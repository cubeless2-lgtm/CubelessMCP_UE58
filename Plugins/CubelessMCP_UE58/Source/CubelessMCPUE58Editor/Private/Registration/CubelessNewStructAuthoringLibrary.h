#pragma once

#include "CoreMinimal.h"
#include "EdGraph/EdGraphPin.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "CubelessNewStructAuthoringLibrary.generated.h"

class UUserDefinedStruct;

UCLASS()
class UCubelessNewStructAuthoringLibrary : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    /** Initialize the fields of a fresh, unsaved StructureFactory asset. Returns an empty string on success. */
    UFUNCTION(BlueprintCallable, Category="Cubeless|Editor Authoring", meta=(AIIgnore))
    static FString InitializeNewStructure(UUserDefinedStruct* Structure, const TArray<FName>& FieldNames, const TArray<FEdGraphPinType>& FieldTypes);
};
