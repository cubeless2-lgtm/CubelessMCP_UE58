#include "CubelessMeshFrameLibrary.h"
#include "Editor.h"
#include "Engine/StaticMesh.h"
#include "MeshDescription.h"
#include "StaticMeshAttributes.h"
#include "StaticMeshCompiler.h"
#include "StaticMeshOperations.h"
#include "Misc/SecureHash.h"
#include "Serialization/JsonSerializer.h"
#include "UObject/Package.h"

namespace Cubeless::UE58::MeshFrames
{
static FString Run(UStaticMesh* Mesh, int32 LOD, const FString* Expected)
{
    const TSharedRef<FJsonObject> Report = MakeShared<FJsonObject>();
    Report->SetBoolField(TEXT("modified"), false);
    auto Finish = [&](const FString& Error)
    {
        Report->SetBoolField(TEXT("success"), Error.IsEmpty());
        Report->SetStringField(TEXT("error"), Error);
        FString Result;
        FJsonSerializer::Serialize(Report, TJsonWriterFactory<>::Create(&Result));
        return Result;
    };
    if (!IsInGameThread() || !GEditor || GEditor->PlayWorld || GEditor->IsPlaySessionInProgress())
        return Finish(TEXT("Requires idle Editor game thread"));
    if (!IsValid(Mesh) || !Mesh->IsAsset() || !Mesh->GetPackage()->GetName().StartsWith(TEXT("/Game/"))
        || Mesh->IsCompiling() || !Mesh->IsSourceModelValid(LOD) || !Mesh->IsMeshDescriptionValid(LOD))
        return Finish(TEXT("Invalid, busy or unavailable source mesh"));
    const FMeshBuildSettings& Build = Mesh->GetSourceModel(LOD).BuildSettings;
    if (Build.bRecomputeNormals || Build.bRecomputeTangents)
        return Finish(TEXT("Source frame would be rebuilt"));
    FMeshDescription* D = Mesh->GetMeshDescription(LOD);
    if (!D) return Finish(TEXT("Missing mesh description"));
    FStaticMeshAttributes Attr(*D);
    auto UV = Attr.GetVertexInstanceUVs();
    auto N = Attr.GetVertexInstanceNormals();
    auto T = Attr.GetVertexInstanceTangents();
    auto S = Attr.GetVertexInstanceBinormalSigns();
    if (!UV.IsValid() || !UV.GetNumChannels() || !N.IsValid() || !T.IsValid() || !S.IsValid())
        return Finish(TEXT("Missing vertex attributes"));
    const FString Digest = Mesh->GetPathName() + TEXT(":") + FString::FromInt(LOD) + TEXT(":")
        + FStaticMeshOperations::ComputeSHAHash(*D, true).ToString();
    Report->SetStringField(TEXT("digest"), Digest);
    if (Expected && (*Expected != Digest || Mesh->GetPackage()->IsDirty()))
        return Finish(TEXT("Stale digest or dirty package"));

    TMap<FVertexInstanceID, float> Desired;
    TSet<FVertexInstanceID> Degenerate;
    int32 Skipped = 0, Incorrect = 0;
    for (FTriangleID Triangle : D->Triangles().GetElementIDs())
    {
        const auto V = D->GetTriangleVertexInstances(Triangle);
        auto Position = [&](int32 I) { return FVector(D->GetVertexPosition(D->GetVertexInstanceVertex(V[I]))); };
        const FVector A = Position(1) - Position(0), B = Position(2) - Position(0);
        const FVector2D U = FVector2D(UV.Get(V[1], 0)) - FVector2D(UV.Get(V[0], 0));
        const FVector2D W = FVector2D(UV.Get(V[2], 0)) - FVector2D(UV.Get(V[0], 0));
        const double Det = U.X * W.Y - U.Y * W.X;
        const FVector Face = A ^ B;
        if (Face.ContainsNaN() || !FMath::IsFinite(Det))
            return Finish(TEXT("Nonfinite triangle"));
        for (FVertexInstanceID ID : V)
        {
            const double Side = Face | FVector(N[ID]);
            const double AlongU = ((A * W.Y - B * U.Y) | FVector(T[ID])) * Det;
            if (!FMath::IsFinite(Side) || !FMath::IsFinite(AlongU) || FMath::Abs(S[ID]) != 1.f)
                return Finish(TEXT("Invalid vertex frame"));
            if (FMath::Abs(Det) < 1.e-12 || FMath::Abs(Side) < 1.e-7)
            {
                ++Skipped;
                Degenerate.Add(ID);
                continue;
            }
            if (AlongU <= 0) return Finish(TEXT("Tangent not aligned to UV0"));
            const float Sign = Side * Det < 0 ? -1.f : 1.f;
            const float* Prior = Desired.Find(ID);
            if (Prior && *Prior != Sign) return Finish(TEXT("Conflicting signs on a shared instance"));
            Desired.Add(ID, Sign);
            Incorrect += S[ID] != Sign;
        }
    }
    // A collapsed UV triangle has no determinant. Only propagate a unanimous
    // sign from independently solved corners at the same position and frame.
    int32 Inferred = 0;
    if (!Degenerate.IsEmpty())
    {
        auto PositionOf = [&](FVertexInstanceID ID) { return D->GetVertexPosition(D->GetVertexInstanceVertex(ID)); };
        TMultiMap<FVector3f, FVertexInstanceID> Candidates;
        for (const auto& Pair : Desired) Candidates.Add(PositionOf(Pair.Key), Pair.Key);
        for (FVertexInstanceID ID : Degenerate)
        {
            if (Desired.Contains(ID)) continue;
            float Consensus = 0.f;
            const FVector3f Point = PositionOf(ID);
            for (auto It = Candidates.CreateConstKeyIterator(Point); It; ++It)
            {
                const FVertexInstanceID Other = It.Value();
                if (UV.Get(ID, 0) != UV.Get(Other, 0) || N[ID] != N[Other] || T[ID] != T[Other]) continue;
                const float Sign = Desired.FindChecked(Other);
                if (Consensus != 0.f && Consensus != Sign)
                {
                    Consensus = 0.f;
                    break;
                }
                Consensus = Sign;
            }
            if (Consensus != 0.f)
            {
                Desired.Add(ID, Consensus);
                ++Inferred;
            }
        }
    }
    Report->SetNumberField(TEXT("inferred_instances"), Inferred);
    Report->SetNumberField(TEXT("corners"), D->Triangles().Num() * 3);
    Report->SetNumberField(TEXT("mismatched_corners"), Incorrect);
    Report->SetNumberField(TEXT("degenerate_corners"), Skipped);
    Report->SetNumberField(TEXT("unresolved_instances"), D->VertexInstances().Num() - Desired.Num());
    int32 Changes = 0;
    for (const auto& Pair : Desired) Changes += S[Pair.Key] != Pair.Value;
    Report->SetNumberField(TEXT("changed_instances_planned"), Changes);
    if (!Expected || !Changes) return Finish(TEXT(""));

    // Compute the postcondition independently on a copy; only write the sign attribute in place.
    FMeshDescription Reference(*D);
    auto RefSigns = FStaticMeshAttributes(Reference).GetVertexInstanceBinormalSigns();
    for (const auto& Pair : Desired) RefSigns[Pair.Key] = Pair.Value;
    const FSHAHash Target = FStaticMeshOperations::ComputeSHAHash(Reference, true);
    Mesh->Modify();
    Report->SetBoolField(TEXT("modified"), true);
    Mesh->ModifyMeshDescription(LOD);
    if (Mesh->GetMeshDescription(LOD) != D) return Finish(TEXT("Source changed during Modify"));
    for (const auto& Pair : Desired) S[Pair.Key] = Pair.Value;
    Mesh->CommitMeshDescription(LOD);
    Mesh->PostEditChange();
    UStaticMesh* Batch[] = { Mesh };
    FStaticMeshCompilingManager::Get().FinishCompilation(Batch);
    const FMeshDescription* Result = Mesh->GetMeshDescription(LOD);
    if (!Result || Mesh->IsCompiling() || FStaticMeshOperations::ComputeSHAHash(*Result, true) != Target)
        return Finish(TEXT("Post-edit verification failed; do not save or retry"));
    Report->SetStringField(TEXT("verified_sha1"), Target.ToString());
    return Finish(TEXT(""));
}
}

FString UCubelessMeshFrameLibrary::InspectUVBinormalSigns(UStaticMesh* Mesh, int32 LODIndex)
{
    return Cubeless::UE58::MeshFrames::Run(Mesh, LODIndex, nullptr);
}

FString UCubelessMeshFrameLibrary::RepairUVBinormalSigns(UStaticMesh* Mesh, int32 LODIndex, const FString& ExpectedDigest)
{
    return Cubeless::UE58::MeshFrames::Run(Mesh, LODIndex, &ExpectedDigest);
}
