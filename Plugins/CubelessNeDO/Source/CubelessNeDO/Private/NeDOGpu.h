#pragma once
#include "CoreMinimal.h"
#include "RenderGraphResources.h"
#include <atomic>

// Network uses metres in a Y-up frame. All shader records have explicit 16-byte lanes.
struct FNeDONode
{
    FVector4f PositionPin, GradientMass, Update, LogScale;
};
struct FNeDOEdge
{
    uint32 Other;
    float RestLength;
    float Stiffness;
    uint32 IsGraphEdge;
};
struct FNeDOJob
{
    TArray<FVector4f> Positions;
    // Animated skin targets in metres, with maximum displacement in W.
    TArray<FVector4f> SkinTargets;
    TArray<FVector4f> CapsuleStarts, CapsuleEnds, HullPlanes;
    TArray<FUintVector4> HullRanges;
    FTransform Transform;
    FVector3f FrameX, FrameY, FrameZ, FrameOrigin;
    int32 Step = 0;
    bool ReadPositions = true;
    FVector3f CapsuleCenter;
    float CapsuleRadius, CapsuleHalfSegment, DeltaTime;
    FVector3f Gravity;
    int32 Iterations;
    std::atomic<bool> Done{false};
    bool Valid = false;
};
struct FNeDOTopology
{
    TArray<FNeDONode> InitialNodes;
    TArray<FVector4f> InitialPositions;
    // Accessed only from ordered render commands for this simulation.
    TRefCountPtr<FRDGPooledBuffer> StateBuffer, PreviousBuffer, RowBuffer, EdgeBuffer;
    TArray<FUintVector2> Rows;
    TArray<FNeDOEdge> Edges;
    TSharedPtr<const TArray<float>, ESPMode::ThreadSafe> Weights;
};
TSharedPtr<const TArray<float>, ESPMode::ThreadSafe> LoadNeDOWeights();
bool CanRunNeDOOnCurrentRHI();
void DispatchNeDO(TSharedRef<FNeDOTopology, ESPMode::ThreadSafe> Topology, TSharedRef<FNeDOJob, ESPMode::ThreadSafe> Job);
