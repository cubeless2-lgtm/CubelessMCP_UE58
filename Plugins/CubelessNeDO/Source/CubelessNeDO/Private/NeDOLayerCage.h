#pragma once
#include "NeDOGarmentBinding.h"
#include "ProceduralMeshComponent.h"

// A pre-separated pair of render skins. Triangles are cut on cage planes at bake time.
// Both layers use the same continuous deformation, including on either side of UV seams.
struct FNeDOLayerCage
{
    struct FVertex { FVector3f Rest; int32 Source; float U,V; };
    struct FLayout
    {
        TArray<FVertex> Vertices;
        TArray<FIntVector4> Nodes;
        TArray<FVector4f> Weights;
        TArray<uint32> Indices;
    };
    TArray<float> FitWeights,Cholesky,RestVolumes;
    TArray<FVector3f> SourceRest,ControlRest;
    TArray<int32> Interior;
    TArray<FIntVector4> SourceNodes,Tetrahedra;
    TArray<FVector4f> SourceWeights;
    FLayout Layers[2];
    FVector Center;
    uint32 Signature=0;
    int32 SourceCount=0,IndexCount=0;

    static const FNeDOLayerCage* Match(const UNeDOGarmentBinding& Binding, bool& Dual);
    void Fit(TConstArrayView<FVector> NeDOPositions,TArray<FVector>& Pose,
        const TFunction<FVector(int,FVector)>& BodyCorrection={}) const;
    void AppendLayout(FProcMeshSection& Out,const UNeDOGarmentBinding& Binding,int Layer,int SourceOffset) const;
    void AppendPose(TArray<FVector>& Out,int Layer,TConstArrayView<FVector> Pose,const FTransform& ToLocal) const;
};
