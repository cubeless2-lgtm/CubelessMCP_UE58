#include "NeDOLayerCage.h"
#include "Interfaces/IPluginManager.h"
#include "Misc/Crc.h"
#include "Misc/FileHelper.h"
#include "Serialization/MemoryReader.h"

namespace
{
TUniquePtr<FNeDOLayerCage> LoadCage()
{
    auto Plugin=IPluginManager::Get().FindPlugin(TEXT("CubelessNeDO"));
    TArray<uint8> Bytes;
    if (!Plugin || !FFileHelper::LoadFileToArray(Bytes,*(Plugin->GetBaseDir()/TEXT("Resources/DryadSkirtLayerCage.bin")))) return {};
    FMemoryReader Reader(Bytes);
    uint32 Magic=0;
    int N=0,Extended=0,Tets=0;
    FVector3f Center;
    auto C=MakeUnique<FNeDOLayerCage>();
    Reader<<Magic<<C->SourceCount<<C->IndexCount<<C->Signature<<N<<Extended<<Tets<<Center;
    if (Magic!=0x32434c4e || C->SourceCount<=0 || C->SourceCount>8192 || C->IndexCount<=0 ||
        C->IndexCount>200000 || N<=0 || N>1000 || Extended<N || Extended>4000 || Tets<=0 || Tets>24000 || Center.ContainsNaN()) return {};
    C->Center=FVector(Center);
    auto Read=[&](auto& Values,int Count)
    {
        Values.SetNumUninitialized(Count);
        Reader.Serialize(Values.GetData(),Count*sizeof(Values[0]));
    };
    Read(C->FitWeights,C->SourceCount*4); Read(C->SourceRest,C->SourceCount); Read(C->ControlRest,Extended);
    Read(C->Interior,N); Read(C->SourceNodes,C->SourceCount); Read(C->SourceWeights,C->SourceCount);
    Read(C->Cholesky,N*N); Read(C->Tetrahedra,Tets); Read(C->RestVolumes,Tets);
    if (Reader.IsError()) return {};
    auto InRange=[](const TArray<FIntVector4>& Indices,int Limit)
    {
        for (auto Ids:Indices) for (int K=0;K<4;++K) if (Ids[K]<0 || Ids[K]>=Limit) return false;
        return true;
    };
    for (int I=0;I<N;++I)
        if (C->Interior[I]<0 || C->Interior[I]>=Extended || !(C->Cholesky[I*N+I]>0)) return {};
    if (!InRange(C->Tetrahedra,Extended) || !InRange(C->SourceNodes,N)) return {};
    for (float Volume:C->RestVolumes) if (!FMath::IsFinite(Volume) || FMath::IsNearlyZero(Volume)) return {};
    for (auto& L:C->Layers)
    {
        int32 Num=0,Indices=0;
        Reader<<Num<<Indices;
        if (Num<C->SourceCount || Num>200000 || Indices<=0 || Indices>1000000 || Indices%3) return {};
        L.Vertices.SetNumUninitialized(Num);
        for (auto& V:L.Vertices)
        {
            Reader<<V.Rest<<V.Source<<V.U<<V.V;
            if (V.Source>=C->SourceCount || V.Source < -(C->IndexCount/3) || V.Rest.ContainsNaN() ||
                !FMath::IsFinite(V.U) || !FMath::IsFinite(V.V)) return {};
        }
        Read(L.Nodes,Num); Read(L.Weights,Num);
        if (Reader.IsError() || !InRange(L.Nodes,Extended)) return {};
        L.Indices.SetNumUninitialized(Indices); Reader.Serialize(L.Indices.GetData(),Indices*sizeof(uint32));
        for (uint32 I:L.Indices) if (I>=uint32(Num)) return {};
    }
    if (Reader.IsError() || Reader.Tell()!=Bytes.Num()) return {};
    return C;
}
}

const FNeDOLayerCage* FNeDOLayerCage::Match(const UNeDOGarmentBinding& B,bool& Dual)
{
    static const auto Profile=LoadCage();
    Dual=false;
    if (!Profile) return nullptr;
    const int N=Profile->SourceCount,T=Profile->IndexCount;
    const bool Two=B.Vertices.Num()==2*N && B.Triangles.Num()==2*T;
    if (!Two && (B.Vertices.Num()!=N || B.Triangles.Num()!=T)) return nullptr;
    uint32 Hash=0;
    for (int I=0;I<N;++I) Hash=FCrc::MemCrc32(&B.Vertices[I].Position,sizeof(FVector3f),Hash);
    if (FCrc::MemCrc32(B.Triangles.GetData(),T*sizeof(int32),Hash)!=Profile->Signature) return nullptr;
    if (Two)
    {
        for (int I=0;I<T;++I) if (B.Triangles[T+I]!=N+B.Triangles[I]) return nullptr;
        for (int I=0;I<N;++I) if (!B.Vertices[I].Position.Equals(B.Vertices[N+I].Position,2.f)) return nullptr;
    }
    Dual=Two;
    return Profile.Get();
}

void FNeDOLayerCage::Fit(TConstArrayView<FVector> Positions,TArray<FVector>& Pose,
    const TFunction<FVector(int,FVector)>& BodyCorrection) const
{
    FVector Affine[4];
    for (int Row=0;Row<4;++Row)
    {
        const float* W=FitWeights.GetData()+Row*SourceCount;
        FVector Sum=FVector::ZeroVector;
        for (int I=0;I<SourceCount;++I) Sum+=Positions[I]*W[I];
        Affine[Row]=Sum;
    }
    const double AffineVolume=FVector::Triple(Affine[1],Affine[2],Affine[3]);
    if (AffineVolume<=0.001)
    {
        if (Pose.Num()==ControlRest.Num()) return;
        for (FVector3f P:ControlRest) Pose.Add(Positions[0]+FVector(P-SourceRest[0]));
        return;
    }
    auto Linear=[&](FVector3f Position)
    {
        const FVector P=FVector(Position)-Center;
        return Affine[0]+P.X*Affine[1]+P.Y*Affine[2]+P.Z*Affine[3];
    };
    const int N=Interior.Num();
    TArray<FVector> Rhs;
    Rhs.Init(FVector::ZeroVector,N);
    for (int I=0;I<SourceCount;++I)
    {
        const FVector Residual=Positions[I]-Linear(SourceRest[I]);
        for (int K=0;K<4;++K) Rhs[SourceNodes[I][K]]+=Residual*SourceWeights[I][K];
    }
    // Solve the regularized least-squares cage fit using the prefactored rest matrix.
    for (int I=0;I<N;++I)
    {
        const float* Row=Cholesky.GetData()+I*N;
        for (int J=0;J<I;++J) Rhs[I]-=Row[J]*Rhs[J];
        Rhs[I]/=Row[I];
    }
    for (int I=N-1;I>=0;--I)
    {
        Rhs[I]/=Cholesky[I*N+I];
        for (int J=0;J<I;++J) Rhs[J]-=Cholesky[I*N+J]*Rhs[I];
    }
    TArray<FVector> Base;
    Base.Reserve(ControlRest.Num());
    for (FVector3f P:ControlRest) Base.Add(Linear(P));
    Pose=Base;
    for (int I=0;I<N;++I) Pose[Interior[I]]+=Rhs[I];
    if (BodyCorrection)
    {
        for (int Pass=0;Pass<3;++Pass) for (int I=0;I<SourceCount;++I)
        {
            const auto T=SourceNodes[I]; const auto W=SourceWeights[I];
            const FVector P=W.X*Pose[Interior[T.X]]+W.Y*Pose[Interior[T.Y]]+W.Z*Pose[Interior[T.Z]]+W.W*Pose[Interior[T.W]];
            const FVector D=BodyCorrection(I,P);
            if (D.IsNearlyZero(.001)) continue;
            const FVector Move=D.GetClampedToMaxSize(2.5)*(.75/W.SizeSquared());
            for (int K=0;K<4;++K) Pose[Interior[T[K]]]+=W[K]*Move;
        }
    }
    // The enclosing boundary follows one orientation-preserving affine transform.
    // With every signed tetrahedron volume positive, the continuous cage cannot fold through itself.
    TBitArray<> Movable(false,Pose.Num());
    for (int I:Interior) Movable[I]=true;
    for (int Pass=0;Pass<24;++Pass)
    {
        bool Valid=true;
        for (int I=0;I<Tetrahedra.Num();++I)
        {
            const auto T=Tetrahedra[I];
            const FVector AB=Pose[T.Y]-Pose[T.X],AC=Pose[T.Z]-Pose[T.X],AD=Pose[T.W]-Pose[T.X];
            const double Volume=FVector::Triple(AB,AC,AD);
            if (Volume/RestVolumes[I]>=0.025*AffineVolume) continue;
            Valid=false;
            FVector G[4];
            G[1]=AC^AD; G[2]=AD^AB; G[3]=AB^AC;
            G[0]=-G[1]-G[2]-G[3];
            double Denominator=0.;
            for (int K=0;K<4;++K) if (Movable[T[K]]) Denominator+=G[K].SizeSquared();
            if (Denominator<UE_SMALL_NUMBER) continue;
            const double Lambda=(0.05*AffineVolume*RestVolumes[I]-Volume)/Denominator;
            for (int K=0;K<4;++K) if (Movable[T[K]]) Pose[T[K]]+=Lambda*G[K];
        }
        if (Valid) return;
    }
    Pose=MoveTemp(Base);
}

void FNeDOLayerCage::AppendPose(TArray<FVector>& Out,int L,TConstArrayView<FVector> Pose,const FTransform& ToLocal) const
{
    const auto& Layer=Layers[L];
    Out.Reserve(Out.Num()+Layer.Vertices.Num());
    for (int I=0;I<Layer.Vertices.Num();++I)
    {
        const auto Nodes=Layer.Nodes[I];
        const auto W=Layer.Weights[I];
        const FVector Position=W.X*Pose[Nodes.X]+W.Y*Pose[Nodes.Y]+W.Z*Pose[Nodes.Z]+W.W*Pose[Nodes.W];
        Out.Add(ToLocal.TransformPosition(Position));
    }
}

void FNeDOLayerCage::AppendLayout(FProcMeshSection& Out,const UNeDOGarmentBinding& B,int L,int Offset) const
{
    const int Start=Out.ProcVertexBuffer.Num();
    for (uint32 I:Layers[L].Indices) Out.ProcIndexBuffer.Add(Start+I);
    for (const auto& V:Layers[L].Vertices)
    {
        const int Face=V.Source<0 ? (-1-V.Source)*3 : 0;
        auto Sample=[&](int K)->const FNeDOGarmentVertex&
        {
            return B.Vertices[Offset+(V.Source>=0 ? V.Source : B.Triangles[Face+K])];
        };
        const auto &A=Sample(0),&D=Sample(1),&E=Sample(2);
        auto UV=[&](auto Field){return FVector2D(A.*Field+(D.*Field-A.*Field)*V.U+(E.*Field-A.*Field)*V.V);};
        auto& P=Out.ProcVertexBuffer.AddDefaulted_GetRef();
        P.Position=FVector(V.Rest); Out.SectionLocalBox+=P.Position;
        P.UV0=UV(&FNeDOGarmentVertex::UV0); P.UV1=UV(&FNeDOGarmentVertex::UV1);
        P.UV2=UV(&FNeDOGarmentVertex::UV2); P.UV3=UV(&FNeDOGarmentVertex::UV3);
        P.Normal=FVector(A.Normal+(D.Normal-A.Normal)*V.U+(E.Normal-A.Normal)*V.V).GetSafeNormal();
        P.Tangent=FProcMeshTangent(FVector(A.Tangent+(D.Tangent-A.Tangent)*V.U+(E.Tangent-A.Tangent)*V.V).GetSafeNormal(),A.FlipTangent);
        P.Color=(FLinearColor(A.Color)*(1.f-V.U-V.V)+FLinearColor(D.Color)*V.U+FLinearColor(E.Color)*V.V).ToFColorSRGB();
    }
}
