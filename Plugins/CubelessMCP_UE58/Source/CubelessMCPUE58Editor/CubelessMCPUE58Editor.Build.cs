using UnrealBuildTool;

public class CubelessMCPUE58Editor : ModuleRules
{
    public CubelessMCPUE58Editor(ReadOnlyTargetRules Target) : base(Target)
    {
        if (Target.Type != TargetType.Editor)
        {
            throw new BuildException("CubelessMCPUE58Editor is an editor-only module.");
        }
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        // Private helpers in the migrated implementation require separate translation units.
        // Do not make clean-checkout builds depend on Adaptive Unity's writable-file heuristic.
        bUseUnity = false;
        PrivateDependencyModuleNames.AddRange(new[]
        {
            "Core", "CoreUObject", "Engine", "UnrealEd", "AssetRegistry",
            "Projects", "Json", "ToolsetRegistry", "EditorScriptingUtilities",
            "InterchangeEngine", "MaterialEditor", "RHI", "RenderCore", "EditorFramework", "BlueprintGraph", "BlueprintEditorLibrary", "KismetCompiler", "Kismet", "Slate", "SlateCore", "Merge", "PropertyEditor", "JsonUtilities", "GameplayTags", "InputCore", "PCG", "Niagara", "NiagaraCore", "NiagaraShader", "NiagaraEditor", "LevelSequence", "UniversalObjectLocator", "MovieScene", "MovieSceneTracks", "AIModule", "BehaviorTreeEditor", "AIGraph", "AssetTools", "AudioEditor", "MetasoundEngine", "MetasoundEditor", "MetasoundFrontend", "MetasoundStandardNodes", "SourceControl", "PythonScriptPlugin", "PhysicsUtilities", "UMG", "UMGEditor", "PropertyPath", "AnimGraph", "PhysicsCore", "AnimGraphRuntime", "ControlRigDeveloper", "ControlRig", "ControlRigEditor", "RigVMDeveloper", "RigVM", "StateTreeModule", "StateTreeEditorModule", "GameplayStateTreeModule", "PropertyBindingUtils", "Foliage", "Landscape", "LevelEditor", "Chaos", "ChaosSolverEngine", "ChaosClothAsset", "ChaosClothAssetEngine", "ChaosClothAssetDataflowNodes", "DataflowCore", "DataflowEngine", "DataflowNodes", "DataflowSimulation", "ClothingSystemRuntimeInterface", "InteractiveToolsFramework", "ChaosClothAssetTools", "ChaosCloth", "ClothingSystemRuntimeCommon", "ClothingSystemEditorInterface", "ChaosCaching", "GeometryCollectionEngine", "FieldSystemEngine", "FractureEngine", "MeshDescription", "EditorSubsystem", "DataflowEditor"
        });
        PrivateDependencyModuleNames.AddRange(new[] { "PoseSearch", "Chooser", "DataLayerEditor" });
        DynamicallyLoadedModuleNames.Add("ClothingSystemEditor");
        PrivateDependencyModuleNames.Add("MeshPaintingToolset");
        PrivateDependencyModuleNames.Add("GraphEditor");
        PrivateDependencyModuleNames.Add("RigVMEditor");
        PrivateDependencyModuleNames.Add("ApplicationCore");
        PrivateDependencyModuleNames.AddRange(new[] { "SubobjectEditor", "SubobjectDataInterface" });
        PrivateDependencyModuleNames.Add("OptimusCore");
        PrivateDependencyModuleNames.Add("StaticMeshDescription");
    }
}
