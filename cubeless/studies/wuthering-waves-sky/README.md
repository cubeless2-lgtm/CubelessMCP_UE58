# Wuthering Waves 스카이돔 재현

[BP_WW_SkyDome 편집 안내](SkyDome-Details.md)에서 프리셋 149개의 레이어별 파라미터와 디테일 패널 사용법을 확인할 수 있다.

전체 재현은 계속 진행 중이다. 이후의 레이어 격리 검증, UV 수정 및 새로 추출한 Blueprint VM 근거는 [후속 작업](CONTINUATION.md)에 기록한다. 아래 최초 인계 시점의 한계·상태는 후속 증거와 함께 읽는다.

목표는 설치된 명조의 스카이돔 구성을 조사하고, 현재 프로젝트의 `/Game/Study/WutheringWavesSky`에 독립적인 Blueprint·머티리얼로 재현하는 것이다. 설치 자료에서 확인한 149개 프리셋을 Blueprint로 구성하고, 10개 마스터 머티리얼과 시간·날씨 컨트롤러를 저장했다. 원본 셰이더 그래프와 Kuro 네이티브 런타임을 완전히 복원한 결과는 아니다. 일부 특수 하늘의 외관에는 아래에 명시한 결함이 남아 있다.

## 현재 사용 상태(후속 구현 반영)

어두운 장면의 세부를 보려면 L_WW_SkyGallery에 BP_WW_GalleryExposure를 하나 배치한다. 기본 갤러리에는 배치하지 않았다. SkyExposure는 우선순위 10의 무한 범위 후처리 컴포넌트로 화면 전체에 히스토그램 자동 노출을 적용한다. 전환 후 몇 초 기다리면 밝기가 안정된다. 노출 보정은 0, EV100 범위는 -10~0이다. 0번과 1번에서는 기존 밝기가 거의 유지됐으며, 화면 구성에 따라 보정량은 달라진다. 컴포넌트의 Enabled를 끄거나 액터를 제거하면 기존 노출로 돌아간다. [고정·자동 노출 비교](tour.html)에서 같은 구도의 다섯 장면을 볼 수 있다.

[시간대별 갤러리](tour.html)에서 149개 프리셋을 번호나 이름으로 검색한다. ‘하루 비교’를 열면 같은 프리셋의 06시, 09시, 12시, 18시, 21시, 00시 촬영본이 표시된다. ‘배경만 보기’는 프리셋 두 개를 숨긴 시간대별 기준 화면이다. 일출과 일몰은 서로 반대 방향을 향하고 정오와 자정은 같은 각도로 위를 본다. 이 비교는 시각에 따라 카메라를 돌리며, 특정 지역의 실제 날씨 일정은 적용하지 않는다.

전체 하늘을 차례로 보려면 L_WW_SkyGallery에서 WW_WeatherController를 선택한다. Details의 Preset Tour에서 Auto Start Preset Tour를 켜고 Simulate를 시작한다. 기본 시작 번호는 0이고 간격은 게임 시간 5초다. Loop Preset Tour를 켜면 148번 다음에 0번으로 돌아간다. 배경만 표시하는 24개도 순서에 포함한다. BP_WW_GalleryCloud를 따로 배치했다면 Initial Preset Index를 -1로 둔다. 별도 시작 장면을 선택하면 그 요청이 순회를 중지한다.

실행 중 `StartPresetTour(0, 5.0, true)`를 호출하면 0번을 즉시 표시하고 5초마다 다음 번호로 바꾼다. 범위를 벗어난 시작 번호와 0 이하의 간격은 기존 순회에 영향을 주지 않는다. `StopPresetTour()`는 다음 장면 예약을 취소한다. 이미 시작한 전환은 끝까지 진행된다. 다른 프리셋이나 장면을 수동으로 선택해 요청이 수락되면 자동 순회가 멈춘다. PresetTourIndex는 마지막으로 순회한 번호다. 현재 시계와 날씨 설정은 그대로 유지한다.

장면을 서서히 바꾸려면 시뮬레이션을 시작하기 전에 WW_WeatherController의 Details에서 Preset Tour → Tour Blend Seconds를 지정한다. 기본값 0과 음수에서는 즉시 전환한다. 첫 프리셋은 즉시 표시하고 그다음부터 반복 구간을 포함해 설정한 시간에 걸쳐 두 장면을 섞는다. 실제 전환 시간은 표시 간격의 80% 이하다. 예를 들어 5초 간격에 2초를 입력하면 2초에 걸쳐 바뀌고 3초 동안 새 장면이 유지된다. 이전 전환이 끝나지 않았거나 새 전환 요청이 거절되면 해당 번호를 즉시 선택한다. [촬영 갤러리](tour.html)에서 전환 전후를 비교할 수 있다.

**실행 중 설정 변경**은 WW_WeatherController의 `ConfigurePresetTour(SecondsPerPreset, BlendSeconds, Loop)`를 사용한다. 예를 들어 순회 중 `ConfigurePresetTour(5, 2, true)`를 호출하면 현재 전환과 남은 예약 시간을 유지하고 다음 장면부터 5초 간격과 2초 전환을 사용한다. 반복 여부는 다음 번호를 결정할 때 반영된다. 표시 간격이 0 이하이거나 전환 시간이 음수이면 Applied가 false이고 기존 값이 유지된다. 이 함수는 정지한 순회를 시작하지 않는다. StartPresetTour는 호출 시 전달한 간격과 반복 여부를 사용한다.

Details에서 직접 설정할 때는 시뮬레이션 전에 변경한다. 시뮬레이션 도중 에디터 속성을 직접 수정하면 Unreal의 액터 재구성으로 구름 액터 참조와 재생 상태가 초기화될 수 있다. 이미 참조가 사라졌다면 시뮬레이션을 종료하고 다시 시작한다.

`ApplySkyScene`은 같은 프리셋을 다시 선택해도 시각과 날씨를 바꾼다. 진행 중인 전환의 목표와 같으면 기존 두 액터를 유지하고 예약을 취소한 뒤 목표 가중치를 1로 설정한다. 개별 호출인 `RequestPresetByIndex`는 대기 중인 요청이 없을 때 동일 목표를 다시 요청하면 기존대로 false를 반환한다.

갤러리에 `BP_WW_GalleryCloud`를 한 개 배치하면 실행 중 해당 액터에서 `ApplySkyScene(PresetIndex, Hour, WeatherId)` 한 번으로 카드 구름, 시각, 볼륨 구름과 날씨 색상을 함께 바꿀 수 있다. 예를 들어 `ApplySkyScene(52, 9.0, 35003)`은 52번 하늘에 오전 9시와 비를 즉시 적용한다. 시각은 24시간 단위로 순환하며 시계의 재생 상태는 유지한다. WeatherId는 [볼륨 날씨 번호](volume_weather.csv) 또는 초기화 값 0이다. 프리셋 번호와 날씨 번호 사이에 자동 대응은 없다.

WW_WeatherController, WW_SkyController, WW_SourceTODCycle이 각각 하나씩 있어야 한다. 주기 액터의 Enabled를 켜고 WeatherOverrides를 연결한다. 번호가 유효하지 않거나 이 조건이 충족되지 않으면 Applied가 false로 반환된다. 전환 중에 유효한 새 장면을 선택하면 대기 중인 전환을 취소하고 즉시 적용한다. 아래 개별 호출은 구름만 서서히 전환하거나 시각만 바꿀 때 사용할 수 있다.

갤러리 실행 중 `WW_WeatherController.RequestPresetByIndex(PresetIndex, Duration)`으로 [프리셋 번호표](presets.csv)의 0~148번을 선택한다. 예를 들어 `RequestPresetByIndex(39, 2.0)`은 LuoYiBaiTian으로 2초 동안 전환한다. 0초는 즉시 적용한다. 반환값 Accepted는 요청 수락 여부이며 범위를 벗어난 번호는 기존 전환을 유지하고 false를 반환한다. 번호표의 VisibleLayers는 기본 표시 상태의 메시 개수다. 이 번호는 날씨 설정의 WeatherIndex와 다르다.

컨트롤러는 클래스 소프트 참조를 보관하고 요청한 클래스만 동기 로드한다. 처음 불러올 때 프레임이 지연될 수 있다. 이미 클래스를 갖고 있으면 기존 RequestWeather도 사용할 수 있다. 번호 추가 시 기존 번호를 유지하고 SkyPresetCatalog와 presets.csv를 함께 갱신한다. 패키징 대상에 L_WW_SkyGallery가 포함되어야 맵에서 이 참조를 추적할 수 있다. 실제 쿠킹 및 패키지 실행은 아직 검증하지 않았다.

실행 중 `WW_SkyController.SetSkyHour(NewHour)`로 시각을 바꾼다. 음수와 24 이상은 하루 단위로 순환하며 자동 진행 여부는 유지한다. `SetClockPlayback(false, 0)`은 현재 시각에서 멈추고 `SetClockPlayback(true, 0)`은 같은 속도로 재개한다. 두 번째 인수 DaySeconds가 양수면 현재 시각을 유지하면서 하루 길이를 초 단위로 변경한다. 예를 들어 `SetClockPlayback(true, 240)`은 4분 동안 하루를 진행한다. 활성화된 WW_SourceTODCycle은 Post Physics 단계에서 시계 값을 읽는다.

직접 시각을 바꾸는 SetSkyHour는 레벨에 BP_WW_SourceTODCycle이 한 개 있고 Enabled가 켜져 있으면 반환 전에 색상과 구름 조명을 갱신한다. 시각 변경 시 AtmoLightScale을 0으로 초기화한 다음 시간대 곡선과 선택한 날씨를 순서대로 적용한다. 기본 대기광은 오전 7시부터 8시까지 프로젝트의 CurveFloat를 따라 0에서 0.7로 증가한다. 날씨에 지정된 대기광이 있으면 그 값이 우선한다. 자동 재생 중 매 프레임의 갱신은 기존 Post Physics 순서를 유지한다. 시간대 액터가 여러 개일 때는 전역 시계만 바뀌며 개별 액터는 직접 호출하거나 다음 Tick을 기다려야 한다.

구름 조명을 연결하면 05:30~06:30과 17:30~18:30에 방향성 조명의 강도가 부드럽게 바뀐다. 06시와 18시에는 방향 벡터를 0으로 줄여 태양과 달이 교대할 때 구름의 밝은 면이 갑자기 뒤집히지 않도록 했다. 시간은 갤러리 시계 기준이다.

갤러리에서 Simulate를 시작하면 활성화된 WW_SourceTODCycle이 날씨 컨트롤러를 찾아 구름 조명을 연결한다. CloudLightController에 이미 지정된 액터가 있으면 유지한다. 지정된 액터가 없으면 BP_WW_WeatherController가 한 개일 때만 자동으로 연결한다. 자동 연결을 끄려면 시작 전에 DisableAutomaticCloudLight를 켠다. 시작 이후에 생성되는 컨트롤러는 ConnectCloudLight로 연결한다.

전환 중인 두 프리셋의 CloudView297LightDirection과 ReconstructionViewLightDirection에 낮에는 태양, 밤에는 달의 방향을 반영한다. 전용 파라미터가 없는 레이어에는 효과가 없다. 새 프리셋은 전환 직후 마지막으로 계산한 방향을 사용한다. 컨트롤러를 바꿀 때는 ConnectCloudLight 또는 DisconnectCloudLight를 사용한다. 참조만 직접 바꾸면 이전 컨트롤러에 저장된 방향이 남는다.

실행 중에는 활성화된 WW_SourceTODCycle에서 `ConnectCloudLight(WW_WeatherController)`를 호출한다. 연결에 성공하면 현재 MPC_WW_Sky.TimeOfDay에 맞춰 두 슬롯의 조명 방향을 즉시 갱신하고 true를 반환한다. 기존 연결이 있으면 먼저 기본 방향으로 복원한다. 컨트롤러가 유효하지 않거나 WW_SourceTODCycle이 비활성 상태이면 기존 연결을 유지하고 false를 반환한다.

실행 중 끄려면 연결된 상태에서 `WW_SourceTODCycle.DisconnectCloudLight()`를 호출한다. 현재 두 슬롯의 일반 구름과 흐름형·다층 구름에 각각 제작 당시의 기본 방향을 적용하고 연결을 해제한다. 외부에서 따로 지정했던 임의 방향은 복구하지 않는다. 참조만 비우면 마지막 방향이 남는다.

087 ShiWangBiAn의 성운은 갤러리 중심에서 pitch 55도, yaw 135도로 볼 수 있다. 017 QiQiu는 기본 상태에서 배경만 표시한다. 현재 배경만 표시하는 프리셋은 24개다. 두 구름 마스터에서 Engine Black 마스크가 표시 상태로 돌아오면 audit_gallery.py가 보고한다. 향후 마스크를 교체할 때는 해당 컴포넌트의 Visible과 Hidden in Game, WWLayer 메타데이터도 함께 갱신한다.

지평선과 구름의 안개색을 맞추려면 `WW_SkyController`에서 `UseSourceTODCurves`를 켜고 `SkyBackground`에 `WW_Background`를 지정한다. `HorizonFogBlend`의 기본값 0은 기존 설정을 유지하며 1은 시간대별 안개색을 적용한다. 실행 중에는 `SetHorizonFogBlend(Strength)`로 조절한다. 0으로 되돌리면 적용 전의 구름 안개색을 복구한다. 이 옵션은 월드의 `MPC_WW_HeightFog.FogFarColor`를 공유하므로 월드마다 한 컨트롤러에서 사용한다.

52, 58, 61, 62, 63, 83, 84번에서 산을 미리 보려면 WW_WeatherController의 `PreviewMountainRidges`를 켜거나 실행 중 `SetMountainPreview(true)`를 호출한다. `SetMountainPreview(false)`로 원래 메시를 복원한다. 기본값은 꺼져 있다. [절차적으로 만든 능선](create_study_ridges.py)은 기존 산 머티리얼의 세 거리별 색상을 보여 주기 위해 독자적으로 작성했다. 원본 산의 형상과 활성화 조건은 미확정이다.

넓은 맵에서 스카이돔이 플레이어를 따라가게 하려면 `WW_WeatherController.FollowCameraXY`를 켠다. `DomePlayerIndex`의 기본값은 0이다. 전환 중인 두 프리셋은 카메라의 수평 위치를 따르고 기본 높이는 컨트롤러의 Z를 유지한다. 카메라 회전은 따라가지 않는다. 실행 중에는 `SetDomeTracking(Enabled)`으로 전환하며 끄면 두 프리셋이 컨트롤러 위치로 돌아간다. 기본 설정은 꺼져 있다. 별도로 배치한 정적 배경에는 적용되지 않는다.

84번과 93~99번의 수평 투영을 돔에 고정하려면 WW_WeatherController의 Dome Position에서 Use Dome Local XY를 켜거나 실행 중 `SetDomeLocalXY(true)`를 호출한다. 카메라를 함께 따라가려면 `SetDomeTracking(true)`도 호출한다. 수평 투영 설정은 전환 중인 두 프리셋과 이후에 선택하는 프리셋에 적용된다. 기본값 false에서는 월드 좌표를 사용한다.

배경 구체는 별도 설정 없이 각 카메라를 따라간다. M_WW_SkyBackground가 World Position Offset으로 화면별 중심을 맞추므로 액터 위치와 물리 반경은 그대로다. 기본 구체의 반경은 500km이고 축별 이동 한도는 1,000km다. 이 범위 안에서도 월드 파티션에서 배경 액터를 언로드하거나 컴포넌트에서 World Position Offset을 끄면 적용되지 않는다.

구름 방향을 바꿀 때는 실행 중 WW_WeatherController의 `SetDomeYaw(Degrees)`를 호출한다. 각도는 월드 기준 절대값이며 컨트롤러의 Pitch와 Roll은 유지한다. 현재 두 프리셋 모두 컨트롤러 방향으로 맞춘다. 외부에서 컨트롤러를 직접 회전했다면 `SyncDomeRotation()`으로 즉시 반영할 수 있다. RequestWeather가 수락될 때도 동기화한다. 개별 프리셋 액터에 따로 지정한 회전은 덮어쓰며 각 메시의 상대 회전은 유지한다. 별도 배경의 해·달 방향은 바뀌지 않는다.

실행 중 컨트롤러의 위치나 크기까지 변경하면 `SyncDomeTransform()`으로 두 프리셋을 맞춘다. RequestWeather가 수락되거나 SelectScenePreset에서 같은 장면을 다시 선택할 때도 실행된다. 두 프리셋의 월드 위치·회전·크기를 컨트롤러에 맞춘 후 카메라 추적이 켜져 있으면 추적 위치와 높이 오프셋을 적용한다. 각 프리셋 액터에 별도로 지정한 월드 변환은 덮어쓴다. 회전만 맞출 때는 SyncDomeRotation을 사용한다.

비행처럼 고도가 크게 변할 때는 FollowCameraXY와 FollowCameraZ를 함께 켠다. 두 프리셋의 Z는 카메라 Z에 DomeHeightOffset(cm)을 더한 값이다. 실행 중에는 `SetDomeTracking(true)` 후 `SetDomeAltitudeTracking(true, -1000)`으로 카메라보다 10m 아래에 돔 중심을 둔다. `SetDomeAltitudeTracking(false, 0)`은 수평 추적을 유지하면서 높이를 컨트롤러의 Z로 되돌린다. 월드 높이로 색상과 투명도를 결정하는 구름은 추적 중에도 외관이 변할 수 있다.

비행 중에도 구름의 높이별 투명도를 일정하게 유지하려면 WW_WeatherController의 Dome Position에서 Use Dome Local Height를 켠다. 실행 중에는 `SetDomeLocalHeight(true)`로 두 슬롯에 즉시 적용한다. 이후 불러오는 프리셋에도 유지된다. 구름 카드와 흐름형 구름의 높이 계산에서 액터 중심 Z를 빼며, 물과 볼륨 구름은 그대로 둔다. 월드 해수면을 기준으로 가려야 하는 장면은 기본값 false를 유지한다. 고도 추적을 꺼도 이 설정은 따로 유지된다.

날씨 전환과 수면 가림을 함께 사용할 때는 `BP_WW_WaterCapture.WeatherController`에 갤러리의 `WW_WeatherController`를 지정한다. `RequestWeather`로 교체한 프리셋도 다음 깊이 갱신에서 연결된다. [캡처와 타깃 설정](PACKED_WATER_INTEGRATION.md)을 참고한다.

실행 중에는 `WW_WeatherController.SetMilkyWayClockFade(Strength)`로 은하수의 시간대별 페이드 강도를 바꾼다. 0~1로 제한한 값을 현재 두 슬롯과 이후 프리셋에 적용한다. 예를 들어 126번 XinHu에서 1로 설정하면 정오에 은하수가 하늘을 가리지 않고 자정의 모습은 유지된다. 전환이 끝나 Tick이 멈춘 상태에서는 속성만 바꿔도 기존 머티리얼에 즉시 전달되지 않으므로 이 함수를 사용한다.

은하수가 낮에 사라지게 하려면 Simulate 전에 `WW_WeatherController.MilkyWayClockFade`를 1로 설정한다. 기본값 0은 기존 연출을 유지한다. 0과 1 사이는 효과의 강도를 조절한다. 일반 은하수 16개 레이어에서 자정의 밝기를 유지하고 6~18시에 숨긴다. 특수 계수를 쓰는 HeiChaoGuangLuHuanJing에는 적용하지 않는다. 이 옵션은 전환 컨트롤러가 생성한 두 프리셋에 적용된다.

전시 레벨의 `WW_SourceTODCycle`이 활성화되어 있다. Simulate 중 `WW_SkyController.TimeOfDay`를 바꾸면 구름의 Base/Dark/Light/Ambient 색과 확인된 AtmoLightScale 값이 따라간다. 원본12시간 구간의 값과 재현용 선형 구간 연결을 사용한다. 기본 전시는09시이며 원본 native 시간 보간을 그대로 복원한 것은 아니다.

갤러리에서 날씨를 연속 비교하려면 `WW_SourceTODCycle.Enabled`를 켜고 `WeatherOverrides`를 연결한 뒤 실행 중 `SelectIsolatedWeather(NewIndex)`를 호출한다. 0~54는 날씨 번호이며 -1은 날씨 해제다. 구름 프리셋 149개의 번호와는 별개다. 함수는 Exp, Translucency, SkyLayer1~3BaseColor, AtmoLightScale을 제작 시점의 MPC 기본값으로 초기화한 뒤 현재 시각의 곡선과 선택한 날씨를 적용한다.

기존 새벽 동작을 유지하려면 WW_SourceTODCycle의 `HoldDawnAtmosphere`를 켠다. 이때만 6.01시 초과 8시 미만 구간의 대기광 곡선 쓰기를 건너뛴다. 이 구간에서 SetSkyHour 또는 SelectIsolatedWeather를 호출하면 날씨에 별도 지정이 없는 한 초기화한 값 0이 유지된다. 기본 설정은 프로젝트의 보간 방식을 사용한다.

같은 함수가 MountainColor와 MountainFogColor도 설정한다. 27번과 38번은 산 안개 레이어를 표시하고 29번은 산 알파가 0이다. 나머지 번호와 -1은 두 색을 MPC 기본값으로 되돌린다. 이 여덟 값에 대한 외부 조정도 덮어쓰므로 유의한다. 039 LuoYiBaiTian에서 `SelectIsolatedWeather(27)`과 `SelectIsolatedWeather(-1)`을 번갈아 호출하면 차이를 볼 수 있다. 별도 산 날씨 액터는 필요 없다.

`WW_SourceWeatherOverrides.WeatherIndex`를 직접 바꾸면 기존처럼 현재 시간대와 날씨가 쓰지 않는 값이 유지된다. 새 함수는 컨트롤러가 꺼져 있거나 WeatherOverrides가 없거나 번호가 범위를 벗어나면 아무 값도 바꾸지 않는다.

CloudFlow 16층은 색상 수식에 연결했고, 다층 날씨와 갤러리 시간 제어는 SIE에서 검증했다. 수면 깊이용 [전용 캡처 블루프린트](PACKED_WATER_INTEGRATION.md)는 플레이어 카메라 추적과 선택한 프리셋의 자동 연결을 지원한다. 갤러리 기본 장면에는 수면 프록시와 캡처를 배치하지 않았다. 원본 물 렌더 패스와 일부 View 입력, 원본과의 시각 대조, 패키징 검증은 미완료다. 아래 최초 구성 수치보다 후속 작업 문서의 최신 근거를 우선한다.

2026-12-12 추가 확인: 원본에 명시된 Mountain의 모바일 CSM 그림자 수신 비활성 설정을 149개 Blueprint에 반영했다. 컴포넌트의 그림자·overlap·정렬 우선순위·모바일 CSM 속성 1,962개를 재조회해 대조 범위의 차이가 없음을 확인했다. 모바일 렌더링은 별도로 실행하지 않았다. 최근 전체 외관 자료는 `wuthering-sky-20261211-source-render-all-000-149`의 낮·밤298장이며, 아래 초기 대표 화면보다 최신이다.

101번과136~146번의 배경만 보이는 상태는 곧바로 자산 누락으로 판정하지 않는다. 101번의 XuanWo 자식 Blueprint에는 전용 머티리얼 지정이 없고,136~146번 데이터 에셋에는 개별 Properties가 없다. 원본 native 부모의 동적 공급 여부는 미확인이다. 이 근거로 임의 효과를 추가하지 않았다.

## 대상과 근거

- 사용자 지정 런처: `C:\Program Files\Wuthering Waves`
- 실제 게임: `D:\Game\Wuthering Waves Game`
- 실행 파일: `Client\Binaries\Win64\Client-Win64-Shipping.exe`
- 콘텐츠 파일 목록: PAK 83개, SIG 83개, PNG 12개, CursorData 1개. Paks·HD·Aki 하위에 존재한다.
- 느슨한 uasset·umap·usmap·usf·ush·hlsl은 해당 콘텐츠 파일 목록에서 발견되지 않았다. 패키지 내부 자료의 부재를 뜻하지 않는다.
- 런처 설정의 기본 버전은 3.6.1, HD 번들은 3.8.0이다. 설치 전체의 단일 버전은 확정하지 않았다.
- 대상 프로젝트: `D:\Git\CubelessMCP_UE58\UnrealMCP5_8_3.uproject`
- 확인한 Editor: UE 5.8.4, CL 58902052, PID 7664, `http://127.0.0.1:8000/mcp`. 연결 시 프로젝트 일치, PIE/SIE 비활성, dirty package 없음 확인.

## 공개 기술 설명

[Epic의 Kuro Games 인터뷰(2024-05-13)](https://www.unrealengine.com/developer-interviews/exploring-the-post-apocalyptic-charm-of-asg-open-worlds-in-wuthering-waves?lang=zh-CN)는 당시의 하늘을 다음과 같이 설명한다.

- 독자적인 TOD 시스템으로 하늘색을 실시간 제어한다.
- 2D 그림과 3D를 연결하는 스카이박스 제작 방식을 사용하며, 구름 변화 효과를 추가한다.
- 특수 날씨에 하늘 바다와 역행하는 비를 표현하고, 관련 연출을 날씨·전투·퀘스트 등에서 공유한다.

이는 당시 개발자의 설명이다. 현재 설치본의 셰이더 코드, 텍스처 채널, 모든 지역·프리셋의 구현을 확인한 증거는 아니다.

## 구성과 사용

`/Game/Study/WutheringWavesSky/L_WW_SkyGallery`가 저장된 전시 레벨이다. `Blueprints/BP_WW_SkyController`의 `TimeOfDay`는 0–24시, `AutoTime`은 0이면 고정·1이면 자동 진행, `DayDurationSeconds`는 기본1440초이다. Construction Script가 Editor에서 값을 전달하고 Tick이 플레이 중 값을 전달한다. 기본9시는 원본 DB의540분에서 얻었다. 태양 방향과 하늘 보간 수식은 재작성했다.

`Presets`에는 원본149개 PD_CloudPrefab을 기준으로 레이어가 분리된 Actor Blueprint가 있다. `Materials/Presets`에는 레이어별 인스턴스651개가 있다. 원본에서 확인하지 못한 활성화 조건과 값은 메타데이터·실행 기록에 구분한다. 원본 Black mask 또는 명시적 null mesh가 있는 층은 임의 텍스처로 채우지 않는다.

`Blueprints/BP_WW_WeatherController`의 `RequestWeather(NewPreset, Duration)`에 프리셋 액터 클래스와 전환 시간(초)을 전달한다. `Accepted`는 예약과 취소를 포함한 요청 수락 여부다. 빈 입력과 컨트롤러 클래스는 무시한다. 공유 배경의 색상과 후처리는 별도로 제어한다.

- 전환 중 출발 날씨를 다시 요청하면 두 액터를 맞바꾸고 현재 가중치에서 돌아간다. 절반 진행했을 때 10초를 지정하면 돌아가는 데 약 5초가 걸린다.
- 전환 중 세 번째 날씨를 양수 시간으로 요청하면 현재 목적지까지 남은 구간과 다음 전환에 시간을 비례 배분한다. 절반 진행했을 때 6초를 요청하면 약 2초 동안 현재 전환을 마치고 약 4초 동안 새 날씨로 넘어간다. 경계에서 프레임 단위 오차가 생길 수 있다.
- 예약은 한 건이며 새 목적지를 요청하면 교체한다. 같은 예약을 반복하면 무시한다. 현재 도착 날씨를 다시 요청하면 예약만 취소한다. 예약이 없으면 같은 도착 날씨 요청은 무시한다.
- 다른 날씨를 0초로 요청하면 즉시 전환한다. `BeginTransition`은 예약을 취소하고 현재 쌍을 다시 재생한다.

전시 레벨에서 `WW_SkyController`를 선택하여 시간을 바꾼다. 날씨 전환은 `WW_WeatherController`의 `SourcePreset`·`TargetPreset`을 설정한 뒤 Simulate로 확인할 수 있다. Editor용 `WW_Preset_Preview`는 플레이에서 숨겨지고, 컨트롤러가 생성한 두 프리셋이 표시된다. 별도의 `L_WW_VolumeGallery`에서 볼륨 구름을 확인한다. 원본 색상 커브13개의 채널을 CurveFloat52개로 보존했지만, 이 커브들은 재작성한 시간 보간 수식에 연결하지 않았다.

## 조사 및 검증 상태

장면 전환을 다시 검사할 때는 L_WW_SkyGallery에 BP_WW_GalleryCloud가 한 개 있는 테스트용 시뮬레이션에서 [check_scene_matrix.py](check_scene_matrix.py)를 실행한다. 실행 중 프리셋과 시각, 날씨가 바뀌며 순회와 예약이 해제된다. 스크립트는 에디터 레벨을 저장하지 않는다. presets.csv와 volume_weather.csv를 기준으로 149개 프리셋마다 날씨 10종과 초기화 값 0을 적용한다. 호출 직후에 표시되는 액터 클래스, 시각, 볼륨 머티리얼, 레이어 높이와 날씨 인덱스를 검사한다. 화면의 외관은 별도로 확인해야 한다.

| 항목 | 현재 확인한 결과 |
| --- | --- |
| PAK 자료 | 83개 마운트, 973개 고유 UObject JSON 확보 |
| 프리셋 참조 | 실제149개 데이터 에셋, 재귀 게임 패키지563개 참조 확보 |
| 원본 그래픽 자료 | Texture2D351개, TextureCube9개, VolumeTexture14개, StaticMesh36개 import·저장 |
| 텍스처 속성 | 명시된 sRGB·압축 설정 적용, Address/Filter/LODGroup/NeverStream 추가304개 보정·저장 |
| 머티리얼 | 배경·구름·다층·하늘 바다·특수 날씨·별 궤적·산2종·은하·볼륨 총10개 master 컴파일·저장 |
| 시간 컨트롤 | Blueprint 컴파일·저장, Construction Script의9→21시 변경과 실제 낮·밤 화면 확인 |
| 프리셋 Blueprint | 149개 컴파일·저장, StaticMeshComponent654개, 파라미터 바인딩10678개 독립 대조 후 대표3개 MI의 시각 매핑 보정 |
| 날씨 컨트롤 | SIE에서10초 중간값·종료값,1초·즉시 전환 및 종료 후 Tick 중지 확인 |
| 볼륨 구름 | 고유 component1개, 정규화된 층 높이와 밀도 단위 보정 후 실제 뷰포트 렌더링 확인 |
| 소스 커브 | CurveFloat52개 저장, 원본 rich key202개 및 보간 샘플 대조 |
| 정적 의존성 | 레벨·Blueprint에서 소유 패키지1069개 추적, 외부 MCP/Toolset 패키지 참조 없음. Import metadata 등의 Editor 참조와 cook 결과는 별도 |
| MCP 없는 패키지 실행 | 미실행. stock runtime 구성과 실제 독립 패키지 실행 증명을 구분 |

상세 근거는 [자료 범위](ASSET_COVERAGE.md), [제어 분석](CONTROL_ANALYSIS.md), [머티리얼 분석](MATERIAL_ANALYSIS.md)에 기록했다. 실행 증거는 `cubeless/records/verification/wuthering-sky-20261211-*`, 작업용 스크립트와 원본값 매핑은 `cubeless/records/operations/wuthering-sky-20261211`에 있다.

## 재현의 한계

현재 추출 JSON에서 원본 MaterialExpression 그래프를 확보하지 못해 실제 셰이더 계산식은 아직 회수하지 못했다. 그래프가 제거됐다는 원인을 이 관찰만으로 확정하지 않는다. Blueprint 함수 본문의 최초 누락은 별개로 CUE4Parse ReadScriptData 옵션 비활성 때문이었으며, 옵션을 켠 뒤 BP_CloudPrefab의 VM을 추출했다. 확인된 원본 연결과 현재 구현 차이는 [VM 분석](VM_RUNTIME_GAPS.md)에 기록했다. 텍스처·메시·직렬화된 설정은 원본을 사용하지만 채널 의미, 흐름 계산, 광량 및 일부 누락 기본값은 재현을 위한 가정이다. native 부모에서 직렬화되지 않은 값은 확인된 기본값으로 취급하지 않는다. 원본 게임 화면과 지역별 동작을 대조하지 않았으므로 동일한 외관·성능·모든 특수 연출을 보장하는 복원은 아니다.

대표8개 프리셋의 화면에서 Flow·MultiLayer의 띠 모양 왜곡, MilkyWayCover의 사각 경계, Mountains의 반복 패턴을 확인했다. 원본 atlas 선택·UV 변형 및 산 메시의 WPO를 복원하지 못했으므로 모든 프리셋의 시각적 재현이 완료된 상태는 아니다. 원본 형상이 매우 작게 접힌 산 메시도 보존했으며, 임의 형상으로 교체하지 않았다. Ocean 계열은 원본의 어두운 색 파라미터 때문에 기본 마스터보다 어둡게 표시된다.

셰이더 갱신 전에 촬영하면 빈 화면으로 오판할 수 있었다. 인스턴스651개를 점검하여 리소스가 없던54개를 갱신·저장한 뒤 별도 호출로 다시 촬영했다. 최종 대표 화면은 `wuthering-sky-20261211-verified-contact.png`, 볼륨 화면은 `wuthering-sky-20261211-volume-native-fixed.png`, 인계 화면은 `wuthering-sky-20261211-final-gallery.png`이다. 레벨 저장은 실패한 EditorLoadingAndSavingUtils 호출 뒤 상태를 확인하고 LevelEditorSubsystem으로 저장했다. 실패 기록을 삭제하거나 성공으로 대체하지 않았다.

최종 인계는 PID7664의 기존 Development Editor에서 `L_WW_SkyGallery`를 열어 둔 상태다. 검증용 SIE는 종료했다. 프로젝트 C++·MCP API 변경, 별도 Editor 실행, cook·패키징 및 MCP 비활성 실행 검증은 하지 않았다. 인계 및 자산 수량은 `cubeless/records/verification/wuthering-sky-20261211-final-handoff.json`에 기록했다.

## 작업 원칙

원본 게임은 읽기 전용으로 조사한다. 게임 실행이나 런타임 관측을 수행하지 않은 결과를 실제 게임 동작 검증이라고 기술하지 않는다. 원본에서 읽은 값, 공개 설명, 추론, 재현을 위한 설계값을 구분한다. 기존 Study 콘텐츠는 보존하며, 결과에 MCP 런타임 의존성을 추가하지 않는다.

## 2026-12-12 기존 갤러리 일괄 점검

보고서의 saved_game_references는 각 맵에 저장된 게임용 하드·소프트 패키지 참조를 별도로 추적한다. parents에서 대상 패키지부터 부모를 따라가면 맵까지의 참조 경로를 볼 수 있다. direct는 직접 참조, detached는 누락된 필수 직접 참조, missing은 맵에서 도달하지 못한 필수 패키지다. unused에는 다른 맵과 연구용 자료도 들어간다. 삭제 대상 목록으로 사용하지 않는다. 이 검사는 미저장 레벨 변경이나 실제 쿠킹 결과를 반영하지 않는다.

프로젝트 루트에서 현재 Editor의 PID를 확인하고 아래 명령의 숫자를 바꿔 실행한다. 기본 MCP 주소는 http://127.0.0.1:8000/mcp 이며 다른 주소는 --endpoint로 지정한다.

```powershell
Get-Process UnrealEditor | Select-Object Id,Path
python cubeless/studies/wuthering-waves-sky/audit_gallery.py --pid 7664
```

[검사 도구](audit_gallery.py)는 공식 MCP에서 프로젝트 경로와 프로세스를 확인한 후 Blueprint 템플릿을 읽는다. 액터 배치, 저장, PIE 실행은 하지 않는다. 보고서와 호출 기록은 cubeless/records/verification/ww-gallery-*.json에 각각 새 파일로 생성한다. issues가 있거나 실행에 실패하면 종료 코드가 0이 아니다.

UE 5.8.4에서 ww-gallery-20261212-123341-518851.json을 생성했다. 프리셋 149개, 컴포넌트 654개, 머티리얼 인스턴스 651개 중 649개가 슬롯에 연결됐다. 첫 검사에서 메시 누락으로 보고된 DA_NotRender의 Top, Cover, Mountain과 JinKuShangCheng의 BigShape는 생성 기록과 현재 메타데이터에서 disabled_explicit_null_mesh이고 에디터와 게임에서 모두 숨겨져 있었다. Mountain과 BigShape에 해당하는 인스턴스 2개는 미연결 상태로 유지했다. DA_NotRender의 숨김 BigShape에는 공용 M_WW_CloudLayer가 연결돼 있다. 검사 결과는 템플릿의 연결 상태와 셰이더 통계에 한정한다. 화면상 일치 여부, 실제 플레이의 동적 할당 및 물 깊이 렌더 패스는 별도로 검증해야 한다.

## 볼륨 구름 날씨 선택

M_WW_VolumetricCloud는 MPC_WW_Sky의 TimeOfDay와 구름 상·하단 색상에 따라 CloudAlbedo를 보정한다. 갤러리의 SetSkyHour와 시계 재생을 그대로 사용한다. 시계가 없는 레벨에서 컬렉션의 기본 시각은 오전 9시다. 머티리얼 인스턴스의 VolumeClockTint는 보정 강도이며 기본 1, 비활성 0이다. VolumeNightGain은 밤의 반사율 배율이며 기본 0.16이다. 두 값은 0~1 범위다. 별도로 레벨 조명을 시간대에 맞춰 어둡게 한다면 VolumeClockTint를 줄여 중복 감쇠를 피할 수 있다. 이 보정은 레벨의 방향광을 회전시키지 않는다.

L_WW_VolumeGallery의 WW_VolumetricCloud에서 실행 중 `SetVolumeWeather(WeatherId)`를 호출한다. [볼륨 날씨 번호표](volume_weather.csv)의 10개 ID를 지원한다. 예를 들어 35003은 구름량 0.55, 구름층 두께 0.5km다. 0은 프로젝트의 기본 머티리얼과 2km 두께로 복원한다. 지정되지 않은 ID는 false를 반환하며 현재 설정을 유지한다. 프리셋 번호와 WeatherIndex는 별개다.

35006, 35007, 35012는 구름량이 0이다. 35007과 35012는 두께 기록이 없어 2km를 적용하고 두 노이즈 크기는 마스터 기본값을 사용한다. 기록된 높이를 UE 구름층 두께(km)로 해석한 것은 프로젝트의 선택이다. 구름층 하단 고도는 변경하지 않는다. 강수 입자, 지면으로 향하는 번개와 천둥 소리는 포함하지 않는다.

속도가 명시된 7개 설정은 기록값에 1,000을 곱해 노이즈 샘플 위치의 초당 이동 거리(cm)로 사용한다. 나머지는 기존 X 150, Y 0을 유지한다. 양수 오프셋은 화면에서 노이즈가 해당 축의 음수 방향으로 움직이게 한다. 단위 환산과 부호는 프로젝트의 해석이다.

35004는 구름 안에서 푸른빛이 약 1초간 밝아졌다 사라진다. 게임 시간에 따라 10~20초 범위에서 반복되며 날씨를 바꿀 때 타이머를 다시 시작하지 않는다. StormLightStrength를 0으로 설정하면 꺼진다. VolumeTimeOverride가 음수면 게임 시간을 사용하고 0 이상이면 해당 초에 바람과 발광을 고정한다.

## 구름 카드와 볼륨 구름을 함께 확인하는 방법

L_WW_SkyGallery에 `Blueprints/BP_WW_GalleryCloud` 한 개를 원점에 배치하고 Details에서 `Initial Weather Id`를 35004로 지정한 뒤 Simulate를 시작하면 뇌우가 적용된다. 이 액터에는 대기와 볼륨 구름이 모두 들어 있다. 이미 SkyAtmosphere가 있는 레벨에서는 기존 BP_WW_VolumetricCloud를 사용해 대기 중복을 피한다. 갤러리 레벨에는 테스트 액터를 저장하지 않았다.

시작할 때 구름과 시각까지 함께 설정하려면 Details의 Gallery 항목에서 다음 값을 지정한다. WW_SourceTODCycle은 하나만 두고 Enabled를 켠 뒤 WeatherOverrides에 WW_SourceWeatherOverrides를 연결한다.

| 설정 | 예시 | 동작 |
| --- | ---: | --- |
| Initial Preset Index | 52 | 0~148에서 시작 프리셋을 선택한다. 기본값 -1은 날씨만 설정한다. |
| Initial Hour | 9 | 기본값은 오전 9시이며 24시간 단위로 순환한다. 프리셋이 -1이면 무시한다. |
| Initial Weather Id | 35003 | 비를 적용한다. 0은 장면을 지정한 경우 기본 날씨로 초기화하고, 프리셋이 -1이면 기존 날씨를 유지한다. |

장면을 지정하면 BeginPlay 다음 Tick에 ApplySkyScene을 한 번 호출한다. 이 시점 이전에 직접 바꾼 장면은 덮어쓸 수 있다. 성공 여부는 InitialSceneApplied에 기록된다. 프리셋이 -1이면 기존 BeginPlay의 날씨 적용 경로만 사용하므로 이 값은 false로 남는다. 실행 중 개별 항목을 제어하려면 다음 순서로 호출한다.

1. 실행 중 WW_WeatherController에서 `RequestPresetByIndex(39, 0.0)`을 호출하고 WW_SkyController에서 `SetSkyHour(9.0)`을 호출한다.
2. 볼륨 액터에서 `SetLinkedWeather(35004, WW_SourceTODCycle)`을 호출한다. Applied가 true이면 뇌우 볼륨과 WeatherIndex 39가 함께 적용된다. 카드 프리셋 번호 39와 날씨 번호 39가 같은 것은 우연이다. [번호표](volume_weather.csv)에서 다른 조합을 확인할 수 있다.
3. `SetLinkedWeather(0, WW_SourceTODCycle)`로 기본 볼륨과 WeatherIndex -1을 복원한다. 카드 선택은 유지된다.

지원하지 않는 ID, 비활성화된 주기, 누락된 주기 또는 WeatherOverrides는 false를 반환하며 기존 설정을 유지한다. 내부에서 SelectIsolatedWeather를 호출하므로 앞서 설명한 MPC 값 8개의 외부 조정도 초기화한다.

## 개별 구름 프리셋의 표시와 숨김

BP_WW_CloudPrefabTransition의 TargetActor에 배치한 프리셋 액터를 지정한다. 실행 중 Active로 표시하고 Hidden으로 숨긴다. 기본 전환 시간은 5초다. 일반 전환은 같은 액터에 완료된 명령을 반복해도 처음부터 재생하지 않는다. 진행 중 방향을 바꾸면 시간을 유지한다. 표시할 때는 진행률의 0.7제곱, 숨길 때는 남은 비율을 사용해 방향 전환 순간에 불투명도가 달라질 수 있다. 새 액터는 첫 명령의 시작값에서 출발한다. 이전 액터는 마지막 상태를 유지한다.

bSequence를 켜면 SequenceProgressCurve를 경과 초로 평가한다. 곡선이 없으면 SequenceConstant를 사용한다. 입력은 0~1로 제한하며 StopTransition으로 재생을 멈춘다. 이 컨트롤러는 CloudPrefabOpacity를 조절한다. 날씨 전환의 WeatherOpacity 값은 유지된다.

## 실제 방향광과 해·달 연동

실행 중 WW_SourceTODCycle에서 `ConnectCelestialLight(WW_Gallery_KeyLight)`를 호출하면 배경 해·달의 반대 방향으로 빛이 들어온다. Enabled가 켜져 있고 Movable 방향광을 지정하면 현재 회전과 밝기를 보관한 뒤 연결한다. 갤러리의 기본값은 미연결이다. 구름 카드의 ConnectCloudLight와 독립적으로 동작한다.

MoonlightRatio는 기존 밝기에 대한 달빛 비율이다. 기본값은 0.2이며 0~1로 제한한다. 해와 달이 바뀌는 오전 6시와 오후 6시 전후 30분에는 수평선에 가까울수록 직접광을 줄이고 정각에 0으로 만든다.

방향광 연결 중에는 볼륨 구름에 하늘에서 들어오는 간접광을 근사하여 더한다. 머티리얼 인스턴스의 VolumeSkyFill로 강도를 조절한다. 기본값은 0.8이고 0으로 설정하면 끌 수 있다. 밤과 수평선에서 가장 강하고 태양 고도 약 22.3도 이상에서는 0이다. 이미 충분한 환경광을 사용한다면 이 값을 낮춘다. 연결 상태는 MPC_WW_VolumeLight를 통해 같은 월드의 볼륨 구름에 공유되므로 한 개의 시간대 컨트롤러에서 관리한다.

`DisconnectCelestialLight()`는 연결 당시의 회전과 밝기를 복원한다. 조명을 교체할 때는 ConnectCelestialLight가 이전 조명을 먼저 복원한다. WW_SourceTODCycle의 Enabled를 끄면 다음 Tick에서, 액터를 제거하면 EndPlay에서 자동으로 복원한다. Tick 자체를 멈출 때는 먼저 DisconnectCelestialLight를 호출한다. 광원을 먼저 삭제하면 다음 갱신에서 볼륨 구름의 조명 연결 표시도 해제된다. 다른 시스템에서 동시에 같은 조명을 제어하면 값이 덮어써질 수 있다.

## 야간 구름 가장자리 미리보기

23번과 53~57번의 WW_Top에서 밤에 구름의 옅은 가장자리를 줄이려면 시뮬레이션 전에 WW_WeatherController의 Sky Preview → Clock Edge Preview를 1로 지정한다. 실행 중에는 `SetClockEdgePreview(Strength)`를 호출한다. 강도는 0~1로 제한되며 기본값 0은 보정을 끈다. 전환 중 두 프리셋과 이후 선택하는 프리셋에도 설정이 유지된다. 개별 동적 머티리얼에 직접 쓴 값은 컨트롤러가 다시 갱신할 수 있다. 5~19시에는 변화가 없다. 이 동작은 프로젝트용 미리보기이며 원본 SDFTime의 실제 렌더링 용도는 확인되지 않았다.

## 뇌우의 구름 카드 조명

BP_WW_GalleryCloud에서 `ApplySkyScene(39, 0.0, 35004)`를 호출하면 자정의 다층 구름과 볼륨 구름에 같은 시간표로 푸른 빛이 번진다. `SetLinkedWeather(35004, WW_SourceTODCycle)`도 카드 조명을 켠다. 날씨를 변경하기 전에 Disable Card Storm을 켜 두면 카드 조명을 생략한다. 실행 중에는 `SetCardStorm(false)`로 즉시 끈다. SetVolumeWeather를 직접 호출하면 성공 시 기존 카드 연동이 풀린다.

카드의 발광은 구름층 중앙을 고도 2.5km로 가정하고 기본 볼륨 뇌우의 시간과 위치를 근사한다. 개별 볼륨 머티리얼에서 강도나 주기를 변경해도 카드에 자동으로 전달되지는 않는다. MPC_WW_CloudCard.LinkedStormLight는 월드에 공유되므로 한 액터에서 관리한다. RGB가 발광색이고 A는 음수일 때 게임 시간, 0 이상이면 테스트용 고정 초다. 고정 비교 시 VolumeTimeOverride도 같은 값으로 지정한다.

## 별 궤적과 선택 액터

L_WW_SkyGallery의 원점에 BP_WW_StarTrails를 배치하면 밤에 별 궤적이 나타난다. 별 궤적의 회전축은 월드 Z이며 카메라 방향으로 회전하지 않는다. 실행 중 SetTrailStrength에 0~1을 전달하면 밝기를 조절한다. 0이면 컴포넌트를 숨긴다. 기본 머티리얼은 낮에 발광을 0으로 낮춘다. 미저장 갤러리에는 액터를 남기지 않았다.

BP_WW_WeatherController의 Optional Sky Actors에는 GalleryCloud, StarTrails, ExtremeWeather, WaterCapture, WaterSurface, CloudPrefabTransition, SourceMountainWeatherOverrides, SourceTODOverrides의 클래스가 소프트 참조로 등록되어 있다. 참조 등록 자체는 액터를 생성하지 않는다. 두 갤러리의 저장된 패키지에서 해당 클래스로 연결되는 경로를 확인했다. 실제 패키지에 포함되는지는 쿠킹 결과로 확인해야 한다.

## 특수 날씨 레이어

갤러리 원점에 BP_WW_ExtremeWeather를 배치하면 구름 카드 뒤에 특수 날씨 하늘이 추가된다. 기본값은 Initial Strength 1, Initial Dissolve 0, Initial Illumination 0이다. 실행 중 `SetExtremeWeather(Strength, Dissolve, Illumination)`을 호출하면 세 입력을 0~1로 제한하고 즉시 반영한다. Strength는 전체 불투명도, Dissolve는 마스크에 따라 구름이 사라지는 정도, Illumination은 추가 발광이다. 예를 들어 `SetExtremeWeather(0.7, 0.5, 0.2)`는 구름 일부가 흩어지고 약하게 발광하는 상태다. Strength가 0이거나 Dissolve가 1이면 구체를 숨긴다. 볼륨 날씨 ID와 독립적으로 동작한다.

시간을 두고 바꾸려면 `BlendExtremeWeather(Strength, Dissolve, Illumination, Duration)`를 호출한다. 예를 들어 `BlendExtremeWeather(0, 1, 0, 3)`은 3초에 걸쳐 구름을 걷어낸다. 전환 도중 새 목표를 지정하면 현재 적용된 세 값에서 다시 시작한다. Duration이 0 이하이거나 SetExtremeWeather를 호출하면 진행 중인 전환을 종료하고 즉시 적용한다. 전환이 끝나면 액터의 Tick이 멈춘다.

## 하늘 수면 반사 조절

84번과 93~98번의 Cover 머티리얼 인스턴스에서 OceanSpecularFilter를 조절한다. 기본값 1에서 노멀의 화면상 변화량에 따라 하이라이트를 넓히며 유효 거칠기의 하한은 0.2다. 0으로 설정하면 인스턴스에 기록된 Roughness를 그대로 사용한다. 중간값으로 효과를 줄일 수 있다. 이 보정은 프로젝트의 독자적인 옵션이다.

84번과 97번은 OceanFilterBaseRoughness를 0.30으로 설정했다. 필터 계산에만 적용하는 입력 거칠기의 하한이다. 이 값을 0으로 낮추면 두 프리셋의 추가 보정만 사라진다. OceanSpecularFilter를 0으로 낮추면 두 보정 모두 꺼진다.

## 갤러리의 쿠킹 범위

두 갤러리를 대상으로 빌드할 때 사용할 맵 패키지는 `/Game/Study/WutheringWavesSky/L_WW_SkyGallery`와 `/Game/Study/WutheringWavesSky/L_WW_VolumeGallery`다. 맵을 제한하는 빌드에서는 두 경로를 해당 빌드의 맵 목록에 포함한다. 프로젝트 공통 설정은 변경하지 않았다.

[audit_gallery.py](audit_gallery.py)는 실행 중인 에디터에서 저장된 게임용 참조와 패키징 설정을 읽는다. 보고서의 packaging은 검사 시점의 설정이며 in_maps_to_cook는 명시 목록에 있는지만 나타낸다. 목록이 비어 있어도 빌드별 맵 지정이나 다른 쿠킹 규칙이 적용될 수 있다. excluded는 참조가 DirectoriesToNeverCook에 포함된 경우, missing_external은 외부 콘텐츠를 디스크 에셋 레지스트리에서 찾지 못한 경우다. 실제 빌드에 포함되었는지는 별도로 쿠킹 결과와 패키지 실행으로 확인해야 한다.

## 같은 구도의 하늘 비교

[갤러리](tour.html)에서 카드의 ‘하루 비교’를 연 뒤 원하는 시각의 ‘겹쳐 보기’를 누른다. 왼쪽은 배경, 오른쪽은 현재 프리셋이다. 경계선을 드래그하거나 방향키로 비교 범위를 조절한다. ‘배경만 보기’를 켠 동안에는 ‘겹쳐 보기’가 숨겨진다.

파일 선택으로 로컬 PNG, JPEG, WebP를 왼쪽에 표시할 수도 있다. 참고 파일을 업로드하거나 저장하지 않는다. 이전·다음 버튼을 누르면 시각과 참고 파일은 유지된다. 비교를 접거나 창을 닫거나 ‘배경과 비교’를 누르면 파일 연결이 해제된다. 갤러리의 시간대별 카메라는 수평 시야각 90도, 화면비 16:9다. 참고 파일의 카메라 자세와 노출은 자동 보정되지 않는다.

## 구름 선택 경로

BP_WW_WeatherController.SelectSourceCloudPreset(SourceId)는 확인된 선택 번호를 프로젝트 순번으로 변환한다. [24개 프리셋별 근거](SourceCloud24.md)를 참고한다. 기존에 추가했던 WW_WeatherField는 24개 Blueprint에서 분리했다. 독립 실험용 머티리얼과 인스턴스는 사용하지 않는다.
