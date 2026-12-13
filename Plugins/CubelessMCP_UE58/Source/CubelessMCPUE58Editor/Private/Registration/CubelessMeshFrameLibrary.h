#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "CubelessMeshFrameLibrary.generated.h"

class UStaticMesh;

UCLASS()
class UCubelessMeshFrameLibrary : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    UFUNCTION(BlueprintCallable, meta=(AIIgnore, ScriptName="inspect_uv_binormal_signs"))
    static FString InspectUVBinormalSigns(UStaticMesh* Mesh, int32 LODIndex);

    UFUNCTION(BlueprintCallable, meta=(AIIgnore, ScriptName="repair_uv_binormal_signs"))
    static FString RepairUVBinormalSigns(UStaticMesh* Mesh, int32 LODIndex, const FString& ExpectedDigest);
};
