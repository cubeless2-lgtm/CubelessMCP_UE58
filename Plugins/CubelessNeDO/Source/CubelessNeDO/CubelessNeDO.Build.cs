using UnrealBuildTool;

public class CubelessNeDO : ModuleRules
{
    public CubelessNeDO(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "ProceduralMeshComponent" });
        PrivateDependencyModuleNames.AddRange(new[] { "Projects", "RenderCore", "RHI" });
        if (Target.Platform == UnrealTargetPlatform.Win64 || Target.Platform == UnrealTargetPlatform.Android)
        {
            PrivateDependencyModuleNames.Add("VulkanRHI");
            AddEngineThirdPartyPrivateStaticDependencies(Target, "Vulkan");
        }
        if (Target.Configuration != UnrealTargetConfiguration.Shipping)
        {
            PrivateDependencyModuleNames.Add("ClothingSystemRuntimeInterface");
        }
        if (Target.bBuildEditor)
        {
            PrivateDependencyModuleNames.AddRange(new[] { "SkeletalMeshEditor", "ClothingSystemEditorInterface", "ClothingSystemRuntimeCommon" });
        }
        RuntimeDependencies.Add("$(PluginDir)/Resources/DryadSkirtLayerCage.bin", StagedFileType.UFS);
        RuntimeDependencies.Add("$(PluginDir)/Resources/NeDO-coalesced-fp32.bin", StagedFileType.UFS);
        RuntimeDependencies.Add("$(PluginDir)/Resources/LICENSE-NeDO.txt", StagedFileType.UFS);
        RuntimeDependencies.Add("$(PluginDir)/Resources/NeDO-source.txt", StagedFileType.UFS);
    }
}
