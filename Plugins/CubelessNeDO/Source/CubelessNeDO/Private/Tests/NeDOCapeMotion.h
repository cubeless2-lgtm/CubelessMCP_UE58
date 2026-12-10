#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"

namespace NeDOCapeTest
{
constexpr double ClipSeconds=2.0;
// Two-second walk with a 90-degree turn between 0.8 and 1.05 seconds.
inline void Pose(AActor& Actor, double Seconds)
{
    const double T=FMath::Clamp(Seconds,0.0,ClipSeconds);
    const double Yaw=90*FMath::Clamp((T-0.8)/0.25,0.0,1.0);
    Actor.SetActorLocationAndRotation(
        FVector(65*FMath::Min(T,0.8),65*FMath::Max(T-0.8,0.0),150+1.4*FMath::Sin(12*T)),FRotator(0,Yaw,0));
}
}
