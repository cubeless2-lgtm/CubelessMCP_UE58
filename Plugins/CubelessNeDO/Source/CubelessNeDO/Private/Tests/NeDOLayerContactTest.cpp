#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "NeDOLayerContacts.h"
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FNeDOElementLayers,"Cubeless.NeDO.ElementLayerContacts",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)
bool FNeDOElementLayers::RunTest(const FString&)
{
    // Crossed strips: no corner of either face lies inside the other face.
    const TArray<FVector> Rest={{-4,-0.5,0},{4,-0.5,0},{0,0.5,0},{-0.5,-4,1},{0.5,4,1},{0.5,-4,1}};
    const TArray<int32> Ids={0,1,2,3,4,5};
    const TArray<FVector> Coincident={Rest[0],Rest[1],Rest[2],Rest[0],Rest[1],Rest[2]};
    const auto Groups=NeDOGarmentWeldGroups(Coincident,Ids);
    TestNotEqual(TEXT("Separate stacked sheets keep separate simulation particles"),Groups[0],Groups[3]);
    const TArray<FVector> Seam={Rest[0],Rest[1],Rest[2],Rest[1],Rest[0],FVector(0,-2,0)};
    const auto SeamGroups=NeDOGarmentWeldGroups(Seam,Ids);
    TestEqual(TEXT("UV-split edge remains welded within one sheet"),SeamGroups[0],SeamGroups[3]);
    FNeDOLayerSurface Layers;
    Layers.Build(Ids,Ids,6);
    TestEqual(TEXT("Two sheets in one element"),Layers.IslandCount,2);
    // Both sheets start coplanar on the same material, with even the outer waistband pinned.
    TArray<FVector> Fitted=Coincident;
    TArray<float> Fixed; Fixed.Init(0.f,Fitted.Num());
    FNeDOLayerContactCache Touching;
    ResolveNeDOLayers(Layers,Coincident,Fitted,Fixed,0.15,Touching,Coincident);
    for (int I=0;I<3;++I)
    {
        TestTrue(TEXT("Initial fit preserves the outer pinned layer"),Fitted[I+3].Equals(Coincident[I+3],1.e-6));
        TestTrue(TEXT("Coincident pinned outer layer clears the same-element support"),
            Fitted[I+3].Z-Fitted[I].Z>=0.14);
    }
    TArray<FVector> Previous=Rest;
    const TArray<float> PinnedInner={0,0,0,1,1,1};
    FNeDOLayerContactCache StripCache;
    double MinGap=DBL_MAX;
    for (int Frame=0;Frame<60;++Frame)
    {
        TArray<FVector> Target=Rest;
        for (int I=3;I<6;++I) Target[I].Z-=2.5*FMath::Abs(FMath::Sin((Frame+1)*0.45));
        ResolveNeDOLayers(Layers,Previous,Target,PinnedInner,0.2,StripCache,Rest);
        for (int I=0;I<3;++I) TestTrue(TEXT("Fixed lining remains on skin"),Target[I].Equals(Rest[I],1.e-6));
        for (int I=3;I<6;++I) MinGap=FMath::Min(MinGap,Target[I].Z);
        Previous=MoveTemp(Target);
    }
    TestTrue(TEXT("Outer sheet cannot tunnel through inner sheet"),MinGap>=0.1999);
    TArray<FVector> Both=Rest;
    for (int I=0;I<3;++I) { Both[I].Z+=2; Both[I+3].Z-=2; }
    const TArray<float> Free={1,1,1,1,1,1};
    ResolveNeDOLayers(Layers,Rest,Both,Free,0.2,StripCache,Rest);
    TestTrue(TEXT("Two free layers share the correction"),Both[3].Z-Both[0].Z>=0.1999 && Both[0].Z>0 && Both[3].Z<1);
    AddInfo(FString::Printf(TEXT("60 crossed-strip frames, minimum gap %.4f cm"),MinGap));
    // Densely tessellated lining and outer panel, in the same element, driven through each other.
    TArray<FVector> DenseRest;
    TArray<int32> DenseIds,DenseIndices;
    TArray<float> DenseMobility;
    constexpr int Width=11,SheetPoints=Width*Width;
    for (int Layer=0;Layer<2;++Layer)
    {
        for (int Y=0;Y<Width;++Y) for (int X=0;X<Width;++X)
        {
            const int V=DenseRest.Add(FVector(X,Y,Layer*0.5));
            DenseIds.Add(V); DenseMobility.Add(float(Layer));
            if (X && Y) DenseIndices.Append({V-Width-1,V-1,V,V-Width-1,V,V-Width});
        }
    }
    FNeDOLayerSurface DenseSurface;
    DenseSurface.Build(DenseIndices,DenseIds,DenseRest.Num());
    FNeDOLayerContactCache Cache;
    double WorstGap=DBL_MAX;
    Previous=DenseRest;
    for (int F=0;F<90;++F)
    {
        auto Target=DenseRest;
        for (int I=0;I<SheetPoints;++I)
        {
            const double Z=0.12*FMath::Sin(F*0.1+DenseRest[I].X*0.3);
            Target[I].Z=Z;
            Target[I+SheetPoints].Z=Z+0.5-1.2*FMath::Abs(FMath::Sin(F*0.2));
        }
        ResolveNeDOLayers(DenseSurface,Previous,Target,DenseMobility,0.15,Cache,DenseRest,2.);
        // The supported sheet can slide sideways. Measure at its final location on the animated grid.
        auto CheckGap=[&](const FVector& P)
        {
            if (P.X<0 || P.X>Width-1 || P.Y<0 || P.Y>Width-1) return;
            const int Col=FMath::Min(Width-2,FMath::FloorToInt(P.X));
            const double InnerZ=FMath::Lerp(Target[Col].Z,Target[Col+1].Z,P.X-Col);
            WorstGap=FMath::Min(WorstGap,P.Z-InnerZ);
        };
        for (int T=DenseIndices.Num()/2;T<DenseIndices.Num();T+=3)
        {
            for (int K=0;K<3;++K)
            {
                const auto A=Target[DenseIndices[T+K]],B=Target[DenseIndices[T+(K+1)%3]];
                CheckGap(A);
                for (int X=FMath::CeilToInt(FMath::Min(A.X,B.X));X<FMath::Max(A.X,B.X);++X)
                    CheckGap(FMath::Lerp(A,B,(X-A.X)/(B.X-A.X)));
            }
        }
        Previous=MoveTemp(Target);
    }
    TestTrue(TEXT("Dense overlapping panels retain their layer order"),WorstGap>0.14);
    AddInfo(FString::Printf(TEXT("400 triangles, 90 animated frames, minimum vertical panel gap %.4f cm"),WorstGap));
    // The two sheets start outside the rest contact radius and exchange sides entirely in one frame.
    for (int I=SheetPoints;I<DenseRest.Num();++I) DenseRest[I].Z=5;
    auto Crossed=DenseRest;
    for (int I=SheetPoints;I<Crossed.Num();++I) Crossed[I].Z=-5;
    FNeDOLayerContactCache Distant;
    ResolveNeDOLayers(DenseSurface,DenseRest,Crossed,DenseMobility,0.15,Distant,DenseRest,1.);
    double SweepGap=5.;
    for (int I=SheetPoints;I<Crossed.Num();++I) SweepGap=FMath::Min(SweepGap,Crossed[I].Z);
    TestTrue(TEXT("Broad phase stops previously distant sheets from crossing between frames"),Distant.Contacts.IsEmpty() && SweepGap>=0.1499);
    AddInfo(FString::Printf(TEXT("10 cm swept crossing, minimum gap %.4f cm"),SweepGap));
    return true;
}
#endif
