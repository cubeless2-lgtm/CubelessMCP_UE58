#include "NeDOLayerContacts.h"
#include "NeDOStats.h"
#include "Algo/Sort.h"

TArray<int32> NeDOGarmentWeldGroups(TConstArrayView<FVector> Rest,TConstArrayView<int32> Triangles)
{
    TArray<int32> Parent,PointId;
    TMap<FIntVector,int32> Points;
    for (int R=0;R<Rest.Num();++R)
    {
        Parent.Add(R);
        const auto& P=Rest[R];
        const FIntVector Key(FMath::RoundToInt(P.X*1000),FMath::RoundToInt(P.Y*1000),FMath::RoundToInt(P.Z*1000));
        PointId.Add(Points.FindOrAdd(Key,R));
    }
    // Two authored copies can coincide at every UV seam. Identify matching oriented
    // triangle occurrences before welding, and accept the partition only if their
    // original vertex indices agree throughout each copy.
    TMap<FIntVector,int> Occurrences;
    TArray<int8> Copy;
    Copy.Init(-1,Rest.Num());
    TArray<int32> Split[2];
    bool Consistent=true;
    for (int T=0;T+2<Triangles.Num() && Consistent;T+=3)
    {
        const int P[3]={PointId[Triangles[T]],PointId[Triangles[T+1]],PointId[Triangles[T+2]]};
        const int J=P[0]<=P[1] && P[0]<=P[2] ? 0 : (P[1]<=P[2] ? 1 : 2);
        const int Rank=Occurrences.FindOrAdd({P[J],P[(J+1)%3],P[(J+2)%3]})++;
        if (Rank>1) {Consistent=false;break;}
        for (int K=0;K<3;++K)
        {
            const int I=Triangles[T+K];
            if (Copy[I]>=0 && Copy[I]!=Rank) {Consistent=false;break;}
            Copy[I]=int8(Rank); Split[Rank].Add(I);
        }
    }
    if (Consistent && !Split[0].IsEmpty() && Split[0].Num()==Split[1].Num())
    {
        const auto A=NeDOGarmentWeldGroups(Rest,Split[0]);
        const auto B=NeDOGarmentWeldGroups(Rest,Split[1]);
        for (int I=0;I<Parent.Num();++I) Parent[I]=Copy[I]==1 ? B[I] : A[I];
        return Parent;
    }
    auto Root=[&](int32 V)
    {
        while (Parent[V]!=V) { Parent[V]=Parent[Parent[V]]; V=Parent[V]; }
        return V;
    };
    struct FEdgeUse { int32 Vertex=0, OtherPoint=0, OtherVertex=0, Count=0; };
    TMap<FIntPoint,FEdgeUse> Edges;
    for (int T=0;T+2<Triangles.Num();T+=3)
    {
        const int Anchor=Triangles[T];
        for (int K=0;K<3;++K)
        {
            const int A=Triangles[T+K],B=Triangles[T+(K+1)%3],C=Triangles[T+(K+2)%3];
            Parent[Root(A)]=Root(Anchor);
            const FIntPoint Edge(FMath::Min(PointId[A],PointId[B]),FMath::Max(PointId[A],PointId[B]));
            auto& Use=Edges.FindOrAdd(Edge);
            if (++Use.Count==1) { Use.Vertex=A; Use.OtherPoint=PointId[C]; }
            else if (Use.Count==2) Use.OtherVertex=Use.OtherPoint!=PointId[C] ? A : INDEX_NONE;
        }
    }
    for (const auto& It:Edges)
    {
        const auto& E=It.Value;
        if (E.Count==2 && E.OtherVertex!=INDEX_NONE) Parent[Root(E.Vertex)]=Root(E.OtherVertex);
    }
    for (int I=0;I<Parent.Num();++I) Parent[I]=Root(I);
    return Parent;
}

void FNeDOLayerSurface::Build(const TArray<int32>& Triangles,const TArray<int32>& RenderToSim,int32 PointCount)
{
    Faces.Reset(); RenderFaces.Reset(); Islands.Reset(); IslandCount=0;
    TArray<int32> Parent;
    for (int32 I=0;I<PointCount;++I) Parent.Add(I);
    auto Root=[&](int32 I)
    {
        while (Parent[I]!=I) { Parent[I]=Parent[Parent[I]]; I=Parent[I]; }
        return I;
    };
    for (int32 I=0;I+2<Triangles.Num();I+=3)
    {
        FIntVector T(RenderToSim[Triangles[I]],RenderToSim[Triangles[I+1]],RenderToSim[Triangles[I+2]]);
        if (T.X==T.Y || T.Y==T.Z || T.Z==T.X) continue;
        Parent[Root(T.X)]=Root(T.Z);
        Parent[Root(T.Y)]=Root(T.Z);
        Faces.Add(T); RenderFaces.Add(I/3);
    }
    TSet<int32> Used;
    for (auto T:Faces) { const int32 Id=Root(T.X); Islands.Add(Id); Used.Add(Id); }
    IslandCount=Used.Num();
}

void FNeDOLayerContactCache::Build(const FNeDOLayerSurface& Surface,TConstArrayView<FVector> Ref,double Reach)
{
    Contacts.Reset(); Neighbors.Reset(); FittedCorners.Reset();
    Sweep.Build(Surface,Ref);
    bBuilt=true;
    SharedEdges.Reset(); Bridges.Reset(); FitReference.Reset();
    if (Sweep.bIntersectingReference)
    {
        FitReference=Ref;
        TMap<FIntPoint,FIntPoint> First;
        for (int F=0;F<Surface.Faces.Num();++F) for (int K=0;K<3;++K)
        {
            const int A=Surface.Faces[F][K],B=Surface.Faces[F][(K+1)%3];
            const FIntPoint Key(FMath::Min(A,B),FMath::Max(A,B));
            const int CA=3*F+K,CB=3*F+(K+1)%3;
            if (const auto* Other=First.Find(Key))
            {
                const bool Same=Surface.Faces[Other->X/3][Other->X%3]==A;
                SharedEdges.Emplace(Other->X,Other->Y,Same ? CA : CB,Same ? CB : CA);
                First.Remove(Key);
            }
            else First.Add(Key,FIntPoint(CA,CB));
        }
        return;
    }
    TArray<TArray<int32>> Incident;
    Incident.SetNum(Ref.Num());
    const double Cell=FMath::Max(1.,Reach);
    auto GridPoint=[&](FVector V)
    {
        return FIntVector(FMath::FloorToInt(V.X/Cell),FMath::FloorToInt(V.Y/Cell),FMath::FloorToInt(V.Z/Cell));
    };
    TMap<FIntVector,TArray<int32>> Grid;
    for (int F=0;F<Surface.Faces.Num();++F)
    {
        const auto T=Surface.Faces[F];
        for (int K=0;K<3;++K) Incident[T[K]].Add(F);
        FBox Box(ForceInit); Box+=Ref[T.X]; Box+=Ref[T.Y]; Box+=Ref[T.Z];
        const FIntVector Lo=GridPoint(Box.Min),Hi=GridPoint(Box.Max);
        // Very long panel faces are rare. Keep them in a separate bucket instead of filling a large grid.
        if ((double(Hi.X)-Lo.X+1)*(double(Hi.Y)-Lo.Y+1)*(double(Hi.Z)-Lo.Z+1)>512)
        {
            Grid.FindOrAdd(FIntVector(MAX_int32)).Add(F);
            continue;
        }
        for (int X=Lo.X;X<=Hi.X;++X) for (int Y=Lo.Y;Y<=Hi.Y;++Y) for (int Z=Lo.Z;Z<=Hi.Z;++Z)
            Grid.FindOrAdd(FIntVector(X,Y,Z)).Add(F);
    }
    TArray<int32> Visited;
    Visited.Init(INDEX_NONE,Surface.Faces.Num());
    int Stamp=0;
    auto BindSample=[&](FIntVector Src,FVector Bary,int Island)
    {
        ++Stamp;
        const FVector P=Ref[Src.X]*Bary.X+Ref[Src.Y]*Bary.Y+Ref[Src.Z]*Bary.Z;
        const FIntVector Mid=GridPoint(P);
        struct FNearest { int Island,Face; double Distance; FVector Point; };
        TArray<FNearest,TInlineAllocator<4>> Best;
        auto Visit=[&](const TArray<int32>* Bucket)
        {
            if (!Bucket) return;
            for (int F:*Bucket)
            {
                const int Other=Surface.Islands[F];
                if (Visited[F]==Stamp || Other==Island) continue;
                Visited[F]=Stamp;
                const auto T=Surface.Faces[F];
                const auto& A=Ref[T.X]; const auto& B=Ref[T.Y]; const auto& C=Ref[T.Z];
                if (((B-A)^(C-A)).SizeSquared()<1.e-12) continue;
                const FVector Q=FMath::ClosestPointOnTriangleToPoint(P,A,B,C);
                const double Dist=FVector::DistSquared(P,Q);
                if (Dist>Reach*Reach) continue;
                FNearest* Hit=Best.FindByPredicate([&](const auto& V){ return V.Island==Other; });
                if (!Hit) Best.Add({Other,F,Dist,Q});
                else if (Dist<Hit->Distance) *Hit={Other,F,Dist,Q};
            }
        };
        for (int X=-1;X<=1;++X) for (int Y=-1;Y<=1;++Y) for (int Z=-1;Z<=1;++Z)
            Visit(Grid.Find(Mid+FIntVector(X,Y,Z)));
        Visit(Grid.Find(FIntVector(MAX_int32)));
        for (const auto& Hit:Best)
        {
            const auto T=Surface.Faces[Hit.Face];
            const auto& A=Ref[T.X]; const auto& B=Ref[T.Y]; const auto& C=Ref[T.Z];
            const auto Normal=((B-A)^(C-A)).GetSafeNormal();
            const double D=(P-Hit.Point)|Normal;
            const double Side=FMath::IsNearlyZero(D,1.e-6) ? (Island<Hit.Island ? -1. : 1.) : FMath::Sign(D);
            FContact Contact{Src,T,Bary,FMath::ComputeBaryCentric2D(Hit.Point,A,B,C),Side};
            if (Src.X==Src.Y)
            {
                Contact.FirstNeighbor=Neighbors.Num();
                TArray<int32,TInlineAllocator<32>> Faces;
                for (int K=0;K<3;++K) for (int Id:Incident[T[K]]) Faces.AddUnique(Id);
                for (int Id:Faces)
                {
                    const auto Other=Surface.Faces[Id];
                    const auto N=((Ref[Other.Y]-Ref[Other.X])^(Ref[Other.Z]-Ref[Other.X])).GetSafeNormal();
                    if ((Normal|N)>0.5) Neighbors.Add(Other);
                }
                Contact.NumNeighbors=Neighbors.Num()-Contact.FirstNeighbor;
            }
            Contacts.Add(Contact);
        }
    };
    TBitArray<> Used(false,Ref.Num());
    for (int F=0;F<Surface.Faces.Num();++F)
    {
        const auto T=Surface.Faces[F];
        for (int K=0;K<3;++K) if (!Used[T[K]])
        {
            Used[T[K]]=true;
            BindSample(FIntVector(T[K]),FVector(1,0,0),Surface.Islands[F]);
        }
        BindSample(T,FVector(1./3),Surface.Islands[F]);
    }
}

void FNeDOLayerContactCache::Project(TArrayView<FVector> P,TConstArrayView<float> Mobility,double Gap) const
{
    for (int Pass=0;Pass<4;++Pass)
    {
        bool Moved=false;
        for (const auto& C:Contacts)
        {
            const FIntVector A=C.Source,B=C.Support;
            const FVector N=((P[B.Y]-P[B.X])^(P[B.Z]-P[B.X])).GetSafeNormal()*C.Side;
            const FVector From=P[A.X]*C.A.X+P[A.Y]*C.A.Y+P[A.Z]*C.A.Z;
            const FVector To=P[B.X]*C.B.X+P[B.Y]*C.B.Y+P[B.Z]*C.B.Z;
            const double Missing=Gap-((From-To)|N);
            if (Missing<1.e-4) continue;
            double InvMass=0;
            for (int K=0;K<3;++K) InvMass+=C.A[K]*C.A[K]*Mobility[A[K]]+C.B[K]*C.B[K]*Mobility[B[K]];
            if (InvMass<1.e-4) continue;
            // Bound each correction near pin boundaries and on severely intersecting inputs.
            const FVector Delta=N*FMath::Min(Missing/InvMass,2.);
            for (int K=0;K<3;++K)
            {
                P[A[K]]+=Delta*(C.A[K]*Mobility[A[K]]);
                P[B[K]]-=Delta*(C.B[K]*Mobility[B[K]]);
            }
            Moved=true;
        }
        if (!Moved) break;
    }
    // Pin constraints take priority. Finish each movable vertex against its fixed supporting face
    // after the shared face/edge corrections, which can otherwise re-enter the lining.
    for (const auto& C:Contacts)
    {
        const int V=C.Source.X;
        const auto B=C.Support;
        if (C.Source.Y!=V || Mobility[V]<=0 || Mobility[B.X]+Mobility[B.Y]+Mobility[B.Z]>0) continue;
        // The closest supporting face can change while the outer sheet slides over a fold.
        double Best=DBL_MAX,Distance=0;
        FVector Direction=FVector::ZeroVector;
        for (int J=C.FirstNeighbor;J<C.FirstNeighbor+C.NumNeighbors;++J)
        {
            const auto T=Neighbors[J];
            const FVector Normal=((P[T.Y]-P[T.X])^(P[T.Z]-P[T.X])).GetSafeNormal()*C.Side;
            if (Normal.IsNearlyZero()) continue;
            const FVector Closest=FMath::ClosestPointOnTriangleToPoint(P[V],P[T.X],P[T.Y],P[T.Z]);
            const double DistSq=FVector::DistSquared(P[V],Closest);
            if (DistSq<Best) { Best=DistSq; Direction=Normal; Distance=(P[V]-Closest)|Normal; }
        }
        if (Distance<Gap) P[V]+=(Gap-Distance)*Direction;
    }
}

void ResolveNeDOLayers(const FNeDOLayerSurface& Surface,TConstArrayView<FVector> Previous,
    TArrayView<FVector> Positions,TConstArrayView<float> Mobility,double GapCm,FNeDOLayerContactCache& Cache,
    TConstArrayView<FVector> Reference,double ReachCm,TConstArrayView<FVector> Skin,int MovingPointCount)
{
    if (Surface.IslandCount<2 || GapCm<=0) return;
    TRACE_CPUPROFILER_EVENT_SCOPE(NeDOLayerContacts);
    SCOPE_CYCLE_COUNTER(STAT_NeDOLayerContacts);
    if (!Cache.bBuilt) Cache.Build(Surface,Reference,FMath::Max(ReachCm,GapCm));
    if (Cache.Sweep.bIntersectingReference)
    {
        FitNeDOIntersectingLayers(Surface,Cache,Positions,MovingPointCount,GapCm);
        return;
    }
    const bool UseContacts=Surface.Faces.Num()>128;
    if (UseContacts) Cache.Project(Positions,Mobility,GapCm);
    // Preserve kinematic targets exactly. A current skin pose can also provide a feasible
    // starting surface after a fast bone movement invalidates the previous display pose.
    TArray<FVector> Start(Previous);
    // Transport the old display sample in its support triangle's moving frame before locking bones.
    // Merely replacing last frame's pins lets an animated lining jump completely past the outer sheet.
    for (const auto& Contact:Cache.Contacts)
    {
        const auto A=Contact.Source,B=Contact.Support;
        if (A.X!=A.Y || Mobility[A.X]<=0 || Mobility[B.X]+Mobility[B.Y]+Mobility[B.Z]>0) continue;
        const FVector OldU=(Previous[B.Y]-Previous[B.X]).GetSafeNormal();
        const FVector OldN=(OldU^(Previous[B.Z]-Previous[B.X])).GetSafeNormal();
        const FVector NewU=(Positions[B.Y]-Positions[B.X]).GetSafeNormal();
        const FVector NewN=(NewU^(Positions[B.Z]-Positions[B.X])).GetSafeNormal();
        if (OldN.IsNearlyZero() || NewN.IsNearlyZero()) continue;
        const FVector W=Contact.B;
        const FVector OldQ=Previous[B.X]*W.X+Previous[B.Y]*W.Y+Previous[B.Z]*W.Z;
        const FVector NewQ=Positions[B.X]*W.X+Positions[B.Y]*W.Y+Positions[B.Z]*W.Z;
        const FVector Offset=Previous[A.X]-OldQ;
        Start[A.X]=NewQ+NewU*(Offset|OldU)+(NewN^NewU)*(Offset|(OldN^OldU))+NewN*(Offset|OldN);
    }
    auto SetPins=[&]()
    {
        for (int I=0;I<Start.Num();++I) if (Mobility[I]<=0) Start[I]=Positions[I];
    };
    SetPins();
    if (UseContacts) Cache.Project(Start,Mobility,GapCm);
    bool Invalid=false;
    double Fraction=Cache.Sweep.SafeFraction(Surface,Start,Positions,GapCm,Invalid);
    if (Invalid && Skin.Num()==Start.Num())
    {
        Start=Skin;
        SetPins();
        Fraction=Cache.Sweep.SafeFraction(Surface,Start,Positions,GapCm,Invalid);
    }
    if (!Invalid && Fraction<1.)
        for (int I=0;I<Start.Num();++I)
            if (Mobility[I]>0) Positions[I]=FMath::Lerp(Start[I],Positions[I],Fraction);
}
