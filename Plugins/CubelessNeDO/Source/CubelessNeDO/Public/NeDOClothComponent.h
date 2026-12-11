#pragma once
#include "ProceduralMeshComponent.h"
#include "NeDOClothComponent.generated.h"

struct FNeDOClothState;
class UNeDOGarmentBinding;

UCLASS(ClassGroup=(Physics), meta=(BlueprintSpawnableComponent, DisplayName="NeDO Cloth"))
class CUBELESSNEDO_API UNeDOClothComponent : public UProceduralMeshComponent
{
    GENERATED_BODY()
public:
    UNeDOClothComponent(const FObjectInitializer& ObjectInitializer);
    UNeDOClothComponent(FVTableHelper& Helper);
    virtual ~UNeDOClothComponent() override;

    /** Optional cape. LOD 0 section 0, local +Z up, Allow CPU Access required for cooked games. An empty slot creates a sample cape. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="NeDO") TObjectPtr<UStaticMesh> CapeMesh;
    /** Select a baked section from an existing skeletal garment on this actor. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="NeDO|Garment") TObjectPtr<UNeDOGarmentBinding> GarmentBinding;
    /** Optional component name when several components wear the same mesh. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="NeDO|Garment") FName GarmentComponentName;
    /** Upper fraction of garment height that follows skinning exactly when no pins are supplied. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="NeDO|Garment", meta=(ClampMin="0",ClampMax="0.99")) float FixedUpperFraction = 0.2f;
    /** Maximum distance at the hem from the animated skin. Tapers to zero at the waist. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="NeDO|Garment", meta=(ClampMin="0",Units="cm")) float GarmentTravelCm = 8.f;
    /** Bones whose physics asset capsules or spheres should collide with the garment. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="NeDO|Garment") TArray<FName> CollisionBones = {TEXT("pelvis"), TEXT("thigh_l"), TEXT("thigh_r")};
    /** Explicit section-local render vertex indices. An empty list uses TopPinBandCm. Coincident seam vertices share a pin. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="NeDO") TArray<int32> PinnedVertices;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="NeDO", meta=(ClampMin="0", Units="cm")) float TopPinBandCm=1.0f;
    /** In component space. Attach the component to the character's upper spine socket. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="NeDO|Body") FVector BodyCenterCm=FVector(13,0,-24);
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="NeDO|Body", meta=(ClampMin="0", Units="cm")) float BodyRadiusCm=12;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="NeDO|Body", meta=(ClampMin="0", Units="cm")) float BodyHalfSegmentCm=16;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="NeDO", meta=(ClampMin="1",ClampMax="30")) int32 Iterations=8;
    /** Fraction of attachment translation and rotation felt as inertia. Gravity stays in world space. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="NeDO", meta=(ClampMin="0",ClampMax="1")) float WorldMotionInfluence=1.f;
    UFUNCTION(BlueprintCallable, Category="NeDO") bool ResetCloth();
    UFUNCTION(BlueprintPure, Category="NeDO") int32 GetCompletedSteps() const;
    virtual void TickComponent(float DeltaTime,ELevelTick TickType,FActorComponentTickFunction* TickFunction) override;
protected:
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
private:
    void RestoreGarment();
    TUniquePtr<FNeDOClothState> Cloth;
};
