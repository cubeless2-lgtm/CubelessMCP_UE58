#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "NeDOClothComponent.h"
#include "NeDOGpu.h"
#include "RenderingThread.h"
#include "NeDOCapeMotion.h"
#include "Engine/StaticMesh.h"

namespace
{
class FExerciseNeDOCape : public IAutomationLatentCommand
{
    FAutomationTestBase* Test;
    TWeakObjectPtr<AActor> Actor;
    TWeakObjectPtr<UNeDOClothComponent> Cape;
    double Deadline;
    int32 LastStep = 0;
    double StartTime;
    uint64 StartFrame=GFrameCounter;
    int32 DisplayUpdates=0;
    TMap<int32,FVector> Pins;
    int32 TipIndex=INDEX_NONE;
    float MaxPenetration=0;
    float LargestDeflection = 0;

public:
    FExerciseNeDOCape(FAutomationTestBase* InTest, AActor* InActor, UNeDOClothComponent* InCape)
        : Test(InTest), Actor(InActor), Cape(InCape), Deadline(FPlatformTime::Seconds()+60), StartTime(InActor->GetWorld()->GetTimeSeconds())
    {
        if(auto* Section=InCape->GetProcMeshSection(0))
        {
            for(int32 I=0; I<Section->ProcVertexBuffer.Num(); ++I)
            {
                const FVector Point=Section->ProcVertexBuffer[I].Position;
                if(Point.Z>=-1) Pins.Add(I,Point);
                if(Point.Equals(FVector(-8,30,-75),0.01)) TipIndex=I;
            }
        }
    }
    virtual bool Update() override
    {
        if (!Actor.IsValid() || !Cape.IsValid() || FPlatformTime::Seconds()>Deadline)
        {
            Test->AddError(TEXT("Cape did not complete 120 GPU steps in the game world"));
            if (Actor.IsValid()) Actor->Destroy();
            return true;
        }
        const double Seconds=Actor->GetWorld()->GetTimeSeconds()-StartTime;
        NeDOCapeTest::Pose(*Actor.Get(),Seconds);
        const int32 Step = Cape->GetCompletedSteps();
        if (Step == LastStep) return false;
        LastStep = Step;
        ++DisplayUpdates;
        FProcMeshSection* Mesh = Cape->GetProcMeshSection(0);
        if (!Mesh || Mesh->ProcVertexBuffer.Num()!=117 || Pins.Num()!=9 || TipIndex==INDEX_NONE)
        {
            Test->AddError(TEXT("Expected 117 cape render vertices"));
            Actor->Destroy(); return true;
        }
        for (const auto& Pin : Pins)
        {
            if (!Mesh->ProcVertexBuffer[Pin.Key].Position.Equals(Pin.Value,0.001))
            {
                Test->AddError(TEXT("Shoulder attachment drifted"));
                Actor->Destroy(); return true;
            }
        }
        FVector Tip = Mesh->ProcVertexBuffer[TipIndex].Position;
        for(const FProcMeshVertex& V:Mesh->ProcVertexBuffer)
        {
            FVector Q=V.Position-FVector(13,0,-24);
            Q.Z-=FMath::Clamp(Q.Z,-16.0,16.0);
            MaxPenetration=FMath::Max(MaxPenetration,float(12-Q.Size()));
        }
        if (Tip.ContainsNaN() || Tip.Size()>250)
        {
            Test->AddError(TEXT("Nonfinite or unstable cape tip"));
            Actor->Destroy(); return true;
        }
        LargestDeflection = FMath::Max(LargestDeflection,float(FVector::Distance(Tip,FVector(-8,30,-75))));
        if (Step>=120 && Seconds>=NeDOCapeTest::ClipSeconds)
        {
            Test->TestTrue(TEXT("Displayed cape stays outside the moving torso"),MaxPenetration<0.005f);
            Test->TestTrue(TEXT("Cape tip responds to a moving anchor"), LargestDeflection>1);
            const uint64 Frames=GFrameCounter-StartFrame;
            if(FApp::UseFixedTimeStep() && FMath::IsNearlyEqual(FApp::GetFixedDeltaTime(),1.0/60,1.e-6))
            {
                Test->TestTrue(TEXT("Readback latency permits 120 solves within 135 fixed frames"),Frames<=135);
            }
            Test->AddInfo(FString::Printf(TEXT("%d GPU steps in %llu game frames, %d display updates; maximum tip excursion %.3f cm; maximum rendered vertex penetration %.4f cm"),Step,Frames,DisplayUpdates,LargestDeflection,MaxPenetration));
            Actor->Destroy(); return true;
        }
        return false;
    }
};
}
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FNeDOCapeGameTest,"Cubeless.NeDO.MovingCape",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)
bool FNeDOCapeGameTest::RunTest(const FString&)
{
    if (!CanRunNeDOOnCurrentRHI()) { AddWarning(TEXT("MovingCape skipped on unsupported RHI")); return true; }
    for (const FWorldContext& C : GEngine->GetWorldContexts())
    {
        UWorld* World = C.World();
        if (!World || !World->IsGameWorld() || !World->HasBegunPlay()) continue;
        AActor* Actor = World->SpawnActor<AActor>();
        if (!Actor) { AddError(TEXT("Could not spawn fixture")); return false; }
        UNeDOClothComponent* Cape = NewObject<UNeDOClothComponent>(Actor);
        FString MeshPath;
        if(FParse::Value(FCommandLine::Get(),TEXT("NeDOCapeMesh="),MeshPath))
        {
            Cape->CapeMesh=LoadObject<UStaticMesh>(nullptr,*MeshPath);
            if(!Cape->CapeMesh){Actor->Destroy();AddError(TEXT("Missing static cape fixture"));return false;}
        }
        Actor->AddInstanceComponent(Cape);
        Actor->SetRootComponent(Cape);
        Cape->SetWorldLocation(FVector(0,0,150));
        Cape->RegisterComponent();
        ADD_LATENT_AUTOMATION_COMMAND(FExerciseNeDOCape(this,Actor,Cape));
        return true;
    }
    AddError(TEXT("Run in a playing client world")); return false;
}

namespace
{
class FCheckNeDOReference : public IAutomationLatentCommand
{
public:
    FCheckNeDOReference(FAutomationTestBase* InTest, TSharedRef<FNeDOJob,ESPMode::ThreadSafe> InJob)
        : Test(InTest), Job(InJob) {}

    bool Update() override
    {
        if(!Job->Done.load() && FPlatformTime::Seconds()<Deadline) return false;
        if(!Job->Done.load() || !Job->Valid || Job->Positions.Num()!=4)
        {
            Test->AddError(TEXT("Reference solve failed to return four GPU positions"));
            return true;
        }
        // Official PyTorch checkpoint with FP16 network parameters and FP32 state, one iteration on the asymmetric four-vertex fixture (metres).
        const FVector3d Expected[]={{0,0,0},{0.1f,0,0},
            {-1.77946513e-5,-0.1f-0.000247532327,3.20389663e-5},
            {0.1f-8.39794939e-6,-0.1f-0.000242812690,1.29407999e-5}};
        double Error=0;
        for(int32 I=0;I<4;++I)
        {
            const FVector4f P=Job->Positions[I];
            Test->TestTrue(TEXT("Finite reference result"), P.W==1 && !P.ContainsNaN());
            const FVector3d Delta=FVector3d(P.X,P.Y,P.Z)-Expected[I];
            Error=FMath::Max(Error,Delta.GetAbsMax());
        }
        Test->TestTrue(TEXT("Agreement with PyTorch FP16 within 2 micrometres"),Error<2.e-6);
        Test->AddInfo(FString::Printf(TEXT("Reference maximum coordinate error %.10g m"),Error));
        return true;
    }
private:
    FAutomationTestBase* Test;
    TSharedRef<FNeDOJob,ESPMode::ThreadSafe> Job;
    double Deadline=FPlatformTime::Seconds()+30;
};
}
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FNeDOReferenceTest,"Cubeless.NeDO.CheckpointReference",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)
bool FNeDOReferenceTest::RunTest(const FString&)
{
    if (!CanRunNeDOOnCurrentRHI()) { AddWarning(TEXT("CheckpointReference skipped on unsupported RHI")); return true; }
    auto Topology=MakeShared<FNeDOTopology,ESPMode::ThreadSafe>();
    Topology->Weights=LoadNeDOWeights();
    if(!Topology->Weights){AddError(TEXT("Missing reference weights"));return false;}
    const FVector3f Points[]={{0,0,0},{0.1f,0,0},{0,-0.1f,0},{0.1f,-0.1f,0}};
    const float Mass[]={0.04f,0.03f,0.07f,0.09f};
    for(int32 I=0;I<4;++I)
    {
        FNeDONode Node;
        Node.PositionPin=FVector4f(Points[I],I<2?1.f:0.f);
        Node.GradientMass=FVector4f(0,0,0,Mass[I]);
        Node.Update=FVector4f(0,0,0,0);
        Node.LogScale=FVector4f(-9.21034037f,-9.21034037f,-9.21034037f,0);
        Topology->InitialNodes.Add(Node);
        Topology->InitialPositions.Add(Node.PositionPin);
        const int32 Start=Topology->Edges.Num();
        for(int32 J=0;J<4;++J)
        {
            if(I==J || (I+J==3 && (I==1 || I==2))) continue;
            Topology->Edges.Add({uint32(J),FVector3f::Distance(Points[I],Points[J]),18.f,1u});
        }
        Topology->Rows.Add(FUintVector2(Start,Topology->Edges.Num()-Start));
    }
    auto Job=MakeShared<FNeDOJob,ESPMode::ThreadSafe>();
    Job->FrameX=FVector3f(1,0,0); Job->FrameY=FVector3f(0,1,0); Job->FrameZ=FVector3f(0,0,1);
    Job->FrameOrigin=Job->CapsuleCenter=FVector3f::ZeroVector;
    Job->Gravity=FVector3f(-0.3f,-9.81f,0.9f);
    Job->CapsuleRadius=Job->CapsuleHalfSegment=0;
    Job->Iterations=1; Job->DeltaTime=1.f/60;
    DispatchNeDO(Topology,Job);
    ADD_LATENT_AUTOMATION_COMMAND(FCheckNeDOReference(this,Job));
    return true;
}
#endif
