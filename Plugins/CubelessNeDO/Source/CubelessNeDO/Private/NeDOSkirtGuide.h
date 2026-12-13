#pragma once
#include "CoreMinimal.h"

class USkeletalMeshComponent;

// A closed skirt has one cross-section around both shins. Skinning each
// side independently can leave a leg outside that section during a stride.
struct FNeDOSkirtGuide
{
    void Initialize(USkeletalMeshComponent& Source, const TArray<FName>& Bones, const TArray<FVector>& Rest);
    void Apply(USkeletalMeshComponent& Source, float Alpha, TArray<FVector>& Skin);
private:
    static constexpr int Rings = 32, Samples = 48;
    struct FPoint { int Ring, Angle; float HeightFrac, AngleFrac, Relief, Weight; };
    TArray<FPoint> Points;
    TArray<FVector3f> Surface;
    TArray<FName> Joints;
    FVector2f Centers[Rings]{}, Extents[Rings]{}, Directions[Samples]{};
    float Radii[2][2]{};
    float Bottom = 0, HipHeight = 0;
    FQuat BindHipRotation = FQuat::Identity;
};
