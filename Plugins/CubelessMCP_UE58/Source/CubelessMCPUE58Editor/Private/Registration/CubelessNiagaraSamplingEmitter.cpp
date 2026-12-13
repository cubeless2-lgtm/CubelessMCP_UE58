#include "Registration/CubelessNiagaraModuleInputLibrary.h"
#include "DeviceProfiles/DeviceProfileManager.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/SkinnedAssetCommon.h"
#include "NiagaraSystem.h"
#include "NiagaraEmitter.h"
#include "NiagaraEmitterHandle.h"
#include "NiagaraDataInterfaceSkeletalMesh.h"
#include "NiagaraGraph.h"
#include "NiagaraNodeFunctionCall.h"
#include "NiagaraNodeInput.h"
#include "NiagaraScriptSource.h"
#include "ViewModels/Stack/NiagaraStackGraphUtilities.h"
#include "ViewModels/Stack/NiagaraParameterHandle.h"

FString UCubelessNiagaraModuleInputLibrary::ConfigureSkeletalMeshSamplingEmitter(
    UNiagaraSystem* System, FName EmitterName, USkeletalMesh* Mesh, FName DeviceProfile, int32 LODIndex, FName DisplayName)
{
    if (!System || !Mesh || LODIndex < 0 || LODIndex >= Mesh->GetLODNum() || DisplayName.IsNone())
        return TEXT("Invalid system, mesh, LOD or display name.");
    UDeviceProfile* Profile = UDeviceProfileManager::Get().FindProfile(DeviceProfile.ToString(), false);
    if (!Profile)
        return TEXT("Unknown device profile.");
    for (const auto& Other : System->GetEmitterHandles())
        if (Other.GetName() != EmitterName && Other.GetName() == DisplayName)
            return TEXT("Duplicate destination emitter name.");
    for (int32 Index = 0; Index < System->GetEmitterHandles().Num(); ++Index)
    {
        auto& Handle = System->GetEmitterHandle(Index);
        if (Handle.GetName() != EmitterName)
            continue;
        auto* Data = Handle.GetEmitterData();
        auto* Source = Data ? Cast<UNiagaraScriptSource>(Data->GraphSource) : nullptr;
        if (!Source || !Source->NodeGraph || Source->GetOutermost() != System->GetOutermost())
            return TEXT("Expected an embedded emitter graph.");
        UNiagaraNodeFunctionCall* Module = nullptr;
        for (UEdGraphNode* Node : Source->NodeGraph->Nodes)
        {
            auto* Call = Cast<UNiagaraNodeFunctionCall>(Node);
            if (Call && Call->FunctionScript && Call->FunctionScript->GetPathName() == TEXT("/Niagara/Modules/Spawn/Location/V2/SkeletalMeshLocation.SkeletalMeshLocation"))
            {
                if (Module) return TEXT("Ambiguous Skeletal Mesh Location modules.");
                Module = Call;
            }
        }
        if (!Module) return TEXT("No Skeletal Mesh Location module.");
        System->Modify();
        Handle.GetInstance().Emitter->Modify();
        Source->NodeGraph->Modify();
        const auto Alias = FNiagaraParameterHandle::CreateAliasedModuleParameterHandle(FName(TEXT("Module.Skeletal Mesh")), FName(*Module->GetFunctionName()));
        UClass* Class = UNiagaraDataInterfaceSkeletalMesh::StaticClass();
        auto& Pin = FNiagaraStackGraphUtilities::GetOrCreateStackFunctionInputOverridePin(*Module, Alias, FNiagaraTypeDefinition(Class), FGuid(), FGuid());
        UNiagaraDataInterface* Interface = nullptr;
        if (Pin.LinkedTo.IsEmpty())
            FNiagaraStackGraphUtilities::SetDataInterfaceValueForFunctionInput(Pin, Class, Alias.GetParameterHandleString().ToString(), Interface);
        else if (Pin.LinkedTo.Num() == 1)
            if (auto* Input = Cast<UNiagaraNodeInput>(Pin.LinkedTo[0]->GetOwningNode()))
                if (const auto* Property = FindFProperty<FObjectPropertyBase>(Input->GetClass(), TEXT("DataInterface")))
                    Interface = Cast<UNiagaraDataInterface>(Property->GetObjectPropertyValue_InContainer(Input));
        auto* DI = Cast<UNiagaraDataInterfaceSkeletalMesh>(Interface);
        if (!DI || DI->GetOutermost() != System->GetOutermost()) return TEXT("No local skeletal mesh interface.");
        DI->Modify();
        DI->DefaultMesh = Mesh;
        DI->WholeMeshLOD = LODIndex;
        DI->SamplingRegions.Reset();
        Data->Platforms = FNiagaraPlatformSet(0);
        Data->Platforms.SetDeviceProfileState(Profile, INDEX_NONE, ENiagaraPlatformSelectionState::Enabled);
        Handle.SetName(DisplayName, *System);
        static_cast<UEdGraph*>(Source->NodeGraph.Get())->NotifyGraphChanged();
        System->MarkPackageDirty();
        System->RequestCompile(true);
        FString Result = FString::Printf(TEXT("OK mesh=%s LOD=%d cpuAccess=%d profile=%s"), *Mesh->GetName(),
            DI->WholeMeshLOD, Mesh->GetLODInfo(LODIndex)->bAllowCPUAccess ? 1 : 0, *DeviceProfile.ToString());
        for (const TCHAR* Name : { TEXT("Windows"), TEXT("WindowsEditor"), TEXT("Android") })
            if (UDeviceProfile* Check = UDeviceProfileManager::Get().FindProfile(Name, false))
                Result += FString::Printf(TEXT(" %sMask=%d"), Name, Data->Platforms.IsEnabledForDeviceProfile(Check));
        return Result;
    }
    return TEXT("Emitter not found.");
}
