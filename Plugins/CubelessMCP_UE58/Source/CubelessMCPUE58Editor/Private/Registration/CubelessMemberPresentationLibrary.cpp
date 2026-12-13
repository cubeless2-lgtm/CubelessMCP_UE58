#include "CubelessMemberPresentationLibrary.h"
#include "Editor.h"
#include "Engine/Blueprint.h"
#include "Kismet2/BlueprintEditorUtils.h"
#include "ScopedTransaction.h"
#include "Serialization/JsonSerializer.h"
#include "UObject/UObjectHash.h"
#include "UObject/UnrealType.h"

FString UCubelessMemberPresentationLibrary::ApplyMemberPresentation(
    UBlueprint* Blueprint, const FString& SettingsJson, bool bVerifyOnly)
{
    int32 Changed = 0, Verified = 0;
    auto Finish = [&](const FString& Error)
    {
        const auto Report = MakeShared<FJsonObject>();
        Report->SetBoolField(TEXT("success"), Error.IsEmpty());
        Report->SetStringField(TEXT("error"), Error);
        Report->SetNumberField(TEXT("fields_changed"), Changed);
        Report->SetNumberField(TEXT("fields_verified"), Verified);
        FString Result;
        FJsonSerializer::Serialize(Report, TJsonWriterFactory<>::Create(&Result));
        return Result;
    };
    if (!IsInGameThread() || !GEditor || GEditor->PlayWorld || GEditor->IsPlaySessionInProgress())
        return Finish(TEXT("Idle editor required"));
    if (!IsValid(Blueprint) || !Blueprint->IsAsset() || !Blueprint->GetPathName().StartsWith(TEXT("/Game/"))
        || !Blueprint->GeneratedClass || Blueprint->bBeingCompiled || Blueprint->BlueprintType != BPTYPE_Normal)
        return Finish(TEXT("Expected a compiled project Blueprint"));
    TSharedPtr<FJsonObject> Settings;
    if (SettingsJson.Len() > 262144 || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(SettingsJson), Settings)
        || !Settings || Settings->Values.IsEmpty() || Settings->Values.Num() > 512)
        return Finish(TEXT("Invalid settings"));
    if (!bVerifyOnly)
    {
        TArray<UObject*> Objects;
        GetObjectsOfClass(Blueprint->GeneratedClass, Objects, true, RF_NoFlags);
        for (UObject* O : Objects)
            if (IsValid(O) && O->GetOutermost() != Blueprint->GetOutermost())
                return Finish(TEXT("Review external instance first: ") + O->GetPathName());
    }

    struct FEdit { FName Name; FGuid Guid; FName Key; FString Value; };
    TArray<FEdit> Edits;
    auto Find = [&](FName Name)
    {
        return Blueprint->NewVariables.FindByPredicate([&](const FBPVariableDescription& D){ return D.VarName == Name; });
    };
    TSet<FName> Seen;
    for (const auto& Row : Settings->Values)
    {
        const FName Name(*FString(Row.Key.ToView()));
        const auto* Member = Find(Name);
        const TSharedPtr<FJsonObject>* Fields = nullptr;
        if (!Member || Seen.Contains(Name) || !Row.Value->TryGetObject(Fields)
            || !(*Fields)->HasField(TEXT("ToolTip")))
            return Finish(TEXT("Missing member, duplicate, or missing ToolTip: ") + Name.ToString());
        Seen.Add(Name);
        for (const auto& Field : (*Fields)->Values)
        {
            FString Key(Field.Key.ToView()), Value;
            if (!Field.Value->TryGetString(Value) || Value.TrimStartAndEnd().IsEmpty() || Value.Len() > 1024)
                return Finish(TEXT("Invalid text: ") + Name.ToString());
            if (Key == TEXT("EditCondition"))
            {
                const auto* Flag = Find(FName(*Value));
                if (!Flag || Flag->VarType.PinCategory != TEXT("bool") || Flag->VarType.IsContainer() || Flag == Member)
                    return Finish(TEXT("Expected a local bool condition"));
            }
            else if (Key != TEXT("ToolTip"))
            {
                if ((Key != TEXT("UIMin") && Key != TEXT("UIMax") && Key != TEXT("ClampMin") && Key != TEXT("ClampMax"))
                    || Member->VarType.IsContainer() || !Value.IsNumeric()
                    || (Member->VarType.PinCategory != TEXT("int") && Member->VarType.PinCategory != TEXT("real")))
                    return Finish(TEXT("Unsupported field: ") + Key);
            }
            Edits.Add(FEdit{Name, Member->VarGuid, FName(*Key), Value});
        }
    }
    if (!bVerifyOnly)
    {
        const FScopedTransaction Transaction(NSLOCTEXT("CubelessMemberPresentation", "Edit", "Set Blueprint variable presentation"));
        Blueprint->Modify();
        for (const FEdit& Edit : Edits)
        {
            auto* Member = Find(Edit.Name);
            if (!Member || Member->VarGuid != Edit.Guid)
                return Finish(TEXT("Member changed during update"));
            if (Member->HasMetaData(Edit.Key) && Member->GetMetaData(Edit.Key) == Edit.Value) continue;
            Member->SetMetaData(Edit.Key, Edit.Value);
            ++Changed;
            FBlueprintEditorUtils::SetBlueprintVariableMetaData(Blueprint, Edit.Name, nullptr, Edit.Key, Edit.Value);
        }
        if (Changed) FBlueprintEditorUtils::MarkBlueprintAsModified(Blueprint);
    }
    for (const FEdit& Edit : Edits)
    {
        const auto* Member = Find(Edit.Name);
        if (!Member || Member->VarGuid != Edit.Guid || !Member->HasMetaData(Edit.Key)
            || Member->GetMetaData(Edit.Key) != Edit.Value)
            return Finish(TEXT("Descriptor mismatch: ") + Edit.Name.ToString());
        if (bVerifyOnly)
        {
            const FProperty* Property = FindFProperty<FProperty>(Blueprint->GeneratedClass, Edit.Name);
            if (!Property || Property->GetMetaData(Edit.Key) != Edit.Value)
                return Finish(TEXT("Compiled property mismatch: ") + Edit.Name.ToString() + TEXT("/") + Edit.Key.ToString());
        }
        ++Verified;
    }
    return Finish(FString());
}
