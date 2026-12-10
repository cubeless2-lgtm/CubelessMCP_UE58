#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "NeDOCapeMotion.h"
#include "Components/SkinnedMeshComponent.h"
#include "ClothingSystemRuntimeTypes.h"
#include "Engine/Engine.h"
#include "Engine/SkinnedAsset.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "PhysicsEngine/SkeletalBodySetup.h"
#include "UObject/StructOnScope.h"

// The baseline is an optional test fixture. Its class and asset are loaded only when this test runs.
namespace
{
class FExerciseChaosReference : public IAutomationLatentCommand
{
    FAutomationTestBase* Test;
    TWeakObjectPtr<AActor> Actor;
    TWeakObjectPtr<USkinnedMeshComponent> Cape;
    TStrongObjectPtr<UPhysicsAsset> Collider;
    int32 Steps=0;
    double StartTime;
    double Deadline=FPlatformTime::Seconds()+60;
    FVector3f TipRest;
    int32 TipIndex=INDEX_NONE;
    float MaxTip=0, MaxPenetration=0;
public:
    FExerciseChaosReference(FAutomationTestBase* T,AActor* A,USkinnedMeshComponent* C,UPhysicsAsset* P)
        : Test(T),Actor(A),Cape(C),Collider(P),StartTime(A->GetWorld()->GetTimeSeconds()) {}
    bool Update() override
    {
        if (!Cape.IsValid() || !Actor.IsValid() || FPlatformTime::Seconds()>Deadline)
        {
            Test->AddError(TEXT("No completed Chaos cape simulation"));
            if (Actor.IsValid()) Actor->Destroy();
            return true;
        }
        const double Seconds=Actor->GetWorld()->GetTimeSeconds()-StartTime;
        NeDOCapeTest::Pose(*Actor.Get(),Seconds);
        TMap<int32,FClothSimulData> Data;
        FMatrix ToWorld;
        float Blend=0;
        Cape->GetUpdateClothSimulationData_AnyThread(Data,ToWorld,Blend);
        auto* Mesh=Data.Find(0);
        if (!Mesh || Mesh->Positions.Num()!=117 || Blend<=0) return false;
        if(TipIndex==INDEX_NONE)
        {
            const FVector3f Tip(-8,30,-75);
            float Best=FLT_MAX;
            for(int32 I=0;I<Mesh->Positions.Num();++I)
            {
                float D=FVector3f::DistSquared(Mesh->Positions[I],Tip);
                if(D<Best){Best=D;TipIndex=I;}
            }
            TipRest=Tip;
        }
        MaxTip=FMath::Max(MaxTip,FVector3f::Distance(Mesh->Positions[TipIndex],TipRest));
        for(FVector3f P:Mesh->Positions)
        {
            P-=FVector3f(13,0,-24);
            P.Z-=FMath::Clamp(P.Z,-16.f,16.f);
            MaxPenetration=FMath::Max(MaxPenetration,12.f-P.Size());
        }
        if(++Steps>=120 && Seconds>=NeDOCapeTest::ClipSeconds)
        {
            Test->AddInfo(FString::Printf(TEXT("%d Chaos samples; maximum tip excursion %.3f cm; maximum vertex penetration %.4f cm"),Steps,MaxTip,MaxPenetration));
            Test->TestTrue(TEXT("Chaos cape deflects and remains bounded"),MaxTip>1 && MaxTip<200);
            Actor->Destroy();
            return true;
        }
        return false;
    }
};
}
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FNeDOChaosTest,"Cubeless.NeDO.ChaosReference",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)
bool FNeDOChaosTest::RunTest(const FString&)
{
    FString Path;
    if(!FParse::Value(FCommandLine::Get(),TEXT("NeDOChaosAsset="),Path)){AddInfo(TEXT("Optional Chaos reference requires -NeDOChaosAsset=<cooked asset>"));return true;}
    UClass* Class=LoadClass<USkinnedMeshComponent>(nullptr,TEXT("/Script/ChaosClothAssetEngine.ChaosClothComponent"));
    USkinnedAsset* Asset=LoadObject<USkinnedAsset>(nullptr,*Path);
    if(!Class || !Asset){AddError(TEXT("Missing Chaos reference fixture"));return false;}
    for(const FWorldContext& C:GEngine->GetWorldContexts())
    {
        UWorld* World=C.World();
        if(!World || !World->IsGameWorld() || !World->HasBegunPlay()) continue;
        AActor* Actor=World->SpawnActor<AActor>();
        if(!Actor) return false;
        auto* Cape=NewObject<USkinnedMeshComponent>(Actor,Class);
        Actor->AddInstanceComponent(Cape); Actor->SetRootComponent(Cape);
        Cape->SetWorldLocation(FVector(0,0,150));
        Cape->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
        Cape->SetSkinnedAssetAndUpdate(Asset,true);
        Cape->RegisterComponent();
        auto* PA=NewObject<UPhysicsAsset>(Actor);
        auto* Body=NewObject<USkeletalBodySetup>(PA);
        Body->BoneName=Cape->GetBoneName(0);
        FKSphylElem Sphyl; Sphyl.Center=FVector(13,0,-24); Sphyl.Radius=12; Sphyl.Length=32;
        Body->AggGeom.SphylElems.Add(Sphyl);
        PA->SkeletalBodySetups.Add(Body);
        PA->UpdateBodySetupIndexMap();
        UFunction* AddSource=Cape->FindFunction(TEXT("AddCollisionSource"));
        if(!AddSource){Actor->Destroy();AddError(TEXT("Missing Chaos AddCollisionSource"));return false;}
        FStructOnScope Args(AddSource);
        auto* Source=FindFProperty<FObjectPropertyBase>(AddSource,TEXT("SourceComponent"));
        auto* Physics=FindFProperty<FObjectPropertyBase>(AddSource,TEXT("SourcePhysicsAsset"));
        if(!Source || !Physics){Actor->Destroy();AddError(TEXT("Chaos collision binding signature differs"));return false;}
        Source->SetObjectPropertyValue_InContainer(Args.GetStructMemory(),Cape);
        Physics->SetObjectPropertyValue_InContainer(Args.GetStructMemory(),PA);
        Cape->ProcessEvent(AddSource,Args.GetStructMemory());
        // The reference capsule uses this component's own bones, so there is no other tick to wait for.
        Cape->PrimaryComponentTick.RemovePrerequisite(Cape, Cape->PrimaryComponentTick);
        ADD_LATENT_AUTOMATION_COMMAND(FExerciseChaosReference(this,Actor,Cape,PA));
        return true;
    }
    AddError(TEXT("Run in a playing client world"));return false;
}
#endif
