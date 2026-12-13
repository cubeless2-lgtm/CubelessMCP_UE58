#pragma once
#include "Engine/DataAsset.h"
#include "NeDOGarmentBinding.generated.h"

class UMaterialInterface;
class USkeletalMesh;
class USkeletalMeshComponent;

USTRUCT()
struct FNeDOGarmentVertex
{
    GENERATED_BODY()
    UPROPERTY() FVector3f Position = FVector3f::ZeroVector;
    UPROPERTY() FVector3f Normal = FVector3f::UpVector;
    UPROPERTY() FVector3f Tangent = FVector3f::ForwardVector;
    UPROPERTY() bool FlipTangent = false;
    UPROPERTY() FVector2f UV0 = FVector2f::ZeroVector;
    UPROPERTY() FVector2f UV1 = FVector2f::ZeroVector;
    UPROPERTY() FVector2f UV2 = FVector2f::ZeroVector;
    UPROPERTY() FVector2f UV3 = FVector2f::ZeroVector;
    UPROPERTY() FColor Color = FColor::White;
#if WITH_EDITORONLY_DATA
    UPROPERTY() int32 PaintSourceVertex = INDEX_NONE;
#endif
    UPROPERTY() int32 InfluenceStart = 0;
    UPROPERTY() int32 InfluenceCount = 0;
};

/** Baked reference geometry and skin weights for all LOD 0 sections of the selected garment material element. */
UCLASS(BlueprintType)
class CUBELESSNEDO_API UNeDOGarmentBinding : public UDataAsset
{
    GENERATED_BODY()
public:
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Garment") TObjectPtr<USkeletalMesh> SourceMesh;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Garment", meta=(ClampMin="0")) int32 SectionIndex = 0;
    /** Variant of the baked slot material that uses UV2.xy and UV3.x as a previous-frame world offset (cm). */
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Garment") TObjectPtr<UMaterialInterface> MotionVectorMaterial;
    /** Run once in the editor after selecting the mesh and section, and after a mesh reimport. */
    UFUNCTION(BlueprintCallable, CallInEditor, Category="Garment") bool BakeGarment();

    /** Optional LOD 0 Paint Maps float attribute. Zero follows skin, one allows full secondary motion.
     *  Painted regions run without body, layer or furniture contacts. Bake after editing for cooked builds. */
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Garment|Paint") FName PaintMaskAttribute;
    UFUNCTION(BlueprintCallable, CallInEditor, Category="Garment|Paint") bool InitializePaintMask();
    /** Batch author a section of the named mesh attribute in binding vertex order. */
    UFUNCTION(BlueprintCallable, Category="Garment|Paint") bool SetSectionPaintWeights(const TArray<float>& Values);
    UFUNCTION(BlueprintPure, Category="Garment|Paint") TArray<FVector> GetGarmentPositions(USkeletalMeshComponent* PosedMesh = nullptr) const;
    bool ReadPaintWeights(TArray<float>& Out) const;
    UPROPERTY() FName BakedMaskName;
    UPROPERTY() TArray<float> BakedPaintWeights;
    UPROPERTY(VisibleAnywhere, Category="Garment") int32 MaterialSlot = INDEX_NONE;
    UPROPERTY() TArray<FNeDOGarmentVertex> Vertices;
    UPROPERTY() TArray<int32> Triangles;
    UPROPERTY() TArray<int32> Bones;
    UPROPERTY() TArray<float> Weights;
    UPROPERTY() TObjectPtr<USkeletalMesh> BakedMesh;
    UPROPERTY() TArray<int32> BakedSections;
    UPROPERTY() int32 BakedSection = INDEX_NONE;

    bool Matches(const USkeletalMeshComponent& Source) const;
    bool Skin(USkeletalMeshComponent& Source, TArray<FVector>& Positions) const;
};
