#include "NeDOClothComponent.h"
#include "NeDOGpu.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "KismetProceduralMeshLibrary.h"
#include "RHI.h"
#include "RenderingThread.h"
#include "StaticMeshResources.h"

DEFINE_LOG_CATEGORY_STATIC(LogNeDOCloth, Log, All);

namespace
{
constexpr int32 MaxNodes=8192;
constexpr float NominalStep=1.0f/60.0f;
FVector3f SolverVector(FVector V) { return FVector3f(V.Y,V.Z,V.X)*0.01f; }
FVector UnrealVector(FVector3f V) { return FVector(V.Z,V.X,V.Y)*100.0; }
FVector4f Lane(FVector3f V,float W=0) { return FVector4f(V.X,V.Y,V.Z,W); }

void MakeCape(TArray<FVector>& V,TArray<int32>& T,TArray<FVector2D>& UV)
{
    constexpr int32 Columns=9, Rows=13;
    for(int32 Y=0;Y<Rows;++Y)
    {
        const double H=double(Y)/(Rows-1);
        for(int32 X=0;X<Columns;++X)
        {
            const double U=double(X)/(Columns-1);
            V.Add(FVector(-8*H,(U-0.5)*(36+24*H),-75*H));
            UV.Add(FVector2D(U,H));
            if(X && Y)
            {
                const int32 I=Y*Columns+X;
                T.Append({I-Columns-1,I-1,I,I-Columns-1,I,I-Columns});
            }
        }
    }
}
}

struct FNeDOClothState
{
    TSharedPtr<FNeDOTopology,ESPMode::ThreadSafe> Topology=MakeShared<FNeDOTopology,ESPMode::ThreadSafe>();
    TArray<TSharedRef<FNeDOJob,ESPMode::ThreadSafe>> Pending;
    TArray<FVector> Rest,RenderVertices,Normals;
    TArray<int32> RenderToSim,Triangles;
    FTransform SubmittedTransform;
    double Accumulator=0;
    int32 SubmittedSteps=0;
    int32 Steps=0;

    ~FNeDOClothState()
    {
        ENQUEUE_RENDER_COMMAND(ReleaseNeDOInstance)([Resources=MoveTemp(Topology)](FRHICommandListImmediate&) {});
    }
};

UNeDOClothComponent::UNeDOClothComponent(const FObjectInitializer& ObjectInitializer) : Super(ObjectInitializer)
{
    PrimaryComponentTick.bCanEverTick=true;
    PrimaryComponentTick.TickGroup=TG_PostPhysics;
    SetCollisionEnabled(ECollisionEnabled::NoCollision);
}
UNeDOClothComponent::UNeDOClothComponent(FVTableHelper& Helper) : Super(Helper) {}
UNeDOClothComponent::~UNeDOClothComponent()=default;
void UNeDOClothComponent::BeginPlay() { Super::BeginPlay(); ResetCloth(); }
void UNeDOClothComponent::EndPlay(const EEndPlayReason::Type Reason) { Cloth.Reset(); Super::EndPlay(Reason); }
int32 UNeDOClothComponent::GetCompletedSteps() const { return Cloth ? Cloth->Steps : 0; }

bool UNeDOClothComponent::ResetCloth()
{
    auto Fail=[&](const TCHAR* Why){UE_LOG(LogNeDOCloth,Warning,TEXT("%s: %s"),*GetPathName(),Why);return false;};
    if(!CanRunNeDOOnCurrentRHI()) return Fail(TEXT("NeDO requires SM5 compute, mobile Vulkan or iOS Metal"));
    TUniquePtr<FNeDOClothState> New=MakeUnique<FNeDOClothState>();
    auto& S=*New;
    S.Topology->Weights=LoadNeDOWeights();
    if(!S.Topology->Weights) return Fail(TEXT("Could not load NeDO checkpoint"));
    TArray<FVector2D> UV; TArray<FProcMeshTangent> Tangents;
    if(CapeMesh)
    {
        const FStaticMeshRenderData* RenderData=CapeMesh->GetRenderData();
        if(!RenderData || RenderData->LODResources.IsEmpty() || RenderData->GetCurrentFirstLODIdx(0)!=0 ||
            RenderData->LODResources[0].Sections.IsEmpty() || (!GIsEditor && !CapeMesh->bAllowCPUAccess))
            return Fail(TEXT("Cape requires LOD 0 section 0 with accessible vertex data"));
        const FStaticMeshLODResources& LOD=RenderData->LODResources[0];
        const FStaticMeshSection& Section=LOD.Sections[0];
        const auto& Buffers=LOD.VertexBuffers;
        const uint64 IndexEnd=uint64(Section.FirstIndex)+3ull*Section.NumTriangles;
        if (!Section.NumTriangles || IndexEnd > uint64(LOD.IndexBuffer.GetIndexDataSize())/(LOD.IndexBuffer.Is32Bit()?4u:2u) ||
            Section.MaxVertexIndex >= Buffers.PositionVertexBuffer.GetNumVertices() ||
            Section.MaxVertexIndex >= Buffers.StaticMeshVertexBuffer.GetNumVertices() ||
            !Buffers.PositionVertexBuffer.GetVertexData() || !Buffers.StaticMeshVertexBuffer.GetTangentData() ||
            !Buffers.StaticMeshVertexBuffer.GetNumTexCoords() || !Buffers.StaticMeshVertexBuffer.GetTexCoordData())
            return Fail(TEXT("Cape requires resident CPU indices, positions, tangents and UV0 for LOD 0 section 0"));
        UKismetProceduralMeshLibrary::GetSectionFromStaticMesh(CapeMesh,0,0,S.RenderVertices,S.Triangles,S.Normals,UV,Tangents);
    }
    else MakeCape(S.RenderVertices,S.Triangles,UV);
    if(S.RenderVertices.IsEmpty() || S.RenderVertices.Num()>65536 || S.Triangles.Num()<3) return Fail(TEXT("Invalid cape geometry"));
    TMap<FIntVector,int32> Weld;
    TArray<TMap<int32,float>> Springs;
    TArray<float> Mass;
    double Top=-DBL_MAX;
    for(FVector P:S.RenderVertices)
    {
        const FIntVector Key(FMath::RoundToInt(P.X*1000),FMath::RoundToInt(P.Y*1000),FMath::RoundToInt(P.Z*1000));
        int32* Found=Weld.Find(Key);
        if(Found){S.RenderToSim.Add(*Found);continue;}
        int32 I=S.Rest.Add(P); Weld.Add(Key,I); S.RenderToSim.Add(I); Top=FMath::Max(Top,P.Z);
    }
    const int32 N=S.Rest.Num();
    if(N>MaxNodes) return Fail(TEXT("Cape exceeds the single-layer prototype limit of 8192 welded vertices"));
    Springs.SetNum(N); Mass.SetNumZeroed(N);
    TMap<FIntPoint,int32> Opposite;
    auto AddEdge=[&](int32 A,int32 B,int32 C)
    {
        Springs[A].Add(B,18.f); Springs[B].Add(A,18.f);
        FIntPoint Key(FMath::Min(A,B),FMath::Max(A,B));
        if(int32* D=Opposite.Find(Key))
        {
            if(*D!=C && !Springs[C].Contains(*D)){Springs[C].Add(*D,0.12f); Springs[*D].Add(C,0.12f);}
        }
        else Opposite.Add(Key,C);
    };
    for(int32 I=0;I+2<S.Triangles.Num();I+=3)
    {
        int32 A=S.RenderToSim[S.Triangles[I]],B=S.RenderToSim[S.Triangles[I+1]],C=S.RenderToSim[S.Triangles[I+2]];
        if(A==B || B==C || A==C) continue;
        const double Area=0.5e-4*FVector::CrossProduct(S.Rest[B]-S.Rest[A],S.Rest[C]-S.Rest[A]).Size();
        if(Area<1e-12) continue;
        AddEdge(A,B,C); AddEdge(B,C,A); AddEdge(C,A,B);
        const float Share=Area*0.2/3; Mass[A]+=Share; Mass[B]+=Share; Mass[C]+=Share;
    }
    TSet<int32> Pins;
    for(int32 I:PinnedVertices)
    {
        if(!S.RenderToSim.IsValidIndex(I)) return Fail(TEXT("PinnedVertices contains an invalid section vertex index"));
        Pins.Add(S.RenderToSim[I]);
    }
    for(int32 I=0;I<N;++I)
    {
        if(Mass[I]<=0) return Fail(TEXT("Mesh contains isolated or degenerate vertices"));
        if(PinnedVertices.IsEmpty() && S.Rest[I].Z>=Top-FMath::Max(0.f,TopPinBandCm)) Pins.Add(I);
        uint32 Start=S.Topology->Edges.Num();
        Springs[I].KeySort(TLess<int32>());
        for(auto& E:Springs[I])
            S.Topology->Edges.Add({uint32(E.Key),float(FVector::Dist(S.Rest[I],S.Rest[E.Key])*0.01),E.Value,uint32(E.Value>1)});
        S.Topology->Rows.Add(FUintVector2(Start,S.Topology->Edges.Num()-Start));
        FNeDONode Node;
        Node.GradientMass=FVector4f(0,0,0,0); Node.Update=FVector4f(0,0,0,0);
        Node.PositionPin=Lane(SolverVector(S.Rest[I]),Pins.Contains(I)?1.f:0.f);
        Node.GradientMass.W=Mass[I]; Node.LogScale=FVector4f(-9.21034037f,-9.21034037f,-9.21034037f,0);
        S.Topology->InitialNodes.Add(Node);
        S.Topology->InitialPositions.Add(Node.PositionPin);
    }
    if(Pins.IsEmpty() || Pins.Num()==N) return Fail(TEXT("Cape needs both pinned and free vertices"));
    S.SubmittedTransform=GetComponentTransform();
    S.Normals.SetNumZeroed(S.RenderVertices.Num());
    TArray<int32> RenderTriangles=S.Triangles;
    // Both sides of an unlined cape remain visible with a one-sided material.
    for(int32 I=0;I<S.Triangles.Num();I+=3) RenderTriangles.Append({S.Triangles[I+2],S.Triangles[I+1],S.Triangles[I]});
    CreateMeshSection(0,S.RenderVertices,RenderTriangles,S.Normals,UV,{},Tangents,false);
    if(CapeMesh && !GetMaterial(0)) SetMaterial(0,CapeMesh->GetMaterial(CapeMesh->GetRenderData()->LODResources[0].Sections[0].MaterialIndex));
    Cloth=MoveTemp(New);
    SetComponentTickEnabled(true);
    return true;
}

void UNeDOClothComponent::TickComponent(float DeltaTime,ELevelTick TickType,FActorComponentTickFunction* TickFunction)
{
    Super::TickComponent(DeltaTime,TickType,TickFunction);
    if(!Cloth) return;
    auto& S=*Cloth;
    S.Accumulator=FMath::Min(S.Accumulator+DeltaTime,4.0*NominalStep);
    const FTransform Transform=GetComponentTransform();
    const float MotionInfluence=FMath::Clamp(WorldMotionInfluence,0.f,1.f);
    TSharedPtr<FNeDOJob,ESPMode::ThreadSafe> Latest;
    while(!S.Pending.IsEmpty() && S.Pending[0]->Done.load())
    {
        Latest=S.Pending[0];
        S.Pending.RemoveAt(0,1,EAllowShrinking::No);
        if(!Latest->Valid){UE_LOG(LogNeDOCloth,Error,TEXT("GPU cloth readback failed"));Cloth.Reset();return;}
    }
    if(Latest)
    {
        for(const FVector4f& P:Latest->Positions)
        {
            if(P.W==0 || P.ContainsNaN() || FVector3f(P).SizeSquared()>1e6f)
            {UE_LOG(LogNeDOCloth,Error,TEXT("Invalid GPU cloth result"));Cloth.Reset();return;}
        }
        S.Steps=Latest->Step;
        FTransform DisplayFrame;
        DisplayFrame.Blend(Transform,Latest->Transform,MotionInfluence);
        for(int32 I=0;I<S.RenderVertices.Num();++I)
        {
            const int32 V=S.RenderToSim[I];
            if(S.Topology->InitialNodes[V].PositionPin.W>0)
            {
                S.RenderVertices[I]=S.Rest[V];
                continue;
            }
            // The torso can move between GPU submission and display. Keep the visible surface outside its current pose.
            FVector Point=Transform.InverseTransformPosition(DisplayFrame.TransformPosition(UnrealVector(FVector3f(Latest->Positions[V]))));
            FVector Offset=Point-BodyCenterCm;
            const double Half=FMath::Max(0.f,BodyHalfSegmentCm);
            Offset.Z-=FMath::Clamp(Offset.Z,-Half,Half);
            const double DistSq=Offset.SizeSquared();
            if(BodyRadiusCm>0 && DistSq<FMath::Square(double(BodyRadiusCm)))
            {
                const FVector Normal=Offset.GetSafeNormal(UE_SMALL_NUMBER,FVector(-1,0,0));
                Point+=Normal*(BodyRadiusCm-FMath::Sqrt(DistSq));
            }
            S.RenderVertices[I]=Point;
        }
        for(auto& Normal:S.Normals) Normal=FVector::ZeroVector;
        for(int32 I=0;I<S.Triangles.Num();I+=3)
        {
            int32 A=S.Triangles[I],B=S.Triangles[I+1],C=S.Triangles[I+2];
            FVector Normal=FVector::CrossProduct(S.RenderVertices[C]-S.RenderVertices[A],S.RenderVertices[B]-S.RenderVertices[A]);
            S.Normals[A]+=Normal; S.Normals[B]+=Normal; S.Normals[C]+=Normal;
        }
        for(auto& Normal:S.Normals) Normal.Normalize();
        UpdateMeshSection(0,S.RenderVertices,S.Normals,{},{},{});
    }
    const int32 Count=FMath::FloorToInt(S.Accumulator/NominalStep);
    if(Count==0) return;
    const FTransform StartTransform=S.SubmittedTransform;
    const double Interval=S.Accumulator;
    S.Accumulator-=Count*double(NominalStep);
    for(int32 I=0; I<Count; ++I)
    {
        FTransform StepTransform;
        StepTransform.Blend(StartTransform,Transform,(I+1)*double(NominalStep)/Interval);
        auto Job=MakeShared<FNeDOJob,ESPMode::ThreadSafe>();
        Job->Transform=StepTransform;
        Job->Step=++S.SubmittedSteps;
        Job->DeltaTime=NominalStep;
        Job->Iterations=FMath::Clamp(Iterations,1,30);
        Job->CapsuleCenter=SolverVector(BodyCenterCm);
        Job->CapsuleRadius=FMath::Max(0.f,BodyRadiusCm)*0.01f;
        Job->CapsuleHalfSegment=FMath::Max(0.f,BodyHalfSegmentCm)*0.01f;
        Job->Gravity=SolverVector(StepTransform.InverseTransformVector(FVector(0,0,GetWorld()->GetGravityZ())));
        FTransform InertialFrame;
        InertialFrame.Blend(StepTransform,S.SubmittedTransform,MotionInfluence);
        auto Axis=[&](FVector3f Unit)
        {
            return SolverVector(StepTransform.InverseTransformVector(InertialFrame.TransformVector(UnrealVector(Unit))));
        };
        Job->FrameX=Axis(FVector3f(1,0,0));
        Job->FrameY=Axis(FVector3f(0,1,0));
        Job->FrameZ=Axis(FVector3f(0,0,1));
        Job->FrameOrigin=SolverVector(StepTransform.InverseTransformPosition(InertialFrame.GetTranslation()));
        Job->ReadPositions=(I+1==Count && S.Pending.Num()<4);
        if(Job->ReadPositions) S.Pending.Add(Job);
        DispatchNeDO(S.Topology.ToSharedRef(),Job);
        S.SubmittedTransform=StepTransform;
    }
}
