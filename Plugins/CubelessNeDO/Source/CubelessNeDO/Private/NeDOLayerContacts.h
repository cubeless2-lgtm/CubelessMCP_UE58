#pragma once
#include "CoreMinimal.h"

// Preserve separate authored sheets when they share a position. Rejoin unambiguous UV seam edges.
TArray<int32> NeDOGarmentWeldGroups(TConstArrayView<FVector> Rest,TConstArrayView<int32> Triangles);

// One independently connected sheet per island. Indices refer to welded simulation points.
struct FNeDOLayerSurface
{
    TArray<FIntVector> Faces;
    TArray<int32> Islands,RenderFaces;
    int32 IslandCount = 0;
    void Build(const TArray<int32>& Triangles,const TArray<int32>& RenderToSim,int32 PointCount);
};

// Refit a per-sheet bounding hierarchy, then bound a proposed linear move using separating planes.
struct FNeDOLayerSweep
{
    struct FNode { int32 A=INDEX_NONE,B=INDEX_NONE,Face=INDEX_NONE; };
    TArray<FNode> Nodes;
    TArray<int32> Roots;
    TArray<FBox> Boxes;
    bool bIntersectingReference=false;
    void Build(const FNeDOLayerSurface& Surface,TConstArrayView<FVector> Reference);
    double SafeFraction(const FNeDOLayerSurface& Surface,TConstArrayView<FVector> Start,
        TConstArrayView<FVector> End,double Gap,bool& InvalidStart,bool StrictStart=false);
};

// Barycentric contacts for high-resolution, authored overlapping layers.
struct FNeDOLayerContactCache
{
    struct FContact
    {
        FIntVector Source, Support;
        FVector A, B;
        double Side;
        int32 FirstNeighbor=0,NumNeighbors=0;
    };
    TArray<FContact> Contacts;
    TArray<FIntVector> Neighbors;
    bool bBuilt=false;
    FNeDOLayerSweep Sweep;
    TArray<FVector> FittedCorners,ExtraSupport,FitReference;
    TArray<FIntVector4> SharedEdges;
    TArray<FIntVector> Bridges;
    int OpenEdges=0;
    double MaxOpenEdgeCm=0.;
    TArray<FVector4d> BodyPlanes;
    TArray<FIntPoint> BodyRanges;
    TArray<FBox> BodyBounds;
    TArray<float> OriginalPinDepth;
    void Build(const FNeDOLayerSurface& Surface,TConstArrayView<FVector> Reference,double Reach);
    void Project(TArrayView<FVector> Positions,TConstArrayView<float> Mobility,double Gap) const;
};

// Enforce the previous ordering of nearby triangles, including edge crossings between samples.
// Pins and fully bone-driven vertices have zero mobility.
void ResolveNeDOLayers(const FNeDOLayerSurface& Surface,TConstArrayView<FVector> Previous,
    TArrayView<FVector> Positions,TConstArrayView<float> Mobility,double GapCm,FNeDOLayerContactCache& Cache,
    TConstArrayView<FVector> Reference,double ReachCm=12.0,TConstArrayView<FVector> Skin={},int MovingPointCount=0);

void FitNeDOIntersectingLayers(const FNeDOLayerSurface& Surface,FNeDOLayerContactCache& Cache,
    TArrayView<FVector> Positions,int MovingPointCount,double Gap);
