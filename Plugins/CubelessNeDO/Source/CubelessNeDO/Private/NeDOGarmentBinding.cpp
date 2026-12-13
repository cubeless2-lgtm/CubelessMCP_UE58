#include "NeDOGarmentBinding.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Rendering/SkeletalMeshRenderData.h"
#if WITH_EDITOR
#include "MeshDescription.h"
#include "Rendering/SkeletalMeshModel.h"
#include "Rendering/SkeletalMeshLODModel.h"
#endif

bool UNeDOGarmentBinding::BakeGarment()
{
#if WITH_EDITOR
    if (!SourceMesh || SourceMesh->IsCompiling()) return false;
    const FSkeletalMeshModel* Model = SourceMesh->GetImportedModel();
    if (!Model || Model->LODModels.IsEmpty()) return false;
    const FSkeletalMeshLODModel& LOD = Model->LODModels[0];
    if (!LOD.Sections.IsValidIndex(SectionIndex) || LOD.NumTexCoords > 4) return false;
    const auto* Info=SourceMesh->GetLODInfo(0);
    if (!Info || LOD.Sections[SectionIndex].bDisabled) return false;
    auto SlotFor=[&](int I)
    {
        return Info->LODMaterialMap.IsValidIndex(I) && Info->LODMaterialMap[I]!=INDEX_NONE ?
            Info->LODMaterialMap[I] : int32(LOD.Sections[I].MaterialIndex);
    };
    const int Slot=SlotFor(SectionIndex);
    TArray<int32> NewSections;
    TArray<FNeDOGarmentVertex> NewVertices;
    TArray<int32> NewBones, NewTriangles;
    TArray<float> NewWeights;
    for (int SectionId=0;SectionId<LOD.Sections.Num();++SectionId)
    {
        const auto& Section=LOD.Sections[SectionId];
        if (Section.bDisabled || SlotFor(SectionId)!=Slot) continue;
        if (Section.SoftVertices.IsEmpty() || !Section.NumTriangles ||
            uint64(Section.BaseIndex)+uint64(Section.NumTriangles)*3>uint64(LOD.IndexBuffer.Num())) return false;
        NewSections.Add(SectionId);
        TMap<int32,int32> Used;
        for (uint32 I = 0; I < Section.NumTriangles*3; ++I)
        {
            const int32 Local = int32(LOD.IndexBuffer[Section.BaseIndex+I]) - int32(Section.BaseVertexIndex);
            if (!Section.SoftVertices.IsValidIndex(Local)) return false;
            if (const int32* Existing = Used.Find(Local)) { NewTriangles.Add(*Existing); continue; }
            const int32 Index = NewVertices.AddDefaulted();
            Used.Add(Local, Index);
            NewTriangles.Add(Index);
            const FSoftSkinVertex& Src = Section.SoftVertices[Local];
            FNeDOGarmentVertex& V = NewVertices[Index];
            const int32 RenderIndex = Section.BaseVertexIndex + Local;
            if (LOD.MeshToImportVertexMap.IsValidIndex(RenderIndex))
                V.PaintSourceVertex = LOD.MeshToImportVertexMap[RenderIndex];
            V.Position = Src.Position;
            V.Normal = FVector3f(Src.TangentZ);
            V.Tangent = Src.TangentX;
            V.FlipTangent = FVector3f::DotProduct(FVector3f::CrossProduct(V.Normal,V.Tangent),Src.TangentY)<0;
            V.Color = Src.Color;
            if (LOD.NumTexCoords > 0) V.UV0 = Src.UVs[0];
            if (LOD.NumTexCoords > 1) V.UV1 = Src.UVs[1];
            if (LOD.NumTexCoords > 2) V.UV2 = Src.UVs[2];
            if (LOD.NumTexCoords > 3) V.UV3 = Src.UVs[3];
            V.InfluenceStart = NewBones.Num();
            uint32 Sum = 0;
            for (int32 J = 0; J < MAX_TOTAL_INFLUENCES; ++J)
            {
                if (!Src.InfluenceWeights[J]) continue;
                if (!Section.BoneMap.IsValidIndex(Src.InfluenceBones[J])) return false;
                NewBones.Add(Section.BoneMap[Src.InfluenceBones[J]]);
                NewWeights.Add(float(Src.InfluenceWeights[J]));
                Sum += Src.InfluenceWeights[J];
            }
            if (!Sum) return false;
            V.InfluenceCount = NewBones.Num()-V.InfluenceStart;
            for (int32 J=V.InfluenceStart; J<NewWeights.Num(); ++J) NewWeights[J] /= Sum;
        }
    }
    TArray<float> NewPaint;
    if (!PaintMaskAttribute.IsNone())
    {
        const FMeshDescription* Desc = SourceMesh->GetMeshDescription(0);
        if (!Desc) return false;
        const auto Map = Desc->VertexAttributes().GetAttributesRef<float>(PaintMaskAttribute);
        if (!Map.IsValid()) return false;
        for (const auto& Vertex : NewVertices)
        {
            const FVertexID Id(Vertex.PaintSourceVertex);
            if (!Desc->Vertices().IsValid(Id) || !FMath::IsFinite(Map[Id])) return false;
            NewPaint.Add(FMath::Clamp(Map[Id], 0.f, 1.f));
        }
    }
    Modify();
    BakedMaskName = PaintMaskAttribute;
    BakedPaintWeights = MoveTemp(NewPaint);
    BakedMesh = SourceMesh;
    BakedSection = SectionIndex;
    BakedSections = MoveTemp(NewSections);
    MaterialSlot = Slot;
    Vertices = MoveTemp(NewVertices);
    Triangles = MoveTemp(NewTriangles);
    Weights = MoveTemp(NewWeights);
    Bones = MoveTemp(NewBones);
    MarkPackageDirty();
    return true;
#else
    return false;
#endif
}

bool UNeDOGarmentBinding::InitializePaintMask()
{
#if WITH_EDITOR
    if (!SourceMesh || SourceMesh->IsCompiling()) return false;
    FMeshDescription* Desc = SourceMesh->GetMeshDescription(0);
    if (!Desc) return false;
    const FName Name = PaintMaskAttribute.IsNone() ? FName(TEXT("NeDOInfluence")) : PaintMaskAttribute;
    if (Desc->VertexAttributes().HasAttribute(Name))
    {
        if (!Desc->VertexAttributes().GetAttributesRef<float>(Name).IsValid()) return false;
    }
    else
    {
        SourceMesh->ModifyMeshDescription(0);
        Desc->VertexAttributes().RegisterAttribute<float>(Name, 1, 0.f, EMeshAttributeFlags::None);
        if (!SourceMesh->CommitMeshDescription(0)) return false;
    }
    Modify();
    PaintMaskAttribute = Name;
    return BakeGarment();
#else
    return false;
#endif
}

bool UNeDOGarmentBinding::SetSectionPaintWeights(const TArray<float>& Values)
{
#if WITH_EDITOR
    if (!SourceMesh || SourceMesh->IsCompiling() || PaintMaskAttribute.IsNone() ||
        SourceMesh != BakedMesh || BakedSection != SectionIndex || Values.Num() != Vertices.Num()) return false;
    FMeshDescription* Desc = SourceMesh->GetMeshDescription(0);
    if (!Desc) return false;
    auto Map = Desc->VertexAttributes().GetAttributesRef<float>(PaintMaskAttribute);
    if (!Map.IsValid()) return false;
    for (int32 I = 0; I < Values.Num(); ++I)
        if (!Desc->Vertices().IsValid(FVertexID(Vertices[I].PaintSourceVertex)) || !FMath::IsFinite(Values[I])) return false;
    SourceMesh->ModifyMeshDescription(0);
    for (int32 I = 0; I < Values.Num(); ++I)
        Map[FVertexID(Vertices[I].PaintSourceVertex)] = FMath::Clamp(Values[I], 0.f, 1.f);
    return SourceMesh->CommitMeshDescription(0) && BakeGarment();
#else
    return false;
#endif
}

bool UNeDOGarmentBinding::ReadPaintWeights(TArray<float>& Out) const
{
    if (PaintMaskAttribute.IsNone() || PaintMaskAttribute != BakedMaskName) return false;
#if WITH_EDITOR
    if (SourceMesh && !SourceMesh->IsCompiling())
    {
        if (const FMeshDescription* Desc = SourceMesh->GetMeshDescription(0))
        {
            const auto Map = Desc->VertexAttributes().GetAttributesRef<float>(PaintMaskAttribute);
            if (!Map.IsValid()) return false;
            Out.Reset(Vertices.Num());
            for (const auto& Vertex : Vertices)
            {
                const FVertexID Id(Vertex.PaintSourceVertex);
                if (!Desc->Vertices().IsValid(Id) || !FMath::IsFinite(Map[Id])) return false;
                Out.Add(FMath::Clamp(Map[Id], 0.f, 1.f));
            }
            return true;
        }
    }
#endif
    Out = BakedPaintWeights;
    return Out.Num() == Vertices.Num();
}

TArray<FVector> UNeDOGarmentBinding::GetGarmentPositions(USkeletalMeshComponent* PosedMesh) const
{
    TArray<FVector> Result;
    if (PosedMesh)
    {
        if (PosedMesh->GetSkeletalMeshAsset() != BakedMesh || !Skin(*PosedMesh, Result)) Result.Reset();
    }
    else
    {
        Result.Reserve(Vertices.Num());
        for (const auto& Vertex : Vertices) Result.Add(FVector(Vertex.Position));
    }
    return Result;
}

bool UNeDOGarmentBinding::Matches(const USkeletalMeshComponent& Source) const
{
    if (!BakedMesh || BakedMesh != SourceMesh || Source.GetSkeletalMeshAsset() != BakedMesh ||
        BakedSection != SectionIndex || Vertices.IsEmpty()) return false;
    const FSkeletalMeshRenderData* Data = SourceMesh->GetResourceForRendering();
    if (!Data || Data->LODRenderData.IsEmpty()) return false;
    const auto& Sections = Data->LODRenderData[0].RenderSections;
    const FSkeletalMeshLODInfo* Info = SourceMesh->GetLODInfo(0);
    if (!Info || !Sections.IsValidIndex(SectionIndex)) return false;
    // UE hides all sections using the same material element. Require a complete binding before replacing it.
    uint64 NumIndices=0;
    int32 MatchingSections=0;
    for (int32 I=0; I<Sections.Num(); ++I)
    {
        const int32 Slot = Info->LODMaterialMap.IsValidIndex(I) && Info->LODMaterialMap[I]!=INDEX_NONE ?
            Info->LODMaterialMap[I] : Sections[I].MaterialIndex;
        const bool Expected=BakedSections.IsEmpty() ? I==SectionIndex : BakedSections.Contains(I);
        if ((Slot==MaterialSlot && !Sections[I].bDisabled)!=Expected) return false;
        if (Expected) { NumIndices+=uint64(Sections[I].NumTriangles)*3; ++MatchingSections; }
    }
    return MatchingSections==FMath::Max(1,BakedSections.Num()) && NumIndices==uint64(Triangles.Num());
}

bool UNeDOGarmentBinding::Skin(USkeletalMeshComponent& Source, TArray<FVector>& Positions) const
{
    TArray<FMatrix44f> Matrices;
    Source.GetCurrentRefToLocalMatrices(Matrices, 0);
    if (Matrices.IsEmpty()) return false;
    Positions.SetNumUninitialized(Vertices.Num());
    for (int32 I=0; I<Vertices.Num(); ++I)
    {
        const auto& V = Vertices[I];
        FVector3f P = FVector3f::ZeroVector;
        for (int32 J=V.InfluenceStart; J<V.InfluenceStart+V.InfluenceCount; ++J)
        {
            if (!Matrices.IsValidIndex(Bones[J])) return false;
            P += FVector3f(Matrices[Bones[J]].TransformPosition(V.Position)) * Weights[J];
        }
        Positions[I] = FVector(P);
    }
    return true;
}
