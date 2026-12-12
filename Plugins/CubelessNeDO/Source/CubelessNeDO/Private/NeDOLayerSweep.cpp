#include "NeDOLayerContacts.h"
#include "Algo/Sort.h"

void FNeDOLayerSweep::Build(const FNeDOLayerSurface& Surface,TConstArrayView<FVector> Ref)
{
    Nodes.Reset(); Roots.Reset();
    TMap<int32,TArray<int32>> Sheets;
    TArray<FVector> Centers;
    for (int F=0;F<Surface.Faces.Num();++F)
    {
        Sheets.FindOrAdd(Surface.Islands[F]).Add(F);
        const auto T=Surface.Faces[F];
        Centers.Add((Ref[T.X]+Ref[T.Y]+Ref[T.Z])/3.);
    }
    auto Split=[&](auto&& Self,TArrayView<int32> Faces)->int32
    {
        if (Faces.Num()==1) return Nodes.Add({INDEX_NONE,INDEX_NONE,Faces[0]});
        FBox B(ForceInit); for (int F:Faces) B+=Centers[F];
        const auto Size=B.GetSize();
        const int Axis=Size.X>=Size.Y && Size.X>=Size.Z ? 0 : (Size.Y>=Size.Z ? 1 : 2);
        Algo::Sort(Faces,[&](int A,int D){return Centers[A][Axis]<Centers[D][Axis];});
        const int Mid=Faces.Num()/2;
        const int A=Self(Self,Faces.Left(Mid)),D=Self(Self,Faces.RightChop(Mid));
        return Nodes.Add({A,D,INDEX_NONE});
    };
    for (auto& Sheet:Sheets) Roots.Add(Split(Split,MakeArrayView(Sheet.Value)));
    Boxes.SetNum(Nodes.Num());
    SafeFraction(Surface,Ref,Ref,0.,bIntersectingReference,true);
}


namespace
{
// For a fixed axis each vertex-pair gap is linear in time. Its smallest value is bounded
// below by the interpolation of the two endpoint minima. Any separating axis suffices.
double PairFraction(FIntVector A,FIntVector B,TConstArrayView<FVector> Start,TConstArrayView<FVector> End,
    double Gap,bool& Invalid,bool StrictStart)
{
    constexpr double Tolerance=1.e-8;
    bool HasPlane=false;
    double Bound=0;
    auto Axis=[&](FVector N)
    {
        if (!N.Normalize(1.e-16)) return false;
        auto Interval=[&](FIntVector T,TConstArrayView<FVector> P)
        {
            const double X=P[T.X]|N,Y=P[T.Y]|N,Z=P[T.Z]|N;
            return FVector2D(FMath::Min3(X,Y,Z),FMath::Max3(X,Y,Z));
        };
        const auto P=Interval(A,Start),Q=Interval(B,Start),R=Interval(A,End),S=Interval(B,End);
        for (int Side=0;Side<2;++Side)
        {
            const double Before=Side ? P.X-Q.Y : Q.X-P.Y;
            if (Before < (StrictStart ? Tolerance : -Tolerance)) continue;
            HasPlane=true;
            const double After=Side ? R.X-S.Y : S.X-R.Y;
            const double Margin=FMath::Min(Gap,FMath::Max(0.,Before-1.e-8));
            if (After>=Margin) { Bound=1.; return true; }
            if (Before>Margin)
                Bound=FMath::Max(Bound,(Before-Margin)/(Before-After));
        }
        return false;
    };
    auto Edge=[&](FIntVector T,int I){ return Start[T[(I+1)%3]]-Start[T[I]]; };
    const FVector NA=Edge(A,0)^Edge(A,1),NB=Edge(B,0)^Edge(B,1);
    if (Axis(NA) || Axis(NB)) return 1.;
    for (int I=0;I<3;++I)
    {
        const auto EA=Edge(A,I),EB=Edge(B,I);
        if (Axis(EA^NA) || Axis(EB^NB)) return 1.;
        for (int J=0;J<3;++J) if (Axis(EA^Edge(B,J))) return 1.;
    }
    if (!HasPlane) Invalid=true;
    return Bound;
}
}

double FNeDOLayerSweep::SafeFraction(const FNeDOLayerSurface& Surface,TConstArrayView<FVector> Start,
    TConstArrayView<FVector> End,double Gap,bool& InvalidStart,bool StrictStart)
{
    InvalidStart=false;
    for (int I=0;I<Nodes.Num();++I)
    {
        const auto& N=Nodes[I];
        if (N.Face==INDEX_NONE) { Boxes[I]=Boxes[N.A]+Boxes[N.B]; continue; }
        const auto T=Surface.Faces[N.Face];
        FBox Box(ForceInit);
        for (int K=0;K<3;++K) { Box+=Start[T[K]]; Box+=End[T[K]]; }
        Boxes[I]=Box.ExpandBy(Gap*0.5);
    }
    double Fraction=1;
    auto Visit=[&](auto&& Self,int A,int B)->void
    {
        if (InvalidStart || !Boxes[A].Intersect(Boxes[B])) return;
        const auto& L=Nodes[A]; const auto& R=Nodes[B];
        if (L.Face!=INDEX_NONE && R.Face!=INDEX_NONE)
        {
            Fraction=FMath::Min(Fraction,PairFraction(Surface.Faces[L.Face],Surface.Faces[R.Face],Start,End,Gap,InvalidStart,StrictStart));
            return;
        }
        if (L.Face==INDEX_NONE && (R.Face!=INDEX_NONE || Boxes[A].GetSize().SizeSquared()>Boxes[B].GetSize().SizeSquared()))
        { Self(Self,L.A,B); Self(Self,L.B,B); }
        else { Self(Self,A,R.A); Self(Self,A,R.B); }
    };
    for (int I=0;I<Roots.Num() && !InvalidStart;++I)
        for (int J=I+1;J<Roots.Num() && !InvalidStart;++J) Visit(Visit,Roots[I],Roots[J]);
    return FMath::Clamp(Fraction,0.,1.);
}
