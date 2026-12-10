#include "Interfaces/IPluginManager.h"
#include "Misc/Paths.h"
#include "Modules/ModuleManager.h"
#include "ShaderCore.h"
#include "Misc/CoreDelegates.h"
#include "RenderingThread.h"
#include "RHICommandList.h"

void PollNeDOReadbacks();
void DrainNeDOReadbacks(FRHICommandListImmediate&);

class FCubelessNeDOModule : public IModuleInterface
{
public:
    FDelegateHandle PollHandle;
    virtual void StartupModule() override
    {
        const FString Root = IPluginManager::Get().FindPlugin(TEXT("CubelessNeDO"))->GetBaseDir();
        PollHandle = FCoreDelegates::OnEndFrameRT.AddStatic(&PollNeDOReadbacks);
        AddShaderSourceDirectoryMapping(TEXT("/Plugin/CubelessNeDO"), FPaths::Combine(Root, TEXT("Shaders")));
    }
    virtual void ShutdownModule() override
    {
        FCoreDelegates::OnEndFrameRT.Remove(PollHandle);
        if (GIsRHIInitialized)
        {
            ENQUEUE_RENDER_COMMAND(DrainCubelessNeDO)([](FRHICommandListImmediate& List){ DrainNeDOReadbacks(List); });
            FlushRenderingCommands();
        }
    }
};
IMPLEMENT_MODULE(FCubelessNeDOModule, CubelessNeDO)
