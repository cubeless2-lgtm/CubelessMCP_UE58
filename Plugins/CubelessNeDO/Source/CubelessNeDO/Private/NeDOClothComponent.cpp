#include "NeDOClothComponent.h"
#include "NeDOGpu.h"
#include "NeDOGarmentBinding.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/Actor.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "PhysicsEngine/SkeletalBodySetup.h"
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
    TWeakObjectPtr<USkeletalMeshComponent> Source;
    TWeakObjectPtr<UNeDOGarmentBinding> Binding;
    bool bHidSource = false;
    bool bGarment = false;
    bool bResumeWithFreshPose = false;
    TSharedPtr<FNeDOJob,ESPMode::ThreadSafe> DisplayJob;
    TArray<FProcMeshTangent> DisplayTangents;
    TArray<int32> Representatives;
    TArray<float> TravelCm;
    TArray<FVector> Skin;
    TArray<FVector4f> Starts, Ends;
    FTransform SubmittedTransform;
    double Accumulator=0;
    int32 SubmittedSteps=0;
    int32 Steps=0;

    ~FNeDOClothState()
    {
        ENQUEUE_RENDER_COMMAND(ReleaseNeDOInstance)([Resources=MoveTemp(Topology)](FRHICommandListImmediate&) {});
    }
};

namespace
{
void GatherBodyShapes(USkeletalMeshComponent& Source, const TArray<FName>& Bones, FNeDOClothState& S)
{
    S.Starts.Reset();
    S.Ends.Reset();
    USkinnedMeshComponent* Body = Source.LeaderPoseComponent.Get();
    if (!Body) Body = &Source;
    const UPhysicsAsset* Asset = Body->GetPhysicsAsset();
    if (!Asset) return;
    const FTransform ToGarment = Body->GetComponentTransform().GetRelativeTransform(Source.GetComponentTransform());
    auto Add = [&](FVector A,FVector B,float Radius)
    {
        if (Radius<=0 || S.Starts.Num()>=12) return;
        S.Starts.Add(Lane(SolverVector(A), Radius*0.01f));
        S.Ends.Add(Lane(SolverVector(B)));
    };
    for (FName Name : Bones)
    {
        const int32 Index = Asset->FindBodyIndex(Name);
        if (!Asset->SkeletalBodySetups.IsValidIndex(Index) || !Asset->SkeletalBodySetups[Index] || Body->GetBoneIndex(Name)==INDEX_NONE) continue;
        const FTransform Bone = Body->GetSocketTransform(Name,RTS_Component)*ToGarment;
        const auto& Geometry = Asset->SkeletalBodySetups[Index]->AggGeom;
        for (const auto& Shape : Geometry.SphylElems)
        {
            const FVector Half = Shape.Rotation.RotateVector(FVector::UpVector)*(Shape.Length*0.5f);
            Add(Bone.TransformPosition(Shape.Center-Half),Bone.TransformPosition(Shape.Center+Half),Shape.Radius*Bone.GetMaximumAxisScale());
        }
        for (const auto& Shape : Geometry.SphereElems)
        {
            const FVector Center = Bone.TransformPosition(Shape.Center);
            Add(Center,Center,Shape.Radius*Bone.GetMaximumAxisScale());
        }
    }
}

FVector ProjectGarment(FVector Point, FVector Animated, float Travel, const FNeDOClothState& S)
{
    FVector3f P = SolverVector(Animated + (Point-Animated).GetClampedToMaxSize(Travel));
    for (int32 I=0; I<S.Starts.Num(); ++I)
    {
        const FVector3f A(S.Starts[I]), Axis=FVector3f(S.Ends[I])-A;
        const FVector3f Delta=P-A-Axis*FMath::Clamp(FVector3f::DotProduct(P-A,Axis)/FMath::Max(Axis.SizeSquared(),1.e-12f),0.f,1.f);
        const float Distance=Delta.Size();
        if (Distance<S.Starts[I].W)
            P+=Delta.GetSafeNormal(UE_SMALL_NUMBER,FVector3f(0,0,-1))*(S.Starts[I].W-Distance);
    }
    return UnrealVector(P);
}
}

UNeDOClothComponent::UNeDOClothComponent(const FObjectInitializer& ObjectInitializer) : Super(ObjectInitializer)
{
    PrimaryComponentTick.bCanEverTick=true;
    PrimaryComponentTick.TickGroup=TG_PostPhysics;
    SetCollisionEnabled(ECollisionEnabled::NoCollision);
}
UNeDOClothComponent::UNeDOClothComponent(FVTableHelper& Helper) : Super(Helper) {}
UNeDOClothComponent::~UNeDOClothComponent()=default;
void UNeDOClothComponent::BeginPlay() { Super::BeginPlay(); ResetCloth(); }
void UNeDOClothComponent::RestoreGarment()
{
    if (!Cloth || !Cloth->bGarment) return;
    auto* Source=Cloth->Source.Get();
    auto* Binding=Cloth->Binding.Get();
    if (Cloth->bHidSource && Binding && Source && Source->GetSkeletalMeshAsset()==Binding->BakedMesh)
        Source->ShowMaterialSection(Binding->MaterialSlot,Binding->BakedSection,true,0);
    if (Source) RemoveTickPrerequisiteComponent(Source);
    ClearMeshSection(0);
    Cloth.Reset();
}
void UNeDOClothComponent::EndPlay(const EEndPlayReason::Type Reason) { RestoreGarment(); Cloth.Reset(); Super::EndPlay(Reason); }
int32 UNeDOClothComponent::GetCompletedSteps() const { return Cloth ? Cloth->Steps : 0; }

bool UNeDOClothComponent::ResetCloth()
{
    RestoreGarment();
    auto Fail=[&](const TCHAR* Why){UE_LOG(LogNeDOCloth,Warning,TEXT("%s: %s"),*GetPathName(),Why);return false;};
    if(!CanRunNeDOOnCurrentRHI()) return Fail(TEXT("NeDO requires SM5 compute, mobile Vulkan or iOS Metal"));
    TUniquePtr<FNeDOClothState> New=MakeUnique<FNeDOClothState>();
    auto& S=*New;
    S.Topology->Weights=LoadNeDOWeights();
    if(!S.Topology->Weights) return Fail(TEXT("Could not load NeDO checkpoint"));
    TArray<FVector2D> UV; TArray<FProcMeshTangent> Tangents;
    TArray<FVector2D> UV1, UV2, UV3;
    TArray<FColor> Colors;
    USkeletalMeshComponent* Source=nullptr;
    if (GarmentBinding)
    {
        TInlineComponentArray<USkeletalMeshComponent*> Candidates(GetOwner());
        for (auto* Candidate : Candidates)
        {
            if (Candidate->GetSkeletalMeshAsset()!=GarmentBinding->BakedMesh ||
                (!GarmentComponentName.IsNone() && Candidate->GetFName()!=GarmentComponentName)) continue;
            if (Candidate==GetAttachParent()) { Source=Candidate; break; }
            if (!Source) Source=Candidate;
            else if (GetAttachParent()!=Candidate && GarmentComponentName.IsNone())
            {
                auto* Parent=Cast<USkeletalMeshComponent>(GetAttachParent());
                if (Parent && Parent->GetSkeletalMeshAsset()==GarmentBinding->BakedMesh) { Source=Parent; break; }
                return Fail(TEXT("More than one matching garment; specify GarmentComponentName"));
            }
        }
        if (!Source || !GarmentBinding->Matches(*Source) || !Source->IsMaterialSectionShown(GarmentBinding->MaterialSlot,0))
            return Fail(TEXT("Expected a baked garment section with its own visible material slot on this actor"));
        for (const auto& V : GarmentBinding->Vertices)
        {
            S.RenderVertices.Add(FVector(V.Position));
            S.Normals.Add(FVector(V.Normal));
            Tangents.Emplace(FVector(V.Tangent), V.FlipTangent);
            UV.Add(FVector2D(V.UV0)); UV1.Add(FVector2D(V.UV1));
            UV2.Add(FVector2D(V.UV2)); UV3.Add(FVector2D(V.UV3));
            Colors.Add(V.Color);
        }
        S.Triangles=GarmentBinding->Triangles;
        S.Source=Source;
        S.Binding=GarmentBinding;
        S.bGarment=true;
        if (!GarmentBinding->Skin(*Source,S.Skin)) return Fail(TEXT("Garment bone transforms unavailable"));
    }
    else if(CapeMesh)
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
    double Top=-DBL_MAX, Bottom=DBL_MAX;
    for(FVector P:S.RenderVertices)
    {
        const FIntVector Key(FMath::RoundToInt(P.X*1000),FMath::RoundToInt(P.Y*1000),FMath::RoundToInt(P.Z*1000));
        int32* Found=Weld.Find(Key);
        if(Found){S.RenderToSim.Add(*Found);continue;}
        int32 I=S.Rest.Add(P); Weld.Add(Key,I);
        S.Representatives.Add(S.RenderToSim.Num());
        S.RenderToSim.Add(I); Top=FMath::Max(Top,P.Z); Bottom=FMath::Min(Bottom,P.Z);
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
        const double Band = Source ? (Top-Bottom)*FMath::Clamp(FixedUpperFraction,0.f,0.99f) : FMath::Max(0.f,TopPinBandCm);
        if(PinnedVertices.IsEmpty() && S.Rest[I].Z>=Top-Band) Pins.Add(I);
        if (Source)
        {
            const float Fraction=PinnedVertices.IsEmpty() ? FMath::Clamp((Top-Band-S.Rest[I].Z)/FMath::Max(Top-Band-Bottom,0.001),0.,1.) : 1.f;
            S.TravelCm.Add(Pins.Contains(I) ? 0.f : FMath::Max(0.f,GarmentTravelCm)*Fraction);
        }
        uint32 Start=S.Topology->Edges.Num();
        Springs[I].KeySort(TLess<int32>());
        for(auto& E:Springs[I])
            S.Topology->Edges.Add({uint32(E.Key),float(FVector::Dist(S.Rest[I],S.Rest[E.Key])*0.01),E.Value,uint32(E.Value>1)});
        S.Topology->Rows.Add(FUintVector2(Start,S.Topology->Edges.Num()-Start));
        FNeDONode Node;
        Node.GradientMass=FVector4f(0,0,0,0); Node.Update=FVector4f(0,0,0,0);
        Node.PositionPin=Lane(SolverVector(Source ? S.Skin[S.Representatives[I]] : S.Rest[I]),Pins.Contains(I)?1.f:0.f);
        Node.GradientMass.W=Mass[I]; Node.LogScale=FVector4f(-9.21034037f,-9.21034037f,-9.21034037f,0);
        S.Topology->InitialNodes.Add(Node);
        S.Topology->InitialPositions.Add(Node.PositionPin);
    }
    if(Pins.IsEmpty() || Pins.Num()==N) return Fail(TEXT("Cape needs both pinned and free vertices"));
    if (Source)
    {
        if (!AttachToComponent(Source,FAttachmentTransformRules::SnapToTargetIncludingScale))
            return Fail(TEXT("Cannot attach the simulated surface to its garment component"));
        SetRelativeTransform(FTransform::Identity);
        AddTickPrerequisiteComponent(Source);
        S.RenderVertices=S.Skin;
        S.DisplayTangents=Tangents;
        SetMaterial(0,Source->GetMaterial(GarmentBinding->MaterialSlot));
    }
    S.SubmittedTransform=GetComponentTransform();
    S.Normals.SetNumZeroed(S.RenderVertices.Num());
    TArray<int32> RenderTriangles=S.Triangles;
    // Both sides of an unlined cape remain visible with a one-sided material.
    if (!Source) for(int32 I=0;I<S.Triangles.Num();I+=3) RenderTriangles.Append({S.Triangles[I+2],S.Triangles[I+1],S.Triangles[I]});
    CreateMeshSection(0,S.RenderVertices,RenderTriangles,S.Normals,UV,UV1,UV2,UV3,Colors,Tangents,false);
    SetMeshSectionVisible(0,!Source);
    if(!Source && CapeMesh && !GetMaterial(0)) SetMaterial(0,CapeMesh->GetMaterial(CapeMesh->GetRenderData()->LODResources[0].Sections[0].MaterialIndex));
    Cloth=MoveTemp(New);
    SetComponentTickEnabled(true);
    return true;
}

void UNeDOClothComponent::TickComponent(float DeltaTime,ELevelTick TickType,FActorComponentTickFunction* TickFunction)
{
    Super::TickComponent(DeltaTime,TickType,TickFunction);
    if(!Cloth) return;
    auto& S=*Cloth;
    if (S.bGarment)
    {
        auto* Source=S.Source.Get();
        if (!Source || !S.Binding.IsValid() || S.Binding!=GarmentBinding || Source->GetSkeletalMeshAsset()!=GarmentBinding->BakedMesh)
        {
            RestoreGarment();
            return;
        }
        const bool Active=Source->GetPredictedLODLevel()==0 && Source->IsVisible() && !Source->bHiddenInGame;
        if (!Active)
        {
            if (S.bHidSource) Source->ShowMaterialSection(GarmentBinding->MaterialSlot,GarmentBinding->SectionIndex,true,0);
            SetMeshSectionVisible(0,false);
            S.bHidSource=false;
            S.Accumulator=0;
            S.bResumeWithFreshPose=true;
            return;
        }
        if (S.bResumeWithFreshPose) { ResetCloth(); return; }
        if (!GarmentBinding->Skin(*Source,S.Skin)) { RestoreGarment(); return; }
        GatherBodyShapes(*Source,CollisionBones,S);
    }
    S.Accumulator=FMath::Min(S.Accumulator+DeltaTime,4.0*NominalStep);
    const FTransform Transform=GetComponentTransform();
    const float MotionInfluence=FMath::Clamp(WorldMotionInfluence,0.f,1.f);
    TSharedPtr<FNeDOJob,ESPMode::ThreadSafe> Latest;
    while(!S.Pending.IsEmpty() && S.Pending[0]->Done.load())
    {
        Latest=S.Pending[0];
        S.Pending.RemoveAt(0,1,EAllowShrinking::No);
        if(!Latest->Valid){UE_LOG(LogNeDOCloth,Error,TEXT("GPU cloth readback failed"));RestoreGarment();Cloth.Reset();return;}
    }
    if (S.bGarment)
    {
        if (Latest) S.DisplayJob=Latest;
        else Latest=S.DisplayJob;
    }
    if(Latest)
    {
        for(const FVector4f& P:Latest->Positions)
        {
            if(P.W==0 || P.ContainsNaN() || FVector3f(P).SizeSquared()>1e6f)
            {UE_LOG(LogNeDOCloth,Error,TEXT("Invalid GPU cloth result"));RestoreGarment();Cloth.Reset();return;}
        }
        S.Steps=Latest->Step;
        FTransform DisplayFrame;
        DisplayFrame.Blend(Transform,Latest->Transform,MotionInfluence);
        for(int32 I=0;I<S.RenderVertices.Num();++I)
        {
            const int32 V=S.RenderToSim[I];
            if(S.Topology->InitialNodes[V].PositionPin.W>0)
            {
                S.RenderVertices[I]=S.bGarment ? S.Skin[I] : S.Rest[V];
                continue;
            }
            // The torso can move between GPU submission and display. Keep the visible surface outside its current pose.
            FVector Point=Transform.InverseTransformPosition(DisplayFrame.TransformPosition(UnrealVector(FVector3f(Latest->Positions[V]))));
            if (S.bGarment)
            {
                S.RenderVertices[I]=ProjectGarment(Point,S.Skin[I],S.TravelCm[V],S);
                continue;
            }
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
        if (S.bGarment)
        {
            for (auto& T : S.DisplayTangents) T.TangentX=FVector::ZeroVector;
            const auto& Verts=GarmentBinding->Vertices;
            for (int32 I=0; I<S.Triangles.Num(); I+=3)
            {
                const int32 A=S.Triangles[I], B=S.Triangles[I+1], C=S.Triangles[I+2];
                const FVector2f U=Verts[B].UV0-Verts[A].UV0, V=Verts[C].UV0-Verts[A].UV0;
                const float Det=U.X*V.Y-U.Y*V.X;
                if (FMath::Abs(Det)<UE_SMALL_NUMBER) continue;
                const FVector T=((S.RenderVertices[B]-S.RenderVertices[A])*V.Y-(S.RenderVertices[C]-S.RenderVertices[A])*U.Y)/Det;
                for (int32 Id : {A,B,C}) S.DisplayTangents[Id].TangentX+=T;
            }
            for (int32 I=0; I<S.DisplayTangents.Num(); ++I)
            {
                FVector& T=S.DisplayTangents[I].TangentX;
                T=(T-S.Normals[I]*FVector::DotProduct(T,S.Normals[I])).GetSafeNormal(UE_SMALL_NUMBER,FVector(Verts[I].Tangent));
            }
        }
        UpdateMeshSection(0,S.RenderVertices,S.Normals,{},{},S.DisplayTangents);
        if (S.bGarment && !S.bHidSource)
        {
            S.Source->ShowMaterialSection(GarmentBinding->MaterialSlot,GarmentBinding->SectionIndex,false,0);
            SetMeshSectionVisible(0,true);
            S.bHidSource=true;
        }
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
        if (S.bGarment)
        {
            Job->CapsuleRadius=0;
            Job->CapsuleStarts=S.Starts;
            Job->CapsuleEnds=S.Ends;
            Job->SkinTargets.Reserve(S.Rest.Num());
            for (int32 V=0; V<S.Rest.Num(); ++V)
                Job->SkinTargets.Add(Lane(SolverVector(S.Skin[S.Representatives[V]]),S.TravelCm[V]*0.01f));
        }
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
