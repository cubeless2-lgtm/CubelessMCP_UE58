#include "NeDOLayerContacts.h"
#include "Async/ParallelFor.h"

namespace
{
struct FTriangle
{
    FVector V[3],Edge[3],Normal;
    FBox Box{ForceInit};
    FIntVector Source{INDEX_NONE,INDEX_NONE,INDEX_NONE};
    explicit FTriangle(const FVector* Points,FIntVector Ids=FIntVector(INDEX_NONE)) : Source(Ids)
    {
        for (int K=0;K<3;++K) {V[K]=Points[K]; Edge[K]=Points[(K+1)%3]-Points[K]; Box+=V[K];}
        Normal=Edge[0]^Edge[1];
    }
};

// The translations for which two convex triangles touch form one interval along a line.
// Intersect the intervals on their separating axes, including the in-plane axes for coplanar cloth.
bool Forbidden(const FTriangle& A,const FTriangle& B,FVector Direction,double Gap,FVector2D& Interval)
{
    auto Axis=[&](const FVector& N)
    {
        const double NSq=N.SizeSquared();
        if (NSq<1.e-18) return true;
        const double Pad=Gap*FMath::Sqrt(NSq);
        const double X0=N|(A.V[0]-B.V[0]),X1=N|(A.V[1]-B.V[0]),X2=N|(A.V[2]-B.V[0]);
        const double Y1=N|B.Edge[0],Y2=N|(B.V[2]-B.V[0]);
        double Lo=FMath::Min3(0.,Y1,Y2)-Pad-FMath::Max3(X0,X1,X2);
        double Hi=FMath::Max3(0.,Y1,Y2)+Pad-FMath::Min3(X0,X1,X2);
        const double Speed=N|Direction;
        if (FMath::Abs(Speed)<=1.e-12*FMath::Sqrt(NSq)) return Lo<=0. && Hi>=0.;
        Lo/=Speed; Hi/=Speed;
        if (Lo>Hi) Swap(Lo,Hi);
        Interval.X=FMath::Max(Interval.X,Lo); Interval.Y=FMath::Min(Interval.Y,Hi);
        return Interval.X<=Interval.Y;
    };
    if (!Axis(A.Normal)||!Axis(B.Normal)) return false;
    for (int K=0;K<3;++K)
    {
        if (!Axis(A.Normal^A.Edge[K])||!Axis(B.Normal^B.Edge[K])) return false;
        for (const auto& E:B.Edge) if (!Axis(A.Edge[K]^E)) return false;
    }
    return true;
}

struct FSupport
{
    const FNeDOLayerSweep& Tree;
    TConstArrayView<FTriangle> Faces;
    const FNeDOLayerContactCache& Cache;
    TConstArrayView<FTriangle> Extra;
    TArray<int> Roots;
    template<typename F> bool Visit(const FBox& Box,F&& Callback) const
    {
        auto Walk=[&](auto&& Self,int I)->bool
        {
            if (!Box.Intersect(Tree.Boxes[I])) return false;
            const auto& N=Tree.Nodes[I];
            if (N.Face!=INDEX_NONE) return Callback(Faces[N.Face]);
            return Self(Self,N.A)||Self(Self,N.B);
        };
        for (int Root:Roots) if (Walk(Walk,Root)) return true;
        for (const auto& T:Extra) if (Box.Intersect(T.Box) && Callback(T)) return true;
        return false;
    }
    template<typename F> bool Body(const FTriangle& T,FVector D,double R,F&& Add) const
    {
        const FBox Query=(T.Box.ShiftBy(R*D)+T.Box.ShiftBy(-R*D)).ExpandBy(0.01);
        for (int H=0;H<Cache.BodyRanges.Num();++H)
        {
            if (Cache.BodyBounds.IsValidIndex(H) && Cache.BodyBounds[H].IsValid && !Query.Intersect(Cache.BodyBounds[H])) continue;
            const auto Range=Cache.BodyRanges[H];
            for (int K=0;K<3;++K)
            {
                const FVector& V=T.V[K];
                const int Key=T.Source[K]*Cache.BodyRanges.Num()+H;
                const double Allow=Cache.OriginalPinDepth.IsValidIndex(Key) ? Cache.OriginalPinDepth[Key] : 0.;
                FVector2D Hit(-R,R);
                for (int J=Range.X;J<Range.X+Range.Y;++J)
                {
                    const auto& P=Cache.BodyPlanes[J];
                    const FVector Normal(P.X,P.Y,P.Z);
                    const double Depth=(V|Normal)+P.W+Allow-0.001,Speed=D|Normal;
                    if (FMath::Abs(Speed)<1.e-10)
                    {
                        if (Depth>0.) {Hit.X=1;Hit.Y=0;break;}
                    }
                    else if (Speed>0.) Hit.Y=FMath::Min(Hit.Y,-Depth/Speed);
                    else Hit.X=FMath::Max(Hit.X,-Depth/Speed);
                    if (Hit.X>Hit.Y) break;
                }
                if (Hit.X<=Hit.Y && Add(Hit)) return true;
            }
        }
        return false;
    }
    bool Touches(const FTriangle& T,double Gap) const
    {
        if (Body(T,FVector::ZeroVector,0.,[](FVector2D){return true;})) return true;
        return Visit(T.Box.ExpandBy(Gap),[&](const FTriangle& Q)
        {
            FVector2D Interval(0,0);
            return Forbidden(T,Q,FVector::ZeroVector,Gap,Interval);
        });
    }
    FVector Correction(const FTriangle& T,double Gap,double Escape) const
    {
        if (!Touches(T,Gap)) return FVector::ZeroVector;
        // Prefer the local surface normal. Try alternate directions only if that contact
        // would require a large move. Both signs are evaluated, including fully coincident faces.
        const FVector Directions[]={T.Normal.GetSafeNormal(),FVector::UpVector,FVector::ForwardVector,FVector::RightVector};
        FVector Best=FVector::ZeroVector;
        double BestLength=DBL_MAX;
        for (double Radius=FMath::Max(2.,4.*Gap);;Radius=FMath::Min(Escape,Radius*4.))
        {
            const double Search=FMath::Min(Radius,Escape);
            for (const FVector& D:Directions)
            {
                if (D.IsNearlyZero()) continue;
                const double R=FMath::Min(Search,BestLength);
                FBox Query=T.Box.ShiftBy(R*D)+T.Box.ShiftBy(-R*D);
                TArray<FVector2D,TInlineAllocator<32>> Hits;
                Body(T,D,R,[&](FVector2D Hit){Hits.Add(Hit);return false;});
                Visit(Query.ExpandBy(Gap),[&](const FTriangle& Q)
                {
                    FVector2D Interval(-R,R);
                    if (Forbidden(T,Q,D,Gap,Interval)) Hits.Add(Interval);
                    return false;
                });
                Hits.Sort([](FVector2D L,FVector2D H){return L.X<H.X;});
                double Lo=0.,Hi=0.;
                bool Found=false;
                for (int I=0;I<Hits.Num();)
                {
                    Lo=Hits[I].X; Hi=Hits[I++].Y;
                    while (I<Hits.Num() && Hits[I].X<=Hi+0.0002) { Hi=FMath::Max(Hi,Hits[I].Y); ++I; }
                    if (Lo<=0. && Hi>=0.) {Found=true;break;}
                    if (Lo>0.) break;
                }
                if (!Found) return FVector::ZeroVector;
                const double Distance=FMath::Abs(Lo)<=Hi+1.e-9 ? Lo-0.0001 : Hi+0.0001;
                if (FMath::Abs(Distance)<R && FMath::Abs(Distance)<BestLength)
                {BestLength=FMath::Abs(Distance);Best=D*Distance;}
                if (BestLength<=Gap*1.25) break;
            }
            if (BestLength<DBL_MAX) return Best;
            if (Search>=Escape) break;
        }
        // Escape spans both meshes' bounding boxes, so this is exterior even for degenerate faces.
        return FVector(0,0,Escape);
    }
    void FitCorners(FVector* V,FIntVector Ids,double Gap,double Escape) const
    {
        const FTriangle Original(V,Ids);
        const FVector Rigid=Correction(Original,Gap,Escape);
        if (Rigid.SizeSquared()<=1.)
        {
            for (int K=0;K<3;++K) V[K]+=Rigid;
            return;
        }
        // In a tight fold a long face can be trapped although its corners need only
        // millimetres of clearance. Let those corners bend before translating the whole face.
        FVector Candidate[3],Best[3];
        double BestCost=Rigid.SizeSquared();
        for (int K=0;K<3;++K)
        {
            Best[K]=Original.V[K]+Rigid;
            const FVector Point[3]={Original.V[K],Original.V[K],Original.V[K]};
            Candidate[K]=Original.V[K]+Correction(FTriangle(Point,FIntVector(Ids[K])),Gap,Escape);
        }
        const FVector Center=(Candidate[0]+Candidate[1]+Candidate[2])/3.;
        for (double Scale:{1.,0.85,0.65})
        {
            FVector Test[3];
            for (int K=0;K<3;++K) Test[K]=FMath::Lerp(Center,Candidate[K],Scale);
            const FVector Offset=Correction(FTriangle(Test,Ids),Gap,Escape);
            double Cost=0.;
            for (int K=0;K<3;++K) Cost=FMath::Max(Cost,FVector::DistSquared(Test[K]+Offset,Original.V[K]));
            if (Cost<BestCost)
            {
                for (int K=0;K<3;++K) Best[K]=Test[K]+Offset;
                BestCost=Cost;
                if (Cost<=1.) break;
            }
        }
        for (int K=0;K<3;++K) V[K]=Best[K];
    }
};
}

void FitNeDOIntersectingLayers(const FNeDOLayerSurface& S,FNeDOLayerContactCache& Cache,
    TArrayView<FVector> Positions,int MovingCount,double Gap)
{
    TRACE_CPUPROFILER_EVENT_SCOPE(NeDOInitialLayerFit);
    Cache.Bridges.Reset(); Cache.OpenEdges=0; Cache.MaxOpenEdgeCm=0.;
    auto& Tree=Cache.Sweep; auto& Corners=Cache.FittedCorners;
    Corners.SetNumUninitialized(3*S.Faces.Num());
    TArray<FTriangle> Geometry;
    FBox Bounds(ForceInit);
    for (int F=0;F<S.Faces.Num();++F)
    {
        for (int K=0;K<3;++K) Corners[3*F+K]=Positions[S.Faces[F][K]];
        Geometry.Emplace(&Corners[3*F],S.Faces[F]); Bounds+=Geometry.Last().Box;
    }
    for (const auto& Box:Cache.BodyBounds) if (Box.IsValid) Bounds+=Box;
    const double Escape=Bounds.GetSize().Size()+2.*Gap+1.;
    TArray<int> Order;
    for (int Id:S.Islands) Order.AddUnique(Id);
    const bool External=MovingCount>0 && MovingCount<Positions.Num();
    TArray<FTriangle> Extra;
    for (int I=0;I+2<Cache.ExtraSupport.Num();I+=3) Extra.Emplace(&Cache.ExtraSupport[I]);
    for (int L=External ? 0 : Order.Num()-2;L>=0;--L)
    {
        const int FirstBridge=Cache.Bridges.Num();
        FSupport Support{Tree,Geometry,Cache,Extra,{}};
        auto IsMoving=[&](int F){return External ? S.Faces[F].X<MovingCount : S.Islands[F]==Order[L];};
        for (int Root:Tree.Roots)
        {
            int N=Root; while (Tree.Nodes[N].Face==INDEX_NONE) N=Tree.Nodes[N].A;
            const int F=Tree.Nodes[N].Face;
            if (External ? !IsMoving(F) : Order.IndexOfByKey(S.Islands[F])>L) Support.Roots.Add(Root);
        }
        if (Support.Roots.IsEmpty()) continue;
        for (int I=0;I<Tree.Nodes.Num();++I)
        {
            const auto& N=Tree.Nodes[I];
            Tree.Boxes[I]=N.Face==INDEX_NONE ? Tree.Boxes[N.A]+Tree.Boxes[N.B] : Geometry[N.Face].Box;
        }
        TArray<FVector> Sum; Sum.Init(FVector::ZeroVector,Positions.Num());
        TArray<int> Count; Count.Init(0,Positions.Num());
        TArray<int> Active;
        for (int F=0;F<S.Faces.Num();++F) if (IsMoving(F)) Active.Add(F);
        // Matching garments share the outer pose where their original layers are interlocked.
        // Preserve a small tangential slide, using the mesh winding to pick the lining side.
        TArray<int> FixedFaces;
        for (int F=0;F<S.Faces.Num();++F) if (!IsMoving(F)) FixedFaces.Add(F);
        bool Matched=Active.Num()>0 && Active.Num()==FixedFaces.Num();
        const int Offset=Matched ? S.Faces[FixedFaces[0]].X-S.Faces[Active[0]].X : 0;
        for (int J=0;Matched && J<Active.Num();++J)
            Matched=S.Faces[Active[J]]+FIntVector(Offset)==S.Faces[FixedFaces[J]];
        if (Matched && Cache.FitReference.Num()==Positions.Num())
        {
            const double ToleranceSq=FMath::Square(FMath::Max(2.*Gap,Bounds.GetSize().Size()*0.075));
            for (int F:Active)
            {
                const int I=S.Faces[F].X;
                if (FVector::DistSquared(Cache.FitReference[I],Cache.FitReference[I+Offset])>ToleranceSq) {Matched=false;break;}
            }
        }
        if (Matched)
        {
            TArray<FVector> N; N.Init(FVector::ZeroVector,Positions.Num());
            double Volume=0.;const FVector Origin=Geometry[FixedFaces[0]].V[0];
            for (int J=0;J<Active.Num();++J)
            {
                const auto& Fixed=Geometry[FixedFaces[J]];
                Volume+=(Fixed.V[0]-Origin)|Fixed.Normal;
                for (int V:{S.Faces[Active[J]].X,S.Faces[Active[J]].Y,S.Faces[Active[J]].Z}) N[V]+=Fixed.Normal;
            }
            if (FMath::Abs(Volume)>0.001)
            {
                TBitArray<> Done(false,Positions.Num());
                for (int F:Active)
                {
                    const auto T=S.Faces[F];
                    for (int K=0;K<3;++K)
                    {
                        const int I=T[K];
                        if (!Done[I])
                        {
                            const FVector In=N[I].GetSafeNormal()*(Volume>0. ? -1. : 1.);
                            const FVector Base=Positions[I+Offset],Delta=Positions[I]-Base;
                            Positions[I]=Base+In*Gap+(Delta-In*(In|Delta)).GetClampedToMaxSize(Gap);
                            Done[I]=true;
                        }
                        Corners[3*F+K]=Positions[I];
                    }
                    Geometry[F]=FTriangle(&Corners[3*F],T);
                }
            }
        }
        TArray<FVector> Deltas; Deltas.SetNumUninitialized(3*Active.Num());
        ParallelFor(Active.Num(),[&](int J)
        {
            const int F=Active[J];
            FVector V[3]={Corners[3*F],Corners[3*F+1],Corners[3*F+2]};
            Support.FitCorners(V,S.Faces[F],Gap,Escape);
            for (int K=0;K<3;++K) Deltas[3*J+K]=V[K]-Corners[3*F+K];
        });
        for (int J=0;J<Active.Num();++J)
            for (int K=0;K<3;++K) { const int I=S.Faces[Active[J]][K];Sum[I]+=Deltas[3*J+K];++Count[I]; }
        for (int I=0;I<Positions.Num();++I) if (Count[I]) Positions[I]+=Sum[I]/Count[I];
        ParallelFor(Active.Num(),[&](int J)
        {
            const int F=Active[J]; auto* V=&Corners[F*3];
            for (int K=0;K<3;++K) V[K]=Positions[S.Faces[F][K]];
            Support.FitCorners(V,S.Faces[F],Gap,Escape);
        });
        // Rejoin corners wherever their entire incident face remains clear. Keep only the
        // incompatible corners independent at an already interlocked fold.
        TArray<TArray<int,TInlineAllocator<8>>> Incident;
        Incident.SetNum(Positions.Num());
        for (int F:Active) for (int K=0;K<3;++K) Incident[S.Faces[F][K]].Add(3*F+K);
        for (int I=0;I<Incident.Num();++I)
        {
            const auto& Fan=Incident[I]; if (Fan.Num()<2) continue;
            FVector Mean=FVector::ZeroVector; bool Split=false;
            for (int C:Fan) {Mean+=Corners[C]; Split|=!Corners[C].Equals(Corners[Fan[0]],0.00001);}
            if (!Split) continue;
            Mean/=Fan.Num();
            auto Accept=[&](int Corner,FVector Candidate)
            {
                const int F=Corner/3;
                FVector V[3]={Corners[3*F],Corners[3*F+1],Corners[3*F+2]};
                V[Corner%3]=Candidate;
                return !Support.Touches(FTriangle(V,S.Faces[F]),Gap*0.5);
            };
            auto Weld=[&](FVector Candidate)
            {
                for (int C:Fan) if (!Accept(C,Candidate)) return false;
                for (int C:Fan) Corners[C]=Candidate;
                return true;
            };
            if (Weld(Mean) || Weld(Positions[I])) continue;
            bool Joined=false;
            for (int C:Fan) if (Weld(Corners[C])) { Joined=true;break; }
            if (!Joined) for (int C:Fan) if (Accept(C,Mean)) Corners[C]=Mean;
        }
        // Fill residual seams only with triangles independently cleared against the support.
        for (auto Edge:Cache.SharedEdges)
        {
            if (!IsMoving(Edge.X/3)) continue;
            const double Width=FMath::Max(FVector::Dist(Corners[Edge.X],Corners[Edge.Z]),FVector::Dist(Corners[Edge.Y],Corners[Edge.W]));
            if (Width<0.0001) continue;
            auto Safe=[&](FIntVector T)
            {
                const FVector V[3]={Corners[T.X],Corners[T.Y],Corners[T.Z]};
                return !Support.Touches(FTriangle(V,{S.Faces[T.X/3][T.X%3],S.Faces[T.Y/3][T.Y%3],S.Faces[T.Z/3][T.Z%3]}),Gap*0.2);
            };
            FIntVector A(Edge.Y,Edge.X,Edge.Z),B(Edge.Y,Edge.Z,Edge.W);
            if (!Safe(A)||!Safe(B)) {A={Edge.Y,Edge.X,Edge.W}; B={Edge.X,Edge.Z,Edge.W};}
            const bool First=Safe(A),Second=Safe(B);
            if (First) Cache.Bridges.Add(A);
            if (Second) Cache.Bridges.Add(B);
            if (!First || !Second) { ++Cache.OpenEdges; Cache.MaxOpenEdgeCm=FMath::Max(Cache.MaxOpenEdgeCm,Width); }
        }
        for (int F:Active) Geometry[F]=FTriangle(&Corners[3*F],S.Faces[F]);
        for (int I=FirstBridge;I<Cache.Bridges.Num();++I)
        {
            const auto T=Cache.Bridges[I]; const FVector V[3]={Corners[T.X],Corners[T.Y],Corners[T.Z]};
            Extra.Emplace(V);
        }
    }
}
