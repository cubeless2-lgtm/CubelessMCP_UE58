#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "CubelessMemberPresentationLibrary.generated.h"

class UBlueprint;

/** Authoring only. Does not compile, save or change variable types/defaults. */
UCLASS()
class UCubelessMemberPresentationLibrary : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    UFUNCTION(BlueprintCallable, meta=(AIIgnore, ScriptName="apply_member_presentation"))
    static FString ApplyMemberPresentation(UBlueprint* Blueprint, const FString& SettingsJson, bool bVerifyOnly);
};
