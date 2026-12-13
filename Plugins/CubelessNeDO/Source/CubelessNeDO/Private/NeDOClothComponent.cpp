#include "NeDOClothComponent.h"
#include "NeDOGpu.h"
#include "NeDOStats.h"
#include "NeDOLayerContacts.h"
#include "NeDOLayerCage.h"
#include "NeDOGarmentBinding.h"
#include "NeDOSkirtGuide.h"
#include "Components/SkeletalMeshComponent.h"
#include "Collision.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/Actor.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "PhysicsEngine/SkeletalBodySetup.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "KismetProceduralMeshLibrary.h"
#include "RHI.h"
#include "RenderingThread.h"
#include "ProfilingDebugging/CsvProfiler.h"
#include "StaticMeshResources.h"

DEFINE_LOG_CATEGORY_STATIC(LogNeDOCloth, Log, All);

DEFINE_STAT(STAT_NeDOLayerContacts);
DECLARE_CYCLE_STAT(TEXT("CPU cloth tick (inclusive)"), STAT_NeDOClothTick, STATGROUP_NeDO);
DECLARE_DWORD_COUNTER_STAT(TEXT("Solver steps"), STAT_NeDOSolverSteps, STATGROUP_NeDO);
DECLARE_DWORD_COUNTER_STAT(TEXT("Solver vertices (sum over steps)"), STAT_NeDOSolverVertices, STATGROUP_NeDO);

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

struct FNeDOSeatBox
{
    FTransform ToGarment;
    FVector Extent;
    bool bSeatTop;
};

struct FNeDOClothState
{
    FNeDOSkirtGuide SkirtGuide;
    TSharedPtr<FNeDOTopology,ESPMode::ThreadSafe> Topology=MakeShared<FNeDOTopology,ESPMode::ThreadSafe>();
    TArray<TSharedRef<FNeDOJob,ESPMode::ThreadSafe>> Pending;
    TArray<FVector> Rest,RenderVertices,Normals;
    TArray<int32> RenderToSim,Triangles;
    TWeakObjectPtr<USkeletalMeshComponent> Source;
    TWeakObjectPtr<UNeDOGarmentBinding> Binding;
    bool bHidSource = false;
    bool bWriteMotionVectors = false;
    uint64 LastDisplayFrame = MAX_uint64;
    FTransform LastDisplayTransform = FTransform::Identity;
    TArray<FVector2D> MotionXY, MotionZ;
    bool bGarment = false;
    bool bPainted = false;
    bool bResumeWithFreshPose = false;
    TSharedPtr<FNeDOJob,ESPMode::ThreadSafe> DisplayJob;
    TArray<FProcMeshTangent> DisplayTangents;
    TArray<FVector2D> FaceTangentWeights;
    TArray<FVector4f> CapsuleAxes; // xyz is the segment vector, w its inverse squared length.
    TArray<int32> Representatives;
    TSharedPtr<FNeDOTopology,ESPMode::ThreadSafe> Region;
    TArray<int32> WeldToGPU,GPUToWeld;
    TBitArray<> ActiveNodes;
    bool RegionWasCompact=false;
    bool CachedCompact=false;
    int LastDispatchCount=0;
    TArray<float> TravelCm;
    float CachedInfluence = -1.f;
    TMap<FName,float> CachedOverrides;
    TArray<float> VertexInfluences;
    const FNeDOLayerCage* Cage=nullptr;
    bool DualCage=false;
    int CageLayout=INDEX_NONE;
    TArray<FVector> CagePose,CagePoints,CageNormals;
    TArray<FProcMeshTangent> CageTangents;
    FNeDOLayerSurface LayerSurface;
    FNeDOLayerContactCache LayerContacts;
    const FGuid LayerRevision=FGuid::NewGuid();
    TArray<FGuid> ContactPartners;
    int ContactPointCount=0;
    double ContactReach=-1;

    TArray<FVector> LastLayerPoints,PreviousLayerPoints,ContactCorners;
    TOptional<FProcMeshSection> SharedLayout;
    FTransform PreviousLayerTransform, LastLayerTransform;
    TArray<TWeakObjectPtr<UNeDOClothComponent>> SupportLayers;
    TArray<FVector> Skin;
    TArray<FVector> FilteredSkinOffsets;
    TArray<FNeDOSeatBox> NearbyFurniture;
    TArray<FVector> ContactPoints;
    TArray<FVector4f> Starts, Ends, HullPlanes;
    TArray<FUintVector4> HullRanges;
    FTransform SubmittedTransform;
    double Accumulator=0;
    int32 SubmittedSteps=0;
    int32 Steps=0;

    ~FNeDOClothState()
    {
        ENQUEUE_RENDER_COMMAND(ReleaseNeDOInstance)([Resources=MoveTemp(Topology),Subset=MoveTemp(Region)](FRHICommandListImmediate&) {});
    }
};

namespace
{
void RebuildBoneRegion(FNeDOClothState& S)
{
    const auto& Source=*S.Topology;
    const int Count=Source.InitialNodes.Num();
    TBitArray<> Active(false,Count);
    // A welded UV seam remains dynamic if any of its render vertices uses simulation.
    for (int I=0;I<S.RenderToSim.Num();++I)
    {
        const int Node=S.RenderToSim[I];
        const float Bone=S.VertexInfluences.IsEmpty() ? S.CachedInfluence : S.VertexInfluences[I];
        if (Bone<1.f-UE_SMALL_NUMBER && Source.InitialNodes[Node].PositionPin.W==0) Active[Node]=true;
    }
    if (S.Region && S.RegionWasCompact==S.CachedCompact && S.ActiveNodes==Active) return;
    S.FilteredSkinOffsets.Reset();
    S.ActiveNodes=Active;
    S.RegionWasCompact=S.CachedCompact;
    TBitArray<> Included=Active;
    if (!S.CachedCompact && Active.Contains(true)) Included.Init(true,Count);
    else for (TConstSetBitIterator<> It(Active);It;++It)
    {
        const auto Row=Source.Rows[It.GetIndex()];
        for (uint32 J=Row.X;J<Row.X+Row.Y;++J) Included[Source.Edges[J].Other]=true;
    }

    auto Region=MakeShared<FNeDOTopology,ESPMode::ThreadSafe>();
    Region->Weights=Source.Weights;
    S.WeldToGPU.Init(INDEX_NONE,Count);
    S.GPUToWeld.Reset();
    for (TConstSetBitIterator<> It(Included);It;++It) S.WeldToGPU[It.GetIndex()]=S.GPUToWeld.Add(It.GetIndex());
    for (int Node:S.GPUToWeld)
    {
        auto State=Source.InitialNodes[Node];
        State.PositionPin=Lane(SolverVector(S.Skin[S.Representatives[Node]]),Active[Node] ? 0.f : 1.f);
        Region->InitialNodes.Add(State);
        Region->InitialPositions.Add(State.PositionPin);
        const uint32 Start=Region->Edges.Num();
        const auto Row=Source.Rows[Node];
        for (uint32 J=Row.X;J<Row.X+Row.Y;++J)
        {
            auto Edge=Source.Edges[J];
            const int Other=S.WeldToGPU[Edge.Other];
            if (Other==INDEX_NONE) continue;
            Edge.Other=Other;
            Region->Edges.Add(Edge);
        }
        Region->Rows.Emplace(Start,Region->Edges.Num()-Start);
    }
    // An asynchronous readback is indexed by the graph that submitted it.
    S.Pending.Reset();
    S.DisplayJob.Reset();
    S.LastDispatchCount=0;
    if (S.Region)
    {
        ENQUEUE_RENDER_COMMAND(ReleaseNeDOBoneRegion)([Old=MoveTemp(S.Region)](FRHICommandListImmediate&) {});
    }
    S.Region=Region;
}

void GatherBodyShapes(USkeletalMeshComponent& Source, const TArray<FName>& Bones, FNeDOClothState& S)
{
    S.Starts.Reset();
    S.CapsuleAxes.Reset();
    S.Ends.Reset();
    S.HullPlanes.Reset();
    S.HullRanges.Reset();
    S.LayerContacts.BodyBounds.Reset();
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
        const FVector3f Axis = FVector3f(S.Ends.Last()) - FVector3f(S.Starts.Last());
        S.CapsuleAxes.Add(Lane(Axis, 1.f / FMath::Max(Axis.SizeSquared(), 1.e-12f)));
    };
    for (FName Name : Bones)
    {
        const int32 Index = Asset->FindBodyIndex(Name);
        if (!Asset->SkeletalBodySetups.IsValidIndex(Index) || !Asset->SkeletalBodySetups[Index] || Body->GetBoneIndex(Name)==INDEX_NONE) continue;
        const FTransform Bone = Body->GetSocketTransform(Name,RTS_Component)*ToGarment;
        const auto& Geometry = Asset->SkeletalBodySetups[Index]->AggGeom;
        for (const auto& Shape : Geometry.ConvexElems)
        {
            if (S.HullRanges.Num()>=12) break;
            TArray<FPlane> Planes;
            Shape.GetPlanes(Planes);
            if (Planes.IsEmpty()) continue;
            const uint32 First=S.HullPlanes.Num();
            const auto Matrix=Bone.ToMatrixWithScale();
            for (const auto& Plane:Planes)
            {
                const FPlane Local=Plane.TransformBy(Matrix);
                S.HullPlanes.Emplace(Local.Y,Local.Z,Local.X,-Local.W*0.01);
            }
            S.HullRanges.Emplace(First,uint32(Planes.Num()),0u,0u);
            FBox HullBox(ForceInit);
            for (const FVector& V:Shape.VertexData) HullBox+=Bone.TransformPosition(V);
            S.LayerContacts.BodyBounds.Add(HullBox);
        }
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

void GatherFurniture(USkeletalMeshComponent& Source, const TArray<FNeDOGarmentContactBox>& Contacts,
    float TravelCm, FNeDOClothState& S)
{
    S.NearbyFurniture.Reset();
    if (Contacts.IsEmpty()) return;
    const FBox Reach = FBox(S.Skin).ExpandBy(TravelCm + 1.);
    for (const FNeDOGarmentContactBox& Contact : Contacts)
    {
        const auto* Component = Cast<USceneComponent>(Contact.Surface.GetComponent(Source.GetOwner()));
        if (!Component || !Component->IsRegistered() || !Component->IsVisible() || Component->bHiddenInGame ||
            Contact.HalfExtent.GetMin() <= 0.) continue;
        const FTransform BoxToWorld = FTransform(Contact.Rotation, Contact.Center) * Component->GetComponentTransform();
        const FTransform ToGarment = BoxToWorld.GetRelativeTransform(Source.GetComponentTransform());
        const FVector Extent = Contact.HalfExtent + FVector(0.25);
        const FBox Bounds = FBox(-Extent, Extent).TransformBy(ToGarment);
        if (!Reach.Intersect(Bounds)) continue;
        S.NearbyFurniture.Add({ToGarment, Extent, Contact.bSeatTop});
        if (S.HullRanges.Num() >= 12) continue;
        const uint32 First = S.HullPlanes.Num();
        const FMatrix Matrix = ToGarment.ToMatrixWithScale();
        for (int Axis = 0; Axis < 3; ++Axis)
        {
            for (int Sign : {-1, 1})
            {
                FVector Normal = FVector::ZeroVector;
                Normal[Axis] = Sign;
                const FPlane Plane = FPlane(Normal * Extent[Axis], Normal).TransformBy(Matrix);
                S.HullPlanes.Emplace(Plane.Y, Plane.Z, Plane.X, -Plane.W * .01);
            }
        }
        S.HullRanges.Emplace(First, 6u, 0u, 0u);
        S.LayerContacts.BodyBounds.Add(Bounds);
    }
}

// A triangle can cross a seat edge even when all three vertices are outside.
// Test in furniture space so a moving chair carries its own contact surface.
bool ClearFurnitureBox(const FNeDOSeatBox& Box, TArray<FVector>& Points, const TArray<int32>& Triangles,
    const TArray<int32>& RenderToPoint, TArray<FVector>& LocalPoints)
{
    LocalPoints.Reset(Points.Num());
    for (const FVector& Point : Points) LocalPoints.Add(Box.ToGarment.InverseTransformPosition(Point));
    bool bChanged = false;
    TArray<FVector> Face;
    Face.SetNumUninitialized(3);
    for (int I = 0; I < Triangles.Num(); I += 3)
    {
        int Ids[3];
        for (int K = 0; K < 3; ++K)
        {
            Ids[K] = RenderToPoint.IsEmpty() ? Triangles[I+K] : RenderToPoint[Triangles[I+K]];
            Face[K] = LocalPoints[Ids[K]];
        }
        const FVector Min = Face[0].ComponentMin(Face[1]).ComponentMin(Face[2]);
        const FVector Max = Face[0].ComponentMax(Face[1]).ComponentMax(Face[2]);
        if ((Box.Extent-Min).GetMin() <= 0. || (Max+Box.Extent).GetMin() <= 0.) continue;
        if (!FSeparatingAxisPointCheck(Face, FVector::ZeroVector, Box.Extent, false).bHit) continue;
        double Best = TNumericLimits<double>::Max();
        int BestAxis = 0, BestSign = 1;
        for (int Axis = 0; Axis < 3; ++Axis)
        {
            for (int Sign : {-1, 1})
            {
                if (Box.bSeatTop && Axis == 2 && Sign < 0) continue;
                const double Depth = Box.Extent[Axis] - (Sign > 0 ? Min[Axis] : -Max[Axis]);
                if (Depth < Best) { Best = Depth; BestAxis = Axis; BestSign = Sign; }
            }
        }
        for (int Id : Ids)
        {
            FVector& P = LocalPoints[Id];
            if (BestSign * P[BestAxis] >= Box.Extent[BestAxis]) continue;
            P[BestAxis] = BestSign * (Box.Extent[BestAxis] + .01);
            Points[Id] = Box.ToGarment.TransformPosition(P);
            bChanged = true;
        }
    }
    return bChanged;
}

void ClearFurnitureFaces(FNeDOClothState& S)
{
    if (S.NearbyFurniture.IsEmpty()) return;
    S.ContactPoints.Reset(S.Representatives.Num());
    for (int R : S.Representatives) S.ContactPoints.Add(S.RenderVertices[R]);
    TArray<FVector> Local;
    for (int Pass = 0; Pass < 4; ++Pass)
    {
        bool bMoved = false;
        for (const FNeDOSeatBox& Box : S.NearbyFurniture)
            bMoved |= ClearFurnitureBox(Box, S.ContactPoints, S.Triangles, S.RenderToSim, Local);
        if (!bMoved) break;
    }
    for (int I = 0; I < S.ContactPoints.Num(); ++I) S.ContactPoints[I] -= S.RenderVertices[S.Representatives[I]];
    for (int R = 0; R < S.RenderVertices.Num(); ++R) S.RenderVertices[R] += S.ContactPoints[S.RenderToSim[R]];
}

FVector ProjectGarment(FVector Point, FVector Animated, float Travel, const FNeDOClothState& S)
{
    FVector3f P = SolverVector(Animated + (Point-Animated).GetClampedToMaxSize(Travel));
    for (int32 I=0; I<S.Starts.Num(); ++I)
    {
        const FVector3f Axis(S.CapsuleAxes[I]);
        const FVector3f Relative = P - FVector3f(S.Starts[I]);
        const FVector3f Delta = Relative - Axis * FMath::Clamp((Relative | Axis) * S.CapsuleAxes[I].W, 0.f, 1.f);
        const float DistanceSq = Delta.SizeSquared();
        const float Radius = S.Starts[I].W;
        if (DistanceSq < Radius * Radius)
            P += Delta.GetSafeNormal(UE_SMALL_NUMBER,FVector3f(0,0,-1)) * (Radius - FMath::Sqrt(DistanceSq));
    }
    for (const auto& Range:S.HullRanges)
    {
        float Nearest=-MAX_flt;
        FVector3f Normal=FVector3f::ZeroVector;
        for (uint32 J=Range.X;J<Range.X+Range.Y;++J)
        {
            const auto& Plane=S.HullPlanes[J];
            const float D=(P|FVector3f(Plane))+Plane.W;
            if (D>Nearest) { Nearest=D; Normal=FVector3f(Plane); }
            if (D>=0.f) break;
        }
        if (Nearest<0.f) P-=Nearest*Normal;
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
    for (const auto& Inner:Cloth->SupportLayers)
        if (Inner.IsValid()) RemoveTickPrerequisiteComponent(Inner.Get());
    ClearMeshSection(0);
    if (GetNumSections()>1) ClearMeshSection(1);
    Cloth.Reset();
}
void UNeDOClothComponent::EndPlay(const EEndPlayReason::Type Reason) { RestoreGarment(); Cloth.Reset(); Super::EndPlay(Reason); }
int32 UNeDOClothComponent::GetCompletedSteps() const { return Cloth ? Cloth->Steps : 0; }
int32 UNeDOClothComponent::GetDispatchedVertexCount() const { return Cloth ? Cloth->LastDispatchCount : 0; }

bool UNeDOClothComponent::ResetCloth()
{
    RestoreGarment();
    auto Fail=[&](const TCHAR* Why){UE_LOG(LogNeDOCloth,Warning,TEXT("%s: %s"),*GetPathName(),Why);return false;};
    if(!CanRunNeDOOnCurrentRHI()) return Fail(TEXT("NeDO requires native FP16 inference on a supported compute RHI"));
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
            return Fail(TEXT("Rebake the complete garment material element and verify that its slot is visible on this actor"));
        TInlineComponentArray<UNeDOClothComponent*> Simulations(GetOwner());
        for (const auto* Other:Simulations)
            if (Other!=this && Other->Cloth && Other->Cloth->Source==Source && Other->Cloth->Binding.IsValid() &&
                Other->Cloth->Binding->MaterialSlot==GarmentBinding->MaterialSlot)
                return Fail(TEXT("Another NeDO component already drives this garment material element"));
        S.bPainted = !GarmentBinding->PaintMaskAttribute.IsNone();
        if (S.bPainted)
        {
            if (!GarmentBinding->ReadPaintWeights(S.VertexInfluences))
                return Fail(TEXT("Rebake the garment binding with a valid float paint map"));
            if (!S.VertexInfluences.ContainsByPredicate([](float Weight) { return Weight > UE_SMALL_NUMBER; }))
            {
                SetComponentTickEnabled(false);
                return true;
            }
            // The legacy blend stores bone influence. The brush stores simulation influence.
            for (float& Weight : S.VertexInfluences) Weight = 1.f - Weight;
            S.CachedCompact = true;
        }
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
        if (!S.bPainted) S.SkirtGuide.Initialize(*Source, SkirtGuideBones, S.RenderVertices);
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
    const TArray<int32> WeldGroups=Source ? NeDOGarmentWeldGroups(S.RenderVertices,S.Triangles) : TArray<int32>();
    TMap<FIntVector4,int32> Weld;
    TArray<TMap<int32,float>> Springs;
    TArray<float> Mass;
    double Top=-DBL_MAX, Bottom=DBL_MAX;
    for(FVector P:S.RenderVertices)
    {
        const FIntVector4 Key(FMath::RoundToInt(P.X*1000),FMath::RoundToInt(P.Y*1000),FMath::RoundToInt(P.Z*1000),Source ? WeldGroups[S.RenderToSim.Num()] : 0);
        int32* Found=Weld.Find(Key);
        if(Found){S.RenderToSim.Add(*Found);continue;}
        int32 I=S.Rest.Add(P); Weld.Add(Key,I);
        S.Representatives.Add(S.RenderToSim.Num());
        S.RenderToSim.Add(I); Top=FMath::Max(Top,P.Z); Bottom=FMath::Min(Bottom,P.Z);
    }
    const int32 N=S.Rest.Num();
    if(N>MaxNodes) return Fail(TEXT("Section exceeds the solver limit of 8192 welded vertices"));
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
    if (!S.bPainted) for(int32 I:PinnedVertices)
    {
        if(!S.RenderToSim.IsValidIndex(I)) return Fail(TEXT("PinnedVertices contains an invalid section vertex index"));
        Pins.Add(S.RenderToSim[I]);
    }
    for(int32 I=0;I<N;++I)
    {
        if(Mass[I]<=0) return Fail(TEXT("Mesh contains isolated or degenerate vertices"));
        const double Band = Source ? (Top-Bottom)*FMath::Clamp(FixedUpperFraction,0.f,0.99f) : FMath::Max(0.f,TopPinBandCm);
        if(!S.bPainted && PinnedVertices.IsEmpty() && S.Rest[I].Z>=Top-Band) Pins.Add(I);
        if (Source)
        {
            const float Fraction=!S.bPainted && PinnedVertices.IsEmpty() ? FMath::Clamp((Top-Band-S.Rest[I].Z)/FMath::Max(Top-Band-Bottom,0.001),0.,1.) : 1.f;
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
    if(!S.bPainted && (Pins.IsEmpty() || Pins.Num()==N)) return Fail(TEXT("Cape needs both pinned and free vertices"));
    if (Source)
    {
        if (!AttachToComponent(Source,FAttachmentTransformRules::SnapToTargetIncludingScale))
            return Fail(TEXT("Cannot attach the simulated surface to its garment component"));
        SetRelativeTransform(FTransform::Identity);
        AddTickPrerequisiteComponent(Source);
        if (S.bPainted)
            RebuildBoneRegion(S);
        else
        {
            S.LayerSurface.Build(S.Triangles,S.RenderToSim,N);
            S.Cage=FNeDOLayerCage::Match(*GarmentBinding,S.DualCage);
        }
        S.RenderVertices=S.Skin;
        S.DisplayTangents=Tangents;
        const auto& Verts = GarmentBinding->Vertices;
        S.FaceTangentWeights.Reserve(S.Triangles.Num() / 3);
        for (int32 I = 0; I < S.Triangles.Num(); I += 3)
        {
            const auto& UV0 = Verts[S.Triangles[I]].UV0;
            const FVector2f U = Verts[S.Triangles[I+1]].UV0 - UV0;
            const FVector2f V = Verts[S.Triangles[I+2]].UV0 - UV0;
            const float Det = U.X * V.Y - U.Y * V.X;
            S.FaceTangentWeights.Add(FMath::Abs(Det) < UE_SMALL_NUMBER ? FVector2D::ZeroVector
                : FVector2D(double(V.Y) / Det, -double(U.Y) / Det));
        }
        UMaterialInterface* SourceMaterial = Source->GetMaterial(GarmentBinding->MaterialSlot);
        const auto& Materials = GarmentBinding->BakedMesh->GetMaterials();
        S.bWriteMotionVectors = GarmentBinding->MotionVectorMaterial && Materials.IsValidIndex(GarmentBinding->MaterialSlot) &&
            SourceMaterial == Materials[GarmentBinding->MaterialSlot].MaterialInterface;
        SetMaterial(0, S.bWriteMotionVectors ? GarmentBinding->MotionVectorMaterial.Get() : SourceMaterial);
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
    if (Source && !S.bPainted && bEnableLayerContacts && GetOwner())
    {
        TInlineComponentArray<UNeDOClothComponent*> Components(GetOwner());
        for (auto* Other:Components)
        {
            if (Other==this || !Other->GarmentBinding || !Other->GarmentBinding->PaintMaskAttribute.IsNone() || !Other->bEnableLayerContacts ||
                Other->GarmentBinding->MaterialSlot!=GarmentBinding->MaterialSlot) continue;
            const bool IsFollower=GarmentLayerOrder!=Other->GarmentLayerOrder ?
                GarmentLayerOrder<Other->GarmentLayerOrder : GetFName().LexicalLess(Other->GetFName());
            auto* Follower=IsFollower ? this : Other;
            auto* Support=IsFollower ? Other : this;
            if (Follower->Cloth && !Follower->Cloth->SupportLayers.Contains(Support))
            {
                Follower->AddTickPrerequisiteComponent(Support);
                Follower->Cloth->SupportLayers.Add(Support);
            }
        }
    }
    SetComponentTickEnabled(true);
    return true;
}

void UNeDOClothComponent::UpdateDisplayedSection(const TArray<FVector>& Points, const TArray<FVector>& Normals, const TArray<FProcMeshTangent>& Tangents)
{
    auto& S = *Cloth;
    if (!S.bWriteMotionVectors)
    {
        UpdateMeshSection(0, Points, Normals, {}, {}, Tangents);
        return;
    }
    const auto& Previous = GetProcMeshSection(0)->ProcVertexBuffer;
    const bool bContinuous = S.bHidSource && S.LastDisplayFrame == GFrameCounter - 1 && Previous.Num() == Points.Num();
    S.MotionXY.SetNumUninitialized(Points.Num());
    S.MotionZ.SetNumUninitialized(Points.Num());
    for (int32 I = 0; I < Points.Num(); ++I)
    {
        // The velocity pass already applies the previous primitive transform to the current local point.
        const FVector Delta = bContinuous ? S.LastDisplayTransform.TransformVector(Previous[I].Position - Points[I]) : FVector::ZeroVector;
        S.MotionXY[I] = FVector2D(Delta.X, Delta.Y);
        S.MotionZ[I] = FVector2D(Delta.Z, 0);
    }
    UpdateMeshSection(0, Points, Normals, {}, {}, S.MotionXY, S.MotionZ, {}, Tangents);
    S.LastDisplayTransform = GetComponentTransform();
    S.LastDisplayFrame = GFrameCounter;
}

bool UNeDOClothComponent::DisplayLayerCage()
{
    auto& S=*Cloth;
    if (!S.Cage || !bEnableLayerContacts || !FMath::IsNearlyEqual(LayerThicknessCm,0.15f) || !GetOwner()) return false;
    int Layout=2;
    const UNeDOClothComponent* Driver=this;
    if (!S.DualCage)
    {
        UNeDOClothComponent* Partner=nullptr;
        TInlineComponentArray<UNeDOClothComponent*> Components(GetOwner());
        for (auto* Other:Components)
        {
            if (Other==this || !Other->Cloth || Other->Cloth->bPainted || !Other->GarmentBinding || !Other->bEnableLayerContacts ||
                Other->LayerThicknessCm<=0 || Other->GarmentBinding->MaterialSlot!=GarmentBinding->MaterialSlot) continue;
            const auto& OS=*Other->Cloth;
            if (!OS.Source.IsValid() || !OS.Source->IsVisible() || OS.Source->bHiddenInGame || OS.Source->GetPredictedLODLevel()!=0) continue;
            if (Partner || OS.Cage!=S.Cage || OS.DualCage || !FMath::IsNearlyEqual(Other->LayerThicknessCm,0.15f) ||
                OS.Source->GetAttachParent()!=S.Source->GetAttachParent()) return false;
            const FTransform Relative=Other->GetComponentTransform().GetRelativeTransform(GetComponentTransform());
            if (!Relative.GetTranslation().IsNearlyZero(.1) || !Relative.GetRotation().Equals(FQuat::Identity,.001) ||
                !Relative.GetScale3D().Equals(FVector::OneVector,.08)) return false;
            Partner=Other;
        }
        if (!Partner) return false;
        const bool Inner=GarmentLayerOrder!=Partner->GarmentLayerOrder ? GarmentLayerOrder<Partner->GarmentLayerOrder :
            GetFName().LexicalLess(Partner->GetFName());
        Layout=Inner ? 0 : 1;
        if (Inner)
        {
            Driver=Partner;
            if (!S.SupportLayers.Contains(Partner)) { AddTickPrerequisiteComponent(Partner); S.SupportLayers.Add(Partner); }
        }
    }
    TRACE_CPUPROFILER_EVENT_SCOPE(NeDOLayerContacts);
    SCOPE_CYCLE_COUNTER(STAT_NeDOLayerContacts);
    const auto* Cage=S.Cage;
    if (Driver==this)
    {
        if (S.CageLayout==0) return false;
        // The two plies are bonded. The outer layer's bone-blended NeDO output drives the common cage.
        const int Offset=S.DualCage ? Cage->SourceCount : 0;
        Cage->Fit(MakeArrayView(S.RenderVertices).Slice(Offset,Cage->SourceCount),S.CagePose,[&](int I,FVector P)
        {
            const int R=I+Offset,Node=S.RenderToSim[R];
            const float Influence=S.VertexInfluences.IsEmpty() ? S.CachedInfluence : S.VertexInfluences[R];
            if (S.Topology->InitialNodes[Node].PositionPin.W>0 || Influence>=1.f-UE_SMALL_NUMBER)
                return (S.Skin[R]-P)*0.08;
            const FVector Target=S.Skin[R]+(P-S.Skin[R]).GetClampedToMaxSize(S.TravelCm[Node]);
            FVector Result=Target;
            for (int H=0;H<S.HullRanges.Num();++H)
            {
                if (!S.LayerContacts.BodyBounds[H].IsInsideOrOn(Result)) continue;
                const auto Range=S.HullRanges[H];
                const FVector3f Q=SolverVector(Result);
                float Nearest=-MAX_flt; FVector3f Normal=FVector3f::ZeroVector;
                for (uint32 J=Range.X;J<Range.X+Range.Y;++J)
                {
                    const auto& Plane=S.HullPlanes[J];
                    const float Depth=(Q|FVector3f(Plane))+Plane.W;
                    if (Depth>Nearest) { Nearest=Depth; Normal=FVector3f(Plane); }
                    if (Depth>.001f) break;
                }
                if (Nearest<.001f) Result+=UnrealVector((.001f-Nearest)*Normal);
            }
            return Result-P;
        });
    }
    const auto& Pose=Driver->Cloth->CagePose;
    if (Pose.IsEmpty()) return false;
    if (Driver!=this) S.Steps=Driver->Cloth->Steps;
    if (S.CageLayout!=Layout)
    {
        if (!S.SharedLayout.IsSet()) S.SharedLayout=*GetProcMeshSection(0);
        FProcMeshSection Section;
        if (Layout!=1) Cage->AppendLayout(Section,*GarmentBinding,0,0);
        if (Layout!=0) Cage->AppendLayout(Section,*GarmentBinding,1,S.DualCage ? Cage->SourceCount : 0);
        S.LastDisplayFrame=MAX_uint64;
        SetProcMeshSection(0,Section);
        if (GetNumSections()>1) ClearMeshSection(1);
        S.ContactCorners.Reset(); S.LastLayerPoints.Reset(); S.LayerContacts.bBuilt=false;
        S.CageLayout=Layout;
    }
    const FTransform Local=Driver->GetComponentTransform().GetRelativeTransform(GetComponentTransform());
    S.CagePoints.Reset();
    if (Layout!=1) Cage->AppendPose(S.CagePoints,0,Pose,Local);
    if (Layout!=0) Cage->AppendPose(S.CagePoints,1,Pose,Local);
    auto* Section=GetProcMeshSection(0);
    const auto& Ids=Section->ProcIndexBuffer;
    S.CageNormals.Init(FVector::ZeroVector,S.CagePoints.Num());
    S.CageTangents.SetNum(S.CagePoints.Num());
    for (auto& T:S.CageTangents) T.TangentX=FVector::ZeroVector;
    for (int J=0;J<Ids.Num();J+=3)
    {
        const int A=Ids[J],B=Ids[J+1],C=Ids[J+2];
        const FVector AB=S.CagePoints[B]-S.CagePoints[A],AC=S.CagePoints[C]-S.CagePoints[A];
        const FVector N=AC^AB;
        const FVector2D U=Section->ProcVertexBuffer[B].UV0-Section->ProcVertexBuffer[A].UV0;
        const FVector2D V=Section->ProcVertexBuffer[C].UV0-Section->ProcVertexBuffer[A].UV0;
        const double Det=U.X*V.Y-U.Y*V.X;
        const FVector T=FMath::Abs(Det)>UE_SMALL_NUMBER ? (AB*V.Y-AC*U.Y)/Det : FVector::ZeroVector;
        for (int I:{A,B,C}) { S.CageNormals[I]+=N; S.CageTangents[I].TangentX+=T; }
    }
    for (int I=0;I<S.CagePoints.Num();++I)
    {
        auto& N=S.CageNormals[I]; N.Normalize();
        auto& T=S.CageTangents[I]; T.TangentX=(T.TangentX-N*(T.TangentX|N)).GetSafeNormal();
        T.bFlipTangentY=Section->ProcVertexBuffer[I].Tangent.bFlipTangentY;
    }
    UpdateDisplayedSection(S.CagePoints,S.CageNormals,S.CageTangents);
    return true;
}

void UNeDOClothComponent::ResolveGarmentLayers()
{
    auto& S=*Cloth;
    S.ContactCorners.Reset(); S.LayerContacts.ExtraSupport.Reset();
    TInlineComponentArray<UNeDOClothComponent*> Components(GetOwner());
    TArray<UNeDOClothComponent*,TInlineAllocator<4>> Supports;
    for (auto* C:Components)
    {
        if (C==this || !C->Cloth || C->Cloth->bPainted || !C->bEnableLayerContacts || C->LayerThicknessCm<=0.f ||
            !C->GarmentBinding || !C->Cloth->bGarment || C->GarmentBinding->MaterialSlot!=GarmentBinding->MaterialSlot) continue;
        if (C->GarmentLayerOrder<GarmentLayerOrder ||
            (C->GarmentLayerOrder==GarmentLayerOrder && !GetFName().LexicalLess(C->GetFName()))) continue;
        Supports.Add(C);
        if (!S.SupportLayers.Contains(C)) { AddTickPrerequisiteComponent(C); S.SupportLayers.Add(C); }
    }
    double MaxOtherTravel=GarmentTravelCm;
    for (const auto* C:Supports) MaxOtherTravel=FMath::Max(MaxOtherTravel,double(C->GarmentTravelCm));
    const double Reach=FMath::Max(double(LayerThicknessCm),MaxOtherTravel+GarmentTravelCm+LayerThicknessCm);
    if (S.ContactReach!=Reach) { S.ContactReach=Reach; S.LayerContacts.bBuilt=false; }
    for (int I=S.SupportLayers.Num()-1;I>=0;--I)
    {
        auto* Previous=S.SupportLayers[I].Get();
        if (Previous && Supports.Contains(Previous)) continue;
        if (Previous) RemoveTickPrerequisiteComponent(Previous);
        S.SupportLayers.RemoveAtSwap(I);
    }
    const int32 Count=S.Rest.Num();
    const bool First=S.LastLayerPoints.Num()!=Count;
    Swap(S.PreviousLayerPoints,S.LastLayerPoints);
    S.LastLayerPoints.SetNumUninitialized(Count);
    if (First) S.PreviousLayerPoints.SetNumUninitialized(Count);
    const auto Transform=GetComponentTransform();
    S.PreviousLayerTransform=First ? Transform : S.LastLayerTransform;
    for (int I=0;I<Count;++I)
    {
        const int R=S.Representatives[I];
        S.LastLayerPoints[I]=S.RenderVertices[R];
        if (First) S.PreviousLayerPoints[I]=S.Skin[R];
    }
    if (S.LayerSurface.IslandCount>1 || !Supports.IsEmpty())
    {
        S.LayerContacts.BodyPlanes.Reset(S.HullPlanes.Num());
        S.LayerContacts.BodyRanges.Reset(S.HullRanges.Num());
        for (const auto& Plane:S.HullPlanes) S.LayerContacts.BodyPlanes.Emplace(Plane.Z,Plane.X,Plane.Y,Plane.W*100.);
        for (const auto& Range:S.HullRanges) S.LayerContacts.BodyRanges.Emplace(Range.X,Range.Y);
        TArray<float> ContactMobility;
        for (int I=0;I<Count;++I)
        {
            float Weight=S.VertexInfluences.IsEmpty() ? S.CachedInfluence : S.VertexInfluences[S.Representatives[I]];
            ContactMobility.Add(S.Topology->InitialNodes[I].PositionPin.W>0 || Weight>=1.f-UE_SMALL_NUMBER ? 0.f : 1.f);
        }
        S.LayerContacts.OriginalPinDepth.Init(0.f,Count*S.LayerContacts.BodyRanges.Num());
        for (int I=0;I<Count;++I) if (ContactMobility[I]==0.f)
        {
            const FVector Skin=S.Skin[S.Representatives[I]];
            for (int H=0;H<S.LayerContacts.BodyRanges.Num();++H)
            {
                const auto Range=S.LayerContacts.BodyRanges[H];
                double Nearest=-DBL_MAX;
                for (int J=Range.X;J<Range.X+Range.Y;++J)
                {
                    const auto& P=S.LayerContacts.BodyPlanes[J];
                    Nearest=FMath::Max(Nearest,Skin.X*P.X+Skin.Y*P.Y+Skin.Z*P.Z+P.W);
                    if (Nearest>0.) break;
                }
                S.LayerContacts.OriginalPinDepth[I*S.LayerContacts.BodyRanges.Num()+H]=FMath::Max(0.,-Nearest);
            }
        }
        TArray<FVector> CurrentSkin;
        CurrentSkin.Reserve(Count);
        for (int R:S.Representatives) CurrentSkin.Add(S.Skin[R]);
        // A single-component element needs no copy of its topology.
        if (Supports.IsEmpty())
        {
            if (!S.ContactPartners.IsEmpty()) { S.ContactPartners.Reset(); S.LayerContacts.bBuilt=false; }
            ResolveNeDOLayers(S.LayerSurface,S.PreviousLayerPoints,S.LastLayerPoints,ContactMobility,LayerThicknessCm,
                S.LayerContacts,S.Rest,Reach,CurrentSkin);
        }
        else
        {
            FNeDOLayerSurface Combined=S.LayerSurface;
            TArray<FVector> Reference=S.Rest;
            TArray<FGuid> Partners;
            TArray<FVector> Previous=S.PreviousLayerPoints, Points=S.LastLayerPoints;
            for (auto* C:Supports)
            {
                const auto& Other=*C->Cloth;
                const auto* SupportSource=Other.Source.Get();
                if (!SupportSource || !SupportSource->IsVisible() || SupportSource->bHiddenInGame || SupportSource->GetPredictedLODLevel()!=0) continue;
                const bool HasDisplay=Other.bHidSource && Other.LastLayerPoints.Num()==Other.Rest.Num();
                Partners.Add(Other.LayerRevision);
                const int32 Base=Points.Num();
                const FTransform ToThis=C->GetComponentTransform().GetRelativeTransform(Transform);
                const FTransform OldToThis=Other.PreviousLayerTransform.GetRelativeTransform(First ? Transform : S.PreviousLayerTransform);
                const bool UseCorners=HasDisplay && Other.ContactCorners.Num()==3*Other.LayerSurface.Faces.Num();
                if (UseCorners) for (auto T:Other.LayerContacts.Bridges) for (int K=0;K<3;++K)
                    S.LayerContacts.ExtraSupport.Add(ToThis.TransformPosition(Other.ContactCorners[T[K]]));
                const int Num=UseCorners ? Other.ContactCorners.Num() : Other.Rest.Num();
                for (int I=0;I<Num;++I)
                {
                    const int Node=UseCorners ? Other.LayerSurface.Faces[I/3][I%3] : I;
                    Reference.Add(ToThis.TransformPosition(Other.Rest[Node]));
                    const FVector P=UseCorners ? Other.ContactCorners[I] :
                        (HasDisplay ? Other.LastLayerPoints[Node] : Other.Skin[Other.Representatives[Node]]);
                    Points.Add(ToThis.TransformPosition(P));
                    Previous.Add(HasDisplay && !UseCorners ? OldToThis.TransformPosition(Other.PreviousLayerPoints[Node]) : Points.Last());
                    ContactMobility.Add(0.f);
                    CurrentSkin.Add(Points.Last());
                }
                for (int F=0;F<Other.LayerSurface.Faces.Num();++F)
                {
                    const auto Face=UseCorners ? FIntVector(3*F,3*F+1,3*F+2) : Other.LayerSurface.Faces[F];
                    Combined.Faces.Add(Face+FIntVector(Base));
                    Combined.Islands.Add(Base);
                }
                ++Combined.IslandCount;
            }
            if (Partners!=S.ContactPartners || S.ContactPointCount!=Points.Num()) { S.ContactPartners=Partners; S.ContactPointCount=Points.Num(); S.LayerContacts.bBuilt=false; }
            ResolveNeDOLayers(Combined,Previous,Points,ContactMobility,LayerThicknessCm,S.LayerContacts,Reference,Reach,CurrentSkin,Count);
            for (int I=0;I<Count;++I) S.LastLayerPoints[I]=Points[I];
        }
        if (S.LayerContacts.Sweep.bIntersectingReference && S.LayerContacts.FittedCorners.Num()>=3*S.LayerSurface.Faces.Num())
            S.ContactCorners.Append(S.LayerContacts.FittedCorners.GetData(),3*S.LayerSurface.Faces.Num());
        TArray<FVector> Delta;
        for (int I=0;I<Count;++I) Delta.Add(S.LastLayerPoints[I]-S.RenderVertices[S.Representatives[I]]);
        for (int R=0;R<S.RenderVertices.Num();++R)
        {
            const int I=S.RenderToSim[R];
            if (S.LayerContacts.Sweep.bIntersectingReference || (ContactMobility[I]>0 && (S.VertexInfluences.IsEmpty() || S.VertexInfluences[R]<1.f-UE_SMALL_NUMBER))) S.RenderVertices[R]+=Delta[I];
        }
    }
    S.LastLayerTransform=Transform;
}

void UNeDOClothComponent::TickComponent(float DeltaTime,ELevelTick TickType,FActorComponentTickFunction* TickFunction)
{
    TRACE_CPUPROFILER_EVENT_SCOPE(NeDOClothTick);
    SCOPE_CYCLE_COUNTER(STAT_NeDOClothTick);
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
        bool Active=Source->GetPredictedLODLevel()==0 && Source->IsVisible() && !Source->bHiddenInGame;
#if PLATFORM_ANDROID || PLATFORM_IOS
        if (Active && MobileSimulationDistanceCm > 0.f)
        {
            const auto& Views = GetWorld()->ViewLocationsRenderedLastFrame;
            // Keep an active garment simulated across small camera movements near the boundary.
            const double Range = MobileSimulationDistanceCm * (S.bHidSource ? 1.15 : 1.0);
            const FVector Center = Source->Bounds.Origin;
            Active = Views.IsEmpty() || Views.ContainsByPredicate([&](const FVector& View)
            {
                return FVector::DistSquared(View, Center) <= FMath::Square(Range);
            });
        }
#endif
        if (!Active)
        {
            if (S.bHidSource) Source->ShowMaterialSection(GarmentBinding->MaterialSlot,GarmentBinding->SectionIndex,true,0);
            SetMeshSectionVisible(0,false);
            if (GetNumSections()>1) SetMeshSectionVisible(1,false);
            S.bHidSource=false;
            S.Accumulator=0;
            S.bResumeWithFreshPose=true;
            return;
        }
        if (S.bResumeWithFreshPose) { ResetCloth(); return; }
        if (!GarmentBinding->Skin(*Source,S.Skin)) { RestoreGarment(); return; }
        if (!S.bPainted)
        {
            S.SkirtGuide.Apply(*Source, WalkingSkirtInfluence, S.Skin);
            GatherBodyShapes(*Source,CollisionBones,S);
            GatherFurniture(*Source,FurnitureContacts,GarmentTravelCm,S);
            const float DefaultInfluence = FMath::Clamp(BoneInfluence,0.f,1.f);
            if (DefaultInfluence != S.CachedInfluence || S.CachedCompact!=bCompactBoneRegion || !S.CachedOverrides.OrderIndependentCompareEqual(BoneInfluenceOverrides))
            {
                S.CachedInfluence = DefaultInfluence;
                S.CachedOverrides = BoneInfluenceOverrides;
                S.VertexInfluences.Reset();
                if (!BoneInfluenceOverrides.IsEmpty())
                {
                    const auto& Skeleton = GarmentBinding->BakedMesh->GetRefSkeleton();
                    for (const auto& Vert : GarmentBinding->Vertices)
                    {
                        double Weighted=0.,WeightSum=0.;
                        for (int32 J=Vert.InfluenceStart; J<Vert.InfluenceStart+Vert.InfluenceCount; ++J)
                        {
                            const float* Override = BoneInfluenceOverrides.Find(Skeleton.GetBoneName(GarmentBinding->Bones[J]));
                            const double W=GarmentBinding->Weights[J];
                            WeightSum+=W;
                            Weighted+=W*(Override ? FMath::Clamp(*Override,0.f,1.f) : DefaultInfluence);
                        }
                        S.VertexInfluences.Add(WeightSum>0. ? float(FMath::Clamp(Weighted/WeightSum,0.,1.)) : DefaultInfluence);
                    }
                }
                S.CachedCompact=bCompactBoneRegion;
                RebuildBoneRegion(S);
            }
        }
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
    if(S.bPainted || Latest || (S.bGarment && (S.GPUToWeld.IsEmpty() || !S.NearbyFurniture.IsEmpty() || (bEnableLayerContacts && LayerThicknessCm>0) || S.CageLayout!=INDEX_NONE)))
    {
        if (Latest)
        {
            for (const FVector4f& P:Latest->Positions)
            {
                if(P.W==0 || P.ContainsNaN() || FVector3f(P).SizeSquared()>1e6f)
                {UE_LOG(LogNeDOCloth,Error,TEXT("Invalid GPU cloth result"));RestoreGarment();Cloth.Reset();return;}
            }
        }
        FTransform DisplayFrame=Transform;
        if (Latest)
        {
            S.Steps=Latest->Step;
            DisplayFrame.Blend(Transform,Latest->Transform,MotionInfluence);
        }
        const bool bFilterOffsets = S.bGarment && GarmentOffsetHalfLife > 0.f;
        const float OffsetAlpha = bFilterOffsets
            ? 1.f - FMath::Exp2(-FMath::Max(0.f, DeltaTime) / GarmentOffsetHalfLife)
            : 1.f;
        if (bFilterOffsets) S.FilteredSkinOffsets.SetNumZeroed(S.RenderVertices.Num());
        else S.FilteredSkinOffsets.Reset();
        for(int32 I=0;I<S.RenderVertices.Num();++I)
        {
            const int32 V=S.RenderToSim[I];
            const int GPU=S.bGarment ? S.WeldToGPU[V] : V;
            if(!Latest || GPU==INDEX_NONE || S.Topology->InitialNodes[V].PositionPin.W>0)
            {
                S.RenderVertices[I]=S.bGarment ? S.Skin[I] : S.Rest[V];
                continue;
            }
            // The torso can move between GPU submission and display. Keep the visible surface outside its current pose.
            FVector Point=Transform.InverseTransformPosition(DisplayFrame.TransformPosition(UnrealVector(FVector3f(Latest->Positions[GPU]))));
            if (S.bGarment)
            {
                const float Influence = S.VertexInfluences.IsEmpty() ? S.CachedInfluence : S.VertexInfluences[I];
                if (Influence >= 1.f - UE_SMALL_NUMBER)
                {
                    S.RenderVertices[I]=S.Skin[I];
                    if (bFilterOffsets) S.FilteredSkinOffsets[I]=FVector::ZeroVector;
                }
                else
                {
                    const FVector Bounded = (Point-S.Skin[I]).GetClampedToMaxSize(S.TravelCm[V]);
                    FVector Offset=Bounded*(1.f-Influence);
                    if (bFilterOffsets)
                    {
                        FVector& History=S.FilteredSkinOffsets[I];
                        History=FMath::Lerp(History,Offset,OffsetAlpha);
                        Offset=History;
                    }
                    S.RenderVertices[I]=S.bPainted ? S.Skin[I]+Offset : ProjectGarment(S.Skin[I]+Offset,S.Skin[I],S.TravelCm[V],S);
                }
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
        const bool Caged=S.bGarment && DisplayLayerCage();
        if (!Caged)
        {
            if (S.CageLayout==0) { ResetCloth(); return; }
            if (S.CageLayout!=INDEX_NONE)
            {
                S.LastDisplayFrame=MAX_uint64;
                SetProcMeshSection(0,S.SharedLayout.GetValue());
                S.SharedLayout.Reset(); S.CageLayout=INDEX_NONE; S.CagePose.Reset();
                SetMeshSectionVisible(0,true);
            }
            if (S.bGarment && !S.bPainted)
            {
                if (bEnableLayerContacts && LayerThicknessCm>0.f) ResolveGarmentLayers();
                else { S.LastLayerPoints.Reset(); S.ContactCorners.Reset(); }
                ClearFurnitureFaces(S);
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
                    const FVector2D W = S.FaceTangentWeights[I/3];
                    const FVector T = (S.RenderVertices[B]-S.RenderVertices[A])*W.X + (S.RenderVertices[C]-S.RenderVertices[A])*W.Y;
                    for (int32 Id : {A,B,C}) S.DisplayTangents[Id].TangentX+=T;
                }
                for (int32 I=0; I<S.DisplayTangents.Num(); ++I)
                {
                    FVector& T=S.DisplayTangents[I].TangentX;
                    T=(T-S.Normals[I]*FVector::DotProduct(T,S.Normals[I])).GetSafeNormal(UE_SMALL_NUMBER,FVector(Verts[I].Tangent));
                }
            }
            if (!S.ContactCorners.IsEmpty())
            {
                if (!S.SharedLayout.IsSet())
                {
                    S.SharedLayout=*GetProcMeshSection(0);
                    FProcMeshSection Split;
                    const auto& Original=S.SharedLayout.GetValue();
                    for (uint32 Index:Original.ProcIndexBuffer)
                    {
                        Split.ProcIndexBuffer.Add(Split.ProcVertexBuffer.Num());
                        Split.ProcVertexBuffer.Add(Original.ProcVertexBuffer[Index]);
                    }
                    Split.SectionLocalBox=Original.SectionLocalBox;
                    S.LastDisplayFrame=MAX_uint64;
                    SetProcMeshSection(0,Split);
                }
                TArray<FVector> Points,Normals;
                TArray<FProcMeshTangent> Tangents;
                Points.Reserve(S.Triangles.Num()); Normals.Reserve(S.Triangles.Num()); Tangents.Reserve(S.Triangles.Num());
                for (int R:S.Triangles)
                {
                    Points.Add(S.RenderVertices[R]); Normals.Add(S.Normals[R]); Tangents.Add(S.DisplayTangents[R]);
                }
                for (int F=0;F<S.LayerSurface.RenderFaces.Num();++F)
                {
                    const int Corner=3*S.LayerSurface.RenderFaces[F];
                    for (int K=0;K<3;++K) Points[Corner+K]=S.ContactCorners[3*F+K];
                }
                UpdateDisplayedSection(Points,Normals,Tangents);
                if (!S.LayerContacts.Bridges.IsEmpty())
                {
                    FProcMeshSection Seam;
                    const auto& Primary=GetProcMeshSection(0)->ProcVertexBuffer;
                    for (auto T:S.LayerContacts.Bridges) for (int K=0;K<3;++K)
                    {
                        const int Corner=T[K],R=3*S.LayerSurface.RenderFaces[Corner/3]+Corner%3;
                        Seam.ProcIndexBuffer.Add(Seam.ProcVertexBuffer.Num());
                        Seam.ProcVertexBuffer.Add(Primary[R]);
                        Seam.SectionLocalBox+=Primary[R].Position;
                    }
                    if (GetMaterial(1)!=GetMaterial(0)) SetMaterial(1,GetMaterial(0));
                    SetProcMeshSection(1,Seam);
                }
                else if (GetNumSections()>1) ClearMeshSection(1);
            }
            else
            {
                if (S.SharedLayout.IsSet())
                {
                    S.LastDisplayFrame=MAX_uint64;
                    SetProcMeshSection(0,S.SharedLayout.GetValue()); S.SharedLayout.Reset();
                    SetMeshSectionVisible(0,true);
                    if (GetNumSections()>1) ClearMeshSection(1);
                }
                UpdateDisplayedSection(S.RenderVertices,S.Normals,S.DisplayTangents);
            }
        }
        if (S.bGarment && !S.bHidSource)
        {
            S.Source->ShowMaterialSection(GarmentBinding->MaterialSlot,GarmentBinding->SectionIndex,false,0);
            SetMeshSectionVisible(0,true);
            S.bHidSource=true;
        }
    }
    // The lining displays the solved cage of its driver.
    if (S.CageLayout==0 || (S.bGarment && S.GPUToWeld.IsEmpty())) { S.LastDispatchCount=0; S.Accumulator=0; S.SubmittedTransform=Transform; return; }
    const double DueSteps = S.Accumulator / NominalStep;
    int32 Count = FMath::Max(0, FMath::FloorToInt(DueSteps));
    if (S.bGarment && UseNeDOMobileStepPacing())
    {
        // Preserve elapsed time as signed debt. A little vsync jitter should not turn
        // adjacent 60 Hz frames into a skipped update and two full solves.
        const bool bNearOneTick = DeltaTime >= 0.75 * NominalStep && DeltaTime <= 1.25 * NominalStep;
        Count = (bNearOneTick && DueSteps >= 0.25 && DueSteps <= 1.75)
            ? 1 : FMath::Max(0, FMath::FloorToInt(DueSteps + 0.5));
    }
    CSV_CUSTOM_STAT_GLOBAL(NeDOFixedSteps, Count, ECsvCustomStatOp::Accumulate);
    CSV_CUSTOM_STAT_GLOBAL(NeDOCatchupComponents, Count > 1 ? 1 : 0, ECsvCustomStatOp::Accumulate);
    if(Count==0) return;
    const FTransform StartTransform=S.SubmittedTransform;
    const double Interval=S.Accumulator;
    S.Accumulator-=Count*double(NominalStep);
    for(int32 I=0; I<Count; ++I)
    {
        FTransform StepTransform;
        StepTransform.Blend(StartTransform,Transform,FMath::Min(1.0,(I+1)*double(NominalStep)/Interval));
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
            const double DistanceCm = FVector::Distance(StartTransform.GetLocation(), Transform.GetLocation());
            const double Turn = StartTransform.GetRotation().AngularDistance(Transform.GetRotation());
            Job->bSteadyGarmentTranslation = Count == 1 && S.NearbyFurniture.IsEmpty()
                && DistanceCm > 0.05 && DistanceCm < 400.0 * NominalStep && Turn < FMath::DegreesToRadians(10.0);
            Job->CapsuleRadius=0;
            Job->CapsuleStarts=S.Starts;
            Job->CapsuleEnds=S.Ends;
            Job->HullPlanes=S.HullPlanes;
            Job->HullRanges=S.HullRanges;
            Job->SkinTargets.Reserve(S.GPUToWeld.Num());
            for (int32 V:S.GPUToWeld)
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
        const auto& GPU=S.bGarment ? S.Region : S.Topology;
        S.LastDispatchCount=GPU->InitialNodes.Num();
        INC_DWORD_STAT(STAT_NeDOSolverSteps);
        INC_DWORD_STAT_BY(STAT_NeDOSolverVertices, S.LastDispatchCount);
        DispatchNeDO(GPU.ToSharedRef(),Job);
        S.SubmittedTransform=StepTransform;
    }
}
