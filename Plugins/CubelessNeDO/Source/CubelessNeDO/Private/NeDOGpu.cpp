#include "NeDOGpu.h"
#include "DataDrivenShaderPlatformInfo.h"
#include "GlobalShader.h"
#include "Interfaces/IPluginManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "RenderGraphBuilder.h"
#include "RenderGraphUtils.h"
#include "RenderingThread.h"
#include "RHIGPUReadback.h"
#include "ShaderParameterStruct.h"
#if PLATFORM_WINDOWS || PLATFORM_ANDROID
#include "IVulkanDynamicRHI.h"
#endif

static bool SupportsNeDOShaderPlatform(EShaderPlatform Platform)
{
    if (IsFeatureLevelSupported(Platform, ERHIFeatureLevel::SM5)) return true;
    return (IsVulkanMobilePlatform(Platform) || IsMetalMobilePlatform(Platform))
        && FDataDrivenShaderPlatformInfo::GetSupportsComputeFramework(Platform);
}

bool CanRunNeDOOnCurrentRHI()
{
    if (!FApp::CanEverRender() || !GIsRHIInitialized || GUsingNullRHI ||
        !SupportsNeDOShaderPlatform(GShaderPlatformForFeatureLevel[GMaxRHIFeatureLevel])) return false;
#if PLATFORM_WINDOWS || PLATFORM_ANDROID
    if (GDynamicRHI->GetInterfaceType() == ERHIInterfaceType::Vulkan)
    {
        auto* Vulkan = GetIVulkanDynamicRHI();
        const auto GetProperties = reinterpret_cast<PFN_vkGetPhysicalDeviceProperties>(
            Vulkan->RHIGetVkInstanceProcAddr("vkGetPhysicalDeviceProperties"));
        if (!GetProperties) return false;
        VkPhysicalDeviceProperties Device{};
        GetProperties(Vulkan->RHIGetVkPhysicalDevice(), &Device);
        // The encoder and message-passing kernels each bind six storage buffers.
        constexpr uint32 RequiredStorageBuffers = 6;
        return Device.limits.maxPerStageDescriptorStorageBuffers >= RequiredStorageBuffers &&
            Device.limits.maxDescriptorSetStorageBuffers >= RequiredStorageBuffers;
    }
#endif
    return true;
}

class FNeDOCompute : public FGlobalShader
{
    DECLARE_GLOBAL_SHADER(FNeDOCompute);
    SHADER_USE_PARAMETER_STRUCT(FNeDOCompute, FGlobalShader);
    class FStage : SHADER_PERMUTATION_INT("STAGE", 8);
    class FSkinned : SHADER_PERMUTATION_BOOL("SKINNED_TARGETS");
    using FPermutationDomain = TShaderPermutationDomain<FStage, FSkinned>;
    static bool ShouldCompilePermutation(const FGlobalShaderPermutationParameters& P)
    {
        const FPermutationDomain Perm(P.PermutationId);
        const int Stage = Perm.Get<FStage>();
        return SupportsNeDOShaderPlatform(P.Platform) && (!Perm.Get<FSkinned>() || Stage == 0 || Stage == 6);
    }
    BEGIN_SHADER_PARAMETER_STRUCT(FParameters, )
        SHADER_PARAMETER(uint32, VertexCount)
        SHADER_PARAMETER_RDG_BUFFER_SRV(StructuredBuffer<float4>, SkinTargets)
        SHADER_PARAMETER(uint32, BodyShapeCount)
        SHADER_PARAMETER_ARRAY(FVector4f, BodyStarts, [12])
        SHADER_PARAMETER_ARRAY(FVector4f, BodyEnds, [12])
        SHADER_PARAMETER(float, Dt)
        SHADER_PARAMETER(float, Radius)
        SHADER_PARAMETER(float, HalfSegment)
        SHADER_PARAMETER(FVector3f, Center)
        SHADER_PARAMETER(FVector3f, Gravity)
        SHADER_PARAMETER_RDG_BUFFER_SRV(StructuredBuffer<float>, Weights)
        SHADER_PARAMETER_RDG_BUFFER_SRV(StructuredBuffer<uint2>, Rows)
        SHADER_PARAMETER_RDG_BUFFER_SRV(StructuredBuffer<Edge>, Edges)
        SHADER_PARAMETER(FVector3f, FrameX)
        SHADER_PARAMETER(FVector3f, FrameY)
        SHADER_PARAMETER(FVector3f, FrameZ)
        SHADER_PARAMETER(FVector3f, FrameOrigin)
        SHADER_PARAMETER_RDG_BUFFER_UAV(RWStructuredBuffer<float4>, PreviousStart)
        SHADER_PARAMETER_RDG_BUFFER_UAV(RWStructuredBuffer<float4>, DisplayPositions)
        SHADER_PARAMETER_RDG_BUFFER_UAV(RWStructuredBuffer<float4>, Inertial)
        SHADER_PARAMETER_RDG_BUFFER_UAV(RWStructuredBuffer<Node>, Nodes)
        SHADER_PARAMETER_RDG_BUFFER_UAV(RWStructuredBuffer<float4>, Gradient)
        SHADER_PARAMETER_RDG_BUFFER_UAV(RWStructuredBuffer<float>, Hidden)
        SHADER_PARAMETER_RDG_BUFFER_UAV(RWStructuredBuffer<float>, Normalized)
        SHADER_PARAMETER_RDG_BUFFER_UAV(RWStructuredBuffer<float4>, Direction)
        SHADER_PARAMETER_RDG_BUFFER_UAV(RWStructuredBuffer<float4>, Control)
    END_SHADER_PARAMETER_STRUCT()
};
IMPLEMENT_GLOBAL_SHADER(FNeDOCompute, "/Plugin/CubelessNeDO/NeDO.usf", "Main", SF_Compute);

TSharedPtr<const TArray<float>, ESPMode::ThreadSafe> LoadNeDOWeights()
{
    static TWeakPtr<const TArray<float>, ESPMode::ThreadSafe> Cache;
    if (auto Existing = Cache.Pin()) return Existing;
    const auto Plugin = IPluginManager::Get().FindPlugin(TEXT("CubelessNeDO"));
    TArray<uint8> Bytes;
    if (!Plugin || !FFileHelper::LoadFileToArray(Bytes, *(Plugin->GetBaseDir() / TEXT("Resources/NeDO-coalesced-fp32.bin"))) || Bytes.Num() != 113574 * sizeof(float)) return nullptr;
    auto Values = MakeShared<TArray<float>, ESPMode::ThreadSafe>();
    Values->SetNumUninitialized(113574);
    FMemory::Memcpy(Values->GetData(), Bytes.GetData(), Bytes.Num());
    Cache = Values;
    return Values;
}

struct FPendingNeDORead
{
    TUniquePtr<FRHIGPUBufferReadback> Readback;
    TSharedRef<FNeDOJob, ESPMode::ThreadSafe> Job;
};
static TRefCountPtr<FRDGPooledBuffer> ResidentWeights;
static TArray<FPendingNeDORead> PendingReads; // Render thread only.
void PollNeDOReadbacks()
{
    for (int32 I = PendingReads.Num() - 1; I >= 0; --I)
    {
        auto& P = PendingReads[I];
        if (!P.Readback->IsReady()) continue;
        const uint32 Bytes = P.Job->Positions.Num() * sizeof(FVector4f);
        if (const void* Data = P.Readback->Lock(Bytes))
        {
            FMemory::Memcpy(P.Job->Positions.GetData(), Data, Bytes);
            P.Readback->Unlock();
            P.Job->Valid = true;
        }
        P.Job->Done.store(true);
        PendingReads.RemoveAtSwap(I);
    }
}
void DrainNeDOReadbacks(FRHICommandListImmediate& RHICmdList)
{
    if (!PendingReads.IsEmpty())
    {
        RHICmdList.SubmitAndBlockUntilGPUIdle();
        PollNeDOReadbacks();
        for (auto& P : PendingReads) P.Job->Done.store(true);
        PendingReads.Empty();
    }
    ResidentWeights.SafeRelease();
}

void DispatchNeDO(TSharedRef<FNeDOTopology, ESPMode::ThreadSafe> Topology, TSharedRef<FNeDOJob, ESPMode::ThreadSafe> Job)
{
    ENQUEUE_RENDER_COMMAND(CubelessNeDOSolve)([Topology, Job](FRHICommandListImmediate& RHICmdList)
    {
        FRDGBuilder Graph(RHICmdList);
        // Per-pass markers end before the graph executes.
        const uint32 N = Topology->InitialNodes.Num();
        auto Resident = [&](const TCHAR* Name, const auto& Initial, TRefCountPtr<FRDGPooledBuffer>& Storage)
        {
            if (Storage) return Graph.RegisterExternalBuffer(Storage);
            FRDGBufferRef Buffer = CreateStructuredBuffer(Graph, Name, Initial);
            Graph.QueueBufferExtraction(Buffer, &Storage);
            return Buffer;
        };
        auto State = Resident(TEXT("NeDO.State"), Topology->InitialNodes, Topology->StateBuffer);
        auto MakeScratch = [&](const TCHAR* Name, uint32 Stride, uint32 Count)
        {
            return Graph.CreateUAV(Graph.CreateBuffer(FRDGBufferDesc::CreateStructuredDesc(Stride, Count), Name));
        };
        FNeDOCompute::FParameters Common{};
        Common.VertexCount = N;
        if (!Job->SkinTargets.IsEmpty())
            Common.SkinTargets = Graph.CreateSRV(CreateStructuredBuffer(Graph, TEXT("NeDO.SkinTargets"), Job->SkinTargets));
        Common.BodyShapeCount = Job->CapsuleStarts.Num();
        for (int32 I=0; I<Job->CapsuleStarts.Num(); ++I)
        {
            Common.BodyStarts[I] = Job->CapsuleStarts[I];
            Common.BodyEnds[I] = Job->CapsuleEnds[I];
        }
        Common.FrameX = Job->FrameX;
        Common.FrameY = Job->FrameY;
        Common.FrameZ = Job->FrameZ;
        Common.FrameOrigin = Job->FrameOrigin;
        Common.Dt = Job->DeltaTime;
        Common.Center = Job->CapsuleCenter;
        Common.Radius = Job->CapsuleRadius;
        Common.HalfSegment = Job->CapsuleHalfSegment;
        Common.Gravity = Job->Gravity;
        Common.Rows = Graph.CreateSRV(Resident(TEXT("NeDO.Rows"), Topology->Rows, Topology->RowBuffer));
        Common.Edges = Graph.CreateSRV(Resident(TEXT("NeDO.Edges"), Topology->Edges, Topology->EdgeBuffer));
        FRDGBufferRef Weights = ResidentWeights ? Graph.RegisterExternalBuffer(ResidentWeights)
            : CreateStructuredBuffer(Graph, TEXT("NeDO.Weights"), *Topology->Weights);
        if (!ResidentWeights) Graph.QueueBufferExtraction(Weights, &ResidentWeights);
        Common.Weights = Graph.CreateSRV(Weights);
        Common.Inertial = MakeScratch(TEXT("NeDO.Inertial"), 16, N);
        Common.PreviousStart = Graph.CreateUAV(Resident(TEXT("NeDO.PreviousStart"), Topology->InitialPositions, Topology->PreviousBuffer));
        Common.Nodes = Graph.CreateUAV(State);
        Common.Gradient = MakeScratch(TEXT("NeDO.Gradient"),16,N);
        Common.Direction = MakeScratch(TEXT("NeDO.Direction"),16,N);
        Common.Hidden = MakeScratch(TEXT("NeDO.Hidden"),4,96*N);
        Common.Normalized = MakeScratch(TEXT("NeDO.Normalized"),4,96*N);
        Common.Control = MakeScratch(TEXT("NeDO.Controller"),16,1);
        auto Pass = [&](int Stage, uint32 Groups)
        {
            FNeDOCompute::FPermutationDomain Perm;
            Perm.Set<FNeDOCompute::FStage>(Stage);
            TShaderMapRef<FNeDOCompute> Shader(GetGlobalShaderMap(GMaxRHIFeatureLevel), Perm);
            auto* Params = Graph.AllocParameters<FNeDOCompute::FParameters>();
            *Params = Common;
            FComputeShaderUtils::AddPass(Graph, RDG_EVENT_NAME("NeDO.Stage%d",Stage), Shader, Params, FIntVector(Groups,1,1));
        };
        {
            RDG_EVENT_SCOPE(Graph, "NeDO.CapeSolve");
            const uint32 Batches = FMath::DivideAndRoundUp(N,64u);
            Pass(0,Batches);
            for (int I=0; I<Job->Iterations; ++I)
            {
                Pass(1,Batches); Pass(2,1); Pass(3,N); Pass(4,N); Pass(5,1); Pass(6,Batches);
            }
        }
        TUniquePtr<FRHIGPUBufferReadback> Read;
        if (Job->ReadPositions)
        {
            Common.DisplayPositions = MakeScratch(TEXT("NeDO.Display"), 16, N);
            Pass(7, FMath::DivideAndRoundUp(N, 64u));
            Read = MakeUnique<FRHIGPUBufferReadback>(TEXT("NeDO.Positions"));
            Job->Positions.SetNumUninitialized(N);
            AddEnqueueCopyPass(Graph, Read.Get(), Common.DisplayPositions->GetParent(), N*sizeof(FVector4f));
        }
        Graph.Execute();
        if (Read) PendingReads.Add({MoveTemp(Read), Job});
    });
}
