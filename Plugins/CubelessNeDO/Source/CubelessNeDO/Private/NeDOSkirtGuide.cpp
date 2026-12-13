#include "NeDOSkirtGuide.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "PhysicsEngine/SkeletalBodySetup.h"

void FNeDOSkirtGuide::Initialize(USkeletalMeshComponent& Source, const TArray<FName>& Bones, const TArray<FVector>& Rest)
{
    if (Bones.Num()!=7 || Rest.IsEmpty()) return;
    const USkinnedMeshComponent* Body=Source.LeaderPoseComponent.Get();
    if (!Body) Body=&Source;
    const UPhysicsAsset* Physics=Body->GetPhysicsAsset();
    if (!Physics) return;
    for (FName Bone:Bones)
        if (Source.GetBoneIndex(Bone)==INDEX_NONE || Body->GetBoneIndex(Bone)==INDEX_NONE) return;
    for (int Side=0;Side<2;++Side)
        for (int Link=0;Link<2;++Link)
        {
            const int Index=Physics->FindBodyIndex(Bones[1+Side*3+Link]);
            if (!Physics->SkeletalBodySetups.IsValidIndex(Index) || !Physics->SkeletalBodySetups[Index]) return;
            for (const auto& Capsule:Physics->SkeletalBodySetups[Index]->AggGeom.SphylElems)
                Radii[Side][Link]=FMath::Max(Radii[Side][Link],Capsule.Radius);
            if (Radii[Side][Link]<=0) return;
        }
    const FTransform RefHip=Source.GetSkeletalMeshAsset()->GetRefSkeleton().GetBoneAbsoluteTransform(Source.GetBoneIndex(Bones[0]));
    BindHipRotation=RefHip.GetRotation();
    HipHeight=RefHip.GetTranslation().Z;
    Bottom=FBox(Rest).Min.Z;
    if (HipHeight-Bottom<1.f) return;
    const float Spacing=(HipHeight-Bottom)/(Rings-1);
    for (int Row=0;Row<Rings;++Row)
    {
        const float Height=Bottom+Spacing*Row;
        FBox Box(ForceInit);
        double Nearest=UE_BIG_NUMBER;
        for (const FVector& P:Rest) Nearest=FMath::Min(Nearest,FMath::Abs(P.Z-Height));
        for (const FVector& P:Rest)
            if (FMath::Abs(P.Z-Height)<=Nearest+Spacing) Box+=P;
        const FVector C=Box.GetCenter(), E=Box.GetExtent();
        Centers[Row]=FVector2f(C.X,C.Y);
        Extents[Row]=FVector2f(FMath::Max(1.,E.X),FMath::Max(1.,E.Y));
    }
    for (int I=0;I<Samples;++I)
    {
        float S,C; FMath::SinCos(&S,&C,2.f*PI*I/Samples); Directions[I]=FVector2f(C,S);
    }
    for (const FVector& P:Rest)
    {
        const float Index=FMath::Clamp(float((P.Z-Bottom)/Spacing),0.f,float(Rings-1));
        const int Row=FMath::Min(FMath::FloorToInt(Index),Rings-2);
        const float Frac=Index-Row;
        const FVector2f C=FMath::Lerp(Centers[Row],Centers[Row+1],Frac), E=FMath::Lerp(Extents[Row],Extents[Row+1],Frac);
        const FVector2f UV=(FVector2f(P.X,P.Y)-C)/E;
        const float Angle=FMath::Fmod(FMath::Atan2(UV.Y,UV.X)+2.f*PI,2.f*PI)*Samples/(2.f*PI);
        const int Col=FMath::FloorToInt(Angle);
        Points.Add({Row,Col%Samples,Frac,Angle-Col,1.f+0.28f*(UV.Size()-1.f),
            FMath::SmoothStep(0.f,0.22f,float((HipHeight-P.Z)/(HipHeight-Bottom)))});
    }
    Joints=Bones;
    Surface.SetNumUninitialized(Rings*Samples);
}

void FNeDOSkirtGuide::Apply(USkeletalMeshComponent& Source, float Alpha, TArray<FVector>& Skin)
{
    if (Alpha<=UE_SMALL_NUMBER || Points.IsEmpty() || Points.Num()!=Skin.Num()) return;
    FVector3f P[7];
    const FTransform Hip=Source.GetSocketTransform(Joints[0],RTS_Component);
    P[0]=FVector3f(Hip.GetTranslation());
    for (int I=1;I<7;++I) P[I]=FVector3f(Source.GetSocketTransform(Joints[I],RTS_Component).GetTranslation());

    const FVector H=(Hip.GetRotation()*BindHipRotation.Inverse()).GetAxisX();
    const FVector2f Heading=FVector2f(H.X,H.Y).GetSafeNormal();
    if (Heading.IsNearlyZero()) return;
    FVector2f RingCenters[Rings];
    for (int Row=0;Row<Rings;++Row)
    {
        const float Z=FMath::Lerp(Bottom,HipHeight,float(Row)/(Rings-1))+(P[0].Z-HipHeight)*0.66f;
        FVector2f Feet[2];
        float Radius=Extents[Row].Y*0.85f;
        for (int Side=0;Side<2;++Side)
        {
            const int Start=1+Side*3, Link=Z>=P[Start+1].Z?0:1;
            const FVector3f A=P[Start+Link], D=P[Start+Link+1]-A;
            const float T=FMath::Abs(D.Z)>0.01f?FMath::Clamp((Z-A.Z)/D.Z,0.f,1.f):0.5f;
            const FVector3f Center=A+D*T;
            Feet[Side]=FVector2f(Center.X,Center.Y);
            Radius=FMath::Max(Radius,1.4f+Radii[Side][Link]/FMath::Max(0.55f,FMath::Abs(D.GetSafeNormal().Z)));
        }
        const FVector2f Delta=(Feet[0]-Feet[1])*0.5f;
        const float Half=Delta.Size();
        const FVector2f Axis=Half>0.01f?Delta/Half:Heading, Perp(-Axis.Y,Axis.X);
        RingCenters[Row]=(Feet[0]+Feet[1])*0.5f;
        // Uniform arc length across the semicircular ends and the straight span.
        for (int Col=0;Col<Samples;++Col)
        {
            const FVector2f N=Directions[Col], U(Heading.X*N.X-Heading.Y*N.Y,Heading.Y*N.X+Heading.X*N.Y);
            const float A=FMath::Atan2(U|Perp,U|Axis), Arc=FMath::Abs(A)*(Radius+2.f*Half/PI), Quarter=0.5f*PI*Radius;
            const float StartAngle=FMath::Min(Arc,Quarter)/Radius, EndAngle=FMath::Clamp((Arc-Quarter-2.f*Half)/Radius,0.f,0.5f*PI);
            float S0,C0,S1,C1; FMath::SinCos(&S0,&C0,StartAngle); FMath::SinCos(&S1,&C1,EndAngle);
            const FVector2f V=Axis*(Half+Radius*C0-FMath::Clamp(Arc-Quarter,0.f,2.f*Half)-Radius*S1)
                              +Perp*(Radius*S0*C1*FMath::Sign(A));
            Surface[Row*Samples+Col]=FVector3f(V.X,V.Y,Z);
        }
    }
    for (int I=0;I<Points.Num();++I)
    {
        const auto& V=Points[I]; if (V.Weight<=0.f) continue;
        const int A=V.Ring*Samples, B=A+Samples, X=V.Angle,Y=(X+1)%Samples;
        const FVector3f Sample=FMath::Lerp(FMath::Lerp(Surface[A+X],Surface[A+Y],V.AngleFrac),
            FMath::Lerp(Surface[B+X],Surface[B+Y],V.AngleFrac),V.HeightFrac);
        const FVector2f C=FMath::Lerp(RingCenters[V.Ring],RingCenters[V.Ring+1],V.HeightFrac);
        Skin[I]=FMath::Lerp(Skin[I],FVector(C.X+V.Relief*Sample.X,C.Y+V.Relief*Sample.Y,Sample.Z),FMath::Clamp(Alpha,0.f,1.f)*V.Weight);
    }
}
