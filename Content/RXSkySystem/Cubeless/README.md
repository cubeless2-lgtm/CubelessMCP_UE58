# Cubeless clouds in RXSkySystem

Open `/Game/RXSkySystem/Cubeless/Maps/L_RXSkySystem_Cubeless`.

VDB authoring and baking now live alongside this integration under RXSkySystem.
See [the consolidated workflow](../WORKFLOW.md) for the editable source level,
baking levels and Python entry points. The two final RX preview paths are unchanged.

### 다른 PC에서 열기

저장소 루트에서 `git pull --ff-only origin main`과 `git lfs pull`을 실행한 뒤
`MCPGameProject/MCPGameProject.uproject`를 UE 5.6.1로 엽니다.
콘텐츠 브라우저의 **RXSkySystem → Cubeless → Maps → L_RXSkySystem_Cubeless**가
새 구름을 적용한 레벨입니다. 원본 `RXSkySystem/Maps/L_RXSkySystem_Preview`와 구분합니다.
실제 파일은 `MCPGameProject/Content/RXSkySystem/Cubeless/Maps/L_RXSkySystem_Cubeless.umap`입니다.
2026-09-15 레벨 동기화에는 현재 편집 상태(시각 16.512, 글로벌 밝기 1)를 저장했습니다.

### Active cloud package

The active package is now `Cubeless_RXPair2K_Rebake_20260915`, recaptured from
the user's rearranged Study03 layout. `active_package.json` points to the new
versioned textures and retains the previous references for rollback.
This is a copy of the user's saved `L_RXSkySystem_Preview`, with its RX palette,
time controls, atmosphere dome, fog, motion and game mode retained. The owned
`BP_RXSkySystem_Cubeless` points to separate cloud and shadow material instances.
The source preview and original RX assets are not modified by this integration.

### Global brightness

Select the placed `BP_RXSkySystem_Cubeless` actor and adjust **기본 설정 →
스카이돔 글로벌 밝기** (`GlobalSkyCloudIntensity`). Default **1** preserves the
existing appearance; 0.5 dims it and 2 brightens it. The slider spans 0–4,
with a minimum of zero and no hard upper limit. The variable is also available
to Blueprint and Sequencer. `UpdateSky` applies it to both sky and cloud MIDs.

It scales sky, cloud and celestial RGB together after cloud composition without
changing cloud opacity or sun occlusion. Scene lighting and height fog retain
their own controls; **스카이라이트 기준 밝기** remains the indirect-light control.

### Height fog

The owned cloud instance now uses `Materials/M_Cubeless_Clouds_Fog`, a copy of
the RX cloud material with **Apply Fogging** and **Compute Fog Per Pixel** enabled.
Both the background sky and the cloud dome can therefore receive the level's
height fog. The original RX cloud material remains unchanged. Fog density,
colour, maximum opacity and the user's scene edits are preserved. This also lets
foreground volumetric fog/light shafts composite over clouds; adjust the RX fog
and sun volumetric controls if that artistic effect becomes too strong.

### Night cloud visibility

The owned cloud shader adds a blue minimum cloud luminance only at night,
weighted by coverage and moon-facing transport. Deep-night opacity is 0.75
instead of 0.42. Daylight, baked coverage and celestial holdout calculations
remain unchanged; fog still applies. This makes cloud masses readable without
raising the whole sky's exposure or changing character lighting.

The night fill now runs **after** dusk grading, so the dusk correction cannot
darken it again during the handoff. A shared smooth solar-elevation weight from
-6° to -45° controls the night fill and opacity (approximately 18:24–21:00 on
the current RX orbit). This also reverses smoothly at dawn. Daylight and the
fully developed night look are preserved; BP palette timings are unchanged.

Select **RXSkySystem** and change **현재 시각** to review lighting. Ordinary editor
viewport review does not require PIE. Cloud motion uses the existing RX controls.
In this preview level, sunset now blends from 16:00 to 17:45 (`SunsetStart=16`,
`SunsetTransition=1.75`) instead of compressing the change into 17:00–17:45.
Cloud, light, sky and fog colours use the existing shared palette interpolation.
Day/full-sunset/night palette colours and the later dusk/night handoff are retained.
The blueprint defaults and other levels are unchanged.

The owned cloud shader fully blocks the HDR solar disc at baked coverage 0.35
instead of 0.65, with a smooth 0.015–0.35 edge ramp. The compensating sky term
preserves cloud colour; the change adds no texture samples and leaves the night
opacity path intact. This prevents a white solar point inside the rebaked masses.
The packaged sky is a dome: individual cloud positions are edited in the original
Cubeless Study03 volume layout and then recaptured, rather than moved in this map.

## Texture contract

Both textures are 2048×2048, linear HDR with alpha retained and trilinear filtering.
They use RX's upper-hemisphere azimuthal equidistant projection.

| Texture | R | G | B | A |
| --- | --- | --- | --- | --- |
| T_Cubeless_CloudLight_Positive | azimuth 0°, elevation 20° | azimuth 90°, elevation 20° | zenith | coverage |
| T_Cubeless_CloudLight_Negative | azimuth 180°, elevation 20° | azimuth 270°, elevation 20° | nadir | mean horizon transport |

Negative alpha is **lighting**, not opacity. The source is a fresh native capture
of the frozen Study03 layout: 11 passes × 6 faces × 8 accumulated captures,
2K faces, 512 view-sample ceiling, one multiple-scattering octave and isotropic
phase. The existing native bake's transport gain of four is retained for RX
artistic lighting. `BakeAnisotropy` is zero in the owned cloud instance.

An offline 5×5 binomial filter with 2-texel spacing softens low-coverage edges.
The same Positive-alpha weight controls filtering of both packs; dense interiors
remain intact. Integrated lighting is not divided by coverage. No extra runtime
filter samples are added to the original RX material. The two HDR textures cost
approximately 85 MiB including full mip chains; this favors original RX data
quality over the earlier single-BC7 preview's smaller texture memory.

Each package's `package.json` records channels, source and numerical results.
`rxsky_native_capture.bake(name, output_resolution=2048)` generates the native
pair in the dedicated baking map. `rxsky_pair_package.package(source_name)` writes
fresh outputs under `Rebakes/<source_name>`; `apply(source_name)` switches the owned
cloud/shadow instances without changing their parents. The original no-argument
calls still address the initial package. It requires full GPU mip residency and
refuses to overwrite existing output. Runtime content uses
native Unreal assets and does not call these Python scripts or UnrealMCP.

The 2026-09-15 rebake uses 512 primary / 5 effective shadow samples, 2K faces,
eight accumulations and a 2K output pair. Higher 1024/32 and 768/10 trials caused
GPU device hangs on this machine; the user approved reducing quality. Those
incomplete trials were not applied. The completed capture took about eight
minutes and verified restoration of temporary quality/light/material settings.
