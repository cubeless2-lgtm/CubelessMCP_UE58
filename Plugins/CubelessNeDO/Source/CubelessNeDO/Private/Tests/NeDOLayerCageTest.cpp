#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "NeDOClothComponent.h"
#include "NeDOGarmentBinding.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"

namespace
{
class FDryadLayerPlayback : public IAutomationLatentCommand
{
public:
    FDryadLayerPlayback(FAutomationTestBase& InTest,UNeDOClothComponent* InInner,UNeDOClothComponent* InOuter,USkeletalMeshComponent* Source)
        : Test(InTest),Inner(InInner),Outer(InOuter),OuterSource(Source) {}
    bool Update() override
    {
        auto* A=Inner.Get();
        if (!A || FPlatformTime::Seconds()>Timeout)
        {
            Test.AddError(TEXT("Paired Dryad playback timed out"));
            Cleanup();
            return true;
        }
        if (!A->GetProcMeshSection(0) || !A->IsMeshSectionVisible(0) || !A->GetCompletedSteps()) return false;
        if (Frames>=45)
        {
            if (A->GetProcMeshSection(0)->ProcVertexBuffer.Num()!=A->GarmentBinding->Vertices.Num()) return false;
            Test.AddInfo(TEXT("The lining resumed independent NeDO playback after removing its partner"));
            return true;
        }
        auto* B=Outer.Get();
        if (!B || !B->GetProcMeshSection(0) || !B->IsMeshSectionVisible(0) || !B->GetCompletedSteps()) return false;
        const int Original=A->GarmentBinding->Triangles.Num();
        if (A->GetProcMeshSection(0)->ProcIndexBuffer.Num()<=Original ||
            B->GetProcMeshSection(0)->ProcIndexBuffer.Num()<=Original)
        {
            Test.AddError(TEXT("The cooked layer profile did not reach both drawn meshes"));
            Cleanup();
            return true;
        }
        if (++Frames==45)
        {
            TSet<FIntVector> FullMesh;
            for (const auto& V:A->GarmentBinding->Vertices)
                FullMesh.Add(FIntVector(FMath::RoundToInt(V.Position.X*1000),FMath::RoundToInt(V.Position.Y*1000),FMath::RoundToInt(V.Position.Z*1000)));
            Test.TestEqual(TEXT("Bonded lining submits no extra GPU work"),A->GetDispatchedVertexCount(),0);
            Test.TestTrue(TEXT("Dryad driver uses a compact GPU region"),B->GetDispatchedVertexCount()>0 && B->GetDispatchedVertexCount()<FullMesh.Num());
            Test.AddInfo(FString::Printf(TEXT("Cooked Dryad driver dispatched %d of %d welded vertices"),B->GetDispatchedVertexCount(),FullMesh.Num()));
            Cleanup();
        }
        return false;
    }
private:
    void Cleanup()
    {
        if (auto* B=Outer.Get()) B->DestroyComponent();
        if (auto* Source=OuterSource.Get()) Source->DestroyComponent();
        Outer.Reset(); OuterSource.Reset();
    }
    FAutomationTestBase& Test;
    TWeakObjectPtr<UNeDOClothComponent> Inner,Outer;
    TWeakObjectPtr<USkeletalMeshComponent> OuterSource;
    int Frames=0;
    double Timeout=FPlatformTime::Seconds()+40.;
};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FNeDODryadLayerGame,"Cubeless.NeDO.DryadLayerPlayback",
    EAutomationTestFlags::ClientContext|EAutomationTestFlags::ProductFilter)
bool FNeDODryadLayerGame::RunTest(const FString&)
{
    for (const auto& Context:GEngine->GetWorldContexts())
    {
        auto* World=Context.World();
        if (!World || !World->IsGameWorld()) continue;
        for (TActorIterator<AActor> It(World);It;++It)
        {
            auto* A=It->FindComponentByClass<UNeDOClothComponent>();
            if (!A || !A->GarmentBinding) continue;
            auto* Original=Cast<USkeletalMeshComponent>(A->GetAttachParent());
            if (!Original || !Original->LeaderPoseComponent.IsValid()) continue;
            auto* Source=NewObject<USkeletalMeshComponent>(*It);
            It->AddInstanceComponent(Source);
            Source->SetupAttachment(Original->GetAttachParent()); Source->SetRelativeTransform(Original->GetRelativeTransform());
            Source->SetSkeletalMesh(Original->GetSkeletalMeshAsset()); Source->RegisterComponent();
            Source->SetLeaderPoseComponent(Original->LeaderPoseComponent.Get(),true); Source->SetForcedLOD(1);
            auto* Outer=NewObject<UNeDOClothComponent>(*It);
            It->AddInstanceComponent(Outer); Outer->SetupAttachment(Source);
            Outer->GarmentBinding=A->GarmentBinding; Outer->GarmentComponentName=Source->GetFName();
            Outer->BoneInfluence=A->BoneInfluence; Outer->BoneInfluenceOverrides=A->BoneInfluenceOverrides;
            Outer->FixedUpperFraction=A->FixedUpperFraction; Outer->bCompactBoneRegion=A->bCompactBoneRegion;
            Outer->GarmentLayerOrder=A->GarmentLayerOrder+1; Outer->RegisterComponent();
            ADD_LATENT_AUTOMATION_COMMAND(FDryadLayerPlayback(*this,A,Outer,Source));
            return true;
        }
    }
    AddError(TEXT("Run DryadLayerPlayback in L_DryadGarment with its animated skirt actor"));
    return false;
}
#endif
