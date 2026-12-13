# 명조 TOD·날씨 제어 분석

2026-12-11 설치 자료의 JavaScript, SQLite 설정 DB, `BP_SkyDome`의 cooked CDO를 읽기 전용으로 조사했다. 원본 게임 실행, 원본 스크립트 실행, 네트워크 통신은 하지 않았다. 여기서 확인한 제어식은 정적 관측이며 원본 게임에서의 실행 검증을 의미하지 않는다.

## 근거와 범위

- JavaScript 루트: `D:\ReverseEngine\WutheringSkyTools\extraction-01\raw\Client\Content\Aki\JavaScript`
- CDO: `D:\ReverseEngine\WutheringSkyTools\extraction-01\raw\Client\Content\Aki\Render\RuntimeBP\GI\Skybox\BP_SkyDome.uasset.json`
- DB 루트: `D:\ReverseEngine\WutheringSkyTools\extraction-configdb\raw\Client\Content\Aki\ConfigDB`
- 원본 PAK별 추출 결과와 SHA256: 각 추출 루트의 `extraction-report.json`
- [설정 값 및 패키지 참조 검증 JSON](../../records/verification/wuthering-sky-20261211-config-values.json)
- [REA JavaScript Evidence](../../records/verification/wuthering-sky-20261211-rea-js-evidence.json)

REA 부모 Evidence ID는 `ev_902d5940bd027dc25d4c18045c9268f94c6122619f1c85425d3f741a6cb4e33f`이다. 선택 분석 대상은 `WeatherActor.js`와 `TimeOfDayModel.js` 두 파일이다. 16개 인벤토리 파일은 REA 선택 범위 밖이며, 해당 파일을 통한 관계는 REA가 확인하지 않았다. 다른 파일의 아래 설명은 추출된 원문을 직접 읽은 결과다.

DB는 SQLite `mode=ro`로 열었다. `BinData` BLOB은 추출된 `Core/Define/Config/*.js`가 선언하는 FlatBuffers vtable 오프셋과 little-endian 타입에 맞춰 값만 읽었다. DB의 SQL ID와 BLOB 내부 ID가 일치함을 확인했다. 전체 PAK 목록의 경로와 대조했으며 DB·PAK 원본을 수정하지 않았다.

## 시간 단위와 실제 설정

`TimeOfDayDefine.js`, `TodDayTime.ConvertFromRealTimeSecond`, `TimeOfDayController.dTo`에서 확인했다.

```text
gameDeltaSeconds = deltaMilliseconds / 1000 × TimeScale × Rate / 10000
gameSeconds = max(0, requestedSeconds) % 86400
rendererHours = gameSeconds / 3600
```

내부 모델의 시간은 게임 초이며 렌더러에는 시간(hour)을 전달한다. `SyncGlobalGameTime`은 `KuroRenderingRuntimeBPPluginBPLibrary.SetGlobalGITime(World, rendererHours)`을 호출한다. 멀티플레이의 일반 시간 진행은 코드에서 `TimeScale=1`을 사용한다.

`db_time_of_day.db`의 `timeofday` 테이블은 1행이다. `TimeOfDayConfig.rTo()`가 ID 1을 읽는다.

| 필드 | DB 관측값 | 소비 코드와 해석 |
| --- | ---: | --- |
| Id | 1 | 선택되는 설정 행 |
| InitTime | 540 | `GetInitTimeSecond`가 60을 곱한다. 따라서 초기 설정은 09:00, 32400 게임 초다. |
| Rate | 600000 | `TOD_RATE_RATIO=10000`으로 나누므로 실제 1초당 게임 60초다. |
| A | 150 | `GetA`가 60을 곱해 9000을 반환한다. 물리적 차원과 사용처는 별도 확인 대상이다. |
| V | 600 | `GetMaxV`가 60을 곱해 36000을 반환한다. 일반 시간 진행 Rate와 혼동하지 않는다. |

따라서 시간 배율 1, 잠금·일시정지 없는 상태의 **설정상 하루 길이는 실제 1440초, 즉 24분**이다. 이는 DB와 변환식에서 계산한 값이며 전체 플레이 중 하루가 항상 이 길이라는 실행 측정은 아니다.

`DicIntInt.js`와 `DicIntString.js`의 key/value 타입·오프셋도 확인한 뒤 배열 값을 파싱했다. `StateSpan`에는 `(540,900)`, `(900,1260)`, `(1260,180)`, `(180,540)`이 저장되어 있다. 시간으로는 09:00–15:00, 15:00–21:00, 21:00–03:00, 03:00–09:00이다. 상태 명칭과 숫자 enum의 대응은 이 표만으로 단정하지 않는다. `TimePreset`은 게임 초 3600부터 86400까지 3600 간격의 24개 항목이며 텍스트 값은 모두 빈 문자열이다. `BanTag`는 `行为状态.逻辑状态.进入战斗` 한 항목이다. subtype 스키마 출처·SHA256과 배열 값은 설정 JSON에 함께 보존했다. DB 3개의 읽기 전후 SHA256도 일치한다.

`TodDayTime.Second`는 음수 입력을 0으로 제한하고 86400으로 나머지를 취한다. `TimeOfDayController.CTo`에는 86400보다 큰 값을 줄인 뒤 모델로 전달하는 별도 경로가 있다. `CheckInMinuteSpan`은 분 단위 `[시작, 끝)`이며 자정을 넘는 범위는 `시작 ≤ 현재 또는 현재 < 끝`이다.

`PauseTime`은 배율을 0으로 바꾸고, `ResumeTimeScale`은 기본값 1 또는 이전 배율을 복원한다. `ForcePauseTime`은 배율 동결까지 설정한다. 시간 진행 잠금과 서버 동기화 잠금은 서로 다른 상태다. 입장 완료, 맵 로딩, UI 시간 전환 여부도 일반 Tick 진행을 제한한다. 렌더링용 재현에는 시간·배율·잠금 의미를 유지하고 계정·서버 프로토콜을 의존성으로 가져오지 않는다.

## 두 가지 날씨 전환 계층

### JavaScript의 환경 날씨 전환

`WeatherActor.ChangeWeather`는 `BP_Weather_C`의 `KuroPostProcess_1`, `KuroPostProcess_2` 두 컴포넌트를 사용한다. 초기 가중치는 1과 0이다. 새 요청이 들어오면 기존 Tick을 제거하고 미완료 비동기 로드를 취소한다. 현재 가중치가 큰 슬롯이 source가 되고 작은 슬롯이 target이 된다. 대상 `Weather.DAPath`의 `KuroWeatherDataAsset`을 target에 비동기로 로드한다.

```text
alpha = clamp(elapsedMilliseconds / (durationSeconds × 1000), 0, 1)
sourceWeight = lerp(sourceWeightAtRequest, 0, alpha)
targetWeight = lerp(targetWeightAtRequest, 1, alpha)
actualComponentWeight = slotWeight × forbiddenFade × externalScale
```

`WeatherController`는 일반 변경에 10초, 빠른 변경에 1초를 전달한다. 재진입 시 적용은 0초이며 슬롯 가중치를 즉시 0/1로 바꾼다. 금지 페이드는 실제 초당 1씩 0↔1로 변한다. `SuppressPostProcessWeight`와 `RestorePostProcessWeight`는 외부 배율을 0/1로 바꾼다. 전환과 금지 페이드가 모두 끝나면 Tick이 제거된다.

원본 JS는 비동기 로드의 완료를 기다리지 않고 전환 시간을 시작한다. 재현에서 로드 후 페이드를 시작하도록 만들면 이는 재현을 위한 설계 변경으로 기록해야 한다. `WeatherModel.IsCurrentTimeInValidTime`은 별도 설정인 `WeatherSwitch.ValidTime`을 **시간(hour), 양 끝 포함** 범위로 판정한다. TOD의 분 단위 반열린 범위와 다르다.

### BP_SkyDome CDO의 자체 프리셋 설정

다음은 `Default__BP_SkyDome_C`에 저장된 값이다. JS 제어기의 기본값과 다른 계층이며, 실제 게임이 어느 시점에 덮어쓰는지는 확인하지 않았다.

| 속성 | CDO 관측값 |
| --- | --- |
| TimeOfDay | 7.0 |
| TimeChangeSpeed | 10.0 |
| TimeCycleDuration | -1.0 |
| UseTimeOfDayCurves | true |
| WeatherChangeDuration | 3.0 |
| WeatherChangeTransition | `EEasingFunc::SinusoidalInOut` |
| WeatherChangeAfterTime | 5.0 |
| TOD preset TransitionDuration | 3.0 |
| TOD preset TransitionFunc | `EEasingFunc::Linear` |
| TOD preset ChangeAfterTime | 5.0 |
| SunMaxAltitude / SunAzimuth | 88.0 / 300.0 |
| SunVisibleDuration / MoonVisibleDuration | 12.0 / 21.0 |
| SkyLightRecaptureDelay | 0.3 |

CDO에는 `WP_Clean`, `WP_Cloudy`, `WP_Foggy`, `WP_Gloomy`, `WP_HalfSunny`, `WP_Overcast`, `WP_Rainy`, `WP_Smoky`, `WP_Snowy`, `WP_Stormy`, `WP_Sunny`, `WP_Blizzard`의 12개 클래스 참조가 있다. 공통 경로는 `/Game/Aki/Render/RuntimeBP/GI/Data/TOD/`다. 이것만으로 현재 게임에서 실제 선택되는 모든 날씨를 설명할 수는 없다.

CDO의 `TimeOfDayCurves`에는 같은 TOD 경로의 `C_SkyUpperColor`, `C_SkyLowerColor`, `C_CloudsUpperColor`, `C_CloudsLowerColor`, `C_CloudsBackgrundColor`, `C_CloudsSecondaryColor`, `C_SunColor`, `C_MoonColor`, `C_StarsColor`, `C_FogColor` 참조가 있다. 원본 이름의 `Backgrund` 철자를 보존한다. 색 값의 A 성분이 1을 넘기도 하므로 일반 투명도로 단정하거나 강제로 0..1로 자르면 안 된다.

`SkyMesh_GEN_VARIABLE`은 상대 스케일 `(200,200,200)`, 충돌 없음, 그림자 없음, 오클루더 사용 안 함, 데칼 수신 안 함으로 저장되어 있다. 메시의 원래 치수를 확인하기 전에는 이 스케일을 특정 km 반경으로 단정할 수 없다.

## DB가 정하는 범위와 정하지 못하는 범위

`db_skybox.db`는 **전체 스카이돔 인벤토리가 아니다.** 단 두 행이며 하나는 테스트 행이다.

| Id | Name | StaticSkybox | DynamicSkybox |
| --- | --- | --- | --- |
| 1 | 测试数据(不可用) | 빈 문자열 | 빈 문자열 |
| 2 | 中午 | `/Game/Aki/Render/DefaultGI/TOD/Common/DA_TOD_12_zhongwu.DA_TOD_12_zhongwu` | 빈 문자열 |

`db_weather.db`의 `weather`는 75행이다. 74개의 DAPath가 실제 83 PAK 인벤토리의 uasset 경로와 일치한다. ID 8002의 DAPath는 문자 `1`로, 유효한 에셋 경로로 취급하지 않았다. 전체 행과 정확한 PAK·경로·크기는 설정 JSON에 보존했다. WeatherType이나 PhotoWeatherType이 0인 행도 많으므로 0을 일괄 삭제하면 특수 연출을 누락한다. Rogue, 지역 Override, Niagara 참조도 있어 74개를 모두 독립 스카이돔이라고 세지 않는다.

원본 하늘의 전체 범위는 BP/CDO, 날씨 DA, 지역 TOD DA, 텍스처·메시·머티리얼 참조를 합쳐 결정해야 한다. DB 이름 또는 파일명 검색 결과만으로 실제 활성 프리셋 우선순위·도달 가능성을 확정할 수 없다.

## Weather DA의 정규화 결과

[Weather manifest](../../records/verification/wuthering-sky-20261211-weather-manifest.json)는 실제 인벤토리에 있는 74개 DA를 원본 속성, 제어 플래그, GI 섹션별 값, 참조, 출처 SHA256으로 정리한다. 73개는 `KuroWeatherDataAsset`이며 ID 33001은 `ClusteredStuffDataAsset`이다. 후자는 `NS_Fx_SC_33RainbowRoad_1` Niagara를 참조하므로 일반 스카이돔 머티리얼 프리셋으로 변환하면 안 된다.

`GISetting`을 직렬화한 에셋은 70개다. 섹션별 존재 수는 다음과 같다. 존재는 설정이 직렬화되었다는 뜻이며 모든 필드가 활성화됐다는 뜻은 아니다.

| 섹션 | DA 수 | 해석 범위 |
| --- | ---: | --- |
| KuroSkybox | 57 | 천정·지평선·하단색, 태양·달, 특수 하늘 설정 |
| CloudCardSetting | 55 | 구름 카드 색·조명·투과 관련 설정 |
| StarSetting | 13 | 별 색·크기·별 지도 참조 |
| SkyVolumetricCloudSetting | 10 | PC/모바일 구름 머티리얼과 볼륨 구름 제어 설정 |
| MultipleLayerSkySetting | 4 | 레이어별 색 설정 |
| MilkyWaySetting | 4 | 은하·별·왜곡 텍스처 및 색 설정 |
| ClusteredStuffSetting | 31 | 구름·달·유성·안개 등의 별도 효과 DA 참조 |

GI 섹션의 직접 멤버 5544개를 정규화했다. 3565개는 `bOverride_X=true`와 X 값이 함께 직렬화되어 있고, 1213개는 override 플래그는 true이지만 X 값이 직렬화되지 않았다. 나머지 766개는 값은 있지만 대응하는 override 플래그가 직렬화되지 않았다. 각각 `explicit_enabled_override`, `enabled_value_unknown`, `stored_value_override_gate_unknown`으로 구분한다. 중첩 구조·MPC의 원문도 보존하며, 위 수치는 GI 섹션 직접 멤버에 대한 집계다.

값이 없는 1213개를 0 또는 false로 채우지 않았다. native 기본값과 상위 환경 상태는 확보되지 않았으므로 최종 유효값은 미확인이다. 예를 들어 `DA_Weather_Sunny`에는 `UseOnlyOverrideProperty=true`만 직렬화되어 있다. 이 에셋을 검정색 하늘이나 무구름 값으로 해석할 근거가 없다. `UseOnlyOverrideProperty` 자체가 없는 DA도 기본값을 추정하지 않았다.

74개 Weather DA의 직접 참조에서 cloud prefab 또는 TOD curve 참조는 확인되지 않았다. 실제 원본 구름 프리팹과 TOD 곡선은 다른 지역 DA/CDO 계층에서 결합해야 한다. 정규화 manifest가 이 관계를 임의로 생성하지 않는다.

현재 설치 자료에는 `KuroRayMarchingCloud/KuroDynamicSky` 및 `PostVolumeGlobal`의 머티리얼 참조가 존재한다. 따라서 2024년 인터뷰의 비볼륨 구름 설명을 현재 설치본 전체에 적용하지 않는다. 예를 들어 ID 35001의 `SkyVolumetricCloudSetting`은 PC의 `MI_Ird3_Spe_02F_01`과 모바일의 `M_DynamicSky_Mobile_3_5`를 분리해 참조한다. ID 35004는 coverage 0.55, layer height 1.0, speed `(-0.15,0)`, thunder 활성화, thunder interval 10–20을 명시한다. 각 필드의 엔진 단위와 최종 수식은 이 DA 관측만으로 확정하지 않는다.

참조는 원본 경로 철자를 보존하면서 Unreal 경로·FName의 대소문자 비구분 규칙으로 비교했다. 패키지와 오브젝트 이름을 함께 사용하고, 내부 객체는 명시된 Outer로 계층 이름을 확인한다. 현재 확보된 추출 인덱스에서 연결된 참조 export와 그 아래 미해결 참조를 manifest에 모두 기록한다. 파일명 유사성으로 누락 참조를 대체하지 않으며, 참조가 남았다는 이유로 원본에 에셋이 없다고 단정하지 않는다.

## 재현 적용과 남은 검증

표준 Blueprint에 게임 초, TimeScale, 시간 잠금, 프리셋 참조, 전환 진행률을 두고 머티리얼 입력을 제어하는 설계는 위 관측과 대응한다. 연속 TOD·전환은 프레임별 계산 대상이며, 유휴 전환 Tick은 끈다. 원본 `KuroRenderingRuntimeBPPluginBPLibrary`, `KuroWeatherDataAsset`, `KuroPostProcess`를 새 프로젝트의 런타임 의존성으로 요구하지 않는다.

네이티브 `SetGlobalGITime` 내부에서 정확히 어떤 곡선·파라미터를 어느 순서로 덮어쓰는지는 이 JS 분석으로 확인되지 않았다. cooked CDO의 기본값 존재는 해당 값이 최종 렌더링에서 사용됐다는 증거가 아니다. 원본 material expression graph 복원, 셰이더 수식 동등성, 게임 영상 대조 및 재현 에셋의 런타임 표시 검증은 별도 작업이다.


## Blueprint VM 재추출에 따른 보완

초기 JSON에 함수 본문이 없던 것은 `provider.ReadScriptData=false`였기 때문이다. cooked stripping이라고 단정할 근거가 아니며, 옵션을 켠 재추출에서 BP_CloudPrefab의 VM을 확보했다. Noise→Noise texture, UV1UV2=float(!bYesUV1NoUV2), bSDF→SDF?, ProgressCurve의 경과초 입력과0.7지수 전환을 확인했다. BP_SkyDome 자체는 일반 Actor부모이며 즉시 반환하는Ubergraph만 있으므로 CDO의10개TOD곡선 참조가 곧 그BP에서 실제평가된다는 증거는 아니다. SDFTime의native평가와TOD외부consumer는미확인이다. 상세근거와baseline구현차이는 [VM_RUNTIME_GAPS.md](VM_RUNTIME_GAPS.md)에 기록했다.
