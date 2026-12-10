#include "NeDOCapeMountSubsystem.h"
#include "NeDOClothComponent.h"
#include "NeDOGpu.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "Engine/StaticMesh.h"
#include "StaticMeshResources.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "RHI.h"

bool UNeDOCapeMountSubsystem::DoesSupportWorldType(EWorldType::Type WorldType) const
{
    return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UNeDOCapeMountSubsystem::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    if (World.GetNetMode() == NM_DedicatedServer || !CanRunNeDOOnCurrentRHI()) return;

    SpawnHandle = World.AddOnActorSpawnedHandler(FOnActorSpawned::FDelegate::CreateUObject(this, &ThisClass::MountCape));
    for (TActorIterator<ACharacter> It(&World); It; ++It) MountCape(*It);
}

void UNeDOCapeMountSubsystem::Deinitialize()
{
    if (SpawnHandle.IsValid()) GetWorldRef().RemoveOnActorSpawnedHandler(SpawnHandle);
    Super::Deinitialize();
}

void UNeDOCapeMountSubsystem::MountCape(AActor* Actor)
{
    ACharacter* Character = Cast<ACharacter>(Actor);
    if (!Character || Character->FindComponentByClass<UNeDOClothComponent>()) return;

    static const FName MountTag(TEXT("NeDO.CapeMount"));
    TInlineComponentArray<UStaticMeshComponent*> Mounts(Character);
    for (UStaticMeshComponent* Mount : Mounts)
    {
        if (!Mount->ComponentHasTag(MountTag) || !Mount->GetStaticMesh()) continue;
        USkeletalMeshComponent* Body = Cast<USkeletalMeshComponent>(Mount->GetAttachParent());
        const FName Socket = Mount->GetAttachSocketName();
        if (!Body || Socket.IsNone() || !Body->DoesSocketExist(Socket)) continue;

        // The ordinary mesh stores the artist-authored offset and surface material
        // even on targets where the simulation plugin is not installed.
        auto* Cape = NewObject<UNeDOClothComponent>(Character, NAME_None, RF_Transient);
        Cape->CapeMesh = Mount->GetStaticMesh();
        Cape->WorldMotionInfluence = 0.35f;
        const FStaticMeshRenderData* RenderData = Cape->CapeMesh->GetRenderData();
        if (RenderData && !RenderData->LODResources.IsEmpty() && !RenderData->LODResources[0].Sections.IsEmpty())
        {
            const int32 MaterialSlot = RenderData->LODResources[0].Sections[0].MaterialIndex;
            Cape->SetMaterial(0, Mount->GetMaterial(MaterialSlot));
        }
        // The solver accepts one upright, mount-local body capsule in centimetres.
        for (USceneComponent* Child : Mount->GetAttachChildren())
        {
            const UCapsuleComponent* Capsule = Cast<UCapsuleComponent>(Child);
            if (Capsule && Capsule->ComponentHasTag(TEXT("NeDO.BodyCapsule")))
            {
                Cape->BodyCenterCm = Capsule->GetRelativeLocation();
                Cape->BodyRadiusCm = Capsule->GetUnscaledCapsuleRadius();
                Cape->BodyHalfSegmentCm = Capsule->GetUnscaledCapsuleHalfHeight() - Cape->BodyRadiusCm;
                break;
            }
        }
        Cape->SetupAttachment(Body, Socket);
        Cape->SetRelativeTransform(Mount->GetRelativeTransform());
        Cape->AddTickPrerequisiteComponent(Body);
        Character->AddInstanceComponent(Cape);
        Cape->RegisterComponent();
        return;
    }
}
