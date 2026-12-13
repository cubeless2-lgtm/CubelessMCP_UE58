# 명조 스카이돔 머티리얼 분석

2026-12-11 정적 자료 분석이다. 게임 실행, 원본 렌더링 비교, 재현 에셋 검증을 수행한 문서가 아니다. 쿠킹된 머티리얼에는 파라미터 캐시·텍스처·함수 참조가 남아 있지만 검사한 자료에서 편집용 `MaterialExpression` 그래프는 제거되어 있다. 아래의 관측과 재현 제안은 구분한다.

## 증거 위치

공통 추출 루트는 `D:\ReverseEngine\WutheringSkyTools`이다.

- `extraction-01/raw/Client/Content/Aki/Render/RuntimeBP/GI/Skybox/`: `BP_SkyDome`, `Material/Main/M_BaseSky`, `Material/MI_Sky`, `Material/Main/MP_SkyMapping` JSON.
- `extraction-newcloud/raw/Client/Content/Aki/Render/RuntimeBP/GI/NewCloud/`: Prefab·머티리얼·함수·메시·텍스처 JSON과 PNG.
- `extraction-newcloud/raw/Client/Content/Aki/Scene/Assets/Levels/LaHaiLuo/Common/SkyBox/Tex/T_Com3_Sky_21H_M.uasset.json` 및 PNG: 대표 마스크의 포맷과 채널 통계.
- `extraction-tod-curves/raw/`: 원본 시간 곡선·날씨 데이터. 시간 제어와 별개로 머티리얼의 값 공급에 필요하다.

`CachedExpressionData.Parameters.RuntimeEntries`의 `ParameterInfos`를 `ScalarValues`와 대응시키며, `[1]`은 `VectorValues`, `[2]`는 `TextureValues`와 대응시킨다. MI의 명시적 `*ParameterValues`는 부모 캐시 기본값을 덮어쓴다. 데이터 에셋에서 생략된 속성이 항상 0 또는 false인 것은 아니다. 원본 클래스/CDO 기본값 상속을 확인해야 한다.

## 실제 구성

### 공통 배경

`M_BaseSky`는 `MSM_Unlit`, `bIsSky=true`, `bUseFullPrecision=true`이다. 스칼라 44개, 벡터 33개, 텍스처 10개의 캐시가 있다. `EmissiveColor.Expression`은 null이고 ExpressionName만 남아 있어 원래 연결 계산을 확인할 수 없다.

보존된 입력은 상·하부 하늘색, 지평선 상·하부 색과 감쇠, 태양·달의 방향과 색, 일식, 구름 두 층, 은하수·성운, 번개, 특수 날씨 텍스처이다. `FinalColorScale=0`, `TimeOfDay=0` 같은 캐시 기본값은 BP와 렌더러의 값 공급 전에 쓰이는 값일 수 있다. 기본값을 그대로 적용한 검은 화면을 원본 정상 화면으로 간주하면 안 된다.

`MI_Sky`의 예시 실제 override는 `CloudHardness1=7.600271`, `CloudHardness2=2.654536`, `SkyTintScale=0.333333`, `MilkyWayBlend=0.161904`, `MilkyWayStarBoost=97.333916`, `UVDisortionStrength=0.080952`이다. `UVDisortionSpped`처럼 원문 파라미터명에 있는 철자도 대조용 자료에서는 보존한다.

### NewCloud 계층

`BP_CloudPrefab`의 컴포넌트 템플릿에서 다음을 확인했다.

| 층 | 원본 메시 | 상대 스케일 | TranslucencySortPriority |
| --- | --- | --- | --- |
| Cloud_Top | CloudTop | (4500,4500,4500) | 1 |
| Cloud_BigShape | CloudBigShape | (4500,4500,4500) | 3 |
| Cloud_Cover | CloudTop | (4500,4500,4500) | 4 |
| Mountain | SM_Mountain | (4500,4500,4500) | JSON에 명시되지 않음 |

이 스케일은 cm 단위의 반지름이 아니다. 원본 메시의 좌표·UV와 결합되는 무차원 배율이다. 네 층 모두 기본 템플릿 `bVisible=false`, 충돌 없음, 그림자 없음이다. 런타임 프리셋 적용 전 상태이므로, 원본에 구름이 없다는 뜻이 아니다.

BP 기본값에는 `ChangeSpeed=0.2`, `CloudRotateSpeed=1`, `SetCoverMaterial=true`, `bFollowChar=true`, `SmoothWidth_0=40`이 있다. 원본 함수 실행을 확인하지 않았으므로 이름만으로 정확한 단위나 수식을 확정하지 않는다.

`BP_Cloud_Anomalies`, `BP_Cloud_Loading`, `BP_Cloud_MingChaoTianQi`, `BP_Cloud_None`, `BP_Cloud_XuanWo`는 `BP_CloudPrefab_C`를 상속한다. Anomalies의 추가 층은 `CloudSpecial` 메시, `clouds_Base_2` 머티리얼, 스케일4600, 정렬 우선순위2를 갖는다.

### 머티리얼 계열

| 계열 | 확인한 구성 | 재현에 필요한 입력 |
| --- | --- | --- |
| M_Clouds | Unlit·Translucent·TwoSided, MF_CloudSample_CloudPrefab 및 MF_CloudLighting 참조 | CloudMask, Noise, 색, UV 선택, 밝기, 불투명도, 번개 |
| M_Clouds_Flow | 위와 같은 혼합 방식, MF_Public_FlowSample_WithOffset·MF_CloudSample_Flowmap 참조 | FlowMap, FlowStrength, FlowSpeed, FlowmapOffset |
| M_MultiLayerSky / New | MF_SkyLayer 또는 New를 3회 참조 | Sky1/2/3의 Color·Flow 텍스처와 각각의 UV·속도·플로 강도 |
| M_FlowColorSky | 두 색/플로 텍스처, SchlickPhase 참조 | ColorMap1/2, FlowMap1/2, BreathNoiseMap 및 산란·호흡 입력 |
| M_CloudsBillboard | 카메라 지향용 함수, 거리 감쇠 입력 | MinDistance5000, MaxDistance10000, DepthFadeWidth300 |
| M_CloudsBillboard_3_5 | 별도 아틀라스 입력 | Cols2, Rows4, Index0, AlphaMulti2, LightIntensity1.6 |
| M_SkyOcean | MF_UVSineWaves, 여러 노멀 혼합, MF_SkyOceanFog 참조 | NormalA/B, 파동·물색·안개·투영 입력 |
| M_XWY | MF_NewModule_ExtremeWeather와 2회 FlowSample 참조 | ST_TopMap, SK_SkyMap, DissloveTex, SK_FlowMap |
| M_StarTrails | Additive, Lerp_3Color 참조 | 별 궤적 입력 |
| Mountains / MountainSkyWithFog | Masked 또는 Translucent | 먼 산 이미지, 알파·안개 입력 |

M_Clouds 공통 캐시 예시는 `DepthFade=829.37946`, `Exp=1`, `UVTiling=1`, `UV1UV2=0`, `Opacity=1`, `OpacityForSwitch=1`, `CloudSpeed=1`, `InscatteringPower=3`이다. M_Clouds_Flow에는 `FlowSpeed=0.1`, `FlowStrength=1.083916`이 있다. 이것은 캐시값이며 실제 활성 프리셋 값과 동일하다고 단정하지 않는다.

`clouds_Base`가 `CloudMask`를 `/Engine/EngineResources/Black`으로 override한다. 따라서 재현 프리셋은 원본 DA의 Mask를 공급해야 한다. 원본의 비표시 기본 상태를 임의의 흰 구름으로 대체하지 않는다.

M_MultiLayerSky_New의 레이어당 벡터 입력명은 `SkyN_UVScaleAndOffset`, `SkyN_UVSelectAndXSpeed`, `SkyN_FlowmapStrengthAndSpeed`, `SkyN_FlowmapOffset`이다. 각 벡터 채널의 배치 의미는 노드 그래프가 없으므로 추가 검증이 필요하다.

## 텍스처 채널에서 확인한 사실

대표 `T_Com3_Sky_21H_M`의 원본 속성은 `SRGB=false`, `TC_BC7`, `PF_BC7`, `TEXTUREGROUP_Skybox`이다. 쿠킹된 유효 이미지 크기는4096×4096이며 ImportedSize8192×8192는 원본 제작 크기 메타데이터다. 재현 결과를8192 원본 복구라고 표현하면 안 된다.

PNG의 RGBA 전 픽셀 통계는 다음과 같다.

| 채널 | 최소~최대 | 평균(0~255) | 관측 |
| --- | --- | --- | --- |
| R | 0~255 | 58.347 | 공간적으로 변하는 정보가 있다. |
| G | 48~255 | 143.990 | 공간적으로 변하는 정보가 있다. |
| B | 253~255 | 255에 근접 | 약99.99%가255다. |
| A | 254~255 | 255에 근접 | 약99.99%가255다. |

이 파일에서 alpha를 곧바로 구름 coverage로 사용하면 거의 전체를 불투명하게 만든다. RGB를 일반 컬러 이미지로 해석하는 근거도 없다. R=coverage, G=음영이라는 배치는 **재현을 위한 가설**이지 복원된 원본 수식이 아니다. 채널 디버그 출력과 다른 마스크의 통계를 통해 검증해야 한다. 모든 `_M` 텍스처에 같은 의미를 일괄 적용해서는 안 된다.

## 표준 UE5.8 재현 제안

다음 계산은 원본 그래프가 아니라 보존된 입력을 사용할 새 구현이다.

1. 원본 메시의 UV0/UV1을 보존하여 Import한다. 구면 위경도 UV로 임의 치환하면 극점·이음새·레이어 위치가 달라지므로, 메시 복원이 가능한 경우 원본 UV를 우선한다.
2. 공통 하늘은 Unlit·IsSky로 구성하고 원본 TOD Curve의 선형 HDR 색을 사용한다. Hex 표시는 보기용이므로 수치의 R/G/B를 읽고, 1을 넘는 값을 잘라내지 않는다.
3. 구름층은 독립적인 Translucent·TwoSided 머티리얼로 만들며 원본 층 순서와 텍스처 포맷을 유지한다. 보존된 채널 의미만 고정하고 나머지는 검증 가능한 파라미터로 노출한다.
4. 반복 플로 샘플의 후보식은 두 위상 `frac(t)`와 `frac(t+0.5)`에서 UV를 왜곡해 삼각 가중치로 교차 혼합하는 방식이다. 원본이 이 식을 사용했다는 증거는 없다.
5. 3층 컬러 하늘, 마스크 구름, 하늘 바다, 특수 날씨, 별 궤적을 서로 다른 머티리얼 계열로 유지한다. 입력 구조가 다른 계열을 하나의 RGB 텍스처 샘플로 축소하지 않는다.
6. 원본의 `bKuroSceneTranslucency`, `RenderQueue`, `bUseAsRaytracedSky` 및 전용 GI 호출은 의미가 일치하는 표준 UE 기능이 검증된 경우에만 대응한다. 이름이 유사하다는 이유로 원본 효과를 구현했다고 보고하지 않는다.

## 남은 검증

- 프리셋별 원본 DA·상속 기본값·참조 closure를 확정해야 한다.
- 원본 메시 좌표와 모든 UV 채널을 실제 디코딩 결과로 검증해야 한다.
- RGBA별 의미, UV 벡터별 성분 의미, 구름·물·번개의 정확한 셰이더 수식은 아직 미확인이다.
- 실행하지 않은 원본 화면과 픽셀 동등성을 주장하지 않는다.
- 현재 문서는 재현 설계이며 구현 완료·컴파일 성공·저장/재로드·실제 표시 검증을 대신하지 않는다.

## 고급 계열 작성 스크립트

`cubeless/records/operations/wuthering-sky-20261211/create_advanced_materials.py`는 다음 네 머티리얼을 작성하도록 준비했다. 작성자가 Editor를 호출하지 않았으며, 이 절의 상태는 **오프라인 Python 구문 검사 통과, Editor 실행·셰이더 검증 대기**다.

| 예정 에셋 | 새 계산과 조정점 |
| --- | --- |
| M_WW_MultiLayerSky | 독립적인 세 Color/Flow 텍스처층, 두 위상 플로 샘플링, 층별 알파 합성. 각 층의 CoverageChannel로 A/R/휘도/불투명을 선택한다. |
| M_WW_SkyOcean | 원본 NormalA/B 입력, 이중 UV 스크롤, 핀치된 파동 왜곡, 수면 밝기·안개. WaterColor와 WaterColor2의 기본색은 검은 원본 캐시값을 대체한 재현 예제값이다. |
| M_WW_ExtremeWeather | 하늘 측면과 상단의 독립 투영, 플로, 방사형 회전, 명시적 dissolve 채널, 외부 제어 번개 밝기. |
| M_WW_StarTrails | 원본 별 텍스처와 MI 색값, 극좌표 회전, 8개 샘플의 각도 방향 궤적. 궤적 계산식은 새 구현이다. |

원본 packed vector는 Material VectorParameter의 RGB 기본 출력과 A 출력을 AppendVector로 합쳐 전달한다. 재현상의 성분 규약은 UVScaleAndOffset=(scaleX,scaleY,offsetX,offsetY), UVSelectAndXSpeed=(UV선택,X속도,Y속도,회전), FlowmapStrengthAndSpeed=(강도,속도,미사용,미사용)이다. 이것을 원본 성분 해석 확정으로 오인하면 안 된다.

모든 고급 계열은 `TimeOfDay`, `AutoTime`, `DayDurationSeconds`, `MotionScale`, `OpacityForSwitch`, `Opacity`, `UseTimeOfDayLighting`을 노출한다. 실제 입력 연결과 저장 bool을 확인하지만, `recompile_material` 반환만으로 셰이더 완료·화면 검증을 통과했다고 주장하지 않는다. 기존 대상이 있으면 스크립트는 생성 전에 중단하며, 자동 삭제·재실행은 하지 않는다.

`create_secondary_materials.py`도 별도 작성했다. 세 계열을 일반 구름 머티리얼로 대체하지 않는다.

- `M_WW_MountainSkyWithFog`는 원본 `MountainTex`와 `MountainDepth`를 별도로 샘플링하고 `FogMin`, `FogMax`, `FogPower`, `MoutainFogScale`로 안개 혼합을 제어한다. 깊이 채널·반전·coverage·하단 fade 해석은 조정 가능하게 노출한다.
- `M_WW_Mountains`는 원본에 텍스처 입력이 없다는 관측에 따라 텍스처 없는 near/mid/far 색 계열로 작성했다. 원본 함수 참조에서 확인된 stock `DitherTemporalAA`를 사용하여 Masked 전환을 만든다. 색 밴드의 위치는 원래 수식이 미확인이라 UVY/VertexR/시선고도 중 선택하는 재현 규약이다. 원본 `SM_Mountain`은 ColorVertexBuffer의 NumVertices=0이므로 vertex color만 요구하면 안 된다.
- `M_WW_MilkyWayCover`는 원본의 `MilkWayTex`, `StarTex`, `FlowMap`, `DisortionTex`를 분리해 보존한다. 별 궤적 계열이나 단일 RGB 구름으로 축소하지 않는다. `MilkWayBrightness`, `StarBrightness`, `MilkyWayBlend`, `MilkyWayWidth`, source UV 벡터와 흐름·왜곡 입력을 제공한다.

두 작성 스크립트 모두 오프라인 Python 구문 검사를 통과했다. 이 기록만으로 Editor 생성·셰이더 완료·표시 검증을 주장하지 않는다.

## Weather controller 재구현 (2026-12-11)

`prepare_weather_controller.py`는 별도 `BP_WW_WeatherController`의 제작 스크립트다. 원본 전환 기록의 기본 10초·빠른 1초·즉시 0초를 참고해 두 프리셋 Actor를 선형으로 교차 전환하는 새 Blueprint를 작성한다. 원본 런타임의 복원은 아니다. `SourcePreset`과 `TargetPreset`을 선택하면 BeginPlay에서 두 프리셋을 생성하고, 모든 StaticMeshComponent에 `SetScalarParameterValueOnMaterials("WeatherOpacity", value)`로 각각 `1-t`, `t`를 전달한다. 전환이 끝나면 Tick을 중단하고, EndPlay에서는 이 컨트롤러가 생성한 두 Actor만 정리한다. 프리셋 클래스는 BeginPlay에만 읽으며, 생성 이후 클래스 교체·전환 도중 세 번째 날씨 요청의 우세 슬롯 승계는 이 재구현에 포함하지 않았다.

`add_weather_opacity.py`는 8개 레이어 master에 가중치를 추가한다. Masked Mountains에는 DitherTemporalAA 입력 전에 곱하여 부분 가중치를 디더 패턴으로 표현한다. Opaque `M_WW_SkyBackground`는 공유 배경이므로 alpha 전환 대상에서 제외한다. 작성 시 두 스크립트의 Python 구문 검사를 통과했다. 이후 직렬 Editor 소유자는 8개 master의 WeatherOpacity 적용과 81개 노드의 weather controller 생성·Blueprint 컴파일·저장을 실제로 완료했다고 보고했다. 이 보고는 PIE 전환·저장 후 재로드·독립 패키징 검증까지 증명하지 않는다. 제작 API만 공식 Editor 도구를 사용하고 저장되는 그래프는 Engine 기본 클래스와 함수로 구성한다.


### Weather 사용법과 정적 감사

이 절은 작성자의 자체 정적 검토이며 독립 QA나 PIE 실행 결과가 아니다. 검토 대상은 `prepare_weather_controller.py`, `add_weather_opacity.py`, `author_cloud_presets.py` 및 설치된 UE5.8의 Actor.cpp, KismetMathLibrary.cpp, GameplayStatics.cpp, MeshComponent.cpp, UnrealMathUtility.h다.

1. `/Game/Study/WutheringWavesSky/Blueprints/BP_WW_WeatherController`를 레벨에 배치한다. 생성될 두 하늘의 중심·회전·배율이 될 Transform을 설정한다. 프리셋 자체의 층별 상대 Transform과 큰 스케일도 적용되므로 controller Scale은 기본 `(1,1,1)`에서 시작한다.
2. Details의 `Weather Reconstruction`에서 `SourcePreset`과 `TargetPreset`에 `/Game/Study/WutheringWavesSky/Presets/`의 생성된 Actor Blueprint 클래스를 지정한다. 두 필드의 기본값은 비어 있다. 미지정 슬롯은 안전하게 건너뛰지만, 그 경우 화면 전환이 의미 있게 보이지 않을 수 있다.
3. Play를 시작하면 두 프리셋을 controller Transform에 생성하고 `TransitionSeconds`에 걸쳐 전환한다. 일반 Editor viewport의 Construction Script 미리보기로 이 weather 전환이 실행되는 것은 아니다. 이미 별도로 배치한 cloud 프리셋은 이 controller의 제어 대상이 아니며 함께 보일 수 있다.
4. Blueprint에서 controller 인스턴스의 `TransitionNormal`, `TransitionQuick`, `TransitionInstant` 이벤트를 호출하면 각각 10초·1초·0초로 같은 두 Actor를 다시 전환한다. 임의 길이는 `TransitionSeconds`를 설정한 후 `BeginTransition`을 호출한다. 완료 후 Tick은 꺼지며 새 전환 호출이 다시 켠다.

| 검토 항목 | 확인한 흐름과 한계 |
| --- | --- |
| 일반·빠른 전환 시작 | StartTime에 GetGameTimeSinceCreation을 먼저 저장하고 같은 동기 호출 체인에서 ApplyWeatherWeights를 실행한다. 시간의 원천은 World.TimeSeconds이므로 한 프레임 안에서 값이 같고, 10초·1초 설정은 정확히 t=0에서 시작한다. |
| 즉시 전환 | TransitionSeconds<=0이면 SelectFloat가 t=1을 선택해 source0/target1을 같은 호출에서 설정하고 Tick을 끈다. MapRangeClamped의 동일 시작·종료 구간도 FMath::GetRangePct에서 0나눗셈을 보호한다. 극히 작은 양수 구간은 엔진의 nearly-zero 기준 때문에 시작부터 완료될 수 있다. |
| 생성 위치 | 생성할 때 컨트롤러의 Transform을 사용하며 CollisionHandlingOverride는 AlwaysSpawn이다. 기본적으로 생성한 액터는 컨트롤러에 부착하지 않는다. FollowCameraXY를 켜면 전환 시작과 이후 매 Tick에 카메라의 X·Y와 컨트롤러의 Z를 적용한다. |
| 머티리얼 범위 | 해당 Actor에 직접 속한 모든 StaticMeshComponent의 머티리얼에 WeatherOpacity를 전달한다. 자식 Actor의 component는 재귀 탐색하지 않는다. 엔진 SetScalarParameterValueOnMaterials는 필요 시 component용 MID를 생성하므로 저장된 공용 MIC를 직접 덮어쓰는 흐름이 아니다. WeatherOpacity가 없는 머티리얼에는 시각적인 효과가 없다. |
| 종료 정리 | SourceActor/TargetActor에 저장된 생성 결과만 IsValid 확인 후 DestroyActor한다. 미지정 클래스나 먼저 제거된 Actor는 건너뛴다. 원래 레벨에 배치된 프리셋을 검색하거나 삭제하지 않는다. |
| 시간 기준 | 게임 시간에 따라 진행하므로 pause와 time dilation의 영향을 받는다. 실제 벽시계 10초를 보장하는 타이머가 아니다. |
| 재전환 | BeginTransition은 같은 두 액터를 처음부터 재생한다. 후속 구현인 RequestWeather는 새 액터 생성 성공 후 기존 두 액터 중 가중치가 큰 쪽을 출발점으로 삼는다. 동률일 때 도착 쪽을 남기는 것은 프로젝트에서 정한 규칙이다. 자세한 검증은 CONTINUATION.md에 기록했다. |
| 화면 합성 | 1-t/t는 머티리얼 가중치다. 반투명 두 표면의 합성은 순서와 alpha에 영향을 받으므로 두 완성된 화면을 lerp한 결과와 일치하지 않는다. Mountains의 디더 마스크는 temporal AA와 겹친 geometry의 깊이에 영향을 받는다. 픽셀 수준 원본 일치 검증은 하지 않았다. |

초기 정적 검토는 inverse 노드 literal 손실을 잡지 못했다. 이후 실제 PIE에서 발견·수정한 결함과 검증 범위는 아래에 기록한다. `BP_WW_SkyController`의 공유 배경/MPC 시간 제어와 이 controller의 두 프리셋 가중치는 별개의 제어 경로다.


### Weather PIE 결함 수정과 관측 결과

첫 PIE 시험에서 WeatherBlend=1과 Tick 정지는 정상이었지만 source MID의 WeatherOpacity=-1이 관측됐다. inverse Subtract 노드의 A=1을 입력 연결 전에 설정했기 때문에, B 연결 중 wildcard 타입 승격으로 A 기본값이 빈 문자열로 바뀐 것이 실제 graph readback에서 확인됐다. 이는 원본 데이터 문제가 아니라 제작 스크립트의 순서 결함이다. Editor 소유자가 A=1을 연결 후 다시 설정하여 컴파일·저장했고, 제작 스크립트도 inverse 및 SelectFloat의 literal을 연결 완료 후 설정하도록 변경했다.

Editor 소유자의 후속 PIE 관측은 일반 전환 시작 source=1/target=0, 약 3.1947초 지점 source=0.68053/target=0.319469, 10초 후 source=0/target=1과 Tick 꺼짐을 기록했다. 즉시 전환도 0/1과 Tick 꺼짐을, 1초 quick 전환도 종료 시 0/1과 Tick 꺼짐을 확인했다. `cubeless/records/verification/wuthering-sky-20261211-weather-normal-start.json`, `-weather-midpoint.json`, `-weather-progress.json`, `-weather-instant-quick.json`, `-weather-quick-end.json`이 해당 근거다. 이 검증은 기록된 두 프리셋의 실제 MID 가중치와 Tick 상태에 한정하며, 모든 family의 화면 품질·EndPlay 수명·독립 패키징을 대신하지 않는다.

### Family 시각 검증에서 드러난 문제

처음 촬영한 `wuthering-sky-20261211-family-contact.png`는 일부 계열에서 배경만 보이고, 다른 preset에는 늘어난 띠가 보였다. 컴파일·저장 성공을 시각적 재현 완료로 간주할 수 없다. 실제 레이어를 하나씩 격리하면 Mountains 대표 preset의 흰띠는 Mountain 자체가 아니라 다른 구름층에서 나오며, Flow 대표의 선형 streak도 focus Flow 층 단독에서는 사라졌다. 한 preset의 모든 층이 보이는 결과를 특정 family의 단독 결과로 해석하지 않아야 한다.

원본 `T_CloudAtlas_TianCheng_D_Mask`는 여러 행으로 나뉜 RGB packed atlas이며 비구름 영역이 빨강이다. 다른 텍스처를 근거로 정한 R coverage/G shading 규약을 이 atlas에 그대로 적용하면 비구름 배경도 불투명해진다. B coverage가 구름 형상을 분리하는 재현 후보이며, 별도 제작 담당자가 해당 atlas를 사용하는 대표 MI의 제한된 변경과 시각 재검증을 맡는다. 임의의 원본 스칼라 변경으로 이를 감추지 않는다.

배경 sphere 크기와 거대한 source mesh의 bounds도 별도로 확인했다. 배경 확대로 가림을 줄인 후에도 비어 있는 계열은 master/MI를 교체하는 격리 시험으로 추가 확인 중이다. `family-graph-readback.json`에서 MultiLayer/Ocean/XWY의 Custom input, A mask, WeatherOpacity=1, Opacity 출력 연결은 확인했으며, 단순한 alpha 연결 누락으로 설명되지 않는다. Ocean 원본 WaterColor 계열의 검은 캐시값은 확인했지만 그것만으로 완전 투명하다는 결론을 내리지 않았다.


### 빈 family 화면의 원인 정정: 캡처 시점

후속 격리 시험에서 같은 XWY component에 CloudLayer를 대입하면 보였고, Temp 복제 XWY master의 alpha를 1로 강제해도 보였다. 그러나 원래 XWY alpha를 RGB로 표시한 진단에서는 alpha 자체가 양수로 관측되어 계산식이 0이라는 가설도 성립하지 않았다. Editor 소유자가 원래 master를 설정하는 호출을 종료한 뒤 **별도 호출로 캡처**하자, 원래 shader 그대로 storm이 정상 표시됐다(`wuthering-sky-20261211-xwy-master-settled.png`).

따라서 앞선 MultiLayer/Ocean/XWY의 빈 화면만으로 source값·shader alpha 결함을 단정하면 안 된다. 같은 Python 호출에서 Spawn/SetMaterial 직후 HighResShot을 요청하면서 render update보다 먼저 캡처한 것이 확인된 원인이다. 제작 변경과 캡처를 서로 다른 호출로 분리하고 렌더 갱신 후 촬영해야 한다. alpha 강제와 진단 색은 Temp 복제 master에만 적용했으며 production shader를 변경하는 해결책으로 채택하지 않았다. family별 최종 판단은 이 방식으로 다시 촬영한 결과를 기준으로 한다.

별도로 SM_Mountain의 관측된 local bounds는 x/y 약 ±0.08246, z 약 -154.946이다. source component scale4500을 적용하면 가로폭 약7.4m, z 약-6.97km이므로 위를 바라보는 카메라에서 Mountain focus가 비는 현상을 shader 단독 문제로 판단할 수 없다. 이 geometry의 source/추출 재현성은 별도 확인 항목이다.


### Ocean MI 추가 원인: 실제 instance shader 컴파일 완료

호출을 나눠도 Ocean 대표 MI가 비어 보이는 경우가 남았다. Editor 소유자가 동일한 MI를 대입한 뒤 `MaterialEditingLibrary.get_statistics(mi)`로 해당 instance의 shader 컴파일 완료를 기다리고 별도로 캡처하자, 원본 WaterColor/WaterColor2=검정인 상태 그대로 어두운 파도가 표시됐다(`wuthering-sky-20261211-ocean-mi-settled.png`). master를 직접 대입한 시험에서는 작성 당시 preview 색의 청록색 파도가 표시됐다(`wuthering-sky-20261211-ocean-master-direct.png`). 색이나 alpha를 변경하지 않고 해결했으므로 black source 값을 임의로 밝히는 수정은 하지 않았다.

설치된 `Engine/Source/Editor/MaterialEditor/Private/MaterialEditingLibrary.cpp`의 `GetStatistics`(2116행 이후)는 해당 resource의 `SubmitCompileJobs_GameThread`와 `FinishCompilation`을 호출한다. 이는 master 생성/저장과 별개로 실제 MI shader의 완료를 확인해야 한다는 근거다. 모든 instance가 완료됐다는 주장은 전체 instance 검증 결과가 나온 뒤에만 할 수 있다. MultiLayer의 남은 빈 화면도 해당 MI의 완료를 먼저 확인한 뒤 판단한다.
