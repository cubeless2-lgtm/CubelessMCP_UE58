#pragma once

#include "Subsystems/WorldSubsystem.h"
#include "NeDOCapeMountSubsystem.generated.h"

/** Mounts a cosmetic cape on characters that opt in using a tagged static mesh. */
UCLASS()
class UNeDOCapeMountSubsystem : public UWorldSubsystem
{
    GENERATED_BODY()

public:
    virtual void OnWorldBeginPlay(UWorld& World) override;
    virtual void Deinitialize() override;

private:
    virtual bool DoesSupportWorldType(EWorldType::Type WorldType) const override;
    void MountCape(AActor* Actor);

    FDelegateHandle SpawnHandle;
};
