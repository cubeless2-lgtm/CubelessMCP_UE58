#if WITH_DEV_AUTOMATION_TESTS && WITH_EDITOR
#include "Misc/AutomationTest.h"
#include "ClothingAsset.h"
#include "SkeletalMeshClothingSystemUtilities.h"
#include "ClothingSimulationInstance.h"
#include "ClothingAssetFactoryInterface.h"
#include "ClothingSystemEditorInterfaceModule.h"
#include "ClothingSimulationInteractor.h"
#include "ClothingSimulationInterface.h"
#include "ClothingSystemRuntimeTypes.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "AssetCompilingManager.h"
#include "Rendering/SkeletalMeshModel.h"
#include "Rendering/SkeletalMeshLODModel.h"
#include "NeDOClothComponent.h"
#include "NeDOLayerContacts.h"
#include "NeDOLayerCage.h"
#include "NeDOGarmentBinding.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "PhysicsEngine/SkeletalBodySetup.h"
#include "HAL/IConsoleManager.h"
#include "Misc/FileHelper.h"
#include "RHI.h"
#include "Materials/MaterialInterface.h"
#include "UnrealClient.h"

namespace
{
const TCHAR* ReferencePath=TEXT("/Game/_MCP_Temp/NeDO/CubelessTests/Precision/SK_DryadChaos.SK_DryadChaos");
const TCHAR* BodyPath=TEXT("/Game/Characters/StylizedFantasyGirls/Meshes/Dryad/Manny/SK_Body.SK_Body");

void BuildReference()
{
    USkeletalMesh* Mesh=LoadObject<USkeletalMesh>(nullptr,ReferencePath);
    USkeletalMesh* Body=LoadObject<USkeletalMesh>(nullptr,BodyPath);
    if (!Mesh || !Body || !Body->GetPhysicsAsset()) return;
    if (!Mesh->GetMeshClothingAssets().IsEmpty())
    {
        if (!Mesh->HasActiveClothingAssetsForLOD(0))
            FSkeletalMeshClothingSystemUtilities::AssignClothingToSection(Mesh,Mesh->GetMeshClothingAssets()[0],0,0,0,nullptr);
        Mesh->MarkPackageDirty();
        return;
    }
    FModuleManager::Get().LoadModule(TEXT("ClothingSystemEditor"));
    auto& Module=FModuleManager::LoadModuleChecked<FClothingSystemEditorInterfaceModule>("ClothingSystemEditorInterface");
    auto* Factory=Module.GetClothingAssetFactory();
    if (!Factory) return;
    FSkeletalMeshClothBuildParams Params;
    Params.LodIndex=0;
    Params.SourceSection=0;
    Params.bRemoveFromMesh=false;
    Params.AssetName=TEXT("DryadChaosCloth");
    auto* Asset=Cast<UClothingAssetCommon>(Factory->CreateFromSkeletalMesh(Mesh,Params));
    if (!Asset) return;
    auto* Physics=DuplicateObject<UPhysicsAsset>(Body->GetPhysicsAsset(),Asset,TEXT("SkirtCollision"));
    Physics->SkeletalBodySetups.RemoveAll([](const auto& Setup)
    { return !Setup || (Setup->BoneName!="pelvis" && Setup->BoneName!="thigh_l" && Setup->BoneName!="thigh_r"); });
    Physics->ConstraintSetup.Reset();
    Physics->UpdateBodySetupIndexMap();
    Physics->UpdateBoundsBodiesArray();
    Asset->PhysicsAsset=Physics;
    auto& Lod=Asset->LodData[0];
    const auto& Vertices=Lod.PhysicalMeshData.Vertices;
    FBox3f Box(ForceInit);
    for (const auto& V:Vertices) Box+=V;
    const float Cut=FMath::Lerp(Box.Max.Z,Box.Min.Z,0.3f);
    Lod.PointWeightMaps.Reset();
    auto& Mask=Lod.PointWeightMaps.AddDefaulted_GetRef();
    Mask.Name="MaxDistance";
    Mask.bEnabled=true;
    Mask.CurrentTarget=uint8(EWeightMapTargetCommon::MaxDistance);
    for (const auto& V:Vertices) Mask.Values.Add(6.f*FMath::Clamp((Cut-V.Z)/(Cut-Box.Min.Z),0.f,1.f));
    Asset->ApplyParameterMasks(true);
    Mesh->AddClothingAsset(Asset);
    if (!FSkeletalMeshClothingSystemUtilities::AssignClothingToSection(Mesh,Asset,0,0,0,nullptr)) return;
    Mesh->PostEditChange();
    Mesh->MarkPackageDirty();
    UE_LOG(LogTemp,Display,TEXT("DryadChaosReference built with %d points and %d collision bodies"),Vertices.Num(),Physics->SkeletalBodySetups.Num());
}
FAutoConsoleCommand BuildCommand(TEXT("NeDO.BuildDryadChaosReference"),TEXT("Bind Chaos cloth to the duplicated Dryad comparison fixture."),FConsoleCommandDelegate::CreateStatic(&BuildReference));

void VerifySharedElementBake()
{
    auto* Original=LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"));
    if (!Original) return;
    auto* Mesh=DuplicateObject<USkeletalMesh>(Original,GetTransientPackage());
    FAssetCompilingManager::Get().FinishAllCompilation();
    const auto& Sections=Mesh->GetImportedModel()->LODModels[0].Sections;
    if (Sections.Num()<2) { UE_LOG(LogTemp,Error,TEXT("Expected a multi-section material test fixture")); return; }
    auto* Info=Mesh->GetLODInfo(0);
    Info->LODMaterialMap.Init(0,Sections.Num());
    auto* Binding=NewObject<UNeDOGarmentBinding>();
    Binding->SourceMesh=Mesh;
    int32 Expected=0,Count=0;
    for (const auto& Section:Sections) if (!Section.bDisabled) { Expected+=3*Section.NumTriangles; ++Count; }
    auto* Component=NewObject<USkeletalMeshComponent>();
    Component->SetSkeletalMesh(Mesh);
    if (!Binding->BakeGarment() || Binding->Triangles.Num()!=Expected ||
        Binding->BakedSections.Num()!=Count || !Binding->Matches(*Component))
    {
        UE_LOG(LogTemp,Error,TEXT("Shared material bake or runtime validation failed"));
        return;
    }
    UE_LOG(LogTemp,Display,TEXT("Verified complete shared material bake: %d sections, %d triangles"),Count,Expected/3);
}
FAutoConsoleCommand VerifyElementCommand(TEXT("NeDO.VerifySharedElementBake"),TEXT("Verify material remapping on a transient multi-section fixture."),FConsoleCommandDelegate::CreateStatic(&VerifySharedElementBake));

// Feed two complete, posed Dryad copies to one element. Exercise the same UV welding,
 // island construction and final fitted corner stream used by a single NeDO component.
bool VerifyMergedDryad(const UNeDOGarmentBinding& Binding,const TArray<FVector>& Skin,bool Coincident,const FString& Path)
{
    const int N=Skin.Num();
    TArray<FVector> Raw,Posed;
    TArray<int> Indices;
    for (int L=0;L<2;++L)
    {
        const FVector Scale=L && !Coincident ? FVector(1.04,1.04,1.) : FVector::OneVector;
        for (int I=0;I<N;++I) {Raw.Add(FVector(Binding.Vertices[I].Position)*Scale); Posed.Add(Skin[I]*Scale);}
        for (int I:Binding.Triangles) Indices.Add(I+L*N);
    }
    if (FParse::Param(FCommandLine::Get(),TEXT("DryadCageAudit")))
    {
        UNeDOGarmentBinding* Combined=NewObject<UNeDOGarmentBinding>();
        Combined->Vertices.Append(Binding.Vertices); Combined->Vertices.Append(Binding.Vertices);
        Combined->Triangles=Indices;
        for (int I=N;I<2*N;++I) Combined->Vertices[I].Position=FVector3f(Raw[I]);
        bool Dual=false;
        const auto* Cage=FNeDOLayerCage::Match(*Combined,Dual);
        if (!Cage || !Dual) return false;
        TArray<FVector> Pose,Vertices;
        Cage->Fit(MakeArrayView(Posed).Slice(N,N),Pose);
        TArray<FVector3f> Drawn;
        for (int L=0;L<2;++L)
        {
            Vertices.Reset(); Cage->AppendPose(Vertices,L,Pose,FTransform::Identity);
            for (uint32 I:Cage->Layers[L].Indices) Drawn.Add(FVector3f(Vertices[I]));
        }
        return FFileHelper::SaveArrayToFile(MakeArrayView(reinterpret_cast<const uint8*>(Drawn.GetData()),
            Drawn.Num()*int(sizeof(FVector3f))),*Path);
    }
    const auto Groups=NeDOGarmentWeldGroups(Raw,Indices);
    TMap<FIntVector4,int> Weld;
    TArray<int> Remap; TArray<FVector> Rest,Points;
    for (int I=0;I<Raw.Num();++I)
    {
        const auto V=Raw[I];
        const FIntVector4 Key(FMath::RoundToInt(V.X*1000),FMath::RoundToInt(V.Y*1000),FMath::RoundToInt(V.Z*1000),Groups[I]);
        if (const int* Existing=Weld.Find(Key)) Remap.Add(*Existing);
        else {const int J=Rest.Add(V); Weld.Add(Key,J); Remap.Add(J);Points.Add(Posed[I]);}
    }
    FNeDOLayerSurface Surface; Surface.Build(Indices,Remap,Points.Num());
    if (Surface.IslandCount!=2 || Surface.Faces.Num()*3!=Indices.Num()) return false;
    FNeDOLayerContactCache Cache;
    TArray<float> Mobility; Mobility.Init(0.f,Points.Num());
    ResolveNeDOLayers(Surface,Rest,Points,Mobility,0.15,Cache,Rest);
    if (Cache.FittedCorners.Num()!=Indices.Num()) return false;
    TArray<FVector3f> Stored;
    for (const auto& V:Cache.FittedCorners) Stored.Add(FVector3f(V));
    for (auto T:Cache.Bridges) for (int K=0;K<3;++K) Stored.Add(FVector3f(Cache.FittedCorners[T[K]]));
    return FFileHelper::SaveArrayToFile(MakeArrayView(reinterpret_cast<const uint8*>(Stored.GetData()),
        Stored.Num()*int(sizeof(FVector3f))),*Path);
}

class FDryadSamples : public IAutomationLatentCommand
{
public:
    FDryadSamples(FAutomationTestBase& T, UNeDOClothComponent& C, USkeletalMeshComponent& S, USkeletalMeshComponent& B, FString M)
        : Test(T), Cloth(&C), Skirt(&S), Body(&B), Binding(C.GarmentBinding), Mode(M) {}
    bool Update() override
    {
        auto* C=Cloth.Get();
        auto* S=Skirt.Get();
        auto* B=Body.Get();
        const bool Chaos=Mode=="chaos";
        if (!B || !S || !Binding.IsValid()) return Fail(TEXT("Missing Dryad benchmark components"));
        if (Frame==0)
        {
            FParse::Value(FCommandLine::Get(),TEXT("DryadCapture="),CaptureDir);
            FParse::Value(FCommandLine::Get(),TEXT("DryadLayerFrames="),LayerFramesPath);
            if (FParse::Param(FCommandLine::Get(),TEXT("DryadDumpBoneWeights")))
            {
                FString Table=TEXT("render,z,bone,weight\n"),Output;
                for (int I=0;I<Binding->Vertices.Num();++I)
                {
                    const auto& V=Binding->Vertices[I];
                    for (int J=V.InfluenceStart;J<V.InfluenceStart+V.InfluenceCount;++J)
                        Table+=FString::Printf(TEXT("%d,%.5f,%s,%.8f\n"),I,V.Position.Z,*S->GetBoneName(Binding->Bones[J]).ToString(),Binding->Weights[J]);
                }
                if (!FParse::Value(FCommandLine::Get(),TEXT("DryadOutput="),Output) ||
                    !FFileHelper::SaveStringToFile(Table,*(Output+TEXT(".weights.csv")))) return Fail(TEXT("Failed to export Dryad bone weights"));
            }
            B->SetPosition(0,false);
            B->Play(true);
            if (Chaos || Mode=="skin")
            {
                C->DestroyComponent();
                if (Chaos)
                {
                    auto* Mesh=LoadObject<USkeletalMesh>(nullptr,ReferencePath);
                    if (!Mesh || Mesh->GetMeshClothingAssets().IsEmpty()) return Fail(TEXT("Chaos reference mesh has not been authored"));
                    auto* ClothMaterial=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/_MCP_Temp/NeDO/CubelessTests/Precision/MI_DryadClothingReference.MI_DryadClothingReference"));
                    if (!ClothMaterial || !ClothMaterial->CheckMaterialUsage_Concurrent(MATUSAGE_Clothing))
                        return Fail(TEXT("Build the Dryad material reference with Clothing usage enabled"));
                    S->SetMaterial(Binding->MaterialSlot,ClothMaterial);
                    S->SetSkeletalMesh(Mesh);
                    S->SetMaterial(Binding->MaterialSlot,ClothMaterial);
                    S->SetLeaderPoseComponent(B,true);
                    auto* Interactor=S->GetClothingSimulationInteractor();
                    if (!Interactor) return Fail(TEXT("No Chaos interactor"));
                    if (!Interactor->GetClass()->GetName().Contains(TEXT("Chaos"))) return Fail(TEXT("Unexpected cloth solver"));
                    Interactor->SetMaxNumIterations(3);
                    Interactor->SetNumIterations(3);
                    Interactor->SetNumSubsteps(1);
                    auto* Asset=CastChecked<UClothingAssetCommon>(Mesh->GetMeshClothingAssets()[0]);
                    const auto& Rest=Asset->LodData[0].PhysicalMeshData.Vertices;
                    for (const auto& V:Binding->Vertices)
                    {
                        int32 Id=INDEX_NONE;
                        float Best=MAX_flt;
                        for (int32 I=0;I<Rest.Num();++I)
                        {
                            const float Dist=FVector3f::DistSquared(V.Position,Rest[I]);
                            if (Dist<Best) { Best=Dist; Id=I; }
                        }
                        if (Best>0.0001f) return Fail(TEXT("Physical topology differs from source skirt"));
                        Remap.Add(Id);
                    }
                }
            }
            else
            {
                const bool Region=FParse::Param(FCommandLine::Get(),TEXT("DryadBoneRegion"));
                if (!Region) { C->BoneInfluence=0; C->BoneInfluenceOverrides.Empty(); }
                C->bCompactBoneRegion=Region && !FParse::Param(FCommandLine::Get(),TEXT("DryadDenseGraph"));
                if (Region && (C->BoneInfluence!=1.f || C->BoneInfluenceOverrides.FindRef(TEXT("thigh_l"))!=0.f ||
                    !C->BoneInfluenceOverrides.Contains(TEXT("thigh_l")) || !C->BoneInfluenceOverrides.Contains(TEXT("thigh_r"))))
                    return Fail(TEXT("Dryad region preset missing on the game character"));
                if (Mode.StartsWith("double"))
                {
                    auto* Owner=S->GetOwner();
                    auto* OuterSource=NewObject<USkeletalMeshComponent>(Owner,TEXT("OuterDryadSkirt"));
                    Owner->AddInstanceComponent(OuterSource);
                    OuterSource->SetupAttachment(S->GetAttachParent());
                    OuterSource->SetSkeletalMesh(S->GetSkeletalMeshAsset());
                    OuterSource->SetRelativeTransform(S->GetRelativeTransform());
                    OuterSource->SetRelativeScale3D(S->GetRelativeScale3D()*(FParse::Param(FCommandLine::Get(),TEXT("DryadCoincident")) ? FVector::OneVector : FVector(1.04,1.04,1)));
                    OuterSource->RegisterComponent();
                    OuterSource->SetLeaderPoseComponent(B,true);
                    OuterSource->SetForcedLOD(1);
                    auto* Outer=NewObject<UNeDOClothComponent>(Owner,TEXT("OuterDryadSimulation"));
                    Owner->AddInstanceComponent(Outer);
                    Outer->SetupAttachment(OuterSource);
                    Outer->GarmentBinding=C->GarmentBinding;
                    Outer->GarmentComponentName=OuterSource->GetFName();
                    Outer->Iterations=3;
                    Outer->BoneInfluence=C->BoneInfluence;
                    Outer->BoneInfluenceOverrides=C->BoneInfluenceOverrides;
                    Outer->bCompactBoneRegion=C->bCompactBoneRegion;
                    Outer->FixedUpperFraction=C->FixedUpperFraction;
                    Outer->GarmentTravelCm=C->GarmentTravelCm;
                    Outer->GarmentLayerOrder=1;
                    Outer->bEnableLayerContacts=Mode=="doubleon";
                    Outer->RegisterComponent();
                    OuterCloth=Outer;
                }
                C->Iterations=3;
                C->bEnableLayerContacts=Mode=="layers" || Mode=="doubleon";
                if (!C->ResetCloth()) return Fail(TEXT("NeDO reset failed"));
            }
        }
        if (!LayerFramesPath.IsEmpty() && Mode.StartsWith("double") && ((Frame>=1 && Frame<=120) || (Frame>=300 && Frame<360 && Frame%3==0)))
        {
            auto* Outer=OuterCloth.Get();
            if (!Outer || !C->IsMeshSectionVisible(0) || !Outer->IsMeshSectionVisible(0))
                return Fail(TEXT("Both NeDO skirts must be displayed from the first tick"));
            auto& Buffer=Frame<300 ? LayerFrames : WalkFaces;
            for (auto* Layer:{C,Outer})
            {
                const auto* Section=Layer->GetProcMeshSection(0);
                const bool CageAudit=FParse::Param(FCommandLine::Get(),TEXT("DryadCageAudit"));
                if (CageAudit)
                {
                    if (Section->ProcIndexBuffer.Num()<=Binding->Triangles.Num()) return Fail(TEXT("Expected a fitted cage from the first tick"));
                    if (Frame==1)
                    {
                        const FString Name=LayerFramesPath+(Layer==C ? TEXT(".inner.indices") : TEXT(".outer.indices"));
                        const auto& Ids=Section->ProcIndexBuffer;
                        if (!FFileHelper::SaveArrayToFile(MakeArrayView(reinterpret_cast<const uint8*>(Ids.GetData()),Ids.Num()*int(sizeof(uint32))),*Name)) return Fail(TEXT("Missing cage indices"));
                    }
                }
                else if (Section->ProcIndexBuffer.Num()!=Binding->Triangles.Num()) return Fail(TEXT("Layer lost render triangles"));
                for (uint32 Id:Section->ProcIndexBuffer)
                {
                    const FVector3f Point(S->GetComponentTransform().InverseTransformPosition(
                        Layer->GetComponentTransform().TransformPosition(Section->ProcVertexBuffer[Id].Position)));
                    Buffer.Append(reinterpret_cast<const uint8*>(&Point),sizeof(Point));
                }
            }
            auto& Extras=Frame<300 ? LayerExtras : WalkExtras;
            for (auto* Layer:{C,Outer})
            {
                const auto* Seam=Layer->GetProcMeshSection(1);
                const int32 N=Seam && Seam->bSectionVisible ? Seam->ProcIndexBuffer.Num() : 0;
                Extras.Append(reinterpret_cast<const uint8*>(&N),sizeof(N));
                for (int I=0;I<N;++I)
                {
                    const FVector3f Point(S->GetComponentTransform().InverseTransformPosition(
                        Layer->GetComponentTransform().TransformPosition(Seam->ProcVertexBuffer[Seam->ProcIndexBuffer[I]].Position)));
                    Extras.Append(reinterpret_cast<const uint8*>(&Point),sizeof(Point));
                }
            }
            if (Frame==120 && !FFileHelper::SaveArrayToFile(LayerExtras,*(LayerFramesPath+TEXT(".extra")))) return Fail(TEXT("Could not write seam samples"));
            if (Frame==357 && !FFileHelper::SaveArrayToFile(WalkExtras,*(LayerFramesPath+TEXT(".walk.extra")))) return Fail(TEXT("Could not write walk seam samples"));
            if (Frame==120 && !FFileHelper::SaveArrayToFile(LayerFrames,*LayerFramesPath))
                return Fail(TEXT("Could not write contiguous layer frames"));
            if (Frame==357 && !FFileHelper::SaveArrayToFile(WalkFaces,*(LayerFramesPath+TEXT(".walk"))))
                return Fail(TEXT("Could not write walk triangles"));
        }
        if (Frame==40) { B->SetPosition(0,false); B->Play(true); }
        if (Frame>=100 && Frame<300)
        {
            TRACE_CPUPROFILER_EVENT_SCOPE(NeDOBenchmarkFrame);
            if (!Chaos && Mode!="skin" && (!C->IsMeshSectionVisible(0) || C->GetCompletedSteps()<=0)) return Fail(TEXT("NeDO did not advance"));
        }
        if (Frame>=300 && Frame<360 && Frame%3==0)
        {
            TArray<FVector> Skin;
            if (!Binding->Skin(*S,Skin)) return Fail(TEXT("Could not sample animated bones"));
            if (Frame==300 && !LayerFramesPath.IsEmpty() && FParse::Param(FCommandLine::Get(),TEXT("DryadMerged")))
            {
                if (!VerifyMergedDryad(*Binding,Skin,FParse::Param(FCommandLine::Get(),TEXT("DryadCoincident")),LayerFramesPath+TEXT(".single")))
                    return Fail(TEXT("Could not resolve two full Dryad sheets in one element"));
                Test.AddInfo(TEXT("Verified one Dryad element with two complete connected sheets; exported rendered corners and seams"));
            }
            if (Frame==300 && !Chaos && Mode!="skin")
            {
                const int Own=C->GetDispatchedVertexCount();
                const int Other=OuterCloth.IsValid() ? OuterCloth->GetDispatchedVertexCount() : 0;
                Test.AddInfo(FString::Printf(TEXT("Actual GPU dispatch vertices: garment=%d partner=%d"),Own,Other));
                if (Own+Other<=0) return Fail(TEXT("Neither garment submitted NeDO"));
            }
            const FClothSimulData* Data=nullptr;
            if (Chaos)
            {
                S->WaitForExistingParallelClothSimulation_GameThread();
                Data=S->GetCurrentClothingData_AnyThread().Find(0);
                if (!Data || Data->Positions.IsEmpty()) return Fail(TEXT("No Chaos particles after warmup"));
            }
            const auto* PA=B->GetPhysicsAsset();
            if (!PA) return Fail(TEXT("No Dryad body physics asset"));
            for (const auto& Setup:PA->SkeletalBodySetups)
            {
                if (!Setup || (Setup->BoneName!="pelvis" && Setup->BoneName!="thigh_l" && Setup->BoneName!="thigh_r")) continue;
                const auto X=B->GetSocketTransform(Setup->BoneName,RTS_Component)*B->GetComponentTransform().GetRelativeTransform(S->GetComponentTransform());
                auto Record=[&](FVector A,FVector End,float Radius)
                {
                    const FVector3f From(X.TransformPosition(A)),To(X.TransformPosition(End));
                    const float Values[]={From.X,From.Y,From.Z,To.X,To.Y,To.Z,float(Radius*X.GetMaximumAxisScale())};
                    Capsules.Append(reinterpret_cast<const uint8*>(Values),sizeof(Values));
                };
                for (const auto& Shape:Setup->AggGeom.ConvexElems)
                {
                    TArray<FPlane> Planes;
                    Shape.GetPlanes(Planes);
                    const int32 N=Planes.Num();
                    Hulls.Append(reinterpret_cast<const uint8*>(&N),sizeof(N));
                    for (const auto& Plane:Planes)
                    {
                        const FPlane P=Plane.TransformBy(X.ToMatrixWithScale());
                        const FVector4f Equation(P.X,P.Y,P.Z,-P.W);
                        Hulls.Append(reinterpret_cast<const uint8*>(&Equation),sizeof(Equation));
                    }
                }
                for (const auto& Shape:Setup->AggGeom.SphylElems)
                {
                    FVector Half=Shape.Rotation.RotateVector(FVector::UpVector)*(Shape.Length*0.5f);
                    Record(Shape.Center-Half,Shape.Center+Half,Shape.Radius);
                }
                for (const auto& Shape:Setup->AggGeom.SphereElems) Record(Shape.Center,Shape.Center,Shape.Radius);
            }
            if (Mode.StartsWith("double"))
            {
                auto* Outer=OuterCloth.Get();
                if (!Outer || !Outer->IsMeshSectionVisible(0) || !Outer->GetCompletedSteps()) return Fail(TEXT("Outer layer did not advance"));
                for (const auto& V:MakeArrayView(Outer->GetProcMeshSection(0)->ProcVertexBuffer).Left(Binding->Vertices.Num()))
                {
                    const FVector3f P(S->GetComponentTransform().InverseTransformPosition(Outer->GetComponentTransform().TransformPosition(V.Position)));
                    OuterPositions.Append(reinterpret_cast<const uint8*>(&P),sizeof(P));
                }
            }
            if (!CaptureDir.IsEmpty())
                FScreenshotRequest::RequestScreenshot(CaptureDir/FString::Printf(TEXT("frame%03d.png"),(Frame-300)/3),false,false);
            const float Phase=B->GetPosition();
            Samples.Append(reinterpret_cast<const uint8*>(&Phase),sizeof(Phase));
            const auto* Section=(!Chaos && Mode!="skin") ? C->GetProcMeshSection(0) : nullptr;
            const bool Split=Section && Section->ProcVertexBuffer.Num()!=Skin.Num() && !FParse::Param(FCommandLine::Get(),TEXT("DryadCageAudit"));
            if (Split && RepresentativeCorners.IsEmpty())
            {
                RepresentativeCorners.Init(INDEX_NONE,Skin.Num());
                for (int J=0;J<Binding->Triangles.Num();++J) RepresentativeCorners[Binding->Triangles[J]]=J;
            }
            for (int32 I=0;I<Skin.Num();++I)
            {
                FVector P=Skin[I];
                if (Chaos)
                {
                    if (!Data->Positions.IsValidIndex(Remap[I])) return Fail(TEXT("Invalid Chaos particle index"));
                    P=Data->ComponentRelativeTransform.TransformPosition(FVector(Data->Positions[Remap[I]]));
                }
                else if (Section && (!Split || RepresentativeCorners[I]!=INDEX_NONE)) P=Section->ProcVertexBuffer[Split ? RepresentativeCorners[I] : I].Position;
                if (P.ContainsNaN()) return Fail(TEXT("Nonfinite skirt sample"));
                const FVector3f Pair[]={FVector3f(P),FVector3f(Skin[I])};
                Samples.Append(reinterpret_cast<const uint8*>(Pair),sizeof(Pair));
            }
        }
        if (Mode=="lining" && Frame>=300 && Frame<360)
        {
            const auto* Section=C->GetProcMeshSection(0);
            if (!Section) return Fail(TEXT("Missing displayed Dryad skirt"));
            if (PanelSampleIds.IsEmpty())
            {
                const auto& Vertices=Binding->Vertices;
                double Best=0;
                for (int T=0;T<Binding->Triangles.Num();T+=3)
                {
                    FIntVector Face(Binding->Triangles[T],Binding->Triangles[T+1],Binding->Triangles[T+2]);
                    const FVector A(Vertices[Face.X].Position),D(Vertices[Face.Y].Position),E(Vertices[Face.Z].Position);
                    if (FMath::Max3(A.Z,D.Z,E.Z)>90.) continue;
                    const double Area=((D-A)^(E-A)).Size();
                    if (Area>Best) { Best=Area; HemTriangle=Face; }
                }
                if (!Best) return Fail(TEXT("No Dryad hem triangle for lining contact test"));
                // A triangular patch subdivided on both sides of this real garment face.
                constexpr int Width=11;
                for (int Layer=0;Layer<2;++Layer)
                {
                    TArray<int> Rows;
                    for (int Y=0;Y<Width;++Y)
                    {
                        Rows.Add(PanelSampleIds.Num());
                        for (int X=0;X<Width-Y;++X)
                        {
                            const int Id=PanelSampleIds.Num();
                            PanelSampleIds.Add(Id);
                            PanelBary.Add(FVector(1.-(X+Y)/10.,X/10.,Y/10.));
                            PanelMobility.Add(float(Layer));
                            if (X && Y) PanelIndices.Append({Rows[Y-1]+X,Id,Id-1});
                            if (Y) PanelIndices.Append({Rows[Y-1]+X,Rows[Y-1]+X+1,Id});
                        }
                    }
                }
                PanelSurface.Build(PanelIndices,PanelSampleIds,PanelSampleIds.Num());
            }
            const auto& V=Section->ProcVertexBuffer;
            const FVector A=V[HemTriangle.X].Position,D=V[HemTriangle.Y].Position,E=V[HemTriangle.Z].Position;
            const FVector Normal=((D-A)^(E-A)).GetSafeNormal();
            TArray<FVector> Target;
            for (int I=0;I<PanelBary.Num();++I)
            {
                const auto& W=PanelBary[I];
                const double Offset=0.5-1.5*FMath::Abs(FMath::Sin((Frame-300)*0.2));
                Target.Add(A*W.X+D*W.Y+E*W.Z+Normal*(PanelMobility[I]*Offset));
            }
            if (PanelRest.IsEmpty()) { PanelRest=Target; PanelPrevious=Target; }
            ResolveNeDOLayers(PanelSurface,PanelPrevious,Target,PanelMobility,0.15,PanelCache,PanelRest,2.);
            for (int I=PanelBary.Num()/2;I<PanelBary.Num();++I)
                MinPanelGap=FMath::Min(MinPanelGap,(Target[I]-A)|Normal);
            PanelPrevious=MoveTemp(Target);
            if (Frame==359)
            {
                Test.AddInfo(FString::Printf(TEXT("Dryad same-element lining: %d triangles, 60 posed frames, minimum plane clearance %.4f cm"),PanelIndices.Num()/3,MinPanelGap));
                if (MinPanelGap<0.14) return Fail(TEXT("Dryad lining violated minimum clearance"));
            }
        }
        if (Frame==360)
        {
            FString Output;
            if (!FParse::Value(FCommandLine::Get(),TEXT("DryadOutput="),Output) || !FFileHelper::SaveArrayToFile(Samples,*Output)) return Fail(TEXT("Could not save skirt samples"));
            TArray<FVector3f> Rest;
            for (const auto& V:Binding->Vertices) Rest.Add(V.Position);
            if ((!OuterPositions.IsEmpty() && !FFileHelper::SaveArrayToFile(OuterPositions,*(Output+".outer"))) ||
                !FFileHelper::SaveArrayToFile(MakeArrayView(reinterpret_cast<const uint8*>(Rest.GetData()),Rest.Num()*int32(sizeof(FVector3f))),*(Output+".rest")) ||
                !FFileHelper::SaveArrayToFile(MakeArrayView(reinterpret_cast<const uint8*>(Binding->Triangles.GetData()),Binding->Triangles.Num()*int32(sizeof(int32))),*(Output+".tri")) ||
                !FFileHelper::SaveArrayToFile(Hulls,*(Output+".hulls")) ||
                !FFileHelper::SaveArrayToFile(Capsules,*(Output+".capsules"))) return Fail(TEXT("Cannot save benchmark reference geometry"));
            if (Chaos)
            {
                const auto& Instances=S->GetClothingSimulationInstances();
                const auto* Sim=Instances.IsEmpty() ? nullptr : Instances[0].GetClothingSimulation();
                if (!Sim || !Sim->GetNumDynamicParticles()) return Fail(TEXT("No dynamic Chaos particles"));
                Test.AddInfo(FString::Printf(TEXT("Chaos particles %d dynamic %d pinned, %d iterations %d substeps"),
                    Sim->GetNumDynamicParticles(),Sim->GetNumKinematicParticles(),Sim->GetNumIterations(),Sim->GetNumSubsteps()));
            }
            if (Mode!="fp16") return true;
            C->bCompactBoneRegion=true;
            C->BoneInfluenceOverrides.Empty();
            C->BoneInfluence=1.f;
        }
        if (Frame==370 || Frame==380)
        {
            TArray<FVector> Skin;
            if (!Binding->Skin(*S,Skin)) return Fail(TEXT("No bone test pose"));
            for (int32 I=0;I<Skin.Num();++I)
                if (!C->GetProcMeshSection(0)->ProcVertexBuffer[I].Position.Equals(Skin[I],0.001))
                    return Fail(TEXT("Full bone influence failed to match skin within 0.001 cm"));
            if (C->GetDispatchedVertexCount()!=0) return Fail(TEXT("Bone-only garment still dispatches GPU work"));
            if (Frame==380) { C->BoneInfluenceOverrides.Empty(); ++Frame; return false; }
            C->BoneInfluence=0.f;
            for (int32 Id:Binding->Bones) C->BoneInfluenceOverrides.Add(S->GetBoneName(Id),1.f);
        }
        if (Frame==398)
        {
            if (C->GetDispatchedVertexCount()<=0 || !C->IsMeshSectionVisible(0)) return Fail(TEXT("NeDO region did not resume"));
            return true;
        }
        ++Frame;
        return false;
    }
private:
    bool Fail(const TCHAR* Message) { Test.AddError(Message); return true; }
    FAutomationTestBase& Test;
    TWeakObjectPtr<UNeDOClothComponent> Cloth, OuterCloth;
    TWeakObjectPtr<USkeletalMeshComponent> Skirt,Body;
    TWeakObjectPtr<UNeDOGarmentBinding> Binding;
    FString Mode;
    FString CaptureDir,LayerFramesPath;
    TArray<uint8> LayerFrames,WalkFaces,LayerExtras,WalkExtras;
    TArray<int32> RepresentativeCorners;
    TArray<int32> Remap;
    TArray<uint8> Samples, Capsules, Hulls, OuterPositions;
    FNeDOLayerSurface PanelSurface;
    FNeDOLayerContactCache PanelCache;
    FIntVector HemTriangle;
    TArray<int32> PanelSampleIds,PanelIndices;
    TArray<FVector> PanelBary,PanelRest,PanelPrevious;
    TArray<float> PanelMobility;
    double MinPanelGap=DBL_MAX;
    int32 Frame=0;
};
}
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FNeDODryadComparison,"Cubeless.NeDO.DryadComparison",EAutomationTestFlags::ClientContext|EAutomationTestFlags::ProductFilter)
bool FNeDODryadComparison::RunTest(const FString&)
{
    FString Mode;
    if (!FParse::Value(FCommandLine::Get(),TEXT("DryadMode="),Mode)) { AddInfo(TEXT("Requires -DryadMode and the Dryad garment map.")); return true; }
    if (Mode!="fp16" && Mode!="chaos" && Mode!="skin" && Mode!="layers" && Mode!="doubleon" && Mode!="doubleoff" && Mode!="lining") { AddError(TEXT("Unknown DryadMode")); return false; }
    for (const auto& Context:GEngine->GetWorldContexts())
    {
        if (!Context.World() || !Context.World()->IsGameWorld()) continue;
        for (TActorIterator<AActor> It(Context.World());It;++It)
        {
            auto* C=It->FindComponentByClass<UNeDOClothComponent>();
            if (!C || !C->GarmentBinding) continue;
            auto* S=Cast<USkeletalMeshComponent>(C->GetAttachParent());
            auto* B=S ? Cast<USkeletalMeshComponent>(S->LeaderPoseComponent.Get()) : nullptr;
            if (!B) continue;
            ADD_LATENT_AUTOMATION_COMMAND(FDryadSamples(*this,*C,*S,*B,Mode));
            return true;
        }
    }
    AddError(TEXT("No animated Dryad found"));
    return false;
}
#endif
