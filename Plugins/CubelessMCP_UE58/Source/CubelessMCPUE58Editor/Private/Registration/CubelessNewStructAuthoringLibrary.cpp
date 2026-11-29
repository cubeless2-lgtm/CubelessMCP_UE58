#include "CubelessNewStructAuthoringLibrary.h"

#include "Editor.h"
#include "Kismet2/StructureEditorUtils.h"
#include "Misc/PackageName.h"
#include "StructUtils/UserDefinedStruct.h"
#include "UserDefinedStructure/UserDefinedStructEditorData.h"

FString UCubelessNewStructAuthoringLibrary::InitializeNewStructure(UUserDefinedStruct* Structure, const TArray<FName>& FieldNames, const TArray<FEdGraphPinType>& FieldTypes)
{
    if (!IsInGameThread() || !GEditor || GEditor->PlayWorld || !IsValid(Structure))
    {
        return TEXT("An editor game thread and a valid structure outside PIE are required");
    }
    const FString Package = Structure->GetOutermost()->GetName();
    if (!Package.StartsWith(TEXT("/Game/")) || FPackageName::DoesPackageExist(Package)
        || FStructureEditorUtils::GetVarDesc(Structure).Num() != 1)
    {
        return TEXT("Expected an unsaved StructureFactory asset with its initial field");
    }
    if (FieldNames.IsEmpty() || FieldNames.Num() != FieldTypes.Num())
    {
        return TEXT("Supply a type for each field");
    }
    TSet<FName> Unique;
    for (FName Name : FieldNames)
    {
        if (Name.IsNone() || Unique.Contains(Name))
        {
            return TEXT("Expected unique non-empty field names");
        }
        Unique.Add(Name);
    }
    for (int32 Index = 0; Index < FieldNames.Num(); ++Index)
    {
        const bool bAdded = Index == 0 || FStructureEditorUtils::AddVariable(Structure, FieldTypes[Index]);
        if (!bAdded)
        {
            return FString::Printf(TEXT("Could not add field %d; inspect the unsaved structure"), Index);
        }
        const FGuid Guid = FStructureEditorUtils::GetVarDesc(Structure).Last().VarGuid;
        if ((Index == 0 && !FStructureEditorUtils::ChangeVariableType(Structure, Guid, FieldTypes[Index]))
            || !FStructureEditorUtils::RenameVariable(Structure, Guid, FieldNames[Index].ToString()))
        {
            return FString::Printf(TEXT("Could not initialize field %d; inspect the unsaved structure"), Index);
        }
    }
    FStructureEditorUtils::CompileStructure(Structure);
    return Structure->Status == UDSS_UpToDate ? FString() : TEXT("Structure did not compile");
}
