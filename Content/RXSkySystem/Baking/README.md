# RXSkyBaking — 독립 구름 기준 구성

## 경계 개선 적용 (2026-09-14)

현재 프리뷰는 `Cubeless_Study03_Static2K_Edge2_20260914`의 2K BC7 결과를 사용합니다. 원본 HDR의 낮은 coverage 경계에 필터를 적용하며 실행 시 추가 필터 샘플은 없습니다. Cubeless 캡처는 primary 512, shadow scale 0.5이며 캡처 후 복원됩니다. [비교와 재조절 안내](../../../Docs/Analysis/CubelessClouds_RXQuality_20260914/README.md)를 참고합니다. 아래 1K 적용 내용은 이전 기록입니다.

## 현재 적용: Cubeless Study03 (2026-09-14)

현재 베이킹 레벨은 `Cubeless/Layouts/Study03_20260914/Materials/MI_CloudSource`, 프리뷰는 `Cubeless_Study03_Static1K_20260914`의 BC7 결과를 사용합니다. 기존 NativeBaseline 설명은 아래에 보존합니다. 구름층은 하단 0.05 km, 두께 12 km이며 이전 NativeBaseline 레이어 수치와 다릅니다.

[이번 적용과 재베이크 안내](../../../Docs/Analysis/CubelessClouds_RXBake_20260914/README.md)를 참고합니다. 에디터에서 `Maps/L_RXSkyBaking_Preview`를 열고 `RXSkyBaking_Preview`의 TimeOfDay로 검수합니다. 이번 소스는 현재 배치를 고정한 복사본이며 원본 액터 수정이 자동 반영되지 않습니다.

현재 단계는 **NativeBaseline의 1K 텍스처 베이킹 테스트**입니다. UDS와 같은 품질이라는 판정이나 최종 아트 승인은 아직 하지 않았습니다.

- 레벨: `/Game/RXSkySystem/Baking/Maps/L_RXSkyBaking`
- 활성 머티리얼: `/Game/RXSkySystem/Baking/Materials/MI_RXSkyBaking_NativeBaseline`
- 부모: `M_RXSkyBaking_NativeBaseline` — 레거시 Volume 도메인, Volumetric Cloud 사용 설정 활성
- `ReferenceUDS` 안의 소유 함수·텍스처만 참조합니다. 원본 `/Game/UltraDynamicSky`, `/Game/cloudsky`, `/Game/RXSkySystem`은 수정하지 않습니다.
- `ReferenceUDS/Materials/Volumetric_Clouds`는 이전 비교 실험이며 활성 부모가 아닙니다.

## 조정과 검수

머티리얼 인스턴스에서 `Cloud Density`, `Clouds Scale`, `Layer Scale`, `Macro Variation`, `3D Erosion`, `HF Noise`, `3D Noise Scale`, `Clouds Position`을 조정할 수 있습니다. 현재 기준 밀도는 `1.07548165`입니다. 이 값은 단순한 최종 불투명도 배수가 아니라 프로파일에 입력되는 값입니다.

`RXSkyBaking_Cloud`의 레이어 하단은 0.6 km, 두께는 0.7 km입니다. 레이어의 높이는 컴포넌트에서 조정합니다. `RXSkyBaking_ReviewCamera`는 비교용 카메라입니다. 노출은 레벨 PostProcessVolume의 Manual 방식이며 자동 노출을 사용하지 않습니다.

`Distance Fade Start Km=15`, `Distance Fade End Km=45`는 중경 이후 밀도를 점진적으로 줄여 원경 끝의 거친 띠를 완화합니다. 15 km 이내 구름의 밀도는 이 페이드로 변경하지 않습니다.

`Fragment Cleanup` 그룹은 큰 구름에서 떨어진 미세 파편을 억제합니다. 최종 밀도 자체의 임계값을 높이는 대신, Formation의 거친 mip와 주변 네 방향을 검사해 큰 덩어리 주변의 파편을 남깁니다. Extinction과 ambient emission에 동일하게 적용합니다.

- `Fragment Cleanup=1`: 정리 강도. 0이면 원래 미세 구름으로 돌아갑니다.
- `Fragment Preserve Radius Km=0.25`: 큰 덩어리 주변에서 작은 파편을 보존할 탐색 반경입니다.
- `Body Support Mip=2.5`: 큰 덩어리 판단에 사용할 저해상도 단계입니다.
- `Body Support Threshold=0.02`, `Body Support Softness=0.05`: 덩어리 판단 기준과 경계 전이 폭입니다.

이 정리는 현재 단일 레이어 기준입니다. 기존 Formation Texture, Clouds Scale, 위치·시간·높이 이동을 따라가며 원본 함수나 텍스처를 변경하지 않습니다. 샘플당 저해상도 3D 텍스처 조회 5회가 추가됩니다. 실제 GPU 비용은 별도 측정이 필요합니다.

네이티브 SkyAtmosphere, SkyLight, DirectionalLight, ExponentialHeightFog는 검수 장면용입니다. `rxsky_baking_review.interactive_quality()`는 세션의 TAA와 구름 렌더 품질을 설정합니다. `setup()`은 이 NativeBaseline의 저장된 조명·노출을 이전 Sculpt 설정으로 덮어쓰지 않습니다.

검수 샘플링은 `SampleMinCount=24`, `DistanceToSampleMaxCount=5 km`, `VolumetricRenderTarget.Mode=1`입니다. 얇은 구름층에서도 실제 샘플을 확보하도록 보강했으며, 최대 샘플 상한만 높인 설정과 다릅니다. `high_quality()`도 이 값을 적용한 뒤 전체 해상도 Mode 3으로 전환합니다. 구름 밀도·형태·침식 파라미터는 이 품질 설정으로 바뀌지 않습니다.

Mode 1과 3은 실시간 뷰포트의 TAA 누적이 필요합니다. UE 5.6에서 원격 연결을 종료한 뒤에도 `Remote Desktop` 실시간 제한이 남을 수 있습니다. 이때 뷰포트 성능 메뉴의 `Disable Realtime Override`로 제한을 제거하고 Realtime을 켭니다. `LevelEditorSubsystem.editor_set_viewport_realtime(True)`만 호출하는 것은 기본 Realtime 스위치를 켜는 동작이 아닙니다. 백그라운드 CPU 절약이 켜져 있으면 에디터를 활성화한 상태에서 몇 프레임 누적시킨 뒤 검수합니다.

## 현재 기본: 1K 스태틱 구름 한 장

NativeBaseline에서 메뉴 `1K 스태틱 구름 베이킹` 또는
`rxsky_baking.bake('Static_1K_새이름')`을 실행하면 `rxsky_static_capture.py`를 사용합니다.
120도 간격의 세 방향(고도 26.565도)과 커버리지를 실제로 캡처합니다.
각 방향은 2K 면 6개 × 실제 8회 누적이며, 총 192회 캡처를 기존 RX 반구 투영의 1K로 변환합니다.
캡처 품질 콘솔 설정과 원상 복원은 아래 HQ 방식과 같습니다.

실행용 `*_Static_BC7`의 RGB는 커버리지로 나눈 세 방향 조명량을 정규화한 뒤
0.75 거듭제곱으로 저장합니다. RGB만 경계 밖으로 4픽셀 확장하며 A의 구름 형태는
확장하지 않습니다. A는 커버리지이며 선형 BC7 압축과 밉맵을 사용합니다.
같이 저장하는 `*_Static_HDR`는 다시 패킹할 수 있는 원본이며 프리뷰가 참조하지 않습니다.
이전 Positive/Negative HDR 베이크도 보존합니다.

성공 결과는 `Saved/RXSkyBaking/latest_static.json`에 기록합니다.
공유한 성공 베이크의 기록은 `Content/RXSkySystem/Baking/Bakes`에도 보관합니다.
적용 도구는 로컬 `Saved` 기록을 우선하고, 없으면 이 보관 기록을 사용하므로 새 체크아웃에서도 적용할 수 있습니다.
`최근 결과를 RX 프리뷰에 적용` 또는 `rxsky_baking.apply_bake()`가 새 부모
`M_RXSkyBaking_StaticClouds`, `M_RXSkyBaking_StaticShadow`를 전용 MI에 지정합니다.
두 머티리얼이 동일한 BC7 한 장을 공유하며 이전 HDR 텍스처 override를 제거합니다.
베이킹/프리뷰 레벨은 기존 두 레벨을 사용합니다. 원본 UDS/RXSkySystem 자산은 변경하지 않습니다.

구름 MI에서 `StaticLightTint`, `StaticShadowTint`, `StaticLightScale`,
`StaticShadowScale`, `StaticContrast`, `StaticSilverStrength`, `StaticBrightness`를
조절할 수 있습니다. `CaptureScale`은 베이크 보고서에서 자동 설정하는 정규화 복원값입니다.
태양·달의 색과 강도, 대기 원근은 native SkyAtmosphere를 사용하고, 기존 시간대별
`AmbientColor`와 `CloudAmbientLevel`이 그늘의 색과 밝기를 조절합니다.
밝은 면/그늘 혼합 후 커버리지를 한 번 곱합니다. 조명 3방향 근사이므로 원본 볼륨의
모든 태양 고도에서 동일한 조명 형태를 복원하지는 않습니다.

1K 실행 텍스처 데이터는 밉 제외 1MiB, 전체 밉 포함 약 1.33MiB입니다.
기존 HDR 두 장의 16MiB/약 21.33MiB보다 16배 작으며, 구름 데이터 조회는 2회에서
1회로 줄어듭니다. 이는 텍스처 비용이며 전체 프레임 성능 배율을 뜻하지 않습니다.

## 보존된 두 장 HDR 고품질 베이킹

이전 두 장 포맷이 필요할 때 `rxsky_native_capture.bake('새_영문_이름')`을 직접 실행합니다. 현재 검수 카메라 위치에서 92도 2K 면을 캡처하고, 실제 8회 캡처의 선형 RGB 평균을 1K RX 극좌표로 투영합니다. 진행 상황과 취소는 기존 메뉴에서 확인합니다. 기본 메뉴는 위의 단일 BC7 방식을 사용합니다.

`rxsky_native_bake.py`는 새 `Bakes/<이름>/Materials`에 Transport/Coverage 부모를 복사합니다. 현재 인스턴스의 스칼라·벡터·텍스처 값을 전달하고 방향 재조명용 위상만 0으로 설정합니다. Transport는 2개 산란 근사를 유지하며 ambient emission을 제거합니다. Coverage는 최종 정리된 extinction을 emission으로 적분하고 albedo 및 추가 산란을 제거합니다. 검수 부모·함수는 변경하지 않습니다.

`rxsky_bake_quality.py`는 캡처 동안 다음 콘솔 값을 적용하고 읽어서 검증합니다. 기본 View 샘플 배율은 8, 그림자 배율은 8입니다.

```text
r.VolumetricRenderTarget 0
r.VolumetricCloud.ViewRaySampleMaxCount 768
r.VolumetricCloud.Shadow.ViewRaySampleMaxCount 128
r.VolumetricCloud.ReflectionRaySampleMaxCount 768
r.VolumetricCloud.Shadow.ReflectionRaySampleMaxCount 128
r.VolumetricCloud.SampleMinCount 64
r.VolumetricCloud.SampleClampCount 768
r.VolumetricCloud.DistanceToSampleMaxCount 1
r.VolumetricCloud.StepSizeOnZeroConservativeDensity 1
```

일반 SceneCapture2D는 primary 샘플 배율을 사용합니다. 실제 primary 상한은 768, 그림자는 `10 × 8 = 80`입니다. `SCS_SCENE_COLOR_HDR`에는 뷰포트 TAA 후처리가 없으므로 전체 해상도 직접 레이마칭과 명시적 8회 누적을 사용합니다. 단순히 캡처 대기 시간을 늘리는 방식이 아닙니다. `r.SkyAtmosphere=0`, Fog/SkyLighting 비활성화로 하늘 배경과 환경광을 분리합니다.

완료·실패·취소 시 머티리얼, 조명, 콘솔 값과 샘플 배율을 복구하고 임시 캡처를 제거합니다. 베이킹 중에는 레벨을 바꾸지 않습니다. 설정/샘플 통계/복구 결과는 `Saved/RXSkyBaking/<이름>/bake.json`에 기록됩니다. 성공한 결과만 `latest.json`으로 지정합니다. Positive 알파는 커버리지, Negative 알파는 수평광 데이터이므로 데이터 텍스처 알파를 불투명으로 변환하지 않습니다.

## 이후 아트 단계

1. 기본 구름의 가장자리, 내부 명암, 원경을 베이킹 레벨에서 비교하고 승인합니다.
2. 승인된 기준에 360도 히어로 5개와 영역별 크기·높이 마스크를 다시 연결합니다. 현재 NativeBaseline에는 이전 Sculpt의 히어로/마스크 제어가 연결되어 있지 않습니다.
3. 현재 기준의 1K 베이킹 결과를 평가하고 필요하면 원본 파라미터를 조정해 다시 베이킹합니다.
4. 베이킹 레벨 검수 이후 별도 프리뷰 레벨의 RXSkySystem에서 확인합니다.

검수 머티리얼 자체에는 `BakeCoverageMode`가 없습니다. 베이킹 출력은 별도 복사본에서 준비합니다. 전용 프리뷰에 적용하려면 베이킹 완료 후 `최근 결과를 RX 프리뷰에 적용`을 실행합니다.

## 작성 및 검증 기록

현재 프리뷰는 RX를 복제한 BP의 구름 돔과 TOD를 사용하고, 배경은 엔진
SkyAtmosphere와 별도 안개로 구성합니다. 원래 RX 배경 하늘·달·별의 최종 검수는
아직 하지 않았습니다. RX `SkyPostProcess`의 기본 렌즈 플레어는 현재 켜져 있습니다.

전용 `L_RXSkyBaking_Preview`는 NativeBaseline의 SkyAtmosphere, 수평선 안개,
태양광 20 lux, SkyLight 0.15, 수동 노출 +0.6을 사용합니다. 원본 RX 대기 돔과
안개는 전용 BP에서 숨기며, `RXSkySystem` 원본 자산은 변경하지 않습니다.
`M_RXSkyBaking_CloudsNativeEnvironment`는 베이크 transport를 /4로 복원하고
네이티브 태양/달 illuminance와 구름 고도에서의 aerial perspective로 합성합니다.
두 텍스처에는 깊이와 산란 차수별 조명이 분리되어 있지 않아 원본 볼륨과
모든 시간대에서 픽셀 단위로 일치하는 방식은 아닙니다.

`TimeOfDay`와 `SunAzimuth`는 기존 TOD 조작을 유지합니다. 전용 BP의 SunLight
강도는 `SunIntensity`를 직접 사용하며 수평선에서 꺼지는 기존 팔레트 게이트를
우회합니다. 지평선 아래 태양의 감쇠와 황혼은 SkyAtmosphere가 계산합니다.
달빛은 실제 선형색 (0.75, 0.82, 1), native atmosphere index 1을 사용합니다.

각 시간대의 `AmbientColor`와 `CloudAmbientLevel`로 구름 색과 환경광을
조정할 수 있습니다. 현재 CloudAmbientLevel은 Dawn .12, Day .80,
Sunset .18, Twilight .08, Night .06입니다. 낮의 기준 환경광 .12에 대해
밤은 7.5%이며, 달의 방향 조명과 구름 내부 명암을 별도로 남깁니다.
MI의 `NativeTransportScale=2.2`, `NativeAmbientScale=4.5`는 현재 1K 베이크의
시각 보정값입니다. `MoonlightStrength`는 실제 MoonLight를 통해 반영됩니다.

작성 도구는 `rxsky_tod_material.update()`, `rxsky_tod_environment.apply_tod()`와
`persist_component_defaults()`입니다. `apply_tod()`는 현재 시간과 카메라를
유지합니다. 검수 PNG는 `capture_viewport_bookmark_screenshot`의 native redraw로
캡처할 수 있어 OS 창 활성화나 마우스·키보드 제어가 필요하지 않습니다.

`Content/RXSkySystem/Python/rxsky_native_baseline.py`의 `build()`, `add_lighting()`, `add_distance_fade()`, `add_fragment_cleanup()`는 순서대로 한 번 실행하는 머티리얼 작성 도구입니다. 기존 자산이 있으면 중복 생성하지 않으며, 레벨 전체를 재구성하는 도구는 아닙니다. 완성 자산은 Python이나 UnrealMCP 없이 로드됩니다.

볼륨 텍스처의 `source2d_texture`를 일반 속성 변경으로 바꾸면 UE가 원본 복셀 데이터를 재생성할 수 있습니다. `*_Voxels` 복제본은 알림 없이 소유 소스 시트로 참조를 바꿔 복셀 데이터를 보존했습니다.

독립 임시 프로젝트 검증 결과는 `Saved/RXSkyBaking/StandaloneValidation/validation_summary.json`에 있습니다. UDS 원본 콘텐츠와 UnrealMCP 없이 NativeBaseline의 부모 체인, Volume 사용 설정, 재귀 의존 패키지 13개 로딩을 검증했습니다. 이것은 시각 품질이나 cook 통과를 의미하지 않습니다.
