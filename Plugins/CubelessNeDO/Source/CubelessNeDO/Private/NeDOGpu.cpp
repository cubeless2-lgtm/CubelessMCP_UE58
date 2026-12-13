#include "NeDOGpu.h"
#include "NeDOStats.h"
#include "GPUProfiler.h"
#include "HAL/IConsoleManager.h"
#include "DataDrivenShaderPlatformInfo.h"
#include "GlobalShader.h"
#include "Interfaces/IPluginManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "RenderGraphBuilder.h"
#include "RenderGraphUtils.h"
#include "RenderingThread.h"
#include "ProfilingDebugging/CsvProfiler.h"
#include "ShaderParameterStruct.h"
#include "ShaderCompilerCore.h"
#if PLATFORM_WINDOWS || PLATFORM_ANDROID
#include "IVulkanDynamicRHI.h"
#endif

DECLARE_CYCLE_STAT(TEXT("CPU render thread submit"), STAT_NeDORenderSubmit, STATGROUP_NeDO);

#if HAS_GPU_STATS && STATS
DECLARE_FLOAT_COUNTER_STAT(TEXT("GPU solver busy (ms)"), STAT_NeDOSolverGpuMs, STATGROUP_NeDO);

// RDG submits these compute passes on the graphics queue. The profiler aggregates
// every occurrence of the scope per GPU frame before reporting the timing.
static struct FNeDOSolverGpuStat final : UE::RHI::GPUProfiler::FGPUStat
{
    FNeDOSolverGpuStat() : FGPUStat(TEXT("NeDOSolver"), TEXT("NeDO Solver"), nullptr) {}

    EOnTimingResultsAction OnTimingResults(UE::RHI::GPUProfiler::FQueue Queue, double BusyMs, double IdleMs, double WaitMs) override
    {
        if (Queue.GPU == 0 && Queue.Index == 0 && Queue.Type == UE::RHI::GPUProfiler::FQueue::EType::Graphics)
        {
            FEndOfPipeStats::Get()->AddMessage(GET_STATID(STAT_NeDOSolverGpuMs).GetName(), EStatOperation::Set, BusyMs);
        }
        return EOnTimingResultsAction::Keep;
    }
} GPUStat_NeDOSolver;
#else
DECLARE_GPU_STAT(NeDOSolver);
#endif

static bool SupportsNeDOShaderPlatform(EShaderPlatform Platform)
{
    if (IsVulkanMobilePlatform(Platform) || IsMetalMobilePlatform(Platform))
        return FDataDrivenShaderPlatformInfo::GetSupportsComputeFramework(Platform);
    return IsFeatureLevelSupported(Platform, ERHIFeatureLevel::SM6) &&
        FDataDrivenShaderPlatformInfo::GetSupportsRealTypes(Platform) != ERHIFeatureSupport::Unsupported;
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
        // Mobile Vulkan shader formats do not advertise RealTypes. UE enables shaderFloat16
        // when the device extension is loaded and its physical feature bit is present.
        if (!GRHIGlobals.SupportsNative16BitOps)
        {
            const auto Extensions = Vulkan->RHIGetLoadedDeviceExtensions();
            if (!Extensions.Contains(FAnsiString(VK_KHR_SHADER_FLOAT16_INT8_EXTENSION_NAME))) return false;
            const auto GetFeatures = reinterpret_cast<PFN_vkGetPhysicalDeviceFeatures2>(
                Vulkan->RHIGetVkInstanceProcAddr("vkGetPhysicalDeviceFeatures2"));
            if (!GetFeatures) return false;
            VkPhysicalDeviceShaderFloat16Int8Features HalfFeatures{};
            HalfFeatures.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SHADER_FLOAT16_INT8_FEATURES;
            VkPhysicalDeviceFeatures2 Features{};
            Features.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2;
            Features.pNext = &HalfFeatures;
            GetFeatures(Vulkan->RHIGetVkPhysicalDevice(), &Features);
            if (!HalfFeatures.shaderFloat16) return false;
        }
        // The encoder and message-passing kernels each bind six storage buffers.
        constexpr uint32 RequiredStorageBuffers = 6;
        return Device.limits.maxPerStageDescriptorStorageBuffers >= RequiredStorageBuffers &&
            Device.limits.maxDescriptorSetStorageBuffers >= RequiredStorageBuffers;
    }
#endif
#if PLATFORM_IOS
    // Native half arithmetic is part of the iOS Metal shading language.
    if (GDynamicRHI->GetInterfaceType() == ERHIInterfaceType::Metal) return true;
#endif
    return GRHIGlobals.SupportsNative16BitOps;
}

static TAutoConsoleVariable<int32> CVarNeDOMobileBatchedInference(
    TEXT("r.NeDO.MobileBatchedInference"), 5,
    TEXT("Mobile Vulkan inference: 0 scalar, 1 four-vertex batches, 2 packed weights, 3 alternate two neural tile phases, 4/5 cycle three/four phases during steady garment movement."),
    ECVF_RenderThreadSafe);

bool UseNeDOMobileStepPacing()
{
    return IsVulkanMobilePlatform(GShaderPlatformForFeatureLevel[GMaxRHIFeatureLevel])
        && CVarNeDOMobileBatchedInference.GetValueOnGameThread() >= 4;
}

// Half-element offsets in the published checkpoint and in its optional mobile tile layout.
namespace NeDOMobileWeights
{
    constexpr int32 PackedStart = 113576;
    constexpr int32 Width = 96;
    struct FMatrix { int32 Source, Inputs; };
    constexpr FMatrix Matrices[] = {{10464, Width}, {94368, Width}, {57216, 384}};
    void Append(const TArray<float>& Source, TArray<uint32>& Packed)
    {
        check(Packed.Num() == PackedStart / 2 - 1);
        Packed.Add(0); // Align four half values to an eight-byte load.
        for (const FMatrix& M : Matrices)
            for (int32 K = 0; K < M.Inputs; K += 4)
                for (int32 C = 0; C < Width; ++C)
                    for (int32 J = 0; J < 4; J += 2)
                    {
                        const int32 I = M.Source + (K + J) * Width + C;
                        Packed.Add(uint32(FFloat16(Source[I]).Encoded) |
                            (uint32(FFloat16(Source[I + Width]).Encoded) << 16));
                    }
    }
}

class FNeDOCompute : public FGlobalShader
{
    DECLARE_GLOBAL_SHADER(FNeDOCompute);
    SHADER_USE_PARAMETER_STRUCT(FNeDOCompute, FGlobalShader);
    class FStage : SHADER_PERMUTATION_INT("STAGE", 11);
    class FSkinned : SHADER_PERMUTATION_BOOL("SKINNED_TARGETS");
    class FMobilePacked : SHADER_PERMUTATION_BOOL("NEDO_MOBILE_PACKED");
    class FInterleaved : SHADER_PERMUTATION_BOOL("NEDO_INTERLEAVED");
    using FPermutationDomain = TShaderPermutationDomain<FStage, FSkinned, FMobilePacked, FInterleaved>;
    static void ModifyCompilationEnvironment(const FGlobalShaderPermutationParameters& P, FShaderCompilerEnvironment& Env)
    {
        FGlobalShader::ModifyCompilationEnvironment(P, Env);
        const int Stage = FPermutationDomain(P.PermutationId).Get<FStage>();
        Env.SetDefine(TEXT("NEDO_PACKED_START"), NeDOMobileWeights::PackedStart);
        if ((Stage >= 3 && Stage <= 5) || Stage == 8 || Stage == 9)
        {
            Env.CompilerFlags.Add(CFLAG_AllowRealTypes);
            // Packed loads avoid an optional 16-bit storage-buffer feature on mobile GPUs.
            Env.SetDefine(TEXT("NEDO_PACKED_LOAD"), IsVulkanPlatform(P.Platform) || IsMetalPlatform(P.Platform) ? 1u : 0u);
        }
    }
    static bool ShouldCompilePermutation(const FGlobalShaderPermutationParameters& P)
    {
        const FPermutationDomain Perm(P.PermutationId);
        const int Stage = Perm.Get<FStage>();
        const bool bPacked = Perm.Get<FMobilePacked>();
        if (Perm.Get<FInterleaved>() && (!IsVulkanMobilePlatform(P.Platform)
            || (Stage != 10 && !(bPacked && (Stage == 5 || Stage == 8 || Stage == 9))))) return false;
        if (bPacked && (!IsVulkanMobilePlatform(P.Platform) || (Stage != 5 && Stage != 8 && Stage != 9))) return false;
        return SupportsNeDOShaderPlatform(P.Platform) && (Stage < 8 || IsVulkanMobilePlatform(P.Platform)) && (!Perm.Get<FSkinned>() || Stage == 0 || Stage == 6);
    }
    BEGIN_SHADER_PARAMETER_STRUCT(FParameters, )
        SHADER_PARAMETER(uint32, VertexCount)
        SHADER_PARAMETER(uint32, NeuralTileStride)
        SHADER_PARAMETER(uint32, NeuralTilePhase)
        SHADER_PARAMETER_RDG_BUFFER_UAV(RWStructuredBuffer<float>, CachedTileMeans)
        SHADER_PARAMETER_RDG_BUFFER_SRV(StructuredBuffer<float4>, SkinTargets)
        SHADER_PARAMETER_RDG_BUFFER_SRV(StructuredBuffer<float4>, HullPlanes)
        SHADER_PARAMETER(uint32, HullCount)
        SHADER_PARAMETER_ARRAY(FUintVector4, HullRanges, [12])
        SHADER_PARAMETER(uint32, BodyShapeCount)
        SHADER_PARAMETER_ARRAY(FVector4f, BodyStarts, [12])
        SHADER_PARAMETER_ARRAY(FVector4f, BodyEnds, [12])
        SHADER_PARAMETER(float, Dt)
        SHADER_PARAMETER(float, Radius)
        SHADER_PARAMETER(float, HalfSegment)
        SHADER_PARAMETER(FVector3f, Center)
        SHADER_PARAMETER(FVector3f, Gravity)
        SHADER_PARAMETER_RDG_BUFFER_SRV(ByteAddressBuffer, Weights16)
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
    TSharedRef<FNeDOTopology, ESPMode::ThreadSafe> Topology;
};
static TRefCountPtr<FRDGPooledBuffer> ResidentHalfWeights;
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
            P.Topology->AvailableReadbacks.Add(MoveTemp(P.Readback));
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
    ResidentHalfWeights.SafeRelease();
}

void DispatchNeDO(TSharedRef<FNeDOTopology, ESPMode::ThreadSafe> Topology, TSharedRef<FNeDOJob, ESPMode::ThreadSafe> Job)
{
    ENQUEUE_RENDER_COMMAND(CubelessNeDOSolve)([Topology, Job](FRHICommandListImmediate& RHICmdList)
    {
        SCOPE_CYCLE_COUNTER(STAT_NeDORenderSubmit);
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
        {
            Common.HullPlanes=Graph.CreateSRV(CreateStructuredBuffer(Graph,TEXT("NeDO.HullPlanes"),Job->HullPlanes));
            Common.HullCount=Job->HullRanges.Num();
            for (int32 I=0;I<Job->HullRanges.Num();++I) Common.HullRanges[I]=Job->HullRanges[I];
            Common.SkinTargets = Graph.CreateSRV(CreateStructuredBuffer(Graph, TEXT("NeDO.SkinTargets"), Job->SkinTargets));
        }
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
        if (ResidentHalfWeights) Common.Weights16=Graph.CreateSRV(Graph.RegisterExternalBuffer(ResidentHalfWeights));
        else
        {
            TArray<uint32> Packed;
            const auto& Weights=*Topology->Weights;
            for (int32 I=0; I<Weights.Num(); I+=2)
                Packed.Add(uint32(FFloat16(Weights[I]).Encoded) | (uint32(FFloat16(Weights[I+1]).Encoded)<<16));
            if (IsVulkanMobilePlatform(GShaderPlatformForFeatureLevel[GMaxRHIFeatureLevel]))
                NeDOMobileWeights::Append(Weights, Packed);
            auto* Buffer=CreateByteAddressBuffer(Graph,TEXT("NeDO.Weights16"),MoveTemp(Packed));
            Graph.QueueBufferExtraction(Buffer,&ResidentHalfWeights);
            Common.Weights16=Graph.CreateSRV(Buffer);
        }
        Common.Inertial = MakeScratch(TEXT("NeDO.Inertial"), 16, N);
        Common.PreviousStart = Graph.CreateUAV(Resident(TEXT("NeDO.PreviousStart"), Topology->InitialPositions, Topology->PreviousBuffer));
        Common.Nodes = Graph.CreateUAV(State);
        Common.Gradient = MakeScratch(TEXT("NeDO.Gradient"),16,N);

        Common.Control = MakeScratch(TEXT("NeDO.Controller"),16,1);
        const int32 MobileMode = IsVulkanMobilePlatform(GShaderPlatformForFeatureLevel[GMaxRHIFeatureLevel])
            ? CVarNeDOMobileBatchedInference.GetValueOnRenderThread() : 0;
        const bool bPacked = MobileMode >= 2;
        const uint32 Tiles = FMath::DivideAndRoundUp(N, 4u);
        const uint32 TilePeriod = uint32(FMath::Clamp(MobileMode, 3, 5) - 1);
        const bool bAlternate = MobileMode >= 3 && Job->bSteadyGarmentTranslation && Job->Iterations == 1 && Tiles >= TilePeriod;
        const bool bReuseLastStep = bAlternate && Topology->LastInferenceStep == Job->Step - 1
            && Topology->LastTilePeriod == TilePeriod && Topology->SearchDirections.IsValid();
        Common.NeuralTileStride = bReuseLastStep ? TilePeriod : 1u;
        Common.NeuralTilePhase = bReuseLastStep ? uint32(Job->Step) % TilePeriod : 0u;
        const uint32 ActiveTiles = FMath::DivideAndRoundUp(Tiles - Common.NeuralTilePhase, Common.NeuralTileStride);
        // The transient encoder residual is used only by the active groups. The
        // normalized features sampled by neighbours keep their full persistent layout.
        const uint32 HiddenRows = bAlternate ? FMath::Max(FMath::Min(N, ActiveTiles * 4u),
            FMath::DivideAndRoundUp(N, 64u)) : N;
        Common.Hidden = MakeScratch(TEXT("NeDO.Hidden"), 4, 96 * HiddenRows);
        if (bAlternate)
        {
            auto History = [&](const TCHAR* Name, uint32 Stride, uint32 Count, TRefCountPtr<FRDGPooledBuffer>& Storage)
            {
                if (Storage) return Graph.CreateUAV(Graph.RegisterExternalBuffer(Storage));
                auto* Buffer = Graph.CreateBuffer(FRDGBufferDesc::CreateStructuredDesc(Stride, Count), Name);
                return Graph.CreateUAV(Buffer);
            };
            Common.Direction = History(TEXT("NeDO.CachedDirections"),16,N,Topology->SearchDirections);
            Common.Normalized = History(TEXT("NeDO.CachedEncoder"),4,96*N,Topology->EncodedFeatures);
            Common.CachedTileMeans = History(TEXT("NeDO.CachedTileMeans"),4,96*Tiles,Topology->TileMeans);
            Topology->LastInferenceStep = Job->Step;
            Topology->LastTilePeriod = TilePeriod;
        }
        else
        {
            Topology->LastInferenceStep = INDEX_NONE;
            Common.Direction = MakeScratch(TEXT("NeDO.Direction"),16,N);
            Common.Normalized = MakeScratch(TEXT("NeDO.Normalized"),4,96*N);
        }
        auto Pass = [&](int Stage, uint32 Groups)
        {
            FNeDOCompute::FPermutationDomain Perm;
            Perm.Set<FNeDOCompute::FStage>(Stage);
            Perm.Set<FNeDOCompute::FInterleaved>(bAlternate && (Stage == 5 || Stage == 8 || Stage == 9 || Stage == 10));
            Perm.Set<FNeDOCompute::FMobilePacked>(bPacked && (Stage == 5 || Stage == 8 || Stage == 9));
            Perm.Set<FNeDOCompute::FSkinned>(!Job->SkinTargets.IsEmpty() && (Stage == 0 || Stage == 6));
            TShaderMapRef<FNeDOCompute> Shader(GetGlobalShaderMap(GMaxRHIFeatureLevel), Perm);
            auto* Params = Graph.AllocParameters<FNeDOCompute::FParameters>();
            *Params = Common;
            FComputeShaderUtils::AddPass(Graph, RDG_EVENT_NAME("NeDO.Stage%d",Stage), Shader, Params, FIntVector(Groups,1,1));
        };
        {
            RDG_EVENT_SCOPE_STAT(Graph, NeDOSolver, "NeDO.CapeSolve");
            const uint32 Batches = FMath::DivideAndRoundUp(N,64u);
            const bool bBatched = MobileMode > 0;
            const uint32 NeuralGroups = bBatched
                ? ActiveTiles : N;
            Pass(0,Batches);
            for (int I=0; I<Job->Iterations; ++I)
            {
                Pass(1,Batches); Pass(2,1);
                Pass(bBatched ? 9 : 3, NeuralGroups);
                Pass(bBatched ? 8 : 4, NeuralGroups);
                if (bPacked) Pass(10, FMath::DivideAndRoundUp(N,64u));
                Pass(5,1); Pass(6,Batches);
            }
        }
        TUniquePtr<FRHIGPUBufferReadback> Read;
        if (Job->ReadPositions)
        {
            Common.DisplayPositions = MakeScratch(TEXT("NeDO.Display"), 16, N);
            Pass(7, FMath::DivideAndRoundUp(N, 64u));
            if (Topology->AvailableReadbacks.IsEmpty())
            {
                Read = MakeUnique<FRHIGPUBufferReadback>(TEXT("NeDO.Positions"));
                CSV_CUSTOM_STAT_GLOBAL(NeDOReadbackCreated, 1, ECsvCustomStatOp::Accumulate);
            }
            else
            {
                Read = Topology->AvailableReadbacks.Pop(EAllowShrinking::No);
                Read->ResetReady();
                CSV_CUSTOM_STAT_GLOBAL(NeDOReadbackReused, 1, ECsvCustomStatOp::Accumulate);
            }
            Job->Positions.SetNumUninitialized(N);
            AddEnqueueCopyPass(Graph, Read.Get(), Common.DisplayPositions->GetParent(), N*sizeof(FVector4f));
        }
        if (bAlternate && !Topology->SearchDirections)
        {
            Graph.QueueBufferExtraction(Common.Direction->GetParent(), &Topology->SearchDirections);
            Graph.QueueBufferExtraction(Common.Normalized->GetParent(), &Topology->EncodedFeatures);
            Graph.QueueBufferExtraction(Common.CachedTileMeans->GetParent(), &Topology->TileMeans);
        }
        Graph.Execute();
        if (Read) PendingReads.Add({MoveTemp(Read), Job, Topology});
    });
}
