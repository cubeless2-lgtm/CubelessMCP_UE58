#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "NeDOClothComponent.h"
#include "NeDOGarmentBinding.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Engine/SkeletalMesh.h"
#include "EngineUtils.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/Actor.h"

namespace
{
class FVerifyAnimatedGarment : public IAutomationLatentCommand
{
public:
    FVerifyAnimatedGarment(FAutomationTestBase& InTest, UNeDOClothComponent& InComponent)
        : Test(InTest), Component(&InComponent) {}

    bool Update() override
    {
        auto* Cloth=Component.Get();
        if (!Cloth || FPlatformTime::Seconds()>Deadline)
        {
            Test.AddError(TEXT("Timed out waiting for a worn NeDO garment"));
            return true;
        }
        auto* Source=Cast<USkeletalMeshComponent>(Cloth->GetAttachParent());
        if (!Source || Cloth->GetCompletedSteps()<=LastStep || !Cloth->IsMeshSectionVisible(0)) return false;
        LastStep=Cloth->GetCompletedSteps();
        auto* Binding=Cloth->GarmentBinding.Get();
        FProcMeshSection* Section=Cloth->GetProcMeshSection(0);
        TArray<FVector> Animated;
        if (!Binding || !Section || !Binding->Skin(*Source,Animated) || Section->ProcVertexBuffer.Num()!=Animated.Num())
        {
            Test.AddError(TEXT("Garment output and current skeletal pose differ in topology"));
            return true;
        }
        if (Frames==0) FirstPose=Animated;
        const auto* SourceMaterial=Source->GetMaterial(Binding->MaterialSlot);
        const bool bVelocityVariant=Binding->MotionVectorMaterial &&
            SourceMaterial==Binding->BakedMesh->GetMaterials()[Binding->MaterialSlot].MaterialInterface.Get();
        if (bVelocityVariant && Frames==0) LastDisplayed.SetNumUninitialized(Animated.Num());
        double Bottom=DBL_MAX, Top=-DBL_MAX;
        for (const auto& V:Binding->Vertices) { Bottom=FMath::Min(Bottom,double(V.Position.Z)); Top=FMath::Max(Top,double(V.Position.Z)); }
        for (int32 I=0; I<Animated.Num(); ++I)
        {
            const FVector P=Section->ProcVertexBuffer[I].Position;
            if (P.ContainsNaN()) { Test.AddError(TEXT("Nonfinite garment vertex")); return true; }
            if (bVelocityVariant)
            {
                if (Frames>0 && LastFrame+1==GFrameCounter)
                {
                    const auto& V=Section->ProcVertexBuffer[I];
                    const FVector Encoded(V.UV2.X,V.UV2.Y,V.UV3.X);
                    const FVector Expected=LastTransform.TransformVector(LastDisplayed[I]-P);
                    MaxMotionVectorError=FMath::Max(MaxMotionVectorError,FVector::Dist(Encoded,Expected));
                    MaxVertexMotion=FMath::Max(MaxVertexMotion,Expected.Size());
                }
                LastDisplayed[I]=P;
            }
            const double Distance=FVector::Dist(P,Animated[I]);
            if (Binding->Vertices[I].Position.Z >= Top-(Top-Bottom)*Cloth->FixedUpperFraction)
            {
                MaxPinError=FMath::Max(MaxPinError,Distance);
                MaxPinMotion=FMath::Max(MaxPinMotion,FVector::Dist(Animated[I],FirstPose[I]));
            }
            else MaxFreeMotion=FMath::Max(MaxFreeMotion,Distance);
        }
        LastFrame=GFrameCounter;
        LastTransform=Cloth->GetComponentTransform();
        if (++Frames<40) return false;
        Test.TestFalse(TEXT("Original section hidden while simulated surface is visible"),Source->IsMaterialSectionShown(Binding->MaterialSlot,0));
        Test.TestTrue(TEXT("Garment uses its authored velocity variant or source material"),
            Cloth->GetMaterial(0)==(bVelocityVariant ? Binding->MotionVectorMaterial.Get() : SourceMaterial));
        if (bVelocityVariant)
        {
            Test.TestTrue(TEXT("Animated cloth writes previous-frame vertex offsets"),MaxVertexMotion>0.05 && MaxMotionVectorError<0.005);
            Test.AddInfo(FString::Printf(TEXT("Maximum vertex motion %.4f cm, encoding error %.6f cm"),MaxVertexMotion,MaxMotionVectorError));
        }
        Test.TestTrue(TEXT("Animated waist moves in component space"),MaxPinMotion>0.1);
        Test.TestTrue(TEXT("Every waist vertex follows current bone skinning within 1 mm"),MaxPinError<0.1);
        Test.TestTrue(TEXT("Free cloth moves relative to the animated skin"),MaxFreeMotion>0.1);
        Test.AddInfo(FString::Printf(TEXT("%d render vertices, %d displayed samples, %.4f cm max waist error, %.3f cm waist motion, %.3f cm max free offset"),Animated.Num(),Frames,MaxPinError,MaxPinMotion,MaxFreeMotion));
        return true;
    }
private:
    FAutomationTestBase& Test;
    TWeakObjectPtr<UNeDOClothComponent> Component;
    double Deadline=FPlatformTime::Seconds()+40;
    int32 LastStep=0, Frames=0;
    double MaxPinError=0, MaxPinMotion=0, MaxFreeMotion=0;
    double MaxMotionVectorError=0, MaxVertexMotion=0;
    uint64 LastFrame=0;
    FTransform LastTransform;
    TArray<FVector> FirstPose, LastDisplayed;
};
}
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FNeDOWornGarmentTest,"Cubeless.NeDO.WornSkeletalGarment",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)
bool FNeDOWornGarmentTest::RunTest(const FString&)
{
    for (const auto& Context:GEngine->GetWorldContexts())
    {
        UWorld* World=Context.World();
        if (!World || !World->IsGameWorld()) continue;
        for (TActorIterator<AActor> It(World); It; ++It)
        {
            auto* C=It->FindComponentByClass<UNeDOClothComponent>();
            if (!C || !C->GarmentBinding || !C->PinnedVertices.IsEmpty()) continue;
            ADD_LATENT_AUTOMATION_COMMAND(FVerifyAnimatedGarment(*this,*C));
            return true;
        }
    }
    AddInfo(TEXT("Run in the animated Dryad garment map to exercise this integration test."));
    return true;
}
#endif
