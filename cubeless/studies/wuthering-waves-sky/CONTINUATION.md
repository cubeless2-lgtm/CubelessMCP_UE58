# 전체 재현 후속 작업

전체 스카이돔 재현 목표는 진행 중이다. 기존 149개 프리셋 생성과 전시 레벨 저장은 전체 외관·동작 재현의 완료 증거가 아니다.

## 2026-12-11 후속 검증

현재 프로젝트의 PID7664와 MCP 연결을 다시 확인했다. 작업 재개 직전 dirty package는 없었고 SIE는 비활성이었다.

은하 대표 프리셋 HeiChaoGuangLuHuanJing을 레이어별로 격리했다. BigShape의 은하 머티리얼은 밤21시에 사각 경계 없이 표시되었다. 검은 경계는 Cover에서 재현되었다. 이 층의 원본 M_FlowColorSky는 UVXSpeed=0, UVOffsetX=.89, UVScaleX/Y=1을 갖지만, 기존 재현은 공통 CloudSpeed=.0002의 평면 UV 회전을 적용했다.

M_WW_CloudLayer에 기본0인 CylindricalUV와 UVScale/Offset 입력을 추가하고, 해당 Cover만 원통형 UV 수평 이동 방식으로 연결했다. 원본값을 읽어 넣었으나 셰이더 수식은 재작성한 것이다. 실제 격리 렌더에서 검은 대각선 경계가 없어지고 수평 구름이 표시되었다. 증거는 `galaxy-cover-night.png`와 `galaxy-cover-projection-fixed.png`이다. 두 파일 모두 verification의 `wuthering-sky-20261211-` 접두사를 사용한다. 다른 인스턴스에는 새 projection을 아직 확대 적용하지 않았다.

LaunchScene의 띠는 BigShape 단독에서도 재현됐다. 원본 Sky1 텍스처는 네 변의 alpha가0이지만 Sky2는 좌우 경계에 alpha가 남아 있다. 재작성한 over 합성이 첫 그림의 투명 영역에도 opacity를 만들었다. M_WW_MultiLayerSky에 CoverageFromLayer1 기본0을 추가하고 해당 BigShape만1로 설정했다. 실제 격리 렌더에서 넓은 사각 띠가 줄었다. 다만 카드의 위쪽 직선 경계는 남아 있으므로 해결 완료가 아니다. 원본 카드 UV는 V=.251220703125~.759765625의 중간 영역을 사용하여 텍스처의 투명 외곽까지 닿지 않는다. 경계 보정은 추가 검증 중이다.

두 마스터의 native compile/save 기준은 `projection-silhouette-compile.json`에서 통과했다. 파라미터 setter의 bool 반환이 false여도 값이 실제 적용되는 경우를 확인하여 readback으로 판정했다. 실패 receipt와 후속 상태 확인을 보존했다.

이후 LaunchScene 카드에 실제 UV crop을 정규화한 geometry 경계 마스크를 추가했다. CardBoundaryEnable 기본0으로 다른 인스턴스를 보존하고 이 BigShape만1로 설정했다. BoundXFade=.4는 원본값이며, smoothstep 해석과 Y방향 폭.08은 재작성한 선택이다. 별도 호출로 촬영한 `flow-card-boundary-fixed.png`에서 남아 있던 직선 테두리가 사라지고 중앙 구름 형상이 유지되는 것을 확인했다. 이 검증은 해당 카드의 경계 보정에 한정되며 원본 화면과의 일치를 증명하지 않는다.

## 새 원본 근거와 미완료 범위

Blueprint 함수 JSON에 body가 없던 것은 실행 코드가 제거되었다는 증거가 아니었다. 추출기의 ReadScriptData 옵션을 활성화하여 BP_CloudPrefab의 VM을 추가로 얻었다. NoiseMap은 원본 Noise 입력에 연결되며, 현재 FlowMap 근사는 원본 경로와 다르다. UV1UV2에는 `!bYesUV1NoUV2`가 들어간다. 전환에는 일부 경로에서 지수.7이 사용되므로 기존 선형 전환만으로 원본 동작 전체를 재현했다고 할 수 없다. 상세 VM 근거와 수정 대상은 제어 분석에서 계속 정리한다.

SM_Mountain은 원본부터 작은 직육면체이며 GLB 변환 오차가 원인이 아니다. 활성화되지 않은 placeholder일 가능성도 있어, 이를 임의로 확대하여 산 능선을 만들면 복원으로 볼 수 없다. 정확한 활용 방식은 아직 미확정이다. 이 불확실성과 이미 원본에서 메시·텍스처로 확인되는 다른 산 계열은 구분한다.

다음 검증 대상은 카드 경계, 다른 FlowColorSky 인스턴스의 UV 매핑, 원본 Noise 입력 및 전환 곡선, 아직 연결하지 않은 시간 커브, 전체 프리셋의 시각·동작 점검이다. cook·독립 패키지 실행 역시 아직 검증하지 않았다.

## 원본 Noise 입력 연결

VM에서 확인한 Noise/NoiseSpeed/NoiseStrength/NoiseTilling 입력을 CloudLayer에 추가했다. 원본 M_Clouds·M_Clouds_build 계열의538개 인스턴스를 대조하고, 이전 Noise→FlowMap 근사 연결은 비활성화했다. 색상 샘플러521개, 선형·회색조·노멀 샘플러17개로 분리하여 텍스처의 압축·sRGB 설정을 변경하지 않고 연결했다. 원본 노멀 텍스처에서 R 채널이 정확히 무엇을 뜻하는지는 미확정이다.

TianCheng Top에서는 원본 NoiseSpeed=.35, NoiseStrength=.1, NoiseTilling=70을 readback으로 확인했다. 별도의 임시 MID에서 시간 이동을0으로 고정하고 NoiseStrength0/.1을 비교하여 실제 화면 반영을 확인했다. `noise-off.png`, `noise-on.png`, `noise-image-comparison.json`이 증거다. 이 비교에는 렌더링 시간 누적의 영향이 있을 수 있고 원본 일치도 측정은 아니다.

텍스처 입력과 scalar 값은 원본 근거가 있으나 R 채널 두 번 샘플링을 이용한 UV 왜곡, 이동계수.01, 왜곡계수.02는 재작성한 계산식이다. CloudSpeed의 기존 단위 변환 가정도 아직 남아 있다. 새 Noise 기능은 기본 비활성이고 분석 대상538개 인스턴스에만 켰다. 대응하는8개 마스터의 컴파일·저장은 `noise-transition-materials-compile.json`에서 통과했다.

Native 정적 조사에서는 SDFTime 등록 문자열과 함수 주소 후보를 얻었으나, 파일상의 코드가 보호·변형되어 정상 명령어를 복구하지 못했다. 따라서 SDFTime의 입력축·출력 파라미터는 여전히 미확정이다. 게임 실행이나 메모리 접근으로 이 한계를 우회하지 않았다. 세부 기록은 operations의 `native-sdf-static-analysis.md`에 있다.

## 구름 프리팹 자체 전환 구현·검증

`Blueprints/BP_WW_CloudPrefabTransition`을 추가했다. TargetActor에 소유 프리셋 Actor를 지정한 뒤 Active/Hidden 또는 StartTransition을 호출한다. 기본 TransitionSeconds는5초이며, AutoStart는 false다. 중간 방향 반전은 진행값을 보존하고, 정상 전환은 끝에서 Tick을 중지한다. SequenceProgressCurve는 경과초로 평가한다. 곡선이 없으면 SequenceConstant를 사용하며, Sequence는 임의로 길이를 정해 끝내지 않고 StopTransition으로 중지한다.

원본 OpacityForSwitch의 역할은 새 CloudPrefabOpacity 곱셈 입력으로 분리했다. 8개 surface 마스터에 기본1로 연결했으며 기존 WeatherOpacity와 source Opacity를 덮어쓰지 않는다. 원본의 camera-follow·이전 Actor 정리 등은 이 컨트롤러에 포함하지 않았다. 이를 원본 프리팹 전체 복원이라고 부르지 않는다.

실제 SIE에서 2.5초 Tick 이벤트를 전달하여 forward0.5^.7=.6155722067, 역방향 중간값.5, 역방향 끝0을 확인했다. 즉시 전환1/0, SequenceConstant=.25의 정방향.3789291416/역방향.75도 대상4개 MID에서 일치했다. 실제 CurveFloat 객체의.5초 값.017936809를 평가하여 .0599268746으로 출력한 경로와 자연 Tick의5초 전환 종료 후 Time1/Opacity1/Tickoff도 확인했다. 증거는 `cloudprefab-formula-results.json`, `cloudprefab-curve-explicit.json`, `cloudprefab-natural-end.json`이다. 검증용 Actor와 SIE를 정리한 뒤 전시 레벨을 저장했다.

초기 작성은 존재하지 않는 SelectBool API에서 중단되었다. 기존107개 노드·연결·상수를 읽어 확인한 뒤 종료 분기만 복구했고, promotion 중 사라진 `1-P`의 상수1도 복원했다. 실패 receipt를 보존했으며 전체 생성을 재실행하지 않았다.

## TOD 및 다층 하늘 후속 배선

MPC_WW_Sky에 원본 TOD색상10개·40채널을 위한 WW_Source_C_* vector와 UseSourceTODCurves scalar를 추가했다. RGBA를 그대로 전달하며 음수 보간값과1을 넘는 alpha도 MPC 단계에서 임의로 자르지 않는다. SkyBackground는 SkyUpper/Lower·Sun·Moon·Stars RGB를, CloudLayer는 CloudsUpper/Lower RGB를 소비하도록 선택 배선을 추가했다. HDR alpha를 무조건 밝기에 곱하지 않았다. Fog·CloudsBackgrund·CloudsSecondary는 아직 shader 소비 경로가 없으며 전달만으로 해당 효과를 재현했다고 주장하지 않는다.

기본 모드는 기존 수식이다. signed-sun-height 평가축은 원본에서 확정되지 않은 재현 모드이므로 수동 입력축도 별도로 제공한다. 시간 컨트롤러에 단일 CPU 시각과40채널 평가를 연결하는 작업은 별도 실행·검증 중이다.

후속으로 BP_WW_SkyController의 EvaluateSourceTOD/ResetTODClock 연결과 검증을 마쳤다. CPU CurrentHour만 MPC TimeOfDay에 전달하고 MPC AutoTime은0으로 두어 GPU에서 시간이 중복 진행되지 않게 했다. -1/0/6/9/12/18/21/24/25시의 wrap과40채널을 대조했으며 최대 오차는0이었다. ManualCurveInput=.25도40채널이 일치했다. SIE에서 연속60초 Tick 두 번으로10→11→12시를 확인했고, 수동12시와 자동12시의40채널도 같았다. 수동 고정과23.5시→0.5시 wrap도 통과했다.

Editor의 set_editor_property는 Construction Script를 재실행하여 시계를 초기화할 수 있다. 이를 고려하지 않은 최초 resume 검증은 실패했으며 상태를 관찰한 뒤 속성 변경 없이 연속 Tick을 전달하는 검증으로 분리했다. 원본 실패 기록과 `tod-runtime-continued.json`을 함께 보존한다. Blueprint의 런타임 변수 Set과 Editor의 속성 변경을 동일하게 취급하지 않는다. 현재 전시 레벨은9시 고정, UseSourceTODCurves=true로 저장했고 Blueprint 클래스 기본값은false로 유지한다.

LuoYiYeWan BigShape의 두 `_M` 텍스처는 RGB에서 오로라와 산 모양이 보이며 alpha는 전부255였다. 다만 원본 StaticSwitch Sky1/2_UseRGBLighting=true이므로 이 RGB가 최종 색인지 조명 가중치인지 확정하지 않았다. 이 대표 MI에만 maxRGB로 coverage를 만들고 RGB를 나누는 선택적 black-matte 해석을 실험했다. Engine DefaultTexture 세 번째 층도 이 MI에서 비활성화했다. 전후 렌더에서 검은 바탕은 줄었지만 상단 각진 경계가 남아 있다. 원본 수식의 복구나 해당 프리셋 외관 완성을 뜻하지 않는다. `luoyi-bigshape-before.png`, `luoyi-bigshape-after.png`, `luoyi-matte-compile.json`에 현재 상태를 보존했다.

## 실제 셰이더 추출 경로 확보

ReadShaderMaps 옵션으로 M_Clouds와 M_Mountains의 ResourceHash를 추가 확보했다. 작은 Client SM5 아카이브에서 해당 셰이더13개를 찾아 LZ4 해제·DXBC 검증·D3DDisassemble을 마쳤다. 기존 shader map 정보의 부재는 추출 옵션의 영향이었으므로 원본이 제거됐다는 증거가 아니다. 실제 명령으로 재작성 수식을 대조하는 후속 분석을 진행한다. 자료는 `D:/ReverseEngine/WutheringSkyTools/shader-subset-sm5/disassembly-manifest.json`에 있다.

## 원본 셰이더 추가 확보 및 산 재질 반영

M_MultiLayerSky_New와 실제 MI_Com3_Sky_15A_01까지 추출 범위를 확장했다. 추가 MI 대조 후 manifest는 중복을 포함한57개 항목이며 고유 DXBC는34개다. 기본 재질과 실제 인스턴스의 컴파일 기능이 다르므로 기본 재질 하나의 식을 모든 프리셋에 적용하지 않는다. 실제 LuoYi 인스턴스에서 RGB는 packed lighting으로 쓰이며 alpha를 사용하지 않는 계산을 확인했다. 앞서 시도한 black-matte 해석은 원본 식과 다르며 교체 대상이다.

Frozen parameter 구조의 파서 오정렬도 확인했다. 원본 parameter info는24바이트이며 scalar/vector/texture stride는28/40/32다. 기존 추출기의 이름·값 오정렬 결과 대신 raw bytes와 name patch, preshader를 대조한 교정 결과를 사용한다. `shader-corrected-frozen-parameters.json`에 교정 범위가 기록되어 있다.

`Controls/MPC_WW_CloudCard`에 원본 CloudCardCollection의 scalar26개·vector18개 기본값을 복원했다. 저장 후 Editor readback의 최대 오차는6.26e-8이었다. 원본 native controller가 런타임에 덮어쓰는 값은 아직 복원되지 않았다.

M_WW_Mountains는 원본 PS569B4C의 정점R 기준0.03/0.05 구간 선택과1e-5 허용값, TintNear/Mid/Far 순서, CloudCard AmbientColor×DarkColor를 반영했다. 이전 UV 기반 연속 그라데이션은 제거했다. 실제 Editor에서 native 컴파일·저장을 통과하고 live graph 연결을 확인했다. 원본 VS 두 개에서는 임의 산 능선 확장을 찾지 못했으므로 작은 원본 메시를 임의 확대하지 않았다. 기존 독립 전환용 opacity/dither는 유지했으며 해당 부분의 원본 일치나 원본 화면 비교는 아직 검증하지 않았다. 근거는 `mountain-source-native-compile.json`, `mountain-source-readback.json`이다.

## 전체 프리셋 화면 검토

149개 프리셋을09시·21시에 각각 촬영한298프레임과15개 접촉시트를 검토했다. 대표8개는 원본 크기로 추가 확인했다. 뚜렷한 직선·사각 경계는26개에서 관찰했다. 우선 수정 대상은30 FanGao의 큰 밝은 면,72 HeiChaoFengBaoJiaQiang의 직각 단절,103 DianDaoTaBaiTian의 밝은 다각형,148 M2_12_19_1Z의 상단 삼각 경계다. 번호는 manifest의0 기반 인덱스다.

빈 하늘·규칙 반복·늘어짐은 원본 화면 reference가 없어 의도 미확정으로 남겼다. 전체 구면, 연속 시간, 원본 일치도, 성능과 패키지 실행은 이 정지영상 검토로 입증하지 않는다. 상세 판정은 operations의 `full-preset-visual-audit.json`과 `.md`에 있다. 따라서149개 생성과298프레임 촬영만으로 전체 재현 완료를 선언하지 않는다.

M_Clouds의 실제 PS에서는 단일 Noise.RG×NoiseStrength×.01, U방향 타일링, UV0 이동/UV1 회전, R 임계값과B coverage 결합을 확인했다. 현재 재작성 식과 다르므로 실제 MI permutation 대응을 확인한 뒤 적용한다. preshader Sub의 피연산자 순서를 재검토하여 임계식이 R+2×OpacityForSwitch−1임을 확인했다. 초기 분석의 R+1−2×OpacityForSwitch와 방향 반대 주장은 철회했다. 수정된 식에서는1이 표시,0이 숨김 방향이다. 단순 opacity 곱셈과는 중간 전환 형태가 다르다.

## 복구한 구름 마스크의 Editor 적용

clouds_Base와HHA의 실제 PS17C707은 분석한 기본 PS67F24E와 disassembly가 완전히 일치했다. 이를 근거로 M_WW_CloudLayer에 선택적 UseRecoveredCloudMask 경로를 추가했다. 기본값은0이며 TianCheng Top 한 곳에서 먼저1로 활성화했다. RecoveredCloudSpeed=.5는 단위 변환 전의 원본값이다. Collection의 TimeControl/TimeOffset/Translucency를 연결하고 기존 프리팹 전환값은 복구한 R 임계식 안에서 평가한다. 새 경로에서는 바깥쪽 동일 전환 곱셈을1로 바꿔 이중 적용을 막았으며, 기존 경로의 곱셈은 유지했다.

native 컴파일·저장과 MI readback을 통과했다. 임시 Actor의Top만 표시하고 이동을 고정한 뒤 CloudPrefabOpacity1/.5/0을 각각 별도 호출로 촬영했다. `recovered-cloud-one.png`, `recovered-cloud-half.png`, `recovered-cloud-zero.png`에서 구름 마스크가 중간값에 따라 변하고0에서 사라짐을 확인했다. 임시 Actor를 제거하고 기존 전시 화면을 복원·저장했다.

이는 원본 UV·노이즈·마스크 부분의 적용 검증이다. 구름색은 아직 기존 재현식을 사용하며 source SDFTime, native collection 갱신, view 시간 필드 대응, 깊이 상호작용과 노멀 샘플러 해석은 별도 확인 대상이다. 원본 색 계산 전체 HLSL은 오프라인 컴파일까지 마쳤으나 아직 Editor 재질로 연결하지 않았다.

LuoYi packed RGB 포팅은 최초 preflight에서 Custom 입력에 WeatherOpacity가 없음을 확인하여 생성 전에 중단했다. readback으로 신규 노드가 없음을 확인했고, 외부 WeatherOpacity 곱셈 및 기존 SkyMotion 포장과 원본값의 대응을 수정하는 중이다. 실패 스크립트를 그대로 재실행하지 않는다.

후속 대조에서 기존 SkyMotion vector 값 자체는 원본 그대로였으며, 이전 HLSL의 채널 해석이 달랐음을 확인했다. 이 인스턴스의 Motion1/2는 모두0이다. 수정한 포팅을 실행하여 원본 UV·flow vector8개를 readback하고 BlackMatte를 해제했다. WeatherOpacity는 외부 곱셈만 사용한다. 마스터 통계는 pixel539/vertex346이었고 인스턴스의 초기0 통계는 update_material_instance 후 동일539/346으로 복구했다. Native compile tool 응답은 serialization_incomplete_or_oversized여서 그 응답 자체를 성공 증거로 사용하지 않는다. 셰이더 통계와 별도 실제 렌더를 근거로 상태를 기록한다.

`luoyi-packed-after.png`에서 RGB packed 조명·B coverage 경로가 렌더되는 것을 확인했다. 중앙 수직 경계는 남아 있다. collection 입력은 직렬화된 기본값이고 LightDirection은 시험값이며, preshader opcode0x18에 대응하는 PackedSwitchWeight는1로 노출한 상태다. TOD·원본 광원 연결과 이 opcode는 후속 대상이다. 따라서 다층 하늘 전체 복원으로 간주하지 않는다.

호환 구름 적용 목록을 별도로 대조해 clouds_Base467/HHA1/clouds_Denglu12, 총480개 MI에 복구한 마스크를 적용했다. M_Clouds_build의58개 MI는 제외했고 normal sampler3개도 모두 그 제외 범위였다. 적용 전에 parent·파라미터·샘플러를 검사하고 각 MI의 scalar readback, 양수 shader instruction 통계, 저장을 확인했다. 가시성·메시·변환값은 변경하지 않았다. 상세 기록은 `recovered-cloud-mask-binding-plan.json`과 `recovered-cloud-mask-binding-result.json`이다. 이 변경에 따라149개 프리셋의 낮·밤 전수 촬영을 다시 수행한다.

후속 촬영은149개·298프레임 모두 완료했다. 경로는 verification의 `wuthering-sky-20261211-recovered-survey-000-149`와 `wuthering-sky-20261211-recovered-survey-contact`다. 고유 이미지 hash243개는 동일 화면 프리셋을 포함한 수치이며 품질 판정이 아니다. 현재 상태는 촬영 완료·재검토 대기다. 촬영 스크립트의 복원 호출이 성공하여 임시 Survey Actor를 제거하고9시의 기존 전시 화면을 저장했다. Editor PID7664는 그대로 열려 있다.

다음 진행은 새298프레임의 전체 시각 QA, 원본 M_Clouds_Flow·M_Clouds_build 및 실제 문제 MI의 추가 셰이더 분석, LuoYi의 미확정 preshader opcode와 수직 경계 조사다. 이 작업은 기존 분석 에이전트가 오프라인으로 맡고 Editor 변경은 계속 root 단일 소유자가 수행한다. 구름 원본색 HLSL의 런타임 연결, native SDF/TOD 입력, 다른 계열의 미복구 계산과 독립 실행 검증도 남아 있다.

## 후속 구현: FlowColor·CloudBuild·메시 원형 복원

이 절은 위의 대기 상태를 갱신한다. LuoYi opcode0x18은 Saturate로 확인해 `saturate(2*OpacityForSwitch*CloudPrefabOpacity-1)`을 적용했다. isolated BigShape를 고정 시간에서1/.75/.5로 촬영하여 전체/중간/비표시를 확인했다. 이전 native compile의 oversized delivery 실패는 retained job의 terminal/success/compiled/saved/known 상태를 별도로 확인한 뒤 root reconciliation으로 해제했다. 원래 실패 journal은 보존했고 컴파일을 재실행하지 않았다.

M_WW_FlowColorSky와 선형 ColorMap sampler 변형을 생성했다. 실제 shader permutation이 일치하는13개 레이어에 두 단계 flow, RGBA 혼합, UV선택·변환, horizon 및 switch 식을 적용하고 저장/readback했다. base native compile과 실제 렌더를 확인했다. 추가8개 permutation의 SphereUV, UV 이동, scatter, breath, water-buffer 조건과 M_Clouds_Flow16개는 후속 구현 대상이다.

M_Clouds_build58개는 별도 CloudBuild 재질5종으로 옮겼다. DA override를 포함해 CloudTex22종/Noise9종 및 normal sampler3개를 보존했다. HeightFog collection 기본값, 실제 WorldPosition.Z, SceneDepth 기반 DepthFade를 연결했다. 5종 native compile을 통과했고, 임시 깊이 fixture로 가까운 면/먼 면/음수 높이의 서로 다른 결과를 촬영했다. fixture를 제거하고 갤러리를 복원했다. 원본 native collection 갱신은 아직 확인하지 못했다.

GLB SourceModel과 RenderData를 대조하여 Nanite fallback이19개 메시의 삼각형을 줄였음을 발견했다. 해당 Study 메시의 Nanite를 끄고 렌더 삼각형 수를 원본 SourceModel과 동일하게 복원했다. 정점·UV 전수 검사에서 CloudCover와 SM_Skyroom_15001의 half precision 손실도 확인했다. 원본의 FullPrecisionUVs=true에 맞춰 설정을 복원한 뒤 두 메시의 정점·UV 비교를 통과했다. 36개 중 나머지2개 대형 SkyDome의 GLB 좌표 변환 오차는 별도 검토 중이다. 원본과의 normals/winding/section 동등성은 이 검사 범위가 아니다.

## Anomalies 표시 조건과 확인된 시각 결과

원본에 남아 있는 Single Building Parameters Initial BP 구현은 Color.IsValid=false이면 컴포넌트를 숨긴다. 현재 호출 대상은 native 함수이므로 같은 동작이라고 확정하지 않는다. 58개 중23개는 Color asset reference가 확인됐고35개는 native 구조체에서 미직렬화되어 기본값을 확정할 수 없었다. explicit null은0개이며 원본 component는 모두 기본 hidden이다.

35개에는 원본 hidden 기본값을 유지하는 보류 정책과 native 미확정 metadata를 적용했다. 실제 visible→hidden 변경은 FanGao와DianDaoTaBaiTian의2개뿐이고 나머지33개는 이미 숨김이었다. Color reference가 있는23개는 변경하지 않았다. material fallback texture를 구조체 Color로 간주해 표시했던 이전 선택을 수정한 것이다. manifest의 초기 enabled 값은 이전 계획의 기록이며 최신 asset 정책은 anomalies-activation-applied.json 및 BP metadata를 따른다.

FanGao의09/21시 재촬영에서 큰 흰색 면은 사라졌으나 Top의 하단 경계는 남아 있다. DianDaoTaBaiTian도09/21시 재촬영했다. 최신 결과는 verification/wuthering-sky-20261211-activation-source-030-031 및 -103-104에 있다. 전수298프레임 QA는 위 변경 전 상태이므로 최신 전체 검증으로 간주하지 않는다.

현재 Editor PID7664에서 owned asset과 갤러리 저장을 완료했다. 프로젝트 C++·MCP plugin 코드·원본 게임은 변경하지 않았다. 남은 주요 작업은 추가 Flow permutation, 원본 구름색 HLSL 연결, native SDF/TOD 입력 대응, 전체 최신 시각 QA와 독립 실행 검증이다. 전체 스카이돔 재현 완료로 선언하지 않는다.

정점·UV 검사 후속 판정: 대형 SkyDome2개는 GLB의XZY×100을 실제 float32로 저장했을 때 모든 corner 좌표가 Source/Render와 정확히 일치했다. double 계산 대비 최대0.08916/0.002352cm 차이는 float32 저장 반올림으로 판정했으며 수정하지 않았다. 따라서34개는 고정허용오차 검사(수정 후2개 포함)를 통과했고,2개는 실제float32 저장값 기준 추가 검사를 통과했다. 36개 정점·원본UV채널의 triangle-corner 비교 범위에서 미해결 불일치는 없다. 근거는 mesh-corner-mismatch-diagnosis.md/json과 mesh-corner-float32-recheck.json이다.

## FlowColor 추가13개 적용

M_WW_FlowColorSky_Extended에 local-position sphere UV와 독립 레이어 UVX 이동을 추가했다. FlowmapMid128은 기존 FlowCenter 입력에128/255로 매핑한다. 13개 source layer의 실제 shader hash/상속 자료를 대조한 flowcolor-extension-binding-plan.json을 적용했다. 이 중9개는추가5종shaderhash이고4개는직계부모shader와동일함을추가확인했다. 따라서현재FlowColor29개중26개에대응계산을적용했다.

실제texture SRGB에맞춰추가sampler변형3개를만들었으며기본확장재질포함4개모두native compile/current-resource/save를통과했다.13개MI scalar/texture readback과저장을확인했다. Source texture설정은바꾸지않았다. vectors는설정했으나이batch에서개별readback검증까지수행한것은아니다.

28/29 CiBao와41 LuoYiHongSeJiGuang을09/21시에재촬영했다.29의구면투영과41의붉은오로라형상이렌더된다.원본실행화면과의시각동등성이나시간이동속도는이정지영상만으로확정하지않는다.확인된Sphere표본은UseUV2=true와USE_Sphere_UV2=true조합이며,Tex2 UVX이동은이번활성shader에없어일반조합동등성검증범위밖이다.

남은3개는36/Cover Breath,40/Top Scatter,49/Cover packed Water이다.앞의2개는원본식/기본입력값을추출중이다. M_Clouds_Flow16개전용색helper는flow-cloud-color-named.hlsl과bindings/layer-plan으로정리했고외부View입력3개를상수로대체하지않은SM5harness컴파일을통과했다.아직UE재질연결전이다.

## FlowColor Breath·Scatter 적용

후속으로M_WW_FlowColorSky_Light와선형ColorMap변형을생성하여36/Cover의Breath,40/Top의Scatter를연결했다. MPC_WW_SourceMainLight에는원본MPC의GlobalSceneMainLightDirection/Color 직렬화default 두개를보존했으며native/TOD갱신은아직연결하지않았다. Breath는sourceBasicNoise의COLOR sampler,noise제곱,첫layeralpha,sin(time*breathSpeed*2pi) 및BreathLight를사용한다. Scatter는원본의phase제곱분모를유지하고camera-relative worldposition을연결했다.해당MI의LightScatterRange=0이므로이프리셋에서는방향항의영향이없지만일반값의엔진좌표동등성은별도검증이다.

최초creation은사전검사에서15C텍스처의실제sRGB=false가계획의추정true와다름을발견해자산생성전에중단했다. 별도읽기로material/MPC미생성과10개texture의실제설정을확인했다. 원본명시값이있는경우만동일성을강제하도록사전검사를교정하고,실제선형텍스처는설정을바꾸지않고전용sampler변형으로연결했다. 최초실패receipt를보존했다.

두master의native compile/current-resource/save 및두MI의scalar/vector/texture readback을통과했다.36/40을09·21시에촬영했다.36야간에는발광무늬가렌더되지만Top의뚜렷한하단경계가남아있다.정지촬영으로발광시간주기또는원본runtime광원동등성을확정하지않는다.현재FlowColor29개중28개에source분기수식을적용했고남은49/Cover는packed water경로다.이수치는전체스카이돔완료율이나원본화면일치율이아니다.

## M_Clouds_Flow 원본 UV·마스크·깊이·높이 적용

M_WW_CloudFlow를기존CloudLayer에서분리하고,sourcephase/UV0pan·UV1rotation/U전용tiling/flowmidpoint0.5/twophase샘플및offset.zw·xy순서를적용했다. alpha는R임계smoothstep×saturate(실제DepthFade×B)×worldZ/objectXscale높이smoothstep×Translucency이다. 기존UVhorizon은이계열에서제거했다. CloudPrefab전환은임계식내부에서만평가하고WeatherOpacity는외부배율을유지한다. RGB는기존재현식을유지하며원본색포팅완료로보고하지않는다.

ObjectScale의직접Python노드가없어최초생성은복제후중단됐다.읽기검사로추가입력없음/기존HLSL상태를확인한뒤Engine기본ObjectScale material function으로이어완료했다. FanGao pilot은vector의dict/배열표현차이로parent/scalar변경후중단됐으며,그상태를assert하고남은vector/texture설정및readback만완료했다.두실패receipt는보존했다.

FanGaoTop의native compile/save및scalar/vector/texture readback을확인했다.동일카메라의cloudflow-source-030-031에서이전뚜렷한하단경계가사라졌다.임시plane/opaque cube로depthgap15cm/1995cm를각각촬영했고,가까운경우매우희미하고먼경우구름이표시됐다.같은fixture를worldZ=-5000으로이동하면구름이완전히숨겨졌다. fixture는제거하고gallery를저장했다.근거는cloudflow-depth-near/far.png와cloudflow-height-below.png다.고정scale20에서검증했으며scale변화의수치동등성은별도다.

부모상속6개를추가적용한뒤,보류9개/7uniqueMI도ReadShaderMaps실제자료에서기본CA7F0...와13개shader hash/frequency가완전히일치함을확인했다. flow-cloud-mask-static-equivalence.json을근거로9개도적용하여16개전체에원본마스크를연결했다. ZhuiLuoLuXin Cover의09A_D가TC_NORMALMAP이어서최초전체사전검사는변경전에중단됐다.실제18개texture설정과9MI원래parent를읽고Normal sampler변형을별도로생성했다.원본texture설정은바꾸지않았다.두master모두native compile/current-resource/save를통과했다.각MI scalar/texture readback및저장도확인했다.일괄적용15개vector는설정했지만개별readback검증을추가하지않았다.

관련입력조사: View.MaterialTextureMipBias는원본sample_b bias와의미상대응할강한근거가있지만CB297광원방향과CB287desaturation의정확한현재엔진대응은미확정이다. view-uniform-input-mapping.md/json에기록했다. source15C_D의sRGB=false는TC_Masks압축설정에따른엔진동작으로확인되어이전True추정이잘못됐음을확정했다.선형sampler유지가맞다.

최신149프리셋/298프레임전수촬영을flow-restored-survey-000-149에서시작했다.완료·복원상태는해당receipt.json과실행세션을확인해야한다.현재모든스카이돔재현완료를의미하지않으며색계산/native time·TOD/물renderer입력/최신시각QA는남아있다.

최신전수촬영완료:flow-restored-survey-000-149의receipt는captured_not_yet_visually_reviewed,298captures,마지막gallery복원호출success=true다.15개접촉시트는flow-restored-contact에생성했고독립시각검토를의뢰했다.249개고유hash는중복프리셋을포함한통계이며품질점수가아니다. Editor PID7664와기존갤러리를유지했고임시fixture/survey actor제거·갤러리저장을완료했다.

## 원본 구름색 수식의 별도 재질 구현

M_WW_CloudFlow_SourceColor를생성하여원본R/G기반조명,HeightFog보간,부분번개투영/atlas/selection/desaturation수식을연결했다. CloudCard/HeightFog는기존source-named MPC를사용한다. View.MaterialTextureMipBias는현재엔진live입력이다. ReconstructionViewLightDirection은원본GlobalSceneMainLightDirection 직렬화기본값을시험입력으로노출했고,SourceViewDesaturation=0은중립프리뷰용작성값이다.이둘을원본View필드복구완료로표시하지않는다.

최초컴파일은UE재질의2개MPC제한에걸렸다.이전재질의사용하지않는Custom입력을제거하고광원시험입력을vectorparameter로분리했다.이후원시SampleBias가closest-hit shader에서지원되지않는오류를확인해Engine Common.ush의Texture2DSampleBias로교체했다.이wrapper는raster에서동일SampleBias를사용하고RT에서는엔진RayConeLOD경로를사용한다.두중간실패receipt를보존했고최종native compile/current-resource/save를통과했다(pixel393).

FanGaoTop만보이는임시Actor에원본mask/color유효값을넣고motion을고정하여cloudflow-source-color-preview.png를촬영했다.원본색수식의실제렌더는확인했으나시간대별MPC갱신이아직없으므로16프리셋의기본parent는변경하지않았다.프리뷰Actor를제거하고갤러리를복원했다.이후dirty내용은소유manifest whitelist내54개MI만저장했으며helper의reason문구가mesh rebuild로남아있지만이번dirty원인을그문구만으로확정하지않는다.

## 최신 시각 감사 결과

flow-restored-visual-audit.json/md에15접촉시트298화면전수검토와19프리셋27원본크기추가검토를기록했다.명확한경계는21/28/42/43/50/72/79/96/126/130/147에남아있다.회백색면이넓은28개는별도분류했다.43의넓은사선띠와147의하단삼각절단이우선레이어격리대상이다.30FanGao의이전경계는이번09/21화면에서식별되지않았지만시간phase가통제되지않아모든상태에서의영구해결은미검증이다.원본reference없는디지털패턴·탑실루엣·빈하늘은의도미확정으로보존했다.

## 경계 레이어 격리

boundary-isolation에43의Top/BigShape/Cover/Mountain과147의Top/BigShape/Cover,총7개고정MotionScale=0프레임을촬영했다.각호출은기존프리뷰만숨기고task-owned임시Actor에서한컴포넌트만표시했다.마지막에임시Actor를제거하고gallery복원·저장success를확인했다. calls.json에는실제mesh/material/transform로그를보존했다.

43의넓은사선띠는Cover에서단독발생했다.43BigShape는별도의수직/면경계가있으며Top/Mountain에서는동일사선띠를확인하지못했다.147의큰사각/삼각절단은BigShape에서단독발생했고Cover는구름무늬를연속표시한다.이는고정카메라·위상범위의원인레이어격리이며원본의도판정은아니다.

실제readback코드/파라미터는boundary-multilayer-current.hlsl와-current-bindings.json에있다.원본43Cover15F는Sky2비활성,Sky1+Sky3사용,Sky3Flow/RGBLighting=false이며147BigShape01D는Sky1/2Flow=false,Sky3Flow=true,UseBoundXFade=true다.기존generic경로는3층을고정가중치로합성하고flow를강제하므로source분기와다르다.원본SM5map은15F=9B47F48CFA438D299579E8C5DA873C6AE38858CA,Lau01D=ADB762BBAD4B7C401D1176C58D7559B844EEFE15로기존15A와다르며,별도13shader씩추출·분해후정확식분석중이다.현재자산에는아직이두source분기수정을적용하지않았다.

## 두 일반 RGBA permutation 적용

M_WW_MultiLayerRGBA_43과M_WW_MultiLayerRGBA_147을새로만들고각해당MI만연결했다.43은Sky1/3만합성하며flow가없다.147은3층을Sky3→Sky2→Sky1순으로over합성하고Sky3만원본flow를사용한다. sourceRGBA collection tint의alpha를포함하고,원본Yfade/직접saturate opacity gate 및147의정확한Uedge감쇠를적용했다. 기존고정층가중치/강제flow/blackmatte는새재질에없다. Viewdesaturation은중립작성값0이며runtime native연결은별도다.원본alpha분모0에서RGB0을반환하는수치보정만명시했다(현코드는alpha>0분기이므로음수alpha도0처리하지만현재확인된입력범위는비음수다).

두master의native compile/current-resource/save와두MI의scalar/vector/texture readback·저장을확인했다. sourcetexture설정은보존했고147Sky3Flow는원본Normal sampler의rawRG를사용한다. fixed MotionScale=0격리후이미지는boundary-rgba-isolation에,전체09/21h는boundary-rgba-full-043-044와-147-148에있다.147의사각외곽은원본U감쇠후부드러워졌다.43은넓은회색불투명면이가느다란밝은줄무늬로바뀌었지만띠형상의외곽은남았다.원본texture/mesh의의도여부확인없이띠를없애거나레이어를숨기지않는다.

독립오프라인HLSL및PS대조는boundary-multilayer-source.hlsl와-independent-review.md에있다.실제Editor작성은root단독으로수행했다.갤러리복원과임시Actor제거·저장을완료했다.

## 원본 날씨의 명시적 부분 오버라이드

`Blueprints/BP_WW_SourceWeatherOverrides`를 생성하고 컴파일·저장했다. 원본 날씨 DA 55개에서 override=true이고 값이 실제 직렬화된 192개 항목만 `MPC_WW_CloudCard`의 같은 이름에 적용한다. `WeatherIndex` 기본값 -1은 적용하지 않으며, 유효 인덱스 0–54는 BeginPlay 또는 `ApplySourceWeather`에서 적용한다. `SourceWeatherName`과 `LastAppliedIndex`로 적용 결과를 확인한다. 누락·미지정 값은 유지하므로 순차 선택 시 앞선 날씨 값이 남을 수 있다. 원본 네이티브 날씨 writer/TOD 블렌딩을 복원한 것으로 해석하지 않는다.

현재 프로젝트 SIE에서 55개 항목과 192개 setter를 전부 실행해 MPC 전체 값, 미지정 값 유지, MainLight 불변을 확인했다. 무효 인덱스 -1/55/1000도 값 변경이 없었다. 최초 검사는 `set_editor_property`가 결과 기록 변수를 초기화하는 동작을 고려하지 않아 실패했다. `weather-property-reset-diagnosis.json`에서 초기화가 이벤트 호출 전에 발생하는 것을 확인하고, 이벤트 호출 전후 비교로 수정한 `source-weather-runtime-verification-corrected.json`이 통과했다. 최초 실패 기록은 보존했다. 테스트 SIE를 종료하고 `WW_SourceWeather_Test`만 제거한 뒤 갤러리를 저장했다.

## 신형 MultiLayer 12개 레이어의 원본 분기 연결

114 BigShape가 147과 동일한 실제 shader hash임을 확인하여 기존 `M_WW_MultiLayerRGBA_147`에 연결했다. 이어 신규 6개 hash를 복구한 `M_WW_MultiLayerSource_15G/16B/16C/22A/28A/30A`를 만들고, 남은 8개 레이어에 원본 scalar/vector/texture를 연결했다. 28A/B/C는 동일 hash로 하나의 body를 공유한다. 신형 `M_MultiLayerSky_New`의 12개 레이어 모두에 분석한 원본 분기가 연결되었다. 구형 9개 레이어는 당시 계획에서 누락됐으며 아래 전체 범위 정정에 명시한다. 6개 신규 master의 native compile/current-resource/save와 8개 MI의 파라미터 readback·저장을 확인했다.

15G/16B의 flow 중심은 128/255, 28A/B/C는 127/255를 사용한다. 활성 레이어, UV 이동·회전 조건, RGBA over 합성, Y 경계와 opacity gate를 분기별로 유지했다. 22A는 packed RGB 조명이며 실제 basepass에서 산란에 쓰는 CameraVector를 연결했다. `LocalPosition`은 world-to-local 변환, `NormalWS`는 VertexNormalWS로 대응시켰으나 원본 보간 입력과의 수치적 동등성은 아직 검증하지 않았다. 광원 방향은 원본 MainLight 기본값을 노출한 재현 입력이며 native View/TOD 연결은 남아 있다. 중립 desaturation/selection과 WeatherOpacity는 별도로 작성한 값이다.

`remaining-multilayer-created.json`, `remaining-multilayer-applied.json`과 `multilayer-remaining-recovery.md`에 근거를 기록했다. `wuthering-sky-20261211-multilayer-source-restored-039-130`에서 변경된 7개 프리셋의 09/21시 14장을 촬영하고 접촉 시트로 검토했다. 39/43의 가는 사선 무늬는 남으며 원본 의도는 미확정이다. 119는 구름, 123/128/129는 색 구름, 127은 발광선과 구름을 표시한다. 이는 재현 화면의 관찰이며 원본 게임과의 일치 판정은 아니다. 임시 프리뷰 제거, 갤러리 복원·저장을 완료했으며 Editor PID 7664는 사용자 작업용으로 유지한다.

전체 목표는 계속 진행 중이다. 원본 TOD/native collection 갱신, CloudFlow 색 경로의 정식 연결, 49 Cover의 water 분기, 다른 경계·회백색 영역, 볼류메트릭 렌더러 대응과 독립 패키징 검증이 남아 있다.

## 13A 물 깊이 소비 경로 구현

49 `XingHaiBOSSYiJie/Cover`의 원본 13A 분기를 `M_WW_FlowColorSky_Water13A`에 구현하고 해당 MI에 연결했다. UV1, 128/255 flow 중심, 단일 RGBA 색상, 원본 Y smooth와 switch smooth를 사용한다. 물 입력은 일반 SceneDepth가 아니라 `SourcePackedWater` TextureObject로 노출했다. alpha byte 하위 4bit가 10일 때 RGB의 24/16/8bit 양자화·비트 삽입으로 deviceZ를 복원한다. 정규화 상수는 DXBC의 실제 비트 `0x33800001`을 사용한다. 무효 태그는 deviceZ=0을 현재 View의 깊이 변환에 넣는다. 물 fade를 임의로 1로 치환하지 않는다.

기본 Black 텍스처는 명시적인 무효 태그 입력이다. **원본 물 버퍼 producer는 아직 구현되지 않았다.** 따라서 이 변경은 물 깊이를 소비하는 머티리얼 경로와 원본 FlowColor 분기의 구현이며, 게임의 물/하늘 교차 효과 전체를 완성한 것이 아니다. 소스 분석·입력 계약은 `water13a-source-*`, 작성·연결 결과는 `water13a-created.json`, `water13a-applied.json`에 있다.

현재 UE 소스에서 일반 basepass의 `Parameters.SvPosition` 전달을 확인했다. 최초 PixelDepth 노드 입력은 perspective에서 동등하지만 orthographic에서 달라지므로, 최종 body는 `Parameters.SvPosition.w`를 직접 사용한다. 화면 버퍼 좌표는 `ScreenPositionToBufferUV`, 깊이 변환은 `ConvertFromDeviceZ`로 연결했다. 수정 후 native compile/current-resource/save를 통과했다. 원본 sampler filter/address와 native producer의 의미는 미확정이다.

GPU 검증에서는 실제 작성 body에서 추출한 해독·깊이·fade 계산을 float32 render target에 출력했다. 유효 태그 10/26/250, 무효 태그 9/0, 깊이 경계와 CoverOpacity를 포함한 7개 수치 검사가 통과했다. `water13a-gpu-decode.json`에 기대값과 실제 픽셀을 보존했다. 이는 producer나 전체 화면 sampling 검증을 대신하지 않는다. 첫 실행 요청은 Python 자산 삭제 안전 검사에서 실행 전에 차단됐고, 검증과 정리를 분리한 후 성공했다. 검증 머티리얼 `/Game/_MCP_Temp/WutheringSky/CubelessTests/Water13A_20261211/M_DecodeProbe`는 저장된 상태로 남겼다. 범용 native 정리 경로가 확인되지 않아 Python Force Delete나 동일 동작의 우회 삭제를 수행하지 않았다. RenderTarget GPU 자원은 해제했다.

`wuthering-sky-20261211-water13a-source-049-050`의 09/21시 두 화면에서 색상 흐름과 별 배경을 확인했다. 촬영은 raw-depth 직접 연결 직전이며, 해당 perspective의 깊이 대응은 설치 소스로 확인했다. 원본 게임 화면과의 일치는 미검증이다. 임시 프리뷰를 제거하고 갤러리를 복원·저장했다. 현재 Study 자산 1,346개를 AssetRegistry hard/soft package dependency로 점검해 MCP 및 테스트 자산 참조가 없음을 확인했다. 이 검사는 독립 cook/package/run 증거는 아니다.

## MultiLayer 전체 범위 정정과 추가 경계 격리

`multilayer-coverage-audit.json/md`에서 전체 manifest를 재대조했다. 기존 계획 생성기가 `/M_MultiLayerSky_New`만 선택해 구형 `/M_MultiLayerSky` 9개 레이어·7개 고유 MI를 누락했다. 실제 전체는 **21개 레이어·18개 고유 MI**이다. 따라서 앞선 “전체 MultiLayer 12개”라는 범위 표현은 잘못이었으며 신형 계열 12개의 구현 증거만 유효하다. 구형 9개를 전체 목표에 다시 포함했다. 기존 성공·실패 실행 기록은 보존한다.

구형 누락 대상은 35 Top/Cover, 36 Top, 37 Top/Cover, 39 Top, 124 BigShape, 126 BigShape, 127 Top이다. 126 XinHu에는 실제 DA mesh와 OverrideMaterial이 명시되어 있어 비활성·메시 부재를 이유로 제외할 수 없다. 원본 component 기본 bVisible=false와 native runtime 활성화 미확정은 별개로 유지한다.

`wuthering-sky-20261211-remaining-boundary-isolation`에 21/28/42/50/72/79/96/126/130의 후보 레이어 18개를 MotionScale=0으로 격리 촬영했다. 96 Cover에서 중앙의 수직 무늬 불연속을 단독으로 확인했고, 현재 `M_WW_SkyOcean`이 원본 shader 복구 이전에 작성한 수식임을 실제 readback으로 확인했다. `sky-ocean-current.hlsl`과 `sky-ocean-current-bindings.json`에 현재 값을 보존했다. 단일 카메라·고정 위상에서 보이지 않는 경계는 해결로 판정하지 않는다. 임시 actor를 제거하고 갤러리를 복원·저장했다. 구형 MultiLayer와 SkyOcean의 실제 shader 자료 추가 추출·대조를 진행한다.

## 구형 26B 적용 및 아직 해결되지 않은 렌더 관찰

누락된 구형 7개 MI의 shader를 추가 추출해 실제 SM5 hash 6종과 63개 asset/shader행을 확보했다. 외부 `D:/ReverseEngine/WutheringSkyTools/old-multilayer-binding-plan.json`에 DA/effective 파라미터와 원본 hash를 보존했다. 전체 source root를 suffix 필터 없이 집계한 `source-material-family-complete-inventory.json`도 작성했다. 12개 원본 master 경로를 서로 구분하며, `M_SkyOcean` 7층과 `M_SkyOceanLaunchScene` 6층도 별개다.

126 XinHu의 26B는 단일 Sky1 텍스처, UV0 U축 시간 이동, RGBA 전체에 saturate(alpha)를 다시 곱하는 분기다. Flow·Sky2/3·X fade는 없다. 실제 preshader bytes에 이전에 확인한 UE4.26 VM을 적용해 gate=`saturate(2*OpacityForSwitch-1)`와 7개 입력값을 검증했다. `M_WW_OldMultiLayer26B`를 생성하고 native compile/current-resource/save를 통과한 뒤 126 BigShape에 연결했다. scalar/vector/texture readback도 통과했다. 근거는 `old-multilayer-26b-*`에 있다. 다른 구형 8층은 아직 미적용이다.

다만 `old-multilayer-26b-isolation` 및 `old26b-directions`의 고정 MotionScale0/pitch25/yaw0·90·180·270 촬영에서 해당 무늬가 식별되지 않고 배경만 보였다. **시각적 해결로 판정하지 않는다.** MPC tint=(1,1,1,1), Switch/Prefab/Weather=1을 live로 확인했고 원본 4096×2048 PNG alpha 범위는0–245다. source RGB/alpha weighting, UV/channel, 실제 texture sampling과 화면의 관계를 추가 대조해야 한다. `old26b-empty-inspection.json`에 읽은 값을 남겼다. 임시 actor 제거 및 갤러리 복원·저장은 완료했다.

독립 시각 QA `remaining-boundary-visual-audit.json/md`는 18개 PNG를 원래 크기로 검토했다. 96 Cover, 28 Cover, 126 BigShape, 130 Top에서 경계를 관찰했고, 50 Cover는 낮은 대비로 확정 보류했다. 21/42/72/79의 이전 경계는 이번 조건에서 미재현이며 해결을 뜻하지 않는다.

SkyOcean의 실제 원본 SM5 hash `4A62EAD438FD95367D1AC0A597011231861A4949`와 17개 shader를 확보했다. `sky-ocean-source-material.hlsl/input-contract.json/uniform-map.json/analysis.md`에는 world ray의 z=500000 평면 투영, 방사형 파도, 4개 normal sample과 angle blend, mask/BaseColor/Roughness/Opacity가 전사되어 있다. 원본은 Translucent + SurfacePerPixelLighting + world-space normal이므로 Unlit 최종색으로 단순 치환하면 안 된다. 오프라인 컴파일은 통과했으나 Editor 구현은 아직 없다. 관찰한 MRT들은 opacity log/depth moments이며 13A의 tag10 packed-water producer로 확인되지 않았다.

## 26B 실제 합성 확인

`old26b-render-diagnosis.md`의 독립 원본 이미지/메시 분석에서 alpha가 지평선 가까이에 집중됨을 확인했다. pitch25 중심의 예상 alpha는 약0.00014–0.00025이며, pitch5에서는 약0.49–0.58이다. 이는 mip0 nearest 근사다. 실제 입력 확인용 `_MCP_Temp/WutheringSky/CubelessTests/Old26B_20261211/M_Inputs`를 별도로 만들었다. `old26b-input-diagnostics`와 `old26b-alpha-diagnostics`는 UV, 샘플 alpha, horizon, collection tint, 최종 alpha, gate를 각각 출력했다. 모든 해당 입력이 실제 렌더에 전달됨을 확인했으며 이 테스트 머티리얼은 Study 자산에 연결하지 않았다.

최종 원본 머티리얼로 pitch5/yaw0/MotionScale0에서 레이어 표시·숨김을 비교했다. `old26b-visible-baseline/comparison.json`에서 중앙 RGB는 표시(90,141,175), 숨김(88,169,203)이었고 RGB 최대 차이는16/30/41이었다. 따라서 레이어가 전혀 렌더되지 않는다는 가설은 기각했다. 강한 구름 무늬가 아니라 낮은 고도의 넓은 음영으로 합성되는 것을 확인했으며 원본 게임과의 시각 동일성은 여전히 미검증이다. 최초 protected CustomInput.Input 접근 실패는 읽기 단계에서 발생했고 후속 code/name만 읽은 기록을 별도로 남겼다.

## SkyOcean96 표면 재질 이식

`M_WW_SkyOcean_Source96`를 생성해 96 Cover에 연결했다. 원본 surface 식의 BaseColor/NormalWS/Emissive/Roughness/Opacity를 Custom additional outputs로 분리하고 Translucent, DefaultLit, SurfacePerPixelLighting, world-space normal 설정을 적용했다. NormalA/B는 raw RG normal sampler, Param은 linear grayscale sampler를 사용한다. 원본 파라미터를 모두 읽어 다시 확인했고 native compile/current-resource/save를 통과했다. 작성/연결 결과는 `sky-ocean-source-created.json`과 `sky-ocean-source-applied.json`에 있다. 현재 CameraWorldAnchor는 stock CameraPositionWS로 대응하며 원본 View/origin 동등성은 별도 검증 대상이다.

첫 격리 화면이 검었던 이유를 조사해 기존 갤러리에 실제 LightComponent가0개임을 확인했다. 원본 lit 재질을 Unlit로 되돌리지 않고 사용자 소유 Study 갤러리에 `WW_Gallery_KeyLight`를 추가했다. 이 광원은 명시적인 검토용 DirectionalLight,10lux,white,cast shadows=false,최종 pitch=-45/yaw=60/roll=0이다. 처음 positional Rotator가 다른 순서로 해석된 것을 readback에서 확인해 named arguments로 수정하고 재확인했다. 원본 게임 광원/TOD 복원값이 아니며 runtime 프리셋에 이 광원을 종속시키지 않았다.

`ocean-source-light-corrected/096_Cover.png`와 `ocean-surface-review-096-097`의 낮·밤 렌더에서 원본 월드 투영·노멀의 조명 반응을 확인했다. 검은 영역과 큰 회색 반사가 남아 있으며 원본 조명·반사·fog 환경은 복원되지 않았다. 이전 중앙 seam 제거 또는 원본 외관 일치를 완료했다고 판정하지 않는다. `ocean-source-lit-096-097`은 광원 추가 전 촬영이므로 최신 결과와 혼동하지 않는다. 임시 Actor 제거, 갤러리 복원·저장을 완료했다. 검토용 광원은 갤러리에 저장하여 사용자가 lit 결과를 볼 수 있게 유지한다.

## SkyOcean7층 확장과 구형07G 적용

`ocean-source-authoring-review.md`의 독립 검토는 문자열 변환, 5개 surface 출력, normal decode에서 직접 오류를 발견하지 못했다. `two_sided=True`는 원본 직렬화 근거가 확인되지 않은 추가 raster 설정이며, CameraPositionWS의 원본 CB67 symbol 대응도 미확정이다. 이 한계를 실제 master의 `WWReviewLimits` 메타데이터에 추가했다.

`ocean-source-compatible-plan.json`으로 나머지6층(84/93/94/95/97/98)을 대조했다. 5층은96과 실제 SM5 hash 및17개 shader frequency/hash쌍이 같고,84는 자체 resource/static permutation 없이 직접 M_SkyOcean을 상속한다. import된 NormalA/B가 Normal sampler, Param이 linear grayscale인 것을 live 사전검사했다. source scalar/vector/texture를 적용하고 모두 readback·저장했다. 정확한 `M_SkyOcean` 계열7층에 원본 표면 수식이 연결됐다. 별도 `M_SkyOceanLaunchScene`6층은 아직 미분석이다. 낮·밤12장과 접촉 시트는 `ocean-compatible-084-099`/`ocean-compatible-contacts`에 있다. 95의 주황색과94/98의 회색 반사,93/97의 회색 덮임 등을 관찰했으며 원본 환경 동일성은 판정하지 않는다.

구형07G의 named body를 `M_WW_OldMultiLayer07G`로 작성하고35/37 Cover 두층에 연결했다. 원본은Sky1/3만 flow를 사용하고Sky2는plain sample이다. RGBA전체를 `C1*saturate(C1.a)`에서 시작해C2/C3의saturate(alpha)로순차lerp한다. 정규화된alpha-over로바꾸지않았다. sourceDXBC 실제float32 midpoint `0.49803900718688965`를 보존하고 live code에서도 확인했다. native compile/current-resource/save와 두MI의scalar/vector/texture readback이 통과했다. `old07g-source-035-038`의낮·밤4장에서구름·색띠·고리무늬를확인하고gallery를복원했다. 이제신형12층+구형26B1층+07G2층,총15/21층에분석한분기를연결했으며나머지구형6층(4packed hash)은미적용이다.

MilkyWay 계열도정확root로전수조사했다. `milkyway-source-binding-plan.json/md`에17층·16MI,실제SM5 3그룹과고유VS2/PS6을보존했다. 자체resource없는3MI는직접parent상속으로별도표시했다. 수식분석은진행중이며아직Editor에새원본분기를적용하지않았다. 이계열의원본낮/밤alpha는별도View/TOD입력에의존하므로현재고정별점근사식과동일하다고보지않는다.


## MilkyWay17층 원본 material core 적용

3개 실제SM5 그룹의 HLSL을 M_WW_MilkyWay_Source0805/5505/C90A로 작성하고, 가져온 텍스처의 Color/LinearColor/LinearGrayscale 차이를 위한8개 sampler 변형을 생성했다. 전체17레이어를 실제hash에 맞춰 연결했으며 source scalar/vector/texture readback, native current-resource compile/save가 통과했다. fixed T_Stars와 StarTex mask를 구분하고, 원본 왜곡B가중/flow/UV선택/별점pow/alpha gate를 유지했다. TODTime은 원본native writer 복원이 아니라 기존 MPC_WW_Sky.TimeOfDay를 사용하는 명시적 adapter다. SunDir는 원본직렬화vector를 유지하며 자동광원대체하지 않았다. 이 때문에원본기본값z0인MI는alpha0이가능하다. MotionScale/CloudPrefabOpacity/WeatherOpacity/two-sided raster는작성된제어확장이다.

milkyway-source-004-134의낮/밤30장을확보하고gallery임시actor제거/복원/저장을완료했다. 41/42와131/132에서오로라,49에서별무늬가표시되는것을확인했다. 4의곡선경계와119의삼각경계는남아있으며이촬영만으로원인/원본일치를판정하지않았다. fullframe전체시각검토와nativeSunDir/TOD writer,원본게임화면대조는미완료다. 수식에대한독립검토를요청했다.


## MountainFog와 구형 packed MultiLayer 적용

MountainSkyWithFog 계열의 07B/16D 두 원본 분기를 `M_WW_MountainFog_Source07B/16D`로 작성하고 9개 레이어에 연결했다. native compile/current-resource/save와 source scalar/vector/texture 재조회가 통과했다. 전체 프리셋 낮·밤 18장(`mountain-fog-source-035-130`)과 두 분기의 격리 렌더를 확보했다.

격리 화면에서 산이 보이지 않아 실제 컬렉션을 읽었다. 원본 직렬화 기본값과 현재 world 값 모두 `MountainColor=(1,1,1,0)`, `MountainFogColor=(0,0,0,0)`였다. source alpha는 MountainColor.a를 곱하므로 0이 된다. 임시 검증에서 MountainColor.a만 1로 바꾼 `mountain-fog-explicit-alpha`의 35에서는 위쪽 바위와 지평선 지형, 39에서는 넓은 회색 띠가 실제 합성됐다. 이 테스트 값은 저장하지 않았으며 world 값과 갤러리를 원복하고 재조회했다. 원본 native 활성화 writer는 아직 복원하지 않았다. 최초 조회의 Python 클래스명 KismetMaterialLibrary 오류는 읽기 단계에서 발생했으며, 노출된 MaterialLibrary 이름으로 수정한 별도 receipt가 있다.

구형 MultiLayer의 남은 07EH/16A/24A/30B 네 분기를 생성해 6개 레이어에 연결했다. source DXBC literal과 register 연산 순서, named MPC 입력을 보존했다. `old-multilayer-remaining-normal-proof.md`는 원본 VS의 tangent-buffer +1 입력이 TangentZ이며 별도 normalize가 없음을 확인한다. 현재 master는 직접 VertexNormalWS를 사용한다. 실제 generated shader의 vertex-factory 경로와 imported mesh normal 동등성은 아직 별도 검사하지 않았다. `ReconstructionViewLightDirection`은 source MainLight 직렬화 기본값을 초기값으로 쓰는 명시적 재작성 입력이며 원본 View atmospheric light writer를 복구한 것은 아니다.

6개 MI의 source 파라미터 재조회와 native compile/save가 통과했다. `old-packed-source-035-128`의 12장에서 35/36/37의 구름, 39의 고리와 구름, 124의 넓은 밝은 덮임, 127의 주황색 선 패턴을 확인했다. 이제 정확한 구형9+신형12, MultiLayer 전체21개 레이어에 분석한 원본 material core 분기가 연결됐다. 원본 시간대 환경 및 화면 동일성이 완료됐다는 뜻은 아니다.

`mountain-fog-packed-independent-review.md`의 독립 오프라인 검토는 두 작성기의 수식 변환, MPC RGBA/alpha, VertexNormalWS 연결에서 오류를 발견하지 못했고 15개 레이어·159개 source binding 불일치가 0건이었다. Editor 재실행 검토는 아니었다.

## 다음 작업

OceanLaunch 6개 레이어와 XWY 1개 레이어의 원본 분석 및 이름 기반 HLSL이 준비됐다. `ocean-launch-material.hlsl`은 표면 출력과 SourceView293ColorUnknown/SourceViewAnchor67 등의 미확정 외부 입력을 구분한다. `xwy-material.hlsl`은 고정 T_WindNoise_M, 회전, dissolve, XWY_DomeColorTint를 포함한다. 두 body 모두 독립 SM5 컴파일만 통과했고 Editor 적용은 아직 하지 않았다. MilkyWay 작성기의 독립 검토와 literal 실제 bits 확인도 진행 중이다. 현재 Editor PID7664는 갤러리로 복원됐으며 PIE/SIE와 임시 검증 Actor는 없다.

마지막 저장 상태에서 Study 1366개 자산의 등록된 hard/soft package 의존성을 다시 순회했다. MCP·Toolset·임시 검증 자산 참조는 없었고 dirty map/content도 없었다. 패키징 실행 검증은 하지 않았다. OceanLaunch/XWY의 HLSL은 6자리 disassembly 상수와 실제 DXBC bits의 차이를 추가 대조 중이므로 아직 Editor에 적용하지 않는다. MilkyWay literal/작성기 독립 검토도 별도 followup 작업으로 진행 중이다.


## XWY와 MilkyWay 상수 교정

사용자는 필요한 API/C++이 없으면 MCP 플러그인을 보완하면서 진행하라고 명시했다. 정확한 동작을 기존 도구로 만들 수 없는 경우 플러그인의 에디터 기능을 수정하며, 이를 피하려고 임의 동작으로 바꾸지 않는다. 프로젝트 runtime C++ 경계는 그대로 유지한다.

MilkyWay 독립 검토에서 flow 중심값이 원본 DXBC와 미세하게 다른 것을 확인했다. 5505는 `0.50196099281311035`, C90A는 `0.49803900718688965`이다. 실제 기본/샘플러 변형 master 6개를 교정하고 code readback·native compile/save를 통과했다. `milkyway-source-equations-authoring-review.md`는 17개 레이어 binding, float4, FixedStars, alpha 변환 오류를 발견하지 못했다. 원본 TODTime 기본값은 0이며 현재 TimeOfDay adapter와는 구분한다.

`M_WW_XWY_Source`와 원본 직렬화 기본값을 가진 `MPC_WW_GlobalSkyEffects`를 생성하고 index99 XuanWo Cover에 연결했다. source body의 실제 DXBC bits는 `xwy-literal-proof.json`으로 대조했다. 고정 T_WindNoise_M, 흐름, source refinement, .25rad/sec top 회전, dissolve 및 XWY_DomeColorTint를 반영했다. 원본 source Color/Primitive/View 후처리와 native MPC writer는 아직 별도 미복원 범위다.

최초 생성은 존재하지 않는 Python `MaterialExpressionObjectScale` 이름 때문에 중단됐다. 현재 상태를 조회해 입력 노드27개와 저장된 MPC, 미저장 master가 있음을 확인했다. 원본에도 참조된 표준 Engine ObjectScale material function을 정식 MaterialFunctionCall로 연결해 이어서 완성했다. 독립 표현식 클래스를 새로 만들거나 임의 scale 계산을 넣지 않았다. 함수 조회 과정의 `get_material_expressions(MaterialFunction)` 타입 오류도 읽기 단계의 실패로 기록했고, 수정한 조회 receipt를 별도로 보존했다. 이 경우 필요한 기능이 기존 엔진 API에 있어서 플러그인 C++ 수정은 발생하지 않았다.

native compile/current-resource/save와 index99 MI scalar/vector/texture 재조회가 통과했다. `xwy-source-099-100` 낮·밤 렌더, `xwy-top-isolation/099_Cover.png` pitch80/MotionScale0 화면에서 소용돌이 형태를 확인했다. 임시 Actor를 제거하고 갤러리와 시간 입력을 복원·저장했다. 원본 게임 최종 화면과의 일치는 아직 판정하지 않는다.

OceanLaunch의 정확한 literal 교정 HLSL도 준비됐다. source View[293].xyz의 의미를 추가 조사 중이며 아직 Editor에 적용하지 않았다. 일반 M_Clouds 480개 레이어의 기존 근사 RGB를 원본으로 바꾸기 위한 source core 분석과 MountainColor/MilkyWay SunDir의 native 활성화 입력 분석을 병행 중이다.


## 사용자 지시에 따른 작업 재개

사용자가 계속 진행을 지시했다. PID7664의 현재 프로젝트/갤러리를 실제 MCP로 확인했다. Study 자산1368개, dirty map/content 없음, 등록된 의존성의 MCP/임시 검증 자산 참조 없음이 확인됐다. OceanLaunch의 Editor 구현 계획을 ocean-launch-editor-implementation-plan.json으로 정리했다. 일반 구름 basepass 수식, native 활성화 입력, OceanLaunch 좌표 adapter 분석을 기존 담당자에게 재개 요청했다. 전체 재현은 계속 미완료 상태다.

OceanLaunch의 source surface를 M_WW_OceanLaunch_SourceCandidate로 작성했다. 카메라 위치, source camera vector, 화면 pixelY/rect/inverseHeight를 adapter 계약에 맞춰 연결했다. native compile/current-resource/save가 통과했다. SourceView293ColorUnknown은 공급자 미확정이며 진단 초기값0으로 명시했다. 아직 프리셋에 연결하지 않았다. 결과는 ocean-launch-candidate-created.json에 있다.

OceanLaunch candidate를 index52/83의 임시 Cover에만 연결해 렌더했다. MotionScale0, pitch25에서 밝은 표면과 지평선 페이드가 관찰됐다. SourceView293ColorUnknown을 진단값(10,0,0)으로 변경한 별도 촬영에서 아래쪽 분홍색 변화가 관찰됐다. ocean-launch-color-input-render-proof.json에 이미지 차이를 기록했다. 이 값은 원본 공급값으로 주장하지 않으며 preset/asset 기본값을 변경하지 않았다. 각 촬영 뒤 임시 Actor 제거와 갤러리 복원·저장을 마쳤다. 원본 View 색 공급자는 여전히 미확정이다. M_Clouds 실제 480층의 원본 파라미터/DA override/분기별 적용 계획 작성은 진행 중이다.

M_Clouds 480층의 실제 MI 및 source core가 소비하는 Noise/CloudMask/ThunderTexture/PartialThunderNoiseTexture를 에디터에서 읽었다. 고유 Texture2D66개가 모두 로드됐고 압축/sRGB/sampler를 mclouds-layer-inputs-live.json에 기록했다. 최초 검사는 사용하지 않는 GodRayRamp CurveAtlas까지Texture2D로검사해실패했으나 실제4종입력으로수정한읽기검사는통과했다. no-water12층은52/58/61/62/63/83의Top/BigShape다. source master작성과원본MountainWeather3DA adapter준비가진행중이다.


## Mountain Weather 선택 적용 구현

`BP_WW_SourceMountainWeatherOverrides`를 생성했다. 원본 Weather DA 세 개의 SHA256과 override=true, RGBA 여섯 값을 검증한 뒤 표준 Blueprint setter로 연결했다. WeatherIndex=-1이 기본값이며 유효 선택은0..2다. ApplySourceMountainWeather 또는 BeginPlay가 선택값을 적용한다. 원본 native 보간 및 지역 우선순위의 복원은 아직 남아 있고 이 자산은 명시적인 DA 선택 적용 기능이다.

실제 기존 Editor의 SIE에서 세 선택의 MountainColor/MountainFogColor 여섯 값을 모두 재조회했다. 미지정 컬렉션 항목과 MainLight 보존, 기본 -1 무적용, invalid [-1,3,1000] 무적용을 확인했다. source-mountain-weather-runtime-verification.json과 source-mountain-weather-runtime.json receipt가 근거다. 시뮬레이션 종료 후 WW_SourceMountainWeather_Test를 제거하고 갤러리를 저장했다. 현재 검증용 PIE/SIE는 없다.


## M_Clouds 물 입력 없는12층 적용

`M_WW_Clouds_SourceNoWater`를 생성하고 native compile/current-resource/save를 통과했다. 작성기에는 Engine Texture2DSampleBias wrapper 치환을 추가했다. source RGB와 mask, SceneDepth/raw SvPosition.w/world-height basepass alpha를 연결하고 CloudCard/HeightFog 두 MPC를 사용한다. View297 방향(초기0,0,-1)과 View287 desaturation(초기0)은 재작성 외부 입력이며 원본 native 공급값 동등성은 미확정이다.

52/58/61/62/63/83의 Top/BigShape 12개 MI를 연결해 원본 MI/DA scalar/vector/texture를 재조회하고 저장했다. `mclouds-no-water-applied.json`이 연결 기록이다. `mclouds-no-water-052-084`에 낮·밤12장을 촬영했다. 다른 레이어의 영향을 분리한 `mclouds-no-water-isolation`에서는52/83 Top·BigShape 네 장을 확보했다. 52 Top의 넓고 뭉친 구름 띠, BigShape의 뚜렷한 사선 경계가 관찰됐다. 표시 자체는 확인됐으나 이 경계 및 원본 외관 동등성은 추가 검증이 필요하다. 모든 촬영 뒤 임시 Actor를 제거하고 갤러리를 복원·저장했다. water468층은 아직 기존 master이며 다음 작성안을 준비 중이다.


## M_Clouds 물 깊이 분기 468층 적용

실제 텍스처 샘플러 조합 다섯 가지에 맞춘 M_WW_Clouds_SourceWater master 5개를 생성하고 native compile/current-resource/save를 통과했다. 원본 MI/DA 파라미터를 468개 MI에 적용해 scalar/vector/texture 값을 재조회하고 저장했다. mclouds-water-applied.json에 전체 결과가 있다. 앞서 적용한 no-water 12층을 합쳐 일반 M_Clouds 480층의 source core 연결을 마쳤다.

원본 763010의 RGB24/alpha tag10 물 깊이 decoder와 raw SvPosition.w alpha를 연결했다. SourcePackedWater는 EngineBlack으로 명시되며 invalid tag→deviceZ0→현재 View 선형화를 수행한다. 원본 물 버퍼 생산부와 실제 sampler 상태는 미복원이며, 외부 입력 없이 물 교차 동작까지 완료했다고 주장하지 않는다. View297 방향과 View287 desaturation의 native 공급도 남아 있다.

대표 7프리셋 낮·밤14장 및 샘플러별 분리5장을 촬영했다. 0 Top의 구름, 12 Top의 얇은 띠, 26 Top의 밝은 전면, 40 BigShape의 넓은 띠가 관찰됐다. 0 BigShape는 이 시점/각도에서 눈에 띄는 구름이 없었다. 원본 최종 외관 동등성은 미판정이다. 분리 촬영 뒤 임시 Actor를 제거하고 갤러리를 복원·저장했다. 149프리셋 전체 촬영을 이어간다.

52 BigShape 사선 경계 분석은 원본 메시의 열린 U≈1 측면 투영과 일치했다. 기존 168tri/UV0 대조에서도 손실이 없었다. 원본 ImportedSize4096²와 별개로 실제 cooked mip 및 추출 PNG는2048²다. 현재 상주 mip는 미확인이고 경계를 임의 수정하지 않았다.


## 구름 텍스처 상주 해상도 수정

UE ListTextures의 실제 조회에서 52번 T_CloudAtlas_TianCheng_D_Mask는 Max2048²인데 Current64²였다. 임시 Top에 표준 ForceMipStreaming을 설정한 뒤 Current2048²와 뚜렷한 구름 형태를 확인했다. 첫 임시 실험은 컴포넌트 property 쓰기에 따른 Blueprint 재구성으로 visibility가 바뀌어 잘못된 Cover 화면을 촬영했다. 재구성 뒤 컴포넌트를 다시 조회하고 visibility/MID를 설정하는 수정 실험은 통과했다. 세 결과는 mip-probe / mip-forced-probe / mip-forced-stable-probe로 모두 보존했다.

149개 Blueprint의 StaticMeshComponent654개에 ForceMipStreaming=true를 적용하고 재조회·compile·save했다(sky-force-mip-applied.json). 엔진 표준 컴포넌트 설정이며 원본 native streaming 정책의 복원이라고 주장하지 않는다. 해당 컴포넌트 레벨이 로드된 동안 텍스처 상주 메모리가 증가한다. 개별 텍스처의 전역 NeverStream/강제상주 flag는 바꾸지 않았다. 전체298장 기존 촬영은 이 수정 전 결과이므로 최종 외관 판정에 그대로 쓰면 안 된다.

## 원본 TOD11종 명시 선택 적용

BP_WW_SourceTODOverrides를 생성하고 compile/save했다. TODConfigIndex=-1 기본값, 0..10 유효 선택, ApplySourceTOD 수동 이벤트만 있다. 원본11DA의 override=true인43개CloudCard값을 검증해 보존했으며 BeginPlay/Tick/ConstructionScript 자동적용은 없다. 기존55WeatherIndex와 원본 참조가 일치하지 않아 별도 인덱스를 사용한다.

SIE에서11선택 전체43값, 미지정MPC값 보존, main-light 보존, 기본-1 및 invalid[-1,11,1000] 무적용을 통과했다(source-tod-runtime-verification.json). 최초시작은 Blueprint재컴파일로갤러리가dirty여서 preflight단계에서중단됐다. 실제상태를조회해테스트Actor부재를확인하고owned갤러리만저장한뒤새receipt로시작했다. SIE종료/테스트Actor제거/갤러리저장을마쳤다. Native 시간보간·지역우선순위·다른atmosphere/light/fog설정은아직미복원이며 기존SourceWeather와같은MPC항목은마지막명시호출이적용된다.


## 재현용 연속 TOD Cycle

사용자에게 원본 방식과 구분해 설명한 후, BP_WW_SourceTODCycle과 CurveFloat13개/312키를 구현했다. 원본12구간 안에서는 DA값을 유지하고 공백만 선형으로 연결한다. 원본 native 보간을 복원한 것은 아니다. 기본 Enabled=false이며 기존 MPC_WW_Sky.TimeOfDay를 읽기만 한다. CloudCard BaseColor/DarkColor/LightColor RGBA를 쓰고, AtmoLightScale의 미확정 열린 구간6.01<h<8.0은 쓰지 않는다.

실제 SIE에서51시각,13출력 및 미지정값 보존, 자정/음수/24초과 순환, 실제Tick6.6h, Atmo보존, DisabledTick 무적용을 통과했다. source-tod-cycle-runtime-verification.json이 최종 근거다. Enabled=true 상태로 처음 BeginPlay에 진입하는 별도 spawn 검사는 하지 않았다. 테스트 Actor와 SIE는 종료·제거했고 갤러리는 저장했다.

작성 도중 GetScalarParameterValue의 동명 검색 결과가 둘이라 중단됐다. 기존13곡선과 부분12노드를 재사용하고 정확한 MaterialLibrary 클래스 경로를 지정했다. 부분 그래프 비교에서 일시적 Python PinID wrapper주소까지 비교한 검사 오류와 이전 imported module cache 때문에 두 차례 읽기 단계에서 중단된 기록도 보존했다. 주소를 제외한 연결 동일성을 확인하고 모듈을 다시 로드해 이어 작성했다. 첫 SIE 검사에서 시간0 고정이 드러나 GetScalarParameterValue의 execute/then 연결 누락을 수정했다. 수정 뒤 전체51사례와 실제Tick이 통과했다. 원본 생성기도 같은 수정을 반영했다.


## CloudFlow 색상 연결과 TOD Ambient 확장

CloudFlow16층의 SourceColor 연결·전체 parameter readback·저장을 완료했다(flow-source-color-applied.json). 최초 연결은 사전 검사에서 Rotation/UVSelect/Tiling 이름 불일치로 중단됐고 자산 변경은 없었다. 실제 Custom 입력이 각각 CloudRotation/UV1UV2/UVTiling scalar에 직접 연결됐음을 검사한 후 mapped 스크립트로 적용했다. 원본 계획 값은 보존했다.

T_Com3_Sky_09A_D는 원본 DXT1의 B=1 채널을 Normal 압축이 없애던 결함을 수정했다. TC_DEFAULT로 바꾸고 sRGB=false는 기존값을 유지했다(원본 sRGB 동등성 미확인). 기존 Normal_Linear master sampler도 LinearColor로 수정했으며 native compile/save 성공했다. 수정 후 ListTextures 실제 로그는 PF_DXT1, Max/Current4096²다. CloudFlow13프리셋26장의 낮/밤 촬영을 완료했고 flow-review.png를 검토했다. 30/35/36/37 등의 구름 구조,130의 유동 무늬가 보이며 51은 옅은 전면 구름이다. 114의 카드 경계는 여전히 보인다. 원본 게임 화면과의 시각 일치는 미검증이다.

TOD Cycle에 원본 HorizonColor를 CloudCard AmbientColor로 전달하는 명시적 legacy adapter4곡선을 더했다. 총17곡선408키이며 51시각·실제Tick·비활성 보존 검증을 통과했다. 6시각 촬영에서 새벽/낮/석양/밤 색상 변화를 확인했다. 원본 native 보간 복원은 아니다. 갤러리에 자동 적용 actor를 아직 배치하지 않았다.

## MCP 대용량 머티리얼 결과 전달 수정

owned plugin Python material_delivery.project_for_delivery와 material_compilation의 전달 경로를 수정했다. 16MiB 응답 제한을 넘긴 결과에서 중복 raw JSON 두 필드만 전송용 사본에서 생략하고 원본 journal과 typed 결과는 유지한다. acknowledge_finalized_material_delivery_failure는 완료·저장까지 끝났으나 응답 전달만 실패한 정확한 작업을 SHA/상태 검증 후 확인 처리한다. 원래 실패한 컴파일은 재실행하지 않았다. 새 소유 fixture에서 실제 MCP compile/save와 축약 응답 성공을 확인했다. 호스트 회귀 검사17개 및 별도 검토를 통과했다. Python 변경이므로 C++ 빌드/Editor 재시작은 수행하지 않았다.

최신 post-flow-source-rgb-audit.json: Study 자산1395개, Blueprint157/Material64/MI688/CurveFloat69. World/Blueprint의1198개 package 의존 경로에서 MCP/Toolset/임시 fixture 참조가 없었다. 패키징 실행은 미검증이다. 테스트 actor 제거, SIE 종료, 갤러리 저장 상태이며 기존 Editor PID7664를 유지했다. 전체 재현은 아직 진행 중이다.


## 다층 하늘 날씨7값 및 갤러리 TOD 통합

기존 BP_WW_SourceWeatherOverrides의 WeatherIndex26/27/29에 원본 명시 SkyLayer1/2/3BaseColor RGBA7값을 추가했다. 기존192개 setter와 그래프·literal·기본-1을 보존했다. 원본 패키지/SHA/override/value와 실제 MPC parameter를 사전 검사했다. 실제SIE에서55선택 전체199값, 미언급 값 유지, 잘못된 인덱스 무적용, main-light 보존을 통과했다(source-weather-multilayer-runtime-verification.json). index27 Layer3는 값 미확정으로 여전히 쓰지 않는다. Aurora는 기존55개에 일치 패키지가 없어 별도 인덱스를 추가하지 않았다. Native setter나 보간 복원이 아니라 원본값 직접 적용 adapter다. 테스트actor 제거/SIE종료/저장까지 완료했다.

L_WW_SkyGallery에 WW_SourceTODCycle을 Enabled=true인 레벨 인스턴스로 배치했다. Blueprint 클래스 기본값은 false를 유지한다. 기존 WW_SkyController의 시간 MPC를 읽으며 시간은 쓰지 않는다. 실제 Simulate에서 별도 수동 적용 없이09시17채널을 확인하고, 기존 SkyController.TimeOfDay를21로 바꾼 다음 실제Tick의17채널 일치를 확인했다. SIE종료 후 Editor09시로 복귀·적용·저장했다. 따라서 앞선 '갤러리 미배치' 기록은 이 단계에서 해소됐다. 원본 native 보간 미복원 상태는 유지된다. 수동 SourceWeather/TODOverride를 함께 쓰면 동일항목은 마지막 writer가 이기므로, 수동 날씨색 검토 시 WW_SourceTODCycle.Enabled를 꺼야 한다.


## Ocean 표면 설정과 인스턴스 리소스 복구

OceanLaunch 후보에서 live graph의 absolute WorldPosition/CameraPositionWS/UV0/Time(ignore_pause=false), Custom의SvPosition/ViewRect/ViewSize/camera-relative vector/mip bias 연결을 대조했다. ocean-launch-live-adapter-contract-check.json에 통과 근거를 보존했다. 원본 CB293 공급자와 원본 픽셀 동일성은 여전히 미확정이다.

원본 serialized property와 UE5.8 Material.cpp3162/4512 변환 코드를 대조해 OceanLaunch 후보의 TranslucencyPass=BeforeDOF, compute_fog_per_pixel=true, cast_ray_traced_shadows=false, float_precision_mode=Full을 수정했다. 실제7층에 사용되는 M_WW_SkyOcean_Source96은 원본에 명시된 BeforeDOF/그림자false/Full만 수정했다(픽셀안개는 source에명시되지않아변경하지않음). 두 생성기에도 반영했고 native compile/save를 통과했다. ray-tracing custom source 기능과 raster two-sided의 동등성은 별개로 미검증이다.

초기7프리셋14장 재촬영에서 Ocean이 사라졌으나, 동일기하에BeforeDOF/AfterDOF master를격리비교하면둘다렌더됐다. 따라서 패스 충돌이라는 최초가설은 기각했다. 실제MI들은 pixel shader instruction0인데 master는1948이었다.7개에update_material_instance후모두1948로복구됐고저장했다. 재촬영14장을마쳤으며96화면에서검은하늘바다와밝은반사무늬가다시보였다. 최초refresh는기존compatibility목록6개만읽어사전길이검사에서중단됐고, 별도96적용기록을합쳐7개로검증한뒤수행했다. 실패receipt는유지했다.

전체651개프리셋MI추가검사에서NoWater/FlowColor/MilkyWay/Mountains계열23개의pixel리소스0이추가발견됐다. 각부모를확인한뒤표준update_material_instance로갱신·양수리소스확인·저장했다. preset-material-resource-refresh.json과후속전체검사에기록했다. 향후master graph/render-property수정뒤에는자식MI리소스도검증해야한다. 이검사는원본시각일치증거가아니다.

새비교fixture는/Game/_MCP_Temp/WutheringSky/CubelessTests/OceanPass20261211/M_AfterDOF에만남겼고Study자산에참조시키지않았다. 임시actor는제거하고갤러리09시를복구했다.


## 전체 계열의 명시적 렌더 속성 복원

cloud-build-manifest의 원본 Material/MI 상속 체인과 현재651개MI의 부모를 연결했다.51개master 모두 단일한 원본 명시 속성 조합으로 묶였고, 원본JSON SHA를 검증했다(renderer-source-properties-by-master.json). 원본에 없는 속성은 기본값을 추정해 추가하지 않았다.

49개master의87속성(주로 BeforeDOF, Full precision, ray-traced shadow false)을 수정하고637개자식MI를갱신·컴파일리소스확인·저장했다(renderer-properties-applied.json). 이후51master재조회에서 이확정항목의잔여차이는0이며651개MI의pixel리소스0도0개다. 이는Python MaterialEditingLibrary 재컴파일/통계·저장 검사이며 이번49개전체에native compile tool을별도로실행한것은아니다.

KuroSceneTranslucency 오버라이드가 있는 HeiHaiAnUP BigShape와 DA_DianDaoTaLiuXin BigShape 때문에 SourceWater_4c881b06 및 MilkyWay_Source0805_LCC 두공유master의패스변경은제외했다. 해당custom경로와표준pass의동등성은미확정이다. 나머지확정속성은반영했다. 이예외를전체원본렌더상태복원완료로해석하면안된다.

명시 bOverride_BlendMode가 있는74개인스턴스를추가검사했다. 최초문자열검사는대소문자차이로정상값도불일치라판정했으므로enum동등비교로교정했다. 실제차이는 Additive가Translucent로남은16개다. 기존base_property_overrides 구조의두blend필드만수정하고16개리소스/저장을확인했다(source-additive-blend-applied.json). 최초적용은대상수를13으로잘못예상해사전길이검사에서중단됐으며mutation전이었다. 전체기록16개를확인한후새receipt로적용했다.

재생성시 기존개별생성기뿐아니라 source render properties의대조·적용과source blend override 단계를마지막에수행해야한다. 무조건기존receipt를재실행하지말고새현재상태검사로계획을생성한다. 모든원본render queue 및custom Kuro renderer정책은아직표준엔진으로완전히대응되지않았다.


전체149프리셋의09/21시298장 재촬영과15개 contact sheet 검토를 완료했다(source-render-all-000-149, source-render-all-contact).260개 고유 이미지이며, 이는 원본 게임과의 비교 검증이 아니다.004의 어두운 은하 카드 경계는 이 시점의 화면에서 사라졌고,022의 별과041/042의 오로라는 배경 위로 합성된다.065/079/114의 카드 경계와019/066의 수평선 이음새는 남아 있다.136~146은 현재 촬영에서 배경만 보이므로 원본 직렬화 설정과 런타임 날씨 연결을 추가 대조해야 한다. 마지막 혼합 모드 재검사74항목의 불일치는0개다. 촬영 임시 액터를 제거하고09시 갤러리를 저장했다.

네이티브 입력 조사에 앞서 REA 연결 능력을 조회했다. 현재 연결 서버는 Ghidra 설치 경로와 Windows native addon manifest가 없고 IDA 연결도 설정되지 않아 native function 분석을 제공하지 못한다. rea-native-provider-availability.json에 정확한 상태를 기록했다. 게임을 열거나 실행하지 않았고 설치·환경 설정도 변경하지 않았다. 이는 Study 작성 전체가 막혔다는 뜻은 아니며, 원본 custom View 입력을 함수 수준에서 조사하려면 정식 분석 제공자 연결을 준비해야 한다.


## 2026-12-12 빈 프리셋 조사와 컴포넌트 설정 보완

ReadScriptData를 켠 BP_Cloud_XuanWo/BP_Cloud_Anomalies/BP_Cloud_None의 새 추출본을 조사했다. blank-prefab-bytecode-review.json에 세 파일 SHA와 함수 참조를 기록했다. XuanWo는 부모 Tick/BeginPlay를 호출하고 Active/Hidden에는 false를 전달한다. 자식에서 별도 머티리얼을 지정하거나 메시 컴포넌트를 덮어쓰는 근거는 없다. None에는 Top/BigShape/Cover/Mountain의 명시적 null mesh가 있다. Anomalies ConstructionScript는 DMI를 생성해 배열에 등록하지만 Color fallback을 공급하지 않는다. 원본 native 부모의 실제 동작은 이 관찰로 확정하지 않는다.

blank-preset-source-review.json에 초기 manifest 기준23개 프리셋의 원본 Properties/SHA를 기록했다. 현재 visibility와 초기 manifest는 다르므로 이 목록을 현재23개 모두 빈 화면이라는 증거로 사용하지 않는다.136~146은 개별 Properties가 없고,101의 XuanWo 클래스만으로99에 명시된 XWY 머티리얼을 사용할 근거는 없다. 해당 프리셋을 임의로 활성화하거나 효과를 추가하지 않았다.

현재 Editor의654개컴포넌트에서 원본에 명시된 CastShadow/bGenerateOverlapEvents/TranslucencySortPriority/bReceiveMobileCSMShadows 총1962항목을 대조했다. Mountain149개의 bReceiveMobileCSMShadows만 source=false/live=true였다. apply_source_mobile_csm_flags.py로149개를false로 수정하고 Blueprint compile 호출·재조회·저장했다. 생성기 author_cloud_presets.py에도 해당 명시 속성 전달을 추가했다. 기존 실패/중간 receipt를 덮어쓰지 않았다.

component-render-flags-audit-final.json에서1962항목 차이0을 확인했다. component-render-flags-final-state.json은 갤러리09시, SourceTODCycle=true, 임시촬영actor없음, dirty content/map없음을 기록한다. 기존 Editor PID7664를 유지했다. 모바일 실제 렌더링·원본게임대조·패키징은 이번에도 미실행이다. MCP API/C++ 변경은 없었다. 전체 재현은 계속 미완료다.


## 2026-12-12 물 깊이 생성식 발견

water/ocean 이름의 MI 후보1008개 중 SingleLayer/WriteDepth/LaunchScene/FFT 관련47개(원본payload2,457,135바이트)를 우선 추출했다. LoadedMaterialResources137개에 등록된 TKuroBlendWaterDepthPS/VS34타입은 없었다. 미해석 타입4개를 MI_FFTSingleWaterEffect_001_MP의SM5 ResourceHash `7E7B08FA19CCB15C060BD17B64125B2066C286C8`에 연결했다.

기존9.6MB archive에는 이map이 없어 원본 Client_Chunk SM5 archive1,339,614,544바이트를 읽기 전용 추출했다. 인덱스34185maps/353690shaders 중map17227의23shader에서 필요한8개만 해제·역어셈블했다. 미해석4타입은 VS/HS/DS 및 opacity discard 뒤0색을 출력하는PS였다. 이 선택 PS는 RGB24 writer가 아니다.

같은map의 BasePass PS4개에는 **SV_Target2로 RGB24 device depth와alpha tag10을 출력하는 식**이 있다. 대표PS `6961423989AA9EAFDADE2CC4631FF8DC8273CB5F`:

- 입력 `SV_Position.z`에16777215를 곱하고 round_ne→ftou한다.
- 정수의0xFF0000/0xFF00/0xFF마스크를 각각float로 바꾼다.
- RGB에rawfloat bits `0x33800001`, `0x37800080`, `0x3b808081`을 곱한다. 대략1/16777215,1/65535,1/255이다. 바이트를 각각255로 나누는 식과 다르다.
- View[276].x==1이면alpha0, 아니면10/255를 출력한다. 해당nativeflag의 의미는 아직 미확정이다.

`packed-water-basepass-writer-evidence.json`에4shaderSHA와 명령어byte offset/원시상수/asmline을, `packed-water-source-encoder.hlsl`에전사한식을저장했다. SV_Target2의nativeattachment포맷과cloud/copy consumer texture로이어지는binding은미확인이다. 따라서 '별도KuroDepth pass가 생성한다'고확정하지않으며, actualBasePass에같은encoding writer가있다는범위만주장한다.

## 실제 Editor GPU 검증

기존Editor에서 소유fixture `/Game/_MCP_Temp/WutheringSky/CubelessTests/WaterWriter20261212/M_SourceRoundTrip`을 생성했다. sourceencoder와현재Study Water13A Custom에서직접읽은decoder를연결했다. 결과는RGBA32F RT에서읽었다.

최초검사는중간UNORM8반올림을넣어도동일할것이라는검사기대를사용했다가deviceZ1에서실패했다(expected1,actual0.9960785508). 원본실패receipt와진행결과를보존하고fixture현재상태를재조회했다. 반복생성하지않고검사범위를형식진단으로수정했다.

후속84사례(14깊이×valid2×중간형식3):

| 중간계산 | 사례 | 원래깊이와불일치 | 최대정규화깊이오차 |
| --- | ---: | ---: | ---: |
| float직접연결 | 28 | 0 | 0 |
| UNORM8양자화수식 | 28 | 10 | 0.0039214492 |
| f32tof16→f16tof32 | 28 | 19 | 0.0039214492 |

형식1/2는shader내변환수식실험이지실제RGBA8/16F attachment관통검사가아니다. 원본attachment포맷을이결과만으로32F라고확정할수없다. 다만임의로8bit/half로낮춰도동일하다는가정은이사례들에서성립하지않는다. 실제RT포맷·sampler·pass순서의확인이필요하다.

fixture는저장했고Study에참조시키지않았다. 물buffer의실제생성actor/pass를연결하지않았으므로현재SourcePackedWater 기본Black은유지된다. 이조사는완성된runtime생산부가아니며, 남아있던생성식을확보하고GPU수치연결을검증한진전이다.


## 2026-12-12 물 입력 바인딩과 분석 엔진 연결

원본 shader code의 resource table과optional UB이름을검사했다. 구름소비자763010의t2는TranslucentBasePass resource54, t1은52,공유s1은68이며UB layout hash는0x18161b73이다. 물BasePass생산자는OpaqueBasePass를사용한다. resource54의native객체·포맷·sampler상태는아직확정하지못했고현대엔진GBuffer배치를그대로대입하지않았다. packed-water-resource-bindings.json과packed-water-resource-binding-analysis.md에근거를보존했다.

실제연결REA는6.4.0이고디스크는7.0.0이다. 현재Windowsnativeaddon manifest는7.0.0으로존재하므로이전missing기록은현재상태가아니다. Ghidra는여전히미설정이다. 기존CodexNode24.22.3으로공식setup dry-run을준비했으며새Ghidra12.2/JDK25설치및공식등록갱신은사용자확인대기다. setup진단과REA AGENTS의ask-before-install요구를설명했다. 확인없이설치·설정변경하거나기존MCP서버를종료하지않았다. 전체목표는active/미완료이며후속은질문응답을먼저확인한다.


## 사용자 요청 일시정지 및 Codex 재시작 인계 (2026-12-12)

사용자가 Ghidra/JDK 설치와 공식 REA 연결을 승인했다. Ghidra12.2는 D:/ReverseEngine/Ghidra/ghidra_12.2_PUBLIC, JDK25.0.5.1+2는 D:/ReverseEngine/Java/jdk-25.0.5.1+2에 설치했고 공식 다운로드SHA256을 확인했다. 기존Java설치는 유지했다. 기존CodexNode24.22.3으로 rea setup --client codex --yes를 적용해 ready/doctor healthy를 받았다. config.toml 백업존재, REA외설정동일, nativeaddon SHA일치를 검증했다. REA스킬은버전63으로갱신됐다. 정확한등록/백업은rea-native-install-verification.json참조.

이대화의기존MCP는여전히6.4.0이므로재연결이필요하다. 새7.0.0공식CLI로게임exe정적overview분석을시작했으나 사용자가잠깐멈추고Codex재시작을제안했다. 실행세션75146에Ctrl-C를전달했고exit1로종료됐다. 소유Java PID2340 종료및 D:/ReverseEngine 아래Java/decompiler프로세스부재를조회했다. overview JSON은0바이트라분석성공/증거로사용하면안된다. 결과가없으므로재시작후현재상태확인뒤새receipt로분석을시작할수있다. 기존실패/중단파일은보존한다.

Unreal Editor는종료하지않았다. 목표는미완료이며사용자요청으로일시정지한다. 재개시새MCP의binary_session요약에서7.0.0/Ghidra12.2/JDK25연결을확인하고, 원본TranslucentBasePass resource54/52 및sampler68의nativebinding/format분석을이어간다. 등록변경은이미완료했으므로반복설치나setup을자동실행하지않는다.


## 재개: REA7 연결 확인 및 장시간 native 분석 진행

사용자가목표를active로재개했다. 새MCP는REA7.0.0/Ghidraavailable이고기존UE Editor7664의갤러리/dirty없음을확인했다. 새로보이는mcp_unreal은다른CubelessStylized프로젝트를가리켜사용하지않는다. 원본exeSHA f648064a90fa818912ce037af9d5c3fd6b94973a415a64862ff52b3cd23e3761을REA에열었다. 첫search_strings는330000ms초기분석제한에걸려provider_timeout으로종료됐고raw오류를rea-native-startup-timeout-20261212.json에보존했다. 파일import후코드분석단계였으며OOM확인없음. 소유Java2240종료/cleanup_pending=false후close_binary완료.

현재공식CLI trace KuroBlendWater를startup1800000ms/JVM8G로실행중이다. 호스트여유메모리14.3GiB를확인했고실제java27300에-Xmx8G가적용됐다. exec_session_id=96016을다음에poll한다. 결과파일만보고종료로판정하거나동일분석을재시작하지않는다. source/업무에무관한analyzer는끄지않았다. 목표active/미완료. pending상세는rea-native-water-trace-running-20261212.json. 공식SDK를NodeREPL에불러오려던시도는모듈shim/Event환경오류로연결생성전에실패했고별도서버/프로젝트변경없음. 공식CLI로진행중이다.


## 2026-12-12 실제 물 버퍼 저장 형식 검사

소유fixture WaterBuffer20261212/M_Writer에서sourceencoder를AlphaComposite material의Emissive/Opacity에연결했다. RGB는원본식의기대값과맞았지만clear alpha0 이후DrawMaterialToRenderTarget의alpha는0으로남았다. 따라서이API설정으로원본MRT의RGBA생산부를완성했다고보고하지않는다. 최초스크립트는렌더완료후존재하지않는force_linear_gamma property조회에서실패했다. 저장된fixture/cleanstate/양수pixel리소스를확인한후재생성없이별도readback스크립트로실제RGBA를기록했다. 원본실패receipt보존및생성기의잘못된property조회제거를마쳤다.

후속M_StoredReadback은현재Study Water13A material에서decoder code를직접읽어작성했다. CPU float32 sourceencoder값을실제RT에clear/store하고, GPU texture sample/decoder를거쳐RGBA32F target에서재조회했다. 실제RT_RGBA32F28사례차이0,RT_RGBA16F28사례중19차이,RT_RGBA8 28사례중12차이를관찰했다. 후자의최대정규화depth오차는0.003921449184417725다. packed-water-actual-buffer-storage.json에84개입력/저장RGBA/해독값을기록했다. 이검사는실제RT포맷을통과하지만writer는CPU전사이고원본MRT할당/패스순서/기하마스크/스크린좌표를검증한것은아니다. 앞선shader내UNORM8변환10개차이와실제RT12개차이는별개결과로유지한다.

원본packaged config10개548031bytes를읽기전용추출했다. DefaultEngine.ini RendererSettings section에r.GBufferFormat=1이명시된다. Android_Adreno830에는r.Mobile.SubmitDepthAfterBlendWaterDepth=1,Android_PowerVR_BXM8xxx에는r.Kuro.DisableBlendWaterTranslucency=1이있지만이를Windows활성값으로사용하지않는다. SceneColorFormat은물attachment포맷으로치환하지않는다. 실제native할당과runtimeoverride는미확정이므로'정확한재현을위해무조건32F를쓴다'는결론도내리지않았다. packed-water-source-config-evidence.json에section/line/SHA를보존했다.

공식REA CLI native trace는exec_session96016에서계속실행중임을poll했다. 재실행하지않았다. 다음turn도해당handle을먼저조회한다. Studyproduction자산/프로젝트render전역설정변경없음,MCP/C++변경없음. 전체목표active/미완료.

## 2026-12-12 사용자 요청으로 두 번째 일시정지

사용자가 Codex 재시작을 위해 잠깐 멈추도록 요청했다. 공식 REA CLI trace 실행 세션 96016에 Ctrl-C를 보내 exit 1로 종료했고, 소유 Java PID 27300이 사라진 것을 확인했다. 네이티브 trace는 완료되지 않았으므로 성공 결과로 취급하지 않는다. Unreal Editor PID 7664는 종료하지 않고 유지했다. 목표는 미완료이며 일시정지한다.

재개할 때 설치와 setup을 반복하지 않는다. REA 7/Ghidra/JDK 연결은 이미 확인했다. 기존 Study 구현 및 실제 물 RT 저장 84사례 검증 기록은 위 항목을 따른다. 남은 핵심은 TranslucentBasePass resource54의 실제 텍스처 할당 포맷, sampler68 및 생산/소비 패스 연결이다. 원본 exe의 직접 종속 Client-Win64-ShippingBase.dll도 발견했으나 실제 엔진 코드 위치인지 아직 확인하지 않았다. PE section 요약은 출력량이 너무 커 끝까지 검토하지 못했으므로 후속에서는 JSON으로 저장하고 집계만 조회한다. 중단된 세션 96016을 다시 poll하거나 완료된 분석으로 보고하지 않는다. 새 분석 전 현재 프로세스와 잔여 파일을 먼저 확인한다.

## 2026-12-12 09시 재개: 분석 대상 확인 및 새 native trace

사용자가 목표를 active로 재개했다. 직전 턴은 사용자 요청에 따른 중단과 인계를 완료한 진행 턴이다. 현재 REA binary_session은 open=false, cleanup_pending=false이며, 이전 Java 프로세스 부재를 확인한 후 새 공식 CLI 분석을 시작했다. 기존 중단된 96016 세션을 재사용하지 않는다.

원본 EXE와 직접 종속 ShippingBase.dll을 PE 헤더 및 명시한 네 개 문자열에 한정해 비교했다. EXE는 166260232 bytes/SHA f648064a90fa818912ce037af9d5c3fd6b94973a415a64862ff52b3cd23e3761이며, KuroBlendWater UTF16 문자열 71개가 있다. DLL은 38673736 bytes/SHA 9ceb2e6f4a2e8d579003374cef95071b3b1de0a64968166a0b457c5af0cfb63c이며 해당 네 문자열의 ASCII/UTF16 검색 결과는 0개다. DLL에 렌더링 코드가 없다는 증명은 아니다. native-pe-target-comparison-20261212.json에 전체 section 정보를 저장했고 EXE 분석을 유지한다.

새 CLI 세션은 10096, Java PID18716, 시작09:13:06+09:00이다. startup1800000ms/Xmx8G 설정이며 공식 trace KuroBlendWater를 실행한다. stdout/stderr는 rea-native-water-trace-resume-20261212.json/.stderr.txt, 최종 evidence는 D:/ReverseEngine/WutheringSkyTools/ww-water-native-trace-resume-20261212.json이다. 런타임 디렉터리는 C:/Users/cubel/AppData/Local/Temp/rea-ghidra-069265c7cc001b3188651880f3c42ebe 이다. 최신 poll에서 세션 실행 중, Java CPU66.046875초/working set3790409728 bytes를 확인했다. import 이후 분석 중이며 아직 결과가 없다. 다음 턴은 세션10096을 먼저 poll한다. 이 기록 자체는 살아 있는 프로세스의 증명이 아니므로 재조회 없이 중복 실행하지 않는다.

wuthering-sky-20261212-resume-state-call.json으로 현재 Editor PID7664, 프로젝트 일치, 갤러리 맵 및 dirty content/maps 빈 목록을 확인했다. Study 자산 변경은 하지 않았다. 목표는 active/미완료다.

## 2026-12-12 메시 노멀 보존 범위 조사

네이티브 분석 세션10096은 계속 실행 중이며 새 external thunk 분석 로그가09:20:11까지 기록됐다. 중복 시작하지 않았다. 직전 턴은 실행 중인 세션을 확인한 verified wait였다.

별도 읽기 전용 Editor 조회로 기존36개 메시의 GLB 노멀과 SourceModel/RenderData를 비교했다. 각 LOD 표현당111249 corner를 조회했다. 최초 검사는 float64 좌표 변환 때문에 두 대형 스카이돔에서13092 corner의 대응을 찾지 못했다. 기존 mesh-corner-mismatch-diagnosis.md에 확인된 float32(XZY*100) 저장 정밀도를 적용한 후 미대응은0이 됐다. 최초 결과는 보존했고 corrected receipt 및 mesh-normal-audit-00-36-float32-nearest.json을 새로 저장했다.

29개 메시에서는 위치/UV0에 대응하는 모든 후보 노멀이 관측 노멀과1도 이내였다. 나머지7개(index1,7,8,17,18,31,33)는 동일 위치/UV0에 서로 다른 노멀이 존재한다. 가장 가까운 후보는 SourceModel에서 거의0도, RenderData에서0.318도 이내지만, 이 선택만으로 정확한 corner 대응을 증명할 수 없다. 삼각형 연결 및 필요한 추가 UV 채널을 사용하는 대응 검사가 후속이다. 미대응/zero normal/최소각1도 초과는0이지만 전체 normal-equivalence 완료로 판정하지 않는다. original cooked→GLB 변환의 충실도, winding 및 tangent handedness도 미검증이다.

작업 스크립트 audit_mesh_normals.py는 import 시 inert, GeometryScript query와 transient DynamicMesh copy만 수행한다. Study 자산/Editor actor/설정은 변경하지 않았다. 요약 mesh-normal-audit-summary.json, 실제 호출 wuthering-sky-20261212-mesh-normals-corrected-call.json. 전체 목표는 active/미완료다. 다음 턴에서 세션10096을 먼저 poll하고 native 결과가 없으면 메시 대응 검사를 이어갈 수 있다.

## 2026-12-12 노멀 대응의 삼각형 단위 후속 검증

직전 턴은 기존에 제외됐던 노멀 보존 범위의 실제 Editor 증거를 확보한 진행 턴이다. 이번에는 index1,7,8,17,18,31,33의 모호한 노멀을 포함하는 삼각형 multiset을 비교했다. SourceModel은7개 모두 최근접 노멀 ID를 포함한 삼각형 구성/개수가 일치했다. RenderData는 index7,17,18에서 각각4개 삼각형이 최근접 ID를 달리 선택해 초기 검사가 실패했다. 해당 최초 결과 mesh-normal-triangle-audit.json은 보존했다.

노멀의 각도 허용치1도는 앞선 검사와 동일하게 유지했다. 정확히 동일한 float32 위치/UV0 그룹에서 허용치 안의 노멀 후보를 모두 만들고, reference triangle의 개수까지 보존하는 이분 매칭으로 일대일 대응을 검사했다. nearest-ID만 강제하지 않되 같은 reference triangle을 중복 사용하지 않는다. 7개 총13332삼각형은 SourceModel/RenderData 양쪽에서 전부 일대일 대응했다. 대응된 최대 노멀 각도차이는 SourceModel0도,RenderData0.3177602484도였다. 초기 실패는 최근접 후보 고정 방식의 한계였으며 이 결과만으로 메시를 수정하지 않았다.

근거: mesh-normal-triangle-audit-tolerance.json, wuthering-sky-20261212-mesh-normal-triangles-tolerance-call.json. 이전29개에서 모든 위치/UV 후보의 노멀 차이가1도 이내였던 결과와 함께,36개 메시의 GLB→현재 LOD0 노멀 보존을1도 허용치 범위에서 확인했다. 원본 cooked→GLB exporter 충실도, tangent handedness, winding은 여전히 별개 미검증이다. 자산/actor/설정 변경 없음.

09:23:09에 native trace 세션10096과 Java18716(CPU625.09375초,working set3808739328bytes)이 실행 중임을 확인했다. 09:21:48까지 새 thunk 분석 로그가 있다. 다음 턴에도 해당 세션부터 poll하며 새로 실행하지 않는다. 전체 재현 목표는 active/미완료다.

## 2026-12-12 전체 메시의 방향 포함 삼각형 대조

직전 턴은7개 메시의 normal-bearing triangle 대응을 실제 Editor에서 검증한 진행 턴이다. 이번에는36개 전체에 같은 검사를 확장하고 canonical triangle을 정렬된 세 ID 대신 cyclic rotation만 허용하는 순서로 정의했다. 뒤집힌 순서는 허용하지 않았다. 정점 속성은 float32 변환 위치/UV0/정규화 노멀이며 reference triangle count를 보존하는 일대일 매칭을 사용했다.

SourceModel과RenderData 각각37083개 삼각형 전부가 reference GLB에 대응했다. 최대 노멀 각도차이는 SourceModel0도,RenderData0.3212058589도다. 노멀을 포함한 corner ID가 중복되어 방향을 구별할 수 없는 reference triangle은0개였다. 따라서 GLB→현재 LOD0의 노멀과 삼각형 순서 보존을 이 비교 속성/각도 허용치 범위에서 확인했다. 원본 cooked→GLB exporter 충실도와 tangent handedness는 여전히 미검증이다. 설치 엔진 GLTFCore ConversionUtilities.h의 XZY변환, GLTFMeshFactory.cpp의 mirrored조건별 인덱스 처리도 읽었으며 소스는 수정하지 않았다.

근거는 mesh-normal-triangle-audit-tolerance-oriented.json 및 wuthering-sky-20261212-mesh-oriented-triangles-call.json이다. 기존 실패/후속 검증 자료는 모두 보존했다. Study 자산·actor·설정은 변경하지 않았다. native trace 세션10096/Java18716은 CPU711.515625초와 working set3811762176bytes로 계속 실행 중임을 조회했다. 다음 턴도 같은 세션을 poll한다. 전체 목표는 active/미완료다.

## 2026-12-12 원본 실행 구역의 엔트로피 관측

직전 턴은36개 메시의 방향 포함 삼각형 검증을 완료한 진행 턴이다. 이번에는 native trace 세션10096이 여전히 실행 중임을 poll한 뒤 target-free REA inspect_byte_entropy로 실행 구역을 조사했다. 최초1MiB에 이어 첫 executable section 전체(raw offset1536,length118384640)를65536바이트 블록1807개로 읽었다. 최소7.9426,최대7.9955,평균7.9910565578 bits/byte였다. 모든 블록이REA의 high threshold7.2 이상이다.

관측은 원본 SHA f648064a90fa818912ce037af9d5c3fd6b94973a415a64862ff52b3cd23e3761에 대한 것이며, 암호화/압축/런타임 복호화/분석 불가를 입증하지 않는다. Ghidra의 새 external thunk 주소만으로 실제 게임 함수라고 판단하지 말고 반환된 참조와 명령어의 일관성을 확인한다. 현재 job을 중단하거나 중복 시작하지 않았다.

REA parent evidence ev_45d5ae772502c9460339a4d506c4d205a66646ae388550c9912008f632265668. 전체bundle은 D:/ReverseEngine/WutheringSkyTools/ww-native-code-section-entropy-complete-20261212.json, 로컬요약은 native-code-section-entropy-summary.json이다. block_size1048576 요청은 maximum65536 입력 제한으로 분석 전 거절됐고65536으로 수정했다. 원본 게임 실행/수정 및 Study asset 변경 없음. 다음 턴은 세션10096을 poll한다. 전체목표active/미완료.

## 2026-12-12 실제 탄젠트 보존 결함 수정

직전 턴은 native executable section 엔트로피 증거 확보 및 실행 중인 분석 확인이었다. 이번에는 설치엔진 GeometryScript GetTriangleNormalTangents를 사용해 GLB의 TANGENT.xyzw와 현재 source/render의 TBN을 oriented triangle bijection으로 비교했다. 기준bitangent는 설치GLTF importer의 XZY/W보존에 따른 normalized cross(N,T)*W이며 허용각1도를 사용했다.

초기 frames 검사에서15개 메시가 기준을 벗어났다. 36개 모두 build setting recompute_tangents=true, recompute_normals=false였다. GeometryScript copy 기본 apply_build_settings=true가 source copy에도 재계산을 적용한다. apply_build_settings=false로36개 저장원본을 다시읽자 모든GLB TBN/삼각형 대응이 통과했다. 따라서 원본탄젠트자료는 import됐으나 build에서재계산되는 실제 차이를 확인했다.

소유36개 메시 LOD0의 recompute_tangents만false로설정하고저장했다. 이설정변경후35개는source/render모두통과했으며CloudSpecial_03(index5)만렌더bitangent가반대였다. 이메시의Nanite가활성화돼있음을확인했고, 해당한개에만Nanite를끄고재빌드하자64개삼각형TBN대조가통과했다. 수정전실패와수정후증거를별도파일로보존했다.

최종36개/37083삼각형의방향포함TBN일대일매칭모두통과. source최대프레임각도차0.0000057123도,render최대0.9850712382도. 정밀도차이를0이라고보고하지않는다. 원본게임시각대조/cooked→GLB exporter충실도/패키징검증은별개미완료다. 자동재계산비활성화와CloudSpecial_03Nanite해제는재import시다시확인해야한다.

근거: preserved-source-mesh-tangents.json, mesh-tangent-build-settings.json, mesh-normal-triangle-audit-tolerance-oriented-frames-raw-source.json, mesh-normal-triangle-audit-tolerance-oriented-frames-preserved.json, cloudspecial03-tangent-preservation.json, mesh-tangent-final-summary.json. 실제호출은verification의preserve-tangents/preserved-tangent-verification/cloudspecial03-frame/tangent-final-state-call들이다. rebuild로dirty된소유149프리셋및갤러리를저장했고,CloudSpecial_03후추가8개소유의존자산도저장했다. 최종현재갤러리/dirty content0/maps0확인. 사용자비소유자산저장없음,프로젝트/MCP C++변경없음.

Native trace 세션10096은최신poll에서도실행중이다. 다음턴에동일세션을먼저확인한다. 전체스카이돔재현목표active/미완료.

## 2026-12-12 cooked→GLB 변환 경로의 managed CIL 조사

직전 턴은36개 메시 tangent재계산해제와CloudSpecial_03Nanite해제의실제수정/검증을완료한진행턴이다. 이번에는현재추출기에사용된 CUE4Parse-Conversion.dll SHA06832849ea81495be83e98809128e145cae39c49b96de5480bddd1a70c44f9a7 및 CUE4Parse.dll SHA9e736d804cfac37be726a0aa7686566b3e4634931e4ffa42996e2134c29e36ad를 REA managed metadata/CIL로읽었다. 게임코드실행/추출기변경없음.

정확한경로: StaticMeshDto.ParseMeshRenderData→MeshLodDto`1.FromStaticMesh→MeshVertex→Gltf.PrepareTris→SharpGLTF VertexPositionNormalTangent/WriteGLB. FromStaticMesh IL309..346은Normal[2]를normal,Normal[0]을tangent로MeshVertex 생성자에전달한다. packed-normal overload0x060004ec는각각FPackedNormal.op_Implicit을호출한다. 현재확인한MeshVertex생성자는받은두벡터를그대로저장한다. Gltf.PrepareTris는position*0.01후XZY,normal은XZY/3D normalize,tangent는System.Numerics.Vector4 overload의XZY/W유지후4D Normalize를수행한다. SharpGLTF에서W가어떻게정규화/검증되는지는아직추적하지않았다.

기존36개GLB의사용정점TANGENT.w는모두+1이었다(gltf-tangent-sign-inventory.json). 이것이원본의실제바이탄젠트부호와같은지는미확정이다. FPackedNormal.op_Implicit 및원본Normal[2].W/Normal[0].W의실제값을확인해야한다. rawpacked→parser→DTO→GLB의부호보존을보지않고GLB대조결과를원본전체TBN복원으로확장하지않는다. 잠재적변환문제이며아직확정결함으로보고하지않았다.

REA전체bundle D:/ReverseEngine/WutheringSkyTools/ww-mesh-uvitem-members-20261212.json(18records,2166630bytes), 주요parent: Gltf ev_fa89c42a0a321c69d14cefd247d5c9db03da3710e54758110fe969fc25546fba, MeshLodDto ev_0aafba6fb4b0d79ff7a2f6875c84bbc93b6e2d668bf05c4f3e41e2f691e98e71, FStaticMeshUVItem ev_7ffd26f2c2baa1681170f07a8cbe9646fcead36f22fa86069ed53166163eba27. 오프라인판독용annotated CIL은OP의gltf-frame-transform-cil.txt/gltf-mesh-lod-from-static-cil.txt/gltf-mesh-vertex-constructor-cil.txt/cue-static-tangent-serialize-cil.txt에보존했다. 추출기소스는D:/ReverseEngine/WutheringSkyTools/PakInventory/AssetExtractor.cs이며현재NuGet배포DLL을사용한다.

09:36:24에도 native trace 세션10096/Java18716은실행중(CPU1418.46875초,working set3807035392bytes)이고최신poll결과running이다. 시작09:13:06,startup1800000ms. 다음턴에도동일세션을먼저조회한다. 전체목표active/미완료.

## 2026-12-12 원본 바이탄젠트 부호 유실 확인

직전 턴은managed CIL경로를확보한진행턴이다. FPackedNormal.get_W/op_Implicit을추가조사했고W바이트를float로전달함을확인했다. CUE4Parse DLL의FStaticMeshUVItem.SerializeTangents는Normal[0]/Normal[2]를각각읽으며,조사한FromStaticMesh/MeshVertex/PrepareTris경로에는Normal[2].W를tangentW로옮기는코드가없다. 설치UE LocalVertexFactory.ush에는TangentY=cross(TangentZ.xyz,TangentX)*TangentZ.w가명시돼있다. 단순한GLB대조로이부호를증명할수없었던이유가드러났다.

D:/ReverseEngine/WutheringSkyTools/PakInventory에MeshFrameEvidence.cs를추가하고AssetExtractor.cs에WW_MESH_FRAMES_ONLY=1인경우의출력분기를추가했다. 이모드에서GLB변환은건너뛰고parsed cooked LOD0의position,UV,packedTangentX/packedNormalZ uint 및decoded xyzw,indices를별도JSON에저장한다. 기존일반extract 동작은유지한다. 외부분석도구C#이며Unreal프로젝트/MCP C++수정은아직없다. --no-restore build성공,새코드null경고수정후오류0/기존NuGet의ImageSharp경고6개만남았다. build log는mesh-frame-extractor-build.log이다.

기존selection자료에서정확한36개경로를선택해 mesh-frame-selection-20261212.json을만들고D:/ReverseEngine/WutheringSkyTools/mesh-frame-source-20261212로읽기전용추출했다. mesh-frames36/raw-and-json36성공. 각.uasset/.uexp/.ubulk가이전GLB추출에사용한원본파일과SHA256동일함을모두확인했다. 게임파일변경/게임실행없음.

원본44493정점에서TangentX.W는모두+1이다. 반면NormalZ.W는14개메시에음수가존재하며총21411정점이다. index [5,7,10,12,13,14,15,16,17,18,19,24,28,35]. 음수의parser표현은-0.99215686이다. 현재GLB W는모두+1이므로원본부호를유실한것이확인됐다. 근거 mesh-source-sign-inventory.json 및원본별*.uasset.mesh-frames.json. packeduint는parser표현이며rawfileoffset독립해독은아니다.

이전turn의36개GLB→UE TBN대조통과는그범위에서유효하지만원본TBN보존완료를뜻하지않는다. 특히CloudSpecial_03의이전Nanitefallback음수bitangent는원본부호와같았고,당시GLB기준으로이를양수에맞춘것은원본충실도관점의최종해결이아니다. 저장된탄젠트XYZ를보존하는recompute_tangents=false는유지하되원본NormalZ.W부호를MeshDescription vertex instance binormal sign에반영해야한다. 아직그수정은실행하지않았다. source1도통과와전체복원을혼동하지않는다.

다음구현경로: 기존정점/UV/색/섹션을보존하며원본부호만직접수정하는semantic API를우선한다. UStaticMeshDescription.GetVertexInstanceBinormalSigns는C++전용이고PythonUFUNCTION setter가없다. ownedMCP에해당API가있는지추가확인후없으면편집플러그인에조회및expected-state기반sign패치API를좁게추가한다. geometry round-trip이나임의reimport로상태를재작성하지않는다. 사용자는필요MCP C++수정을허용했고프로젝트runtime C++는별도c++1218없이불가다. 재빌드/Editor재시작정책과dirty상태를먼저확인해야한다. 현재Editor는직전탄젠트최종상태call에서갤러리/dirty없음이확인됐으며이번턴은Editor변경없음이다.

Native trace세션10096/Java18716은최근poll에서도실행중이다. 시작09:13:06/startup1800000ms이므로다음턴에동일handle을먼저조회한다. REA parentFPackedNormal ev_bbc5d7d9e2a490624a410847964655518ef4b8cada6a9154c1eb2184d2f50f89, vertexbuffer ev_3e2ff1afa6aa2e855ada9153081839d830dd0c1f713bb1e1760fed70a326bd72. 전체bundle ww-mesh-vertexbuffer-members-20261212.json. 전체목표active/미완료.

## 2026-12-12 사용자 요청으로 재시작 전 일시 정지

사용자가 Codex를 껐다 켜기 위해 잠깐 멈추기를 요청했다. 새 분석·Editor 변경·빌드는 시작하지 않는다. 전체 스카이돔 목표는 미완료이며 재개 요청을 기다린다.

세션10096의 종료 결과를 회수했다: exit_code=1, 결과 JSON code=provider_timeout. Ghidra가 1800000ms(30분) 내 초기 import/analysis를 완료하지 못했다. 결과는 rea-native-water-trace-resume-20261212.json(43583bytes)에 보존되어 있다. OOM은 확인되지 않았다. Java PID18716은 조회 시 존재하지 않았다. 이전의 '실행 중, 같은 handle poll' 지시는 이 기록으로 대체한다. 세션10096을 다시 poll하거나 동일 cold import를 자동 재실행하지 않는다.

재개 위치: 원본 14개 메시의 바이탄젠트 부호 유실 보정. 기존 공식 MCP API를 확인하고, 없으면 owned editor MCP plugin에 MeshDescription vertex instance binormal-sign 조회 및 expected-state 기반 수정 API를 추가한다. 아직 이 C++ API 구현/빌드/부호 패치는 하지 않았다. 기존 Study 저장 결과와 증거는 유지한다. Unreal Editor는 이번 정지 처리에서 종료하거나 변경하지 않았다. 재개 시 실제 PID·프로젝트·dirty/PIE 상태부터 확인한다. 네이티브 water pass 분석은 timeout 원인과 분석 범위를 검토한 뒤 별도로 이어간다.

## 2026-12-12 Study LOD0 바이탄젠트 부호 보정

기존 /Game/Study/WutheringWavesSky/SourceMeshes에서 지정한 메시 14개를 처리했다. 이 단계의 기준은 프로젝트 안의 위치, UV0, 노멀, 탄젠트다. 이전 기록에서 언급한 게임의 packed NormalZ.W를 직접 이식하거나 원본과 동일하다고 검증한 결과는 아니다.

CubelessMCP_UE58 에디터 모듈의 CubelessMeshFrameLibrary에 inspect_uv_binormal_signs 및 repair_uv_binormal_signs를 추가했다. 공식 MCP의 execute_unreal_python을 통해 호출한다. 소스 프레임 재계산이 꺼진 메시에서 삼각형의 기하 방향과 노멀의 내적 부호 및 UV 행렬식 부호를 곱한다. 탄젠트가 U 증가 방향과 맞지 않거나 한 정점 인스턴스에서 상충하는 결과가 있으면 적용을 거부한다. 검사 시점의 경로·LOD·속성 해시가 일치해야 한다. 수정 시 복사본에서 부호만 변경한 예상 속성 해시와 재빌드 후 속성 해시를 대조한다. 저장은 호출자가 별도로 수행한다. 오래된 해시 입력 거부를 실제 에디터에서 확인했다.

14개 중 13개 메시에서 삼각형 코너 57,261개의 부호를 수정했다. SM_SkyDome의 두 삼각형은 UV0이 겹쳤다. 이 6개 코너는 위치와 UV0, 노멀, 탄젠트가 모두 같은 다른 코너의 부호가 음수로 일치해 추가로 보정했다. 총 57,267개를 변경했다. SM_Com3_Sky_01AH는 1,440개 전체가 UV 기준과 일치해서 수정하지 않았고 파일 SHA256이 백업과 일치한다. 이전 원본 부호 조사와의 차이는 미해결이다.

최종 14개, 86,433개 코너의 SourceModel 및 RenderData 검사에서 직접 판정한 86,427개 부호 불일치 0건, 추론 6개 모두 음수, 미판정 0건을 확인했다. 첫 13개 수정 후 에디터를 다시 열었다. 마지막 6개는 저장 후 현재 에디터에서 검사했으며 추가 재시작은 수행하지 않았다. 게임 원본과의 일치, 전체 스카이돔 외관, 패키징은 이번 검증 범위 밖이다. 갤러리 카메라와 선택을 복구했고 최종 dirty 패키지는 없다.

로컬 기록은 cubeless/records/operations/wuthering-sky-20261211 아래 uv-frames-before-backup/manifest.json, uv-native-plan.json, uv-repair-single.json, uv-repair-batch.json, uv-frames-neighbor-fix.json, uv-frames-local-confirmed.json이다. MCP 호출 기록은 cubeless/records/verification/ww-signs-*.json이다.

## 2026-12-12 갤러리 카드 경계 보정

UE 5.8.4의 기존 갤러리에서 065, 079, 114를 임시 액터로 생성하고 SceneCapture2D의 show_only_component로 레이어별 경계를 확인했다. 초기 캡처는 리소스가 준비되기 전에 배경만 표시되어 비교에서 제외했다. 065와 079의 BigShape는 MotionScale 0에서 보이지 않던 경계가 1에서 다시 나타났다. 가로 UV0의 양 끝에서만 smoothstep으로 알파를 감쇠하도록 M_WW_Clouds_SourceWater_1c16e178과 M_WW_Clouds_SourceWater_049a2f42에 CardHorizontalFeather를 추가했다. 기본 0이고 DA_CloudyEffect 및 HeiHaiAnOvercast의 BigShape만 0.12다. 456개 중 10개는 컴파일 후 픽셀 통계가 0이어서 인스턴스를 갱신했다. 최종 456개 모두 통계 404, 비영점 감쇠 설정은 2개다.

114의 BigShape는 UV0.y가 0.251220703125~0.759765625인 카드이며 기존 세로 감쇠가 이 구간에 도달하지 않았다. M_WW_MultiLayerRGBA_147에 CardVerticalBounds를 추가했다. R과 G는 카드의 최소·최대 V이며 B는 높이 대비 경계 폭이다. 0.10, 0.22, 0.35를 비교하고 Q1에만 0.22를 적용했다. Q2는 기본값 B=0을 유지했고 컴파일 후 인스턴스를 갱신했다. 양쪽 픽셀 통계 289. 114의 사선 절단면은 부드러워졌으나 중앙 어두운 띠는 남는다. 세 폭 설정은 독자적인 시각 보정이며 원본 수치로 해석하지 않는다.

검증 자료는 cubeless/records/verification/ww-edge-motion, ww-edge-cloud-compare, ww-edge-compare2, ww-edge-verified 및 ww-gallery-20261212-131741-257322.json이다. 시점은 위치 (0,0,1000), pitch 25, yaw 0이다. 실제 시간이 흐르므로 프레임 간 픽셀 단위 동일성을 주장하지 않는다. 기존 149개 프리셋 검사에서 예외 0건이다. 재생성 시 작업 스크립트 edge_114.py, edge_114_save.py, edge_cloud_masters.py, edge_cloud_save.py의 처리를 반영해야 한다. 이전 생성기만 실행하면 보정이 유지되지 않는다.

## 2026-12-12 019·066·069 수평선 이음새

현재 프로젝트의 CloudCover를 GeometryScript로 검사했다. 하단의 열린 메시 경계는 약 -32도에 있으나, 끊김은 고도 약 3.4도에서 관찰됐다. 해당 고리의 40개 위치마다 UV1에 서로 다른 좌표 두 개가 대응했다. 중심 (1.5,0.5)인 하단 좌표를 반사하고 상단 좌표의 중심 (0.5,0.5)에 맞춰 회전·스케일을 추정했다. 복소 비율 평균은 (-0.922999,0.38739684), 평균에서 가장 먼 비율과의 차이는 0.00020 이하다. 회전 애니메이션을 적용하기 전에 좌표를 맞추고 반지름이 마스크 끝을 지나며 드러나는 틈을 줄이기 위해 바깥쪽 0.035 구간부터 좌표를 완만하게 압축했다. 첫 시도인 하단 좌표 연장만으로는 066의 틈이 남았다. 0.46, 0.48, 0.50을 비교해 반지름 한계를 0.48로 정했다. 기존 프로젝트의 시각 보정이며 원작의 동작과 일치한다고 판정한 값은 아니다.

M_WW_Clouds_SourceWater_1c16e178의 LowerDiscAlignment는 기본 비활성이다. SuiBoBaiTian, AnQuanDianBaiTian, DSLHJYYJM_H의 BigShape에만 활성화했다. 공유 인스턴스 62개를 검사하고 컴파일 통계가 0인 2개를 갱신했다. 이전 카드 가로 감쇠는 유지한다. 현재 프로젝트 자산에 적용한 변경이며 구형 생성기로 재생성하면 horizon_master.py, horizon_limit.py, horizon_save.py의 처리를 통합해야 한다.

갤러리에서 실제 MotionScale 1, pitch 8도, yaw 0/90/180/270도로 각 프리셋을 촬영했다. 864×396 합성 화면의 y=215~241 구간에서 세로로 이웃한 픽셀 간 RGB 절대차의 채널 평균을 계산했다. 12개 시점 최대치는 비활성 38.67, 활성 4.33이었다. 069의 정면은 원래부터 최대 4.33이었고 다른 세 방향에서 줄었다. 전체 장면이나 다른 시간대에 대한 동등성 검사가 아니다. 검증 자료는 cubeless/records/verification/ww-edge-horizon-views/vertical_steps.json 및 같은 폴더의 전후 프레임 24개, ww-horizon-instances.jsonl, ww-gallery-20261212-132254-306857.json이다.

## 2026-12-12 114번 암부 합성과 배경만 보이는 프리셋

기존 Q1 BigShape에 연결된 T_Lau_Sky_02C_D, 02E_M, 02I_M의 ListTextures 출력에서 최초 64×64, 한시적 선로딩 후 4096×4096을 확인했다. 고해상도에서도 검은 바탕이 남았다. M_WW_MultiLayerRGBA_147에 ShadowTransmission을 추가했다. RGB 최대값 0~0.24의 암부에서만 투과율을 smoothstep으로 조절한다. 0.045 범위는 검은 띠가 남았고 1.0 범위는 건물까지 희미해졌다. 기존 프로젝트를 위한 시각 보정이며 원본 파라미터가 아니다. Q1 인스턴스에서 0.65, 공유 Q2와 기본값은 0으로 두었다. 각 세로 경계 폭은 0.22와 0으로 유지했다. 기존 생성기 재실행 시 이 보정도 반영해야 한다.

UE 5.8.4에서 머티리얼 컴파일과 저장을 확인했고 두 인스턴스 모두 픽셀 셰이더 통계 294였다. ww-edge-launch-confirm의 864×396 합성 비교에서 RGB 모두 10 미만인 픽셀은 114_0.png에서 10,068개, 114_65.png에서 0개였다. pitch 25, yaw 0인 한 시점에서 검은 바탕이 완화된 결과로 한정한다. 첫 임시 캡처에서 레이어가 표시되지 않은 ww-edge-launch-test는 비교에서 제외했다. 저장 후 ww-gallery-20261212-132730-175958.json의 149개 검사에서 issues가 없었다.

위 검사 결과에서 현재 모든 스태틱 메시 템플릿이 숨김인 프리셋 23개를 다시 선별했다. ww-blank-bindings.json에 기록한 136~146번은 각각 4개 컴포넌트가 모두 비활성이고 각 CloudMask가 엔진 Black으로 설정돼 있다. Asset Registry 하드·소프트 패키지 역참조에서 23개를 가리키는 패키지를 발견하지 못했다. 동적 로딩·이름 기반 할당이나 실행 중 전환을 배제하는 증거는 아니다. 빈 마스크를 임의로 다른 프리셋과 바꾸지 않았다.

## 2026-12-12 갤러리 시간대 및 부분 날씨 제어

BP_WW_SourceTODCycle의 WeatherOverrides에 갤러리의 WW_SourceWeatherOverrides를 연결했다. AtmoWritten의 두 경로 모두 시간대 계산 직후 참조와 0~54 범위를 검사하고 ApplySourceWeather를 호출한다. 액터 검색은 하지 않는다. 기본 인덱스는 -1이다. 시간대가 쓰지 않는 값은 날씨를 바꾸거나 해제해도 유지된다. 대기광을 쓰지 않는 6.01~8시 사이에도 같은 원칙이 적용된다.

UE 5.8.4 SIE에서 9시와 6.6시에 각 55개 날씨의 적용 전후 MPC 전체를 비교했다. 시간과 주광 MPC는 변하지 않았다. 별도 호출에서 15시의 26번 날씨 값과 해제 후 9시의 곡선 17채널을 실제 Tick으로 확인했다. 근거는 ww-signs-weather-runtime.json, ww-signs-weather-tick15.json, ww-signs-weather-return.json이다. ww-signs-weather-verify.json에서 레벨과 두 Blueprint의 직접 패키지 의존성에 MCP 및 Toolset 참조가 없음을 확인했다. 패키징은 검증하지 않았다. ww-gallery-20261212-133338-238819.json의 149개 프리셋 연결 검사에서 오류는 없었다.

## 2026-12-12 수면 깊이 캡처

BP_WW_WaterCapture와 M_WW_PackCaptureDepth를 저장했다. 사용 조건은 [수면 깊이 문서](PACKED_WATER_INTEGRATION.md)에 기록했다. ww-water-compile-final.json에서 7개 머티리얼의 컴파일과 저장을 확인했다. water-verified-instances.json에는 469개 인스턴스의 셰이더 통계가 있다. ww-signs-water-sie-pre.json에서 두 신규 자산의 직접 패키지 의존성을 확인했다.

water-geometry.json의 RGBA32F 깊이 검증은 128×64 및 96×96에서 카메라 이동, 가림 해제, 배경을 포함해 16건을 통과했다. R32F 타깃의 CPU 단일 픽셀 읽기는 200cm를 1로 반환해 직접 깊이 비교에서 제외했다. GPU가 R32F를 읽고 RGBA32F에 쓴 결과는 ww-signs-water-sie-tick.json 및 tick2에서 실제 Tick으로 확인했다. 200cm와 100cm에서 각각 838861과 1677721을 얻었다. 둘 다 유효 태그는 10, 배경은 0이었다.

water-bp-coverage/metrics.json은 65번 프리셋의 두 MID에 출력 타깃을 바인딩한 512×256 비교다. 가림 해제와 배경의 RGB 평균 절대 차이는 34.137이었다. 근거리와 배경, 먼 거리와 가림 해제는 각각 0이었다. 오른쪽 절반만 가릴 때 경계 4열을 제외한 좌측과 가림 해제의 차이는 0.178, 우측과 배경의 차이는 0.256이었다. 기존 씬 버퍼 UV로는 반쪽 가림에 실패해 마스터 6개에 WaterViewportUV 옵션을 추가했다. 나머지 마스터의 개별 가림과 독립 실행은 검증하지 않았다.

테스트 중 임시 메시를 제거해도 갤러리 맵이 변경 상태로 남았다. SIE를 종료하고 테스트 액터를 모두 제거한 뒤 기존 액터 9개, 카메라와 선택 상태를 확인했다. 맵은 저장하거나 되돌리지 않았다.

## 2026-12-12 플레이어 카메라와 프리셋 자동 연결

BP_WW_WaterCapture가 Post Update Work에서 선택한 플레이어의 위치, 회전과 FOV를 갱신하도록 구현했다. SIE에서 X 0→100cm, pitch 0→3도, yaw 0→7도, FOV 75→58도 변경 후 캡처와 카메라가 일치했다. 중앙 깊이 코드는 838861에서 1662427로 바뀌었다. 65번의 네 MID에 출력 타깃이 연결됐다. ww-signs-camera-test-move.json 및 ww-signs-camera-moved-check.json에 기록했다.

water-bind-all.json은 임시 액터로 149개 프리셋의 654개 컴포넌트를 검사한 결과다. 137개 프리셋의 467개 슬롯에 태그가 있는 수면 버퍼를 읽는 파라미터가 있었다. 모두 출력 타깃과 전용 UV를 받았고 나머지 183개 슬롯은 기존 머티리얼을 유지했다. 숨겨진 슬롯을 포함한 연결 검사다. ww-signs-camera-deps.json에는 마스터 6개, 출력 머티리얼, 엔진 표준 매크로가 직접 의존성으로 기록됐다.

water-six-baseline/delta.json은 각 마스터에서 보이는 레이어 하나씩을 골라 320×160으로 네 각도를 비교한 결과다. 각 배열은 가림 해제와 배경, 가림 적용과 배경, 해제와 적용 사이의 RGB 평균 절대 차이다. 24개 중 22개는 구름이 보였고 가림 후 모두 배경과 일치했다. 049a2f42와 4c881b06의 45도 상승각, 방위각 270도에서는 해제 상태에서도 배경과 같아 유효 사례에서 제외했다. 갤러리 맵의 미저장 상태를 유지하고 테스트 액터를 제거했다.

## 2026-12-12 은하수 시간대 제어와 전환 가중치

BP_WW_WeatherController의 출발 프리셋에 연결된 뺄셈 노드의 A 입력이 비어 있었다. 실제 SIE에서 전환이 끝난 두 컨트롤러의 출발 MID가 모두 -1이었다. ww-signs-milky-sie-probe.json과 ww-signs-milky-ops.json에서 확인했다. A를 1로 설정하고 컴파일 후와 저장 후 다시 읽었다. 갤러리의 10초 전환 중 전환율 0.23333에서 출발 5개와 도착 4개의 WeatherOpacity는 각각 0.76667, 0.23333이었다. 10초 종료 후 0과 1, 1초 재시작 직후 1과 0, 종료 후 0과 1이었고 종료 시 Tick이 멈췄다. ww-signs-milky-gallery-mid.json, normal 및 quick에 기록했다. 즉시 전환도 ww-signs-milky-sie-three-check.json에서 확인했다.

사용 중인 은하수 마스터 8개에 선택형 MilkyWayClockFade를 추가하고 17개 인스턴스를 갱신했다. 기존 방향과 UV를 유지하면서 PolarSwitch가 0인 경우에만 시계 기반 야간 가중치를 곱한다. -4인 HeiChaoGuangLuHuanJing은 제외했다. 원본 태양 방향의 동적 공급은 여전히 미확인이다. ww-milky-clock-native.json은 컴파일 및 저장 근거다. 전환 양쪽에 0, 0.5, 1이 적용되는지 별도 인스턴스로 확인했다. SIE 도중 set_editor_property로 컨트롤러 값을 바꾸면 생성된 액터 참조가 초기화되는 사례가 있어 시작 전에 설정했다.

milky-ready/checks.json은 MotionScale 0에서 17개 레이어를 다섯 각도로 촬영한 RGB 평균 절대 차이의 각도별 최댓값이다. 옵션을 켜고 끈 자정 화면은 모두 같았고 정오에는 16개가 달라졌다. 3시와 21시 화면은 같았다. 처음 컴파일 직후의 milky-cycle은 레이어가 나타나지 않아 제외했다. 이 비교는 사각 경계 해소나 원본 시각 일치의 근거가 아니다. 갤러리 레벨은 저장하지 않았으며 테스트 액터를 제거하고 SIE를 종료했다.

## 2026-12-12 전환 중 프리셋 교체

BP_WW_WeatherController에 RequestWeather(NewPreset, Duration) 함수를 추가했다. 호출자는 프리셋 액터 클래스를 전달한다. 클래스가 비었거나 컨트롤러 계열이거나 현재 유효한 도착 클래스와 같으면 Accepted가 거짓이며 기존 전환을 유지한다. 새 액터를 생성한 뒤 기존 도착 액터가 유효하고 전환율이 0.5 이상이거나 기존 출발 액터가 무효인 경우에 도착 쪽을 승계한다. 나머지 한 액터를 제거하고 BeginTransition을 호출한다. 기존 합성 화면을 저장하지 않으므로 중간 가중치는 불연속적으로 바뀔 수 있다. 기존 액터에 별도로 연결한 수면 캡처는 새 액터에 다시 연결해야 한다.

ww-signs-req-dedupe.json에서 경고 및 오류 0건으로 컴파일과 저장을 확인했다. ww-signs-req-final-early.json에서 23.33% 시점의 출발 승계와 중복 요청 무시를, ww-signs-req-final-late.json에서 62.5% 시점의 도착 승계와 1초 전환 시작을 확인했다. 빈 입력과 컨트롤러 클래스도 거부했다. ww-signs-req-final-stress.json 및 ww-signs-req-final-end.json에서 12회 추가 즉시 전환 후 기존 미리보기와 두 슬롯의 액터만 남았음을 확인했다. 실제 동률과 생성 실패를 강제한 검증은 하지 않았다. 갤러리 맵은 미저장 상태로 유지했다.

## 2026-12-12 수면 캡처와 날씨 전환 연동

BP_WW_WaterCapture가 WeatherController의 두 슬롯을 읽고, 출발·도착 액터 또는 출력 타깃이 달라지면 SyncWaterPresets에서 연결을 갱신한다. 컨트롤러를 지정하지 않으면 SkyPreset을 사용하며 기존 BindWaterPreset 직접 호출도 유지한다. 저장 직후 Asset Registry 조회는 이전 의존성을 반환했다. 다음 호출인 ww-signs-auto-deps.json에서 저장 상태와 컨트롤러로의 단방향 참조를 확인했다.

ww-signs-auto-sie-mid.json에서 도착 가중치 0.18889일 때 양쪽 슬롯이 타깃을 공유했고 불투명도 합은 1이었다. ww-signs-auto-sie-cache.json에서 출력 타깃 교체 후 양쪽의 새 타깃 연결을 확인했다. 입력이 같을 때 WaterViewportUV를 일시적으로 0.75로 설정해 다음 캡처가 값을 덮어쓰지 않음을 확인한 뒤 복원했다. ww-signs-auto-single-check.json에서 단일 액터와 카메라 추적도 확인했다.

water-rebind-all.json과 water-transition-sweep.json은 수동 연결과 SIE 자동 연결의 대조 자료다. 149개 프리셋과 첫 프리셋 재선택을 합한 150회 즉시 전환에서 각 교체 후 UpdateWaterDepth를 호출했다. 출발·도착 각각 467개 지원 슬롯의 타깃과 UV 설정, WeatherOpacity를 가진 슬롯의 종료 가중치를 확인했다. 프리셋별 개별 이미지 비교는 포함하지 않는다. ww-signs-auto-sweep-count.json에서 미리보기 외 두 액터만 남은 것을 확인했다. 테스트를 종료하고 갤러리 기존 9개 액터와 미저장 상태를 유지했다.

## 2026-12-12 스카이돔 수평 추적

65번에서 MotionScale을 0으로 설정하고 카메라와 돔을 함께 이동했다. dome-displacement의 세 축 이동에서는 높이 300m 변화와 함께 네 방향의 평균 절대 RGB 차이가 3.02~3.07이었다. 구름의 높이 가중치는 월드 Z에 의존한다. dome-xy의 수평 이동(X 3km, Y 1.5km)에서 돔을 고정하면 차이가 3.44~4.28이었고, 돔도 같이 옮기면 네 방향 모두 0이었다. 이 수치는 해당 프리셋의 분리 촬영 결과다.

BP_WW_WeatherController에 FollowCameraXY와 DomePlayerIndex를 추가했다. 추적을 켜면 Post Update Work에서 두 슬롯의 월드 위치만 갱신한다. 전환 종료 후에는 가중치를 다시 쓰지 않는다. ww-signs-dome-sim-mid.json과 dome-follow-149.json에서 회전 17도, 높이 720cm가 유지됐고, 음수 좌표에서도 149개 프리셋의 위치와 654개 메시 컴포넌트의 이동 가능 여부를 확인했다. ww-signs-dome-final-mid.json에서 전환율 0.18889일 때 SetDomeTracking을 껐다 켜도 양쪽 가중치가 유지됐다. 추적이 꺼진 상태에서 전환이 끝나면 Tick도 정지했다. 정적 배경은 이동하지 않는다. SIE 종료 후 검증용 액터를 제거하고 갤러리의 미저장 상태를 유지했다.

## 2026-12-12 배경 천체와 지평선 안개색

M_WW_SkyBackground에서 태양과 달의 원반은 시선의 월드 Z를 기준으로 지평선에서 잘리며, 태양의 산란광은 지평선 아래 약 6도까지 감쇠한다. 태양·달·별의 음수 RGB는 발광에 더하기 전에 0으로 제한했다. 곡선과 MPC의 원본 수치는 유지했다. bg-light-before 및 bg-light-after의 pixels.json에서 자정에 천저를 향한 중심 RGB는 (6.00, 6.57, 6.93)에서 (0.005, 0.074, 0.240)으로 바뀌었다. 6시와 18시의 중심 열에서 수평선 위쪽에는 원반이 남고 아래쪽에는 배경색이 보인다. 768×384 캡처에서 별의 기여도를 비교했을 때 9시에 어두워진 픽셀은 318개에서 0개로 줄었다. 자정에 밝아진 픽셀은 520개로 같았다.

HorizonFogBlend로 배경의 지평선에 WW_Source_C_FogColor를 혼합한다. bg-horizon-fog/pixels.json에는 여섯 시각, 곡선 활성·비활성, 강도 세 단계의 결과가 있다. BP_WW_SkyController에서는 지정한 배경에 강도를 전달하고 FogFarColor를 원래 값과 시간대 색상 사이에서 보간한다. SIE의 ww-signs-bg-fog-half.json과 ww-signs-bg-fog-night.json에서 9시와 21시의 실시간 반영을 확인했다. ww-signs-bg-fog-final.json에서 서로 다른 안개색 두 개로 강도 제한과 해제 시 복구를 검증했다. 갤러리 기본 강도는 0이며 배경 액터를 지정하지 않으면 구름 쪽에만 적용된다. 별도 높이 안개 렌더러와의 합성은 검증하지 않았다.

ww-bg-light-compile.json에서 배경 머티리얼 컴파일 및 저장, ww-signs-bg-final-state.json에서 변경 자산 두 개의 직접 의존성과 갤러리의 9시 복원을 확인했다. 미저장 레벨은 유지했다.

## 2026-12-12 비활성 프리셋 재확인과 96번 지평선 보정

hidden-23-live.json에서 배경만 보였던 프리셋 23개를 에디터의 임시 액터로 조회했다. 메시 컴포넌트 95개 모두 숨김이다. 88개는 CloudMask가 엔진 Black이었다. DA_NotRender의 4개와 나머지 Anomalies 3개는 해당 마스크가 없다. ww-signs-blank-anomalies.json에서 특수 레이어 세 개의 CloudTex는 동일한 기본 텍스처였다. 개별 연출을 식별할 근거가 없어 활성화하지 않았다.

boundary-current의 30번 FanGao에서는 이전 하단 경계가 이번 촬영에서도 보이지 않았다. 96번 WYQ_03은 합성 화면과 Cover 단독 화면에서 같은 지평선 절단이 보였다. M_WW_SkyOcean_Source96에 카메라 시선의 고도에 따른 OceanHorizonFade를 추가했다. 0이면 기존 출력을 유지한다. 0.22, 0.34, 0.45의 비교 후 MI_WW_WYQ_03_Cover만 0.34로 설정했다. 나머지 6개 MI는 0이며 ww-signs-ocean-rim-save.json에 기록했다. 기존 생성기를 다시 실행하면 이 보정도 반영해야 한다.

ocean-confirm/report.json은 저장 직후 640×320, pitch 25도, MotionScale 0에서 네 방향을 비교한 결과다. y=255~308 구간에서 인접 행 RGB 채널의 최대 변화량은 방위각 0, 90, 180, 270도 순서로 157→4, 136→10, 150→5, 136→5였다. 상단 100행의 평균 절대 채널 차이는 최대 0.031 미만이었다. 컴파일 직후의 ocean-rim은 레이어가 표시되지 않아 제외했다. 상단의 어두운 반사와 원본 외관의 일치는 확인하지 않았다. 갤러리의 미저장 상태는 유지했다.

## 2026-12-12 130번 ShuiXia 구름 경계

ShuiXia Top의 돌출부가 CloudRotation을 바꾸면 이동했다. ww-signs-shui-rings.json에서 CloudTop의 UV1 범위는 0~1이고 ww-signs-shui-tex.json에서 CloudMask와 FlowMap은 두 축 모두 Wrap이었다. 두 흐름의 샘플 위치가 가장자리 밖으로 나가면 반대편의 마스크가 보일 수 있다. M_WW_CloudFlow_SourceColor에 FlowEdgeWidth를 추가해 두 샘플을 섞기 전에 각각 B 채널의 가장자리 기여를 감쇠했다. 공유 텍스처의 주소 모드는 그대로다.

shui-test/delta.json에서 폭 0.02, 0.06, 0.10 모두 정지 상태의 문제 영역에서 인접 행 최대 채널 차이를 59에서 3으로 줄였다. 전체 화면 변화가 가장 작은 0.02를 MI_WW_ShuiXia_Top에 적용했다. 다른 15개 인스턴스는 0이다. ww-shui-master.json과 ww-signs-shui-save.json에서 컴파일, 저장 및 모든 인스턴스의 픽셀 셰이더 통계 405를 확인했다. 기존 생성기를 재실행하면 이 옵션도 반영해야 한다.

shui-confirm/metrics.json은 640×320에서 FlowSpeed 0, 0.01, 0.03, 0.08의 순간 캡처다. pitch 9도, yaw 40도의 x=260~559, y=135~204 영역에서 최대 인접 행 차이는 45~68에서 3으로 감소했다. pitch 25도, yaw 0도 우하단에서는 6~26에서 4로 줄었다. 반대 방향 180도에서는 전체 화면의 최대 인접 행 차이가 동일했다. 전 위상이나 다른 프리셋의 시각 일치까지 검증한 결과는 아니다.

## 2026-12-12 수평선과 마스크 스트리밍

MingChaoTianQi(084)와 WYQ_04(097)의 Cover 인스턴스에서 OceanHorizonFade를 각각 0.08과 0.26으로 저장했다. 다른 다섯 인스턴스는 WYQ_03의 0.34를 포함해 기존 값을 유지했다. 생성기를 다시 실행할 때 세 값을 유지해야 한다.

rim-saved-84와 rim-saved-97의 delta.json은 pitch 25도, yaw 0·90·180·270도, 640×320에서 308행과 309행 사이 RGB 절댓값 차이의 평균을 기록한다. 보정을 껐을 때와 켰을 때 084는 88.93~89.02에서 4.01~4.02로, 097은 50.89~53.04에서 4.01~4.04로 줄었다. 이 수치는 해당 화면의 수평선 경계만 평가한다.

016 PaErMiLuoMuDi는 생성 직후 촬영하면 마스크가 흐리다. 갤러리 Simulate에서 RequestWeather로 전환한 뒤 WW_Top의 force_mip_streaming이 켜져 있었고 ListTextures에서 T_Com2_Sky_01A_M의 최대·현재 해상도가 모두 4096×2048이었다. 스트리밍 설정은 유지했다. 004의 원호는 이번 촬영에서 재현되지 않았다. ww-gallery-20261212-142606-697900.json에서 프리셋 149개, 컴포넌트 654개, 인스턴스 651개의 구조 검사 오류는 0건이다.

## 2026-12-12 투명 레이어와 성운

087 ShiWangBiAn은 24개 방향에서 배경 전용 캡처와 비교했다. nebula-views/delta.json에서 pitch 55도, yaw 135도일 때 한 채널에서 차이 8 이상인 픽셀이 37,735개였다. 성운은 유지했다.

017 QiQiu의 Top을 포함한 18개 프리셋의 19개 레이어는 기존 컴포넌트 설정이 숨김이고 실제 CloudMask는 Engine Black이었다. 두 마스터가 투명도에 곱하는 청색 채널은 128×64 표본에서 전부 0이었다. zero-saved.json에 기록한 레이어의 Visible을 끄고 Hidden in Game을 켰으며 WWLayer 메타데이터에 판단 근거를 남겼다. 추후 재생성 시 이 조건을 유지한다. 원 게임에서 동적으로 할당하는 마스크가 있는지는 확인되지 않았다.

ww-signs-zero-live.json에서 Simulate 중 RequestWeather로 18개를 전환해 19개 숨김과 나머지 표시 레이어 26개의 WeatherOpacity 1을 확인했다. ww-gallery-20261212-142959-236885.json과 변경 전 보고서를 비교한 결과 컴포넌트 654개의 메시와 머티리얼 연결은 동일하다. 배경만 표시하는 프리셋은 24개다. QiQiu는 변경 전에도 Top이 완전 투명했다.

## 2026-12-12 날씨 전환 시 이전 값 초기화

BP_WW_SourceTODCycle에 SelectIsolatedWeather(NewIndex)를 추가했다. 24개 배경 전용 프리셋과 55개 날씨 사이에 이름만으로 확정할 수 있는 대응 관계가 없어 선택은 분리했다. 첫 실험에서 6.6시의 54번 날씨에 직전 AtmoLightScale 0.1이 남았다. 이 구간에서 시간대 곡선이 쓰지 않는 대기광까지 초기화하도록 수정했다. 함수 내부의 기본값은 제작 시점 MPC_WW_CloudCard에서 읽어 저장한 상수다. MPC 기본값을 변경하면 이 함수도 맞춰야 한다.

ww-signs-iso-verify.json과 iso-runtime.json에서 9시, 6.6시, 15시에 55개 전체 선택과 재선택, 해제를 포함한 180회 검사를 통과했다. 시계와 주광은 유지했다. 범위 밖 인덱스, 비활성 상태, 연결 누락도 확인했다. ww-signs-iso-tick.json과 ww-signs-iso-return.json에서 15시 26번 적용 후 9시 곡선 17채널을 확인했다. ww-signs-iso-handoff.json에서 맵과 두 Blueprint의 직접 의존성에 MCP나 Toolset이 없음을 확인했다. 패키징은 검사하지 않았다.

## 2026-12-12 구름 조명 방향

여섯 구름 마스터의 인스턴스 480개에서 CloudView297LightDirection의 초기 RGB가 (0,0,-1)이었다. BP_WW_SourceTODCycle의 UpdateCloudLight는 선택 참조 CloudLightController의 양쪽 슬롯에 방향을 전달한다. 갤러리 시각으로 a=(h-6)π/12를 계산해 낮에는 (cos a, 0, -sin a), 밤에는 부호를 뒤집는다. 태양과 달이 바뀌는 지평선에서 방향 전환은 즉시 일어난다. 기존 셰이더의 산란 방향을 기준으로 수평 부호를 결정했다. 이 방식은 갤러리용 근사다.

ww-signs-sun_runtime-corrected.json과 ww-signs-sun_tick-corrected.json에서 016과 087 전환 중 8개 컴포넌트의 방향과 가중치를 확인했다. 11개 시각에 음수와 24시 초과도 포함했다. 별도 정지 캡처에서 AtmoLightScale 0은 방향 차이가 없었다. 0.7에서는 sun-final/delta.json의 016 정면 평균 RGB가 9시 방향 115.506에서 15시 방향 109.454로 내려갔고 반대편은 108.839에서 114.896으로 올라갔다. 세 방향에서 9시와 33시의 픽셀 차이는 0이었다. 087 정면에서는 성운이 보이지 않아 차이가 없었다.

초기 캡처의 복원 변수 충돌은 ww-signs-sun-restore.json과 ww-signs-sun-restore2.json에서 대기광 0 복구 및 이번 검사 액터 4개 제거로 처리했다. 수정한 검사로 재측정했다. ww-signs-sun-final-handoff.json에서 기존 맵의 미저장 상태, 카메라와 선택을 확인했다. 갤러리에는 선택 참조를 저장하지 않았다.

## 2026-12-12 일출과 일몰 구름 조명 전환

BP_WW_SourceTODCycle.UpdateCloudLight에서 기존 방향 벡터에 smoothstep(0, sin(π/24), abs(sin(a)))를 곱했다. 06시와 18시를 기준으로 양쪽 30분씩 방향의 영향을 줄이는 갤러리용 설정이다. 두 시각 전후 35분을 1분 단위로 재고 나머지 정각 22개를 비교했다. 016과 087의 컴포넌트 8개에서 1분 간격 벡터 차이의 최댓값이 약 2에서 0.05002로 감소했다. 처음 검사에서는 테스트 변수명이 컨트롤러 참조를 덮어써 정각 검사가 중단됐다. 수정 후 ww-signs-tw-verify.json에서 164개 시각을 모두 확인했다.

tw-render/metrics.json은 실제 시뮬레이션에서 읽은 벡터를 정지 장면에 적용해 조명만 비교한 결과다. AtmoLightScale 0.7, pitch 45도, yaw 0·135·180도, 640×320에서 016의 경계 직전과 직후 두 1분 구간 중 큰 쪽의 평균 RGB 절댓값 차이가 15.86~20.28에서 0.044 이하로 감소했다. 087은 구름이 보이는 두 방향에서 2.06~2.73에서 0.0062 이하로 감소했다. 양쪽 30분 지점은 전후 픽셀이 동일했다. 전체 시간대의 배경 밝기 변화나 모든 하늘의 일치까지 검증한 결과는 아니다.

## 2026-12-12 시계 재생 제어와 갱신 순서

BP_WW_SkyController에 SetClockPlayback과 SetSkyHour를 추가했다. 재생 여부나 하루 길이를 변경할 때 CurrentHour를 새 시작점으로 사용하고 ResetTODClock으로 경과 시간을 초기화한다. 기존 AutoTime 직접 편집 경로는 유지했다.

두 컨트롤러 모두 Pre Physics에서 실행될 때 Tick을 재활성화한 뒤 배경 1.75시와 구름 1.66667시, 배경 3.75시와 구름 3.66667시를 관찰했다. 하루 96초와 프레임당 약 0.333초 조건에서 한 프레임 차이다. BP_WW_SourceTODCycle의 클래스 기본값만 바꾸면 기존 배치 액터가 이전 그룹을 유지했다. BeginPlay에서 SetTickGroup으로 Post Physics를 지정했다. 별도 배치에서도 이 Blueprint는 같은 그룹을 사용한다.

ww-signs-clk-verify-post.json과 clk-runtime-post.json은 SIE에서 Tick을 직접 호출한 13단계 검사다. 시각, GPU 중복 진행 방지, 배경 커브 40채널과 016·087의 구름 방향을 확인했다. 실제 Tick을 다시 켠 뒤 ww-signs-clk-pause2.json과 ww-signs-clk-resume.json에서 경과 시간 10.67초 동안 1.833334시를 유지했고 96초에서 24초로 하루 길이를 바꿔 재개했다. ww-signs-clk-sync-0~2.json에서 두 시각이 각각 8.500005, 10.833339, 13.166674로 일치했다. ww-signs-clk-handoff.json에서 기존 맵 상태와 두 컨트롤러의 직접 패키지 의존성을 확인했다.

## 2026-12-12 산과 안개 날씨 연동

native-sky-mountain-weather-plan.json의 세 패키지 경로가 기존 날씨 27·29·38번과 각각 일치했다. BP_WW_SourceTODCycle.SelectIsolatedWeather에 두 벡터 쓰기를 추가했다. 27과 38은 같은 색을 사용한다. 29는 MountainColor.a가 0이다. 다른 유효 선택과 해제는 제작 시점의 두 MPC 기본값을 쓴다. 기존 WeatherIndex 직접 편집 경로와 별도 산 날씨 액터는 그대로다.

mount-runtime.json에서 세 시각과 180회 선택을 검사했다. mount-snap.json은 시뮬레이션에서 읽은 네 조합이다. 이 두 색만 바꿔 산과 배경을 640×320, pitch 3도, 네 방향에서 촬영했다. mount-render/metrics.json에 산이 활성화된 16개 프리셋의 결과를 기록했다. MountainFog 9개는 27번과 해제 사이에 채널 최댓값 차이 59 또는 127이 나타났다. 38번은 27번과 같았고 29번은 해제와 같았다. M_WW_Mountains 7개는 정점 색에 따라 TintNear·TintMid·TintFar를 선택하고 Ambient와 Dark를 곱하므로 산 안개 값에는 반응하지 않는다. 이 검사는 두 색의 효과를 분리했으며 전체 날씨의 결과를 비교하지 않았다. ww-gallery-20261212-145031-302196.json에서 구조 검사 오류는 0건이었다.

## 2026-12-12 LuoYiYeWan의 세로 경계

multi-screen에서 다층 레이어 21개를 네 방향으로 촬영했다. LuoYiYeWan BigShape의 첫 번째 레이어는 흐름을 꺼도 세로 경계가 남았고 U 오프셋에 따라 이동했다. luo-layers와 luo-shift에서 확인했다. M_WW_MultiLayerSky에 Sky1SeamWidth를 추가해 첫 번째 레이어의 두 흐름 샘플에서 각각 정수 U 근처만 반대편과 대칭으로 섞었다. 기본값은 0이며 MI_WW_LuoYiYeWan_BigShape에만 0.002를 저장했다. 원본 텍스처와 두 번째 레이어는 유지했다. 이 기능은 텍스처 샘플 두 개를 추가한다. GPU 시간은 측정하지 않았다.

입력 핀 작성 도중 컴파일 경고가 발생해 최초 배경 전용 캡처는 제외했다. ww-luo-seam-master.json에서 최종 컴파일과 저장을 확인하고 인스턴스를 갱신했다. luo-width2/roi.json에서 폭 0, 0.002, 0.005, 0.01, 0.02를 비교했다. luo-moving/roi.json은 640×320, yaw 0도, pitch 25·39·56도, MotionScale 0·1·2·3에서 촬영한 12쌍이다. x=250~299, y는 각도별로 0~89, 90~169, 185~259 영역에서 가로 인접 픽셀의 최대 채널 차이가 9~14에서 5~7로 감소했다. 전체 화면의 평균 RGB 절댓값 차이는 0.0081 이하였다. 모든 위상의 영상 검사는 아니다. ww-gallery-20261212-145516-660792.json에서 구조 검사 오류는 0건이었다.

## 2026-12-12 번호 선택과 패키지 참조

ww-signs-cook-walk.json에서 두 맵으로부터 도달 가능한 프리셋이 2개였다. BP_WW_WeatherController.SkyPresetCatalog에 149개 Actor 소프트 클래스 참조를 기존 번호 순으로 저장했다. RequestPresetByIndex가 범위를 검사한 뒤 선택한 클래스만 동기 로드하고 Actor 클래스 변환 후 기존 RequestWeather에 전달한다. ww-signs-cat-finish.json의 컴파일 오류와 경고는 0건이다. catalog-live.json에서 SIE로 149개를 즉시 전환해 생성 클래스와 컴포넌트 654개를 확인했다. ww-signs-cat-mid.json과 ww-signs-cat-ended.json에서 148→39 전환 중 범위 밖 입력을 무시하고 마지막 가중치가 0과 1이 된 것을 확인했다. 에디터에 이미 로드된 클래스가 있어 첫 디스크 로드 지연은 측정하지 않았다.

catalog-deps.json에서 L_WW_SkyGallery는 149개, 독립 볼륨 맵은 0개에 도달한다. 컨트롤러의 프리셋 직접 참조는 소프트 149개, 하드 0개다. Study 폴더의 1,397개 패키지를 시작점으로 하드·소프트·관리 참조를 순회했다. 실행용 그래프 1,427개, 에디터 참조 포함 그래프 1,435개에서 MCP 및 Toolset 패키지명은 발견되지 않았다. catalog-all-refs.json의 UnrealEd는 에디터 참조를 포함할 때만 나타났다. InterchangeAssets의 표준 glTF 머티리얼 의존성이 있다. 플러그인을 끈 상태의 로드, 쿠킹과 패키지 실행은 미실시다. ww-gallery-20261212-150007-587136.json에서 번호 순서와 참조 유형을 포함한 검사 오류는 0건이었다.

## 2026-12-12 갤러리 전체 표시 검사와 XinHu 경계

fullvis-day와 fullvis-night의 stats.json은 각각 9시와 0시의 SIE 기록이다. RequestPresetByIndex로 전환 직후 배경과 활성 프리셋만 192×192, FOV 100도, pitch 8도 네 방위 및 천정으로 촬영했다. 프리셋 1,490장과 배경 기준 10장을 비교했다. 배경과 채널 차이가 8 이상인 픽셀 수를 세고 그중 가장 큰 채널과 방향의 값을 사용했다. 표시 레이어가 있는 125개에서 이 수치의 최솟값은 낮 1,826개, 밤 1,059개였다. 나머지 24개는 두 시각 모두 기준을 넘은 픽셀이 없었다. 이 검사는 표시 여부를 다루며 전환 직후의 텍스처 해상도, 모든 레이어의 기여, 원 게임과의 시각 일치까지 보장하지 않는다.

126 XinHu의 수평선 아래로 이어지는 검은 경계를 xin-parts에서 Cover로 분리했다. M_WW_MilkyWay_Source0805_LCL에 카메라 벡터의 수직 성분으로 투명도를 조절하는 MilkyWayHorizonFade를 추가했다. 0, 0.04, 0.08, 0.12, 0.18을 비교하고 MI_WW_XinHu_Cover에만 0.12를 저장했다. 같은 마스터의 다른 세 인스턴스는 0이다. ww-xin-master.json과 ww-signs-xin-save.json에서 저장을 확인했다.

xin-committed/delta.json은 수정 후 SIE에서 pitch 5도 네 방향으로 저장값과 0을 비교한 결과다. 640×320에서 y=157~210과 다음 행의 최대 채널 차이가 오전 9시에 116에서 15~21로, 자정에 77~78에서 18~25로 감소했다. ww-gallery-20261212-150537-039702.json에서 전체 구조 검사 오류는 0건이다. 두 임시 캡처 액터를 제거하고 원래 갤러리 9개 액터와 선택 상태를 확인했다.

## 2026-12-12 WYQ 수평선 보정과 흐름 레이어 재검사

028 CiBaoHouZhi와 050 XingMenBOSS는 pair2850과 pair-neg에서 Cover를 분리하고 흐름과 두 번째 색상 입력을 바꿔 비교했다. 어두운 영역의 대비를 확인하기 위해 캡처 노출도 바꿨다. 이전 쐐기 경계를 명확히 재현하지 못해 두 자산은 유지했다. 050의 실제 두 번째 색상 입력은 꺼져 있다.

전체 낮 촬영본에서 인접 행 차이가 가장 컸던 095·093·094·098은 M_WW_SkyOcean_Source96을 공유했다. wyq-four/metrics.json에서 폭 0, 0.06, 0.08, 0.12, 0.18, 0.22, 0.26, 0.30, 0.34를 비교했다. OceanHorizonFade를 093 WYQIdle 0.08, 094 WYQ_01 0.26, 095 WYQ_02 0.30, 098 WYQ_05 0.26으로 저장했다. 084·096·097은 기존 0.08·0.34·0.26을 유지했다.

wyq-live/metrics.json은 7개 프리셋을 RequestPresetByIndex로 선택한 후 오전 9시와 자정, 네 방향에서 보정값과 0을 비교한 112장이다. 640×320, pitch 8도, FOV 90도에서 y=165~213의 각 픽셀과 바로 아래 픽셀의 RGB 차이 중 가장 큰 값을 가로로 평균한 뒤 전체 행과 방향 중 최댓값을 구했다. 093은 오전 140에서 9로, 자정 53에서 8로 감소했다. 094와 098은 각각 58과 90에서 4로, 095는 207과 226에서 4로 줄었다. 하늘 전체의 색상이나 원본 일치를 측정한 값은 아니다. ww-gallery-20261212-151033-258641.json에서 구조 검사 오류는 0건이었다.

## 2026-12-12 흐름형·다층 구름의 시각별 조명

007 DiSiTaiDiRiYueTongHui의 틈은 seven-angle에서 CloudRotation 0, 0.05, 0.25에 따라 움직였고 기본 시점에서 태양을 드러냈다. 메시 수정은 하지 않았다. 여섯 마스터의 ReconstructionViewLightDirection을 사용하는 17개 프리셋의 23개 인스턴스가 동일한 고정 방향을 썼다. flow-light-probe/delta.json은 AtmoLightScale 0.7에서 광원 벡터의 X 부호를 바꿔 두 시야를 비교한 기록이다. 21개 레이어는 yaw 0과 180에서 반대 방향으로 밝기가 변했다. 147 Cover는 한쪽으로만 표시되는 카드로 정면에서 변화 부호가 반대였고 038 BigShape는 두 시야에서 차이가 없었다. 이 두 경우의 시각적 일치는 미확정이다.

BP_WW_SourceTODCycle.UpdateCloudLight에서 기존 선택 참조가 있을 때 두 슬롯의 추가 광원 입력에 같은 월드 방향을 전달한다. DisconnectCloudLight는 일반 구름에 (0,0,-1), 추가 레이어에 (0.072236,0.687278,-0.722794)를 쓰고 참조를 해제한다. 외부에서 바꾼 값을 캐시하지 않는다. ww-signs-flow-light-mid.json 및 mid15에서 007→035 전환 중 9시와 15시의 방향과 가중치를 확인했다. ww-signs-flow-disc-test.json에서 23개 레이어의 11시각 입력, 016을 포함한 기본 방향 복구 및 미연결 호출을 검증했다. 입력 검사는 전체 253가지 조합의 화면 비교를 뜻하지 않는다. ww-signs-flow-disc-handoff.json에서 갤러리의 기존 미저장 상태와 선택을 확인했다.

## 2026-12-12 038·147 광원 방향 재검증

twoangle-probe에서 각 레이어를 17개 시야로 분리해 비교했다. 038 LaHaiLuoYinTian의 BigShape는 pitch 45도에서 보이지 않았지만 9도에서는 광원에 반응했다. 147 DSLHJYYJM_Q2_LaunchScene Cover는 정면에서 반대로 반응했다. ww-signs-twoangle-norm.json에서 로컬 위치 단위 벡터와 정점 법선의 내적은 CloudTop에서 -0.998~-0.915, SM_Lau_Sky_05AS에서는 삼각형 코너 420개 모두 +0.764~+0.998이었다.

147의 WW_Cover에 WW_OutwardCloudNormal 컴포넌트 태그를 추가했다. BP_WW_SourceTODCycle.UpdateCloudLight에서 해당 태그가 있을 때만 ReconstructionViewLightDirection을 반전한다. 메시의 법선과 탄젠트, 머티리얼의 고정 방향은 유지했다. DisconnectCloudLight의 복원은 반전을 거치지 않는다. audit_gallery.py에서 현재 태그 위치와 메시 이름을 검사한다. 새 메시의 방향은 별도 검사가 필요하다.

ww-signs-outward-test.json에서 23개 레이어의 11시각 및 복원을 확인했다. ww-signs-outward-capture.json에서 147→038 전환 가중치 0.25와 0.75를 확인했다. 이후 개별 레이어 비교를 위해 캡처 중 가중치를 1로 고정하고 흐름을 멈췄다. outward-live/metrics.json에서 9시 배경을 유지하고 9시와 15시의 광원만 바꿨을 때 147의 여섯 시야와 038의 낮은 세 시야에서 9시 방향이 더 밝았다. 038의 높은 세 시야는 변화가 없었다. ww-gallery-20261212-152004-463629.json의 태그 및 구조 검사 오류는 0건이다.

## 2026-12-12 전환 종료 및 반투명 레이어 확인

PID 7000에서 갤러리 SIE 9시, 192×192, FOV 100도, 방위 네 방향과 천정을 사용했다. fade_end_a/b/c에서 각 번호 i를 활성화한 후 (i+1)%149로 즉시 전환했다. 이전 슬롯의 WeatherOpacity 0과 배경만 남았을 때의 RGB 일치를 745개 시야에서 확인했다. ml_b/c/d에서는 각 활성 프리셋을 1로 촬영하고 SIE 내 동적 머티리얼에 직접 0.5를 써서 비교했다. 실행 중 WeatherBlend와 StartTime의 외부 쓰기가 거부되어 실제 5초 시점 측정은 제외했다. 125개에서 배경 대비 RGB 절대차 합의 비율은 0.4355~0.7056이었다. VisibleLayers=0인 24개는 두 값 모두 배경과 같았다. 이 결과는 원본 지역별 의도나 전환 곡선의 정확성을 보증하지 않는다.

python cubeless/studies/wuthering-waves-sky/check_fade.py cubeless/records/operations/wuthering-sky-20261211 로 기존 캡처를 다시 검사한다. Pillow가 필요하다. 오류 0건. ww-signs-fade-stop/clean/state/recheck.json에서 SIE 종료, 임시 카메라 제거, 기존 갤러리만 미저장임을 확인했다. 작업 중 뷰포트 방향과 선택이 변경되어 사용자 조작 가능성을 고려해 최신 상태를 유지했다.

## 2026-12-12 전환 도중 출발 날씨로 복귀

ww-signs-rev-before-turn.json에서 147→038의 36.11% 지점에 147을 요청하자 양쪽이 모두 147이 되고 038 가중치가 즉시 사라졌다. BP_WW_WeatherController.RequestWeather는 두 액터가 유효하고 출발 클래스를 요청하면 액터와 클래스 슬롯을 서로 교환한다. 기존 진행률 b와 새 전체 구간 시간 D에 대해 StartTime을 액터 나이에서 (1-b)×D를 뺀 값으로 설정한다. 따라서 반환에 필요한 시간은 b×D이며 D가 0 이하면 즉시 완료한다. 다른 세 번째 프리셋은 기존처럼 우세한 슬롯만 승계하므로 그 경우에는 두 레이어의 연속성을 보장하지 않는다.

ww-signs-rev-apply.json 컴파일 오류 및 경고 0건. rev-round에서 30.56% 지점의 두 번 역전과 실제 경과 시간을 확인했다. rev-all에서 149개 즉시 복귀와 중복 및 범위 밖 요청 거부를 확인했다. rev-finish는 진행률 91.5%에서 종료 판정을 일찍 실행했다. 새 SIE의 rev-confirm-turn 및 rev-confirm-end에서 61.4% 지점에 교환한 두 액터와 9개 MID의 값이 유지되고 복귀 완료 후 0과 1 및 Tick 정지를 확인했다. 화면 픽셀의 연속성은 측정하지 않았다. rev-confirm-handoff에서 갤러리 미저장 상태를 유지했고 ww-gallery-20261212-152847-575775.json의 구조 오류는 0건이다.

## 2026-12-12 전환 도중 세 번째 프리셋 요청

BP_WW_WeatherController의 RequestWeather와 EventGraph를 수정했다. 유효한 두 액터가 0<b<1로 혼합 중일 때 양수 시간 D의 세 번째 요청을 받으면 각 전체 구간의 시간을 D/(2-b)로 설정한다. 첫 구간은 현재 진행률 b부터 이어가며 끝에 도달해야 다음 액터를 생성한다. 따라서 세 번째 날씨 표시에는 지연이 생기며 현재 두 액터의 가중치는 요청 순간 유지된다. Accepted는 예약 수락이며 나중의 생성 성공까지 보증하지 않는다. README에 교체 및 취소 규칙을 기록했다.

ww-signs-queue-mid/stage1/stage2/end에서 147→038 전환 38.89%에 035 예약, 취소, 교체 후 007 도달을 확인했다. queue-all에서 149개 즉시 복귀를 확인하고 queue-cancel에서 역전과 0초 요청의 예약 해제를 확인했다. 수동 재생 시 예약 해제를 추가한 뒤 queue-restart 컴파일 오류 및 경고 0건, queue2-manual에서 즉시 재생 후 038 유지, queue2-mid/stage/next/end에서 19.44%의 기존 가중치 유지, 038→007 후 Tick 종료를 확인했다. 화면 픽셀이나 정확한 완료 프레임을 측정하지 않았다. queue2-handoff에서 미저장 갤러리를 유지했고 ww-gallery-20261212-153233-920443.json 구조 검사 오류는 0건이다.

## 2026-12-12 구름 조명 런타임 연결

BP_WW_SourceTODCycle.ConnectCloudLight(Controller)를 추가했다. 기존 연결을 해제하고 새 컨트롤러의 두 슬롯에 현재 시계의 방향을 적용한다. 기본 참조는 비워 두었다. 최초 컴파일에서 MPC 읽기 실행 핀이 빠진 경고를 확인해 실행 경로에 연결했고 ww-signs-dusk-link.json에서 컴파일 오류와 경고가 0건이었다.

SIE에서 149개 프리셋의 표시 레이어 235개 중 CloudView297LightDirection 99개, ReconstructionViewLightDirection 23개를 확인했다. ww-signs-dusk2-check.json에서 각 레이어의 05:45, 06:00, 06:15, 17:45, 18:00, 18:15 방향 732개가 허용 오차 0.0001 이내였다. 빈 참조 입력 시 기존 연결 유지도 확인했다. dusk2-tick과 dusk2-follow에서는 147→038 전환 도중 9시 연결 직후와 15시 변경 후 자동 Tick에서 네 방향을 검사했다. 이 검사는 렌더링 픽셀 비교를 포함하지 않는다. dusk2-handoff에서 미저장 갤러리만 유지됐으며 ww-gallery-20261212-153544-965808.json 구조 검사 오류는 0건이다.

## 2026-12-12 일출·일몰의 렌더링 비교

갤러리 SIE에서 9시 배경과 시각을 고정했다. ConnectCloudLight 연결 후 UpdateCloudLight의 시각만 6시 및 18시 기준 -15분, -1분, 정각, +1분, +15분으로 바꿨다. 149개 중 방향 파라미터가 있는 122개 레이어가 포함된 97개 프리셋을 다섯 방향에서 128×128로 촬영했다. 4,850장 모두 같은 프리셋 안에서 시뮬레이션 한 프레임에 비교했다. 각 프리셋은 두 시각 모두 ±15분 사이 최소 한 방향에서 RGB가 달라졌다. 레이어별 기여도와 실제 배경 시간 진행은 이 검사 범위 밖이다.

python cubeless/studies/wuthering-waves-sky/check_twilight.py cubeless/records/operations/wuthering-sky-20261211/sunstep 명령으로 비교한다. 정각과 ±1분 비교의 시야별 평균 절대 RGB 차이는 최대 0.0291/255였다. 31,784,960개 픽셀 비교 중 한 채널 이상 32단계 이상 달라진 경우는 8건, 최대 34단계였다. sun-hi에서 005, 056, 107의 두 방향을 MotionScale 0으로 고정하고 640×640으로 재검사했다. sunhi_check.py에서 동일 조명 반복 캡처는 일치했다. 정각과 +1분 사이 최대 채널 차이는 21이었다. 국소 차이의 원인은 확정하지 않았고 조명 곡선을 유지했다. ww-signs-sunstep-stop/clean/handoff에서 SIE 종료 및 임시 카메라 제거와 기존 갤러리 미저장 상태를 확인했다.

## 2026-12-12 갤러리 24시각 합성 검사

PID 7000 SIE에서 149개 프리셋과 배경 단독을 0~23시 정각, 수평 네 방향과 천정, 96×96 FOV 100도로 18,000장 촬영했다. 시각마다 SetSkyHour와 ApplySourceTODCycle을 호출하고 EvaluatedHour를 확인했다. ConnectCloudLight를 사용했고 MilkyWayClockFade는 0이었다. 실제 시간 연속 재생이나 전체 레벨의 렌더링과는 조건이 다르다.

python cubeless/studies/wuthering-waves-sky/check_hourly.py cubeless/records/operations/wuthering-sky-20261211/hourly 로 재검사한다. Pillow가 필요하다. 24개 배경은 모두 달랐다. 3,576개 조합에서 125개 프리셋은 매시 최소 한 시야에서 배경과 차이가 있었고 24개는 항상 배경과 같았다. 단일 시야 전체가 8비트 휘도 0 또는 255인 경우는 없었다. 개별 레이어의 가시성과 기준 화면 일치까지 증명하지 않는다.

hourly-hi에서 078 8시, 031 18시, 088 12시의 낮은 대비를 512×512로 재확인했다. 126은 배경 대비 휘도 0 증가량이 5시 천정에서 9,216개 중 8,344개로 가장 컸다. hourly-xin에서 자정 천정의 휘도 0 픽셀은 262,144개 중 배경만 200,935개, BigShape 추가 시 200,934개, Cover 추가 시 237,230개였다. 자정과 정오 모두 Cover와 전체 합성 결과가 천정에서는 같고 수평 네 방향에서는 달랐다. 어두운 정도의 근거가 부족해 설정을 유지했다. ww-signs-hourly-stop/clean/handoff에서 임시 카메라 제거 및 SIE 종료를 확인했다. 기존 갤러리 미저장 상태와 작업 중 변경된 최신 시점을 유지했다.

## 2026-12-12 은하수 페이드 실시간 갱신

ww-signs-mwrt-before.json에서 126번 전환 완료 후 MilkyWayClockFade를 직접 1로 바꿔도 MID에는 0이 남았다. BP_WW_WeatherController.SetMilkyWayClockFade(Strength)에서 값을 0~1로 제한하고 유효한 두 액터의 컴포넌트에 즉시 전달한다. 기존 기본값은 0이다. ForEachLoop의 실행 핀 이름을 Exec으로 수정한 뒤 mwrt-resume 컴파일 경고와 오류는 0건이었다.

mwrt-test에서 은하수 레이어 17개에 범위 안팎 입력을 확인했다. mwrt-queue에서 126→042 전환 중 가중치, Tick, 시간, 예약이 유지됐고 새로 선택한 119의 두 은하수에도 설정이 이어졌다. mwrt-render의 750장과 mwrt/metrics.json에서 15개 프리셋의 자정·정오, 5개 방향, 192×192 화면을 비교했다. 특수 규칙의 073은 변화가 없었다. 나머지 14개는 정오 강도 1에서 은하수만 제외한 기준 화면과 RGB가 일치했다. 0.5에서는 기준 대비 RGB 절대차의 합이 0과 1의 결과 사이였다. 모든 자정 화면과 0으로 돌린 화면은 원래 값과 같았다. mwrt-handoff에서 기존 미저장 갤러리만 유지했고 ww-gallery-20261212-154548-962750.json 구조 검사 오류는 0건이었다.

## 2026-12-12 갤러리의 카메라 충돌 및 이동

ww-signs-track-coll2에서 프리셋의 654개 컴포넌트는 NoCollision이었다. track-actors와 track-trace3에서 갤러리 WW_Background와 WW_CloudTop_Preview의 BlockAll 및 카메라 단순 충돌 검사가 시작 지점부터 배경에 막히는 문제를 확인했다. 두 컴포넌트만 NoCollision으로 변경했다. 원래부터 갤러리가 미저장 상태여서 맵을 저장하지 않았다. 맵을 저장하지 않고 닫으면 이 수정도 사라진다. 같은 갤러리의 에디터 월드에서 disable_gallery_collision.py로 재적용할 수 있다.

track-trace-after에서 3개 선분의 단순 및 복잡 카메라 검사 모두 충돌이 없었다. track-queue, track-qmid, track-qend에서 카메라 XY를 (300000,150000), (-430000,277500), (-500000,-130000)으로 바꾸며 147→038→007 예약 전환을 검사했다. 양쪽 액터 위치는 카메라의 XY, 컨트롤러의 Z와 일치했고 고정 배경은 원점을 유지했다. track-clean, track-handoff에서 임시 카메라 제거와 갤러리 미저장 상태를 확인했다. audit_gallery.py에 프리셋 및 현재 열린 갤러리 두 액터의 충돌 검사를 추가했다. ww-gallery-20261212-154941-071621.json 오류 0건.

## 2026-12-12 개별 레이어 기여도 및 102번 UV 보정

check_layers.py에 cubeless/records/operations/wuthering-sky-20261211/contrib 폴더를 전달하면 수정 전 자정·정오 5개 시야의 전체 합성과 한 레이어씩 제외한 캡처를 비교한다. 표시 레이어 235개 중 218개가 최소 한 시각과 방향에서 RGB에 기여했다. 차이가 없던 17개를 재검사했다.

102 ZongDuRiYueTongHui의 WW_BigShape는 SM_Com2_Sky_20AH의 UV1을 사용해 투명했다. ww-signs-iso102-uv.json에서 UV1의 삼각형 코너 150개는 모두 (0,0), UV0은 고유 좌표 36개였다. focus102에서 기존 화면은 배경과 같았고 UV0만 바꿔도 차이가 나타났다. 기록된 UseUV2 스위치는 true지만 이 프로젝트의 머티리얼은 해당 값을 UV1 선택으로 해석해 MI_WW_ZongDuRiYueTongHui_BigShape 한 곳에서만 0으로 보정했다. 원본의 투영 방식과 동일하다는 의미는 아니다. ww-signs-iso102-fix.json에서 픽셀 셰이더 명령 236개 및 저장을 확인했다. ww-gallery-20261212-155357-080546.json 검사 오류 0건.

contrib2에서 102의 기본 날씨에 대해 같은 방식으로 재검사해 BigShape 제외 시 RGB 절대차 합 699093을 확인했다. 나머지 16개는 SelectIsolatedWeather(27)에서 9개 MountainFog 레이어가 기여했고 052, 058, 061, 062, 063, 083, 084의 WW_Mountain은 여전히 차이가 없었다. contrib/iso-data.json에서 이들 SM_Mountain의 월드 중심 Z는 약 -697257cm였다. 두 차례의 SIE 종료와 임시 카메라 제거를 마쳤고 기존 미저장 갤러리를 유지했다.

## 2026-12-12 산 레이어 미리보기

SM_Mountain은 12개 삼각형으로 구성되어 있고 월드 위치가 수평선에서 크게 벗어나 있다. 원래 사용 조건을 확정하지 못해 원본 메시와 프리셋은 보존했다. 세 거리별 정점 색으로 M_WW_Mountains의 TintNear/Mid/Far를 선택하는 별도 독자 제작 메시 SM_WW_StudyRidges를 저장했다. 2,048구간 × 3층 × 2삼각형이며 충돌은 사용하지 않는다. BP_WW_WeatherController에서 PreviewMountainRidges 기본값은 false다. SetMountainPreview는 양쪽 프리셋의 보이는 SM_Mountain만 교체하며 껐을 때 미리보기 메시를 원래대로 되돌린다.

ww-signs-ridge-all에서 숨긴 메시까지 교체되는 문제를 확인하고 ridge-guard에서 IsVisible 조건을 추가했다. ridge-v2에서 149개 프리셋의 654개 컴포넌트 중 052, 058, 061, 062, 063, 083, 084의 일곱 곳만 바뀌고 모두 복원됐다. ridge-final의 자정과 정오 네 방향 768×320 캡처 168장에서 켰을 때 56개 화면이 달라지고 껐을 때 56개 모두 RGB가 원래 값과 같았다. ridge-init/swap/done에서 052→058→084 예약 전환 중 현재 가중치와 미리보기 유지 및 종료 후 복원을 확인했다. ridge-handoff에서 기존 갤러리 미저장 상태를 확인했다. ww-gallery-20261212-155912-638502.json 오류 0건. 원본과의 동등성과 패키지 실행은 검증하지 않았다.

## 2026-12-12 052 등 여섯 BigShape의 수직 경계 보정

능선 미리보기에서 보이던 수직 절단을 cut52-before의 단독 캡처로 CloudBigShape에 한정했다. M_WW_Clouds_SourceNoWater에 UV0 양끝의 알파를 감쇠하는 CardHorizontalFeather를 기본 0으로 추가했다. ww-cut52-master.json에서 현재 셰이더 리소스 검증과 저장을 확인했다. 최초 비교 직후 BigShape 6개의 픽셀 셰이더 통계가 0이라 배경만 나온 캡처를 제외했다. ww-signs-cut52-refresh에서 해당 인스턴스를 갱신하고 cut52try-0에서 기존 경계가 다시 재현되는 것을 확인했다.

052에서 0, 0.02, 0.04, 0.06, 0.08, 0.12를 비교해 052, 058, 061, 062, 063, 083의 BigShape만 0.06으로 저장했다. ww-signs-cut52-save에서 Top 6개는 0이고 12개 모두 픽셀 명령 수 383이었다. cut52-before 및 cut52-after에서 정오, 768×320, yaw 0, pitch 5, 회전 오프셋 0/0.1/0.25/0.5/0.75로 검사했다. cut52_measure.py의 x=235~246, y=60~185에서 인접 열의 RGB 절대차 합 최댓값은 2530에서 239로 줄었다. Top 단독 30장은 변경 전후가 일치했다. cut52-ridge에서 동일한 30개 조건으로 미리보기를 켰고 052 오프셋 0.1의 합성에서 직선 끝이 사라졌다. 다른 방위와 연속적인 시간 진행까지 검사한 결과는 아니다. ww-gallery-20261212-160306-235023.json 구조 검사 오류 0건. cut52-final에서 SIE와 임시 카메라를 정리하고 기존 갤러리 미저장 상태를 유지했다.

## 2026-12-12 CloudBigShape 양끝 검사

ww-signs-cardscan-uv.json의 UV0 양끝 로컬 방위 -144도와 108도에 컴포넌트 yaw를 더해 시야 중앙에 경계를 맞췄다. 정오, pitch 0, 512×384, 단독 레이어와 배경을 합성했다. MotionScale 0에서 Rotation 0, 0.12, 0.25, 0.5, 0.75를 썼다. 030 및 119는 해당 회전 입력이 없어 한 상태만 검사했다.

M_WW_Clouds_SourceWater_4c881b06, d83dccae에 CardHorizontalFeather 기본 0을 추가했다. ww-cardscan-master.json에서 native 컴파일 및 저장에 성공했다. cardscan-refresh에서 통계가 0이던 인스턴스 4개를 갱신했다. cardprobe에서 0, 0.04, 0.08, 0.12를 비교해 003, 012, 070, 086, 148의 BigShape에만 0.08을 적용했다. cardscan-save에서 함께 확인한 Top 7개는 0이었다.

cardstats.py로 cardedges와 cardend에서 화면 상단 192행의 255·256열 사이 RGB 절대차 합을 비교했다. 수정한 5개 프리셋의 양끝과 회전 5개 조합에서 최대 13716이 302로 감소했다. 최종 15개 프리셋의 134장에서도 최댓값은 302였다. 이 수치는 검사한 경계의 국소 지표다. audit_gallery.py는 CloudBigShape 13개의 보정값과 메시를 확인한다. ww-gallery-20261212-160707-445714.json 오류 0건. cardscan-handoff에서 SIE 종료, 카메라 제거와 기존 갤러리 미저장 상태를 확인했다.

## 2026-12-12 숨김 레이어 및 볼륨 구름 날씨

hidden-check에서 배경만 보인 24개 프리셋의 메시와 머티리얼이 있는 숨김 컴포넌트 96개를 SIE에서 하나씩 활성화해 자정·정오 5방향으로 검사했다. metrics.json에서 92개는 배경과 차이가 없었다. 067, 077, 082의 Anomalies는 같은 파라미터를 가진 숨긴 레이어가 33개에 이르며, 112는 DA_NotRender의 BigShape였다. 별도 활성화 근거가 없어 기본 상태를 유지했다.

프로젝트에 기록된 volumetric-source-presets.json의 10개 ID를 BP_WW_VolumetricCloud.SetVolumeWeather와 Materials/VolumeWeather에 연결했다. ww-signs-vol-mi2에서 각 MI의 픽셀 명령 수는 341이었다. vol-link 컴파일 경고와 오류는 0건이다. vol-verify에서 10개 ID를 양방향으로 순회하고 잘못된 번호 4개와 0 복원을 검사했다. vol-runtime에서 512×288 SIE 캡처 11장을 비교했다. 구름량 0인 항목 간 작은 차이가 있어 vol-control에서 두께만 2km로 고정하고 재촬영했다. 이때 35006·35007·35012는 RGB가 같았고 나머지 7개는 기준 대비 평균 RGB 절대차가 6.219~56.837이었다. 미저장 맵을 전환하지 않고 기존 갤러리에서 임시 볼륨과 대기, 카메라를 사용했다. vol-clean과 vol-handoff에서 임시 액터 제거 및 기존 조명과 미저장 상태를 확인했다. ww-gallery-20261212-161255-612040.json에서 10개 MI의 참조와 파라미터를 포함해 오류 0건이다. 원본 실행 화면과 독립 패키지 실행은 검증하지 않았다.

## 2026-12-12 볼륨 구름 바람과 내부 발광

M_WW_VolumetricCloud의 두 노이즈 좌표에 Y축 이동을 연결하고 7개 인스턴스에 XY 속도를 적용했다. 35004만 색 (0.697917, 0.818989, 1), 강도 0.8, 간격 10~20초로 구름 밀도에 따른 국소 발광을 추가했다. 속도 단위와 발광 분포, 지속 시간은 프로젝트 추정이다. ww-storm-master.json에서 컴파일과 저장을 확인했다.

storm-render의 512×288 102장에서 같은 시각의 발광 유무, Y 이동 유무를 비교했다. 구름량 양수 7개는 0초와 60초가 달랐다. 35004는 발광 유무의 RGB 평균 절대차가 4.0초 0, 4.12초 6.8204, 4.5초 4.3314, 5초 0, 22.21초 5.6908이었다. 4.12초에 다른 9개는 차이가 없었다. storm-live에서 35003의 게임 시간 37.07초와 45.07초 캡처가 달랐다. 최초 회귀 검사에서 직전 선택인 35003을 기본값으로 잘못 비교했다. ww-signs-storm-regress2.json에서 ID 0의 기본 마스터를 명시적으로 확인한 뒤 10종 양방향 전환과 복원이 통과했다. storm-clean 및 storm-handoff에서 임시 액터 제거와 이전 갤러리 미저장 상태를 확인했다. ww-gallery-20261212-161621-170031.json 구조 오류 0건.

## 2026-12-12 볼륨 날씨와 색상 연동

BP_WW_VolumetricCloud.SetLinkedWeather를 추가했다. ww-signs-volmatch-apply/test/mpc 기록에서 컴파일, 시간대 5개별 10종과 초기화, 잘못된 인수의 상태 보존을 확인했다. 별도로 9시, 6.6시, 15시의 33개 조합에서 MPC 값을 예상값과 대조했다.

첫 캡처는 컴포넌트 숨김 상태가 다음 비교에 영향을 줘 제외했다. 같은 세션의 linked-volume-actor도 제외했다. 새 시뮬레이션에서 linked-volume-120으로 다시 촬영했다. 120번의 WW_Top은 10종 모두 표시 상태였고 8종에서 화면 차이가 있었다. 나머지 35005와 35012는 Translucency가 0인 안개 설정이다. ww-signs-volmatch-render5 및 volmatch-recheck-clean에서 재검증과 정리를 확인했다. linked-volume-39는 39번 9시, 피치 32도, 요 110도에서 날씨마다 합성, 볼륨만, 카드만, 배경을 각각 480×270으로 촬영했다. 합성에서 카드 제거 시 RGB 평균 절대차는 5.80~12.54였다. 볼륨 제거 시 구름량 양수 7종은 10.43~47.26, 구름량 0인 3종은 0.05~0.35였다. 이 수치는 레이어 기여도만 측정한다.

ww-signs-volmatch-clean/handoff에서 임시 액터 3개를 제거하고 기존 미저장 갤러리와 카메라를 유지했다. volmatch-deps2에서 두 레벨 모두 프리셋 149개에 도달하며 컨트롤러의 직접 참조는 소프트 149개, 하드 0개다. ww-gallery-20261212-162122-719086.json에서 구조 오류 0건을 확인했다.

## 2026-12-12 갤러리 통합 액터

BP_WW_GalleryCloud는 기존 볼륨 Blueprint를 상속하고 SkyAtmosphereComponent를 추가한다. ww-signs-combo-wire에서 컴파일 오류와 경고 0건을 확인했다. combo-test에서 시작값 35004로 1km 구름층과 날씨 39번이 함께 적용됐다. combo-switch에서 5개 시간대 전환과 초기화를 검증했다. combo-39의 40장 비교에서 구름량 양수 7종의 볼륨 제거 차이는 10.31~48.98, 10종의 카드 제거 차이는 5.95~11.91이었다.

상속받은 동일 템플릿이 여러 핸들로 조회되어 audit_gallery.py에서 오브젝트 경로로 중복을 제거했다. ww-gallery-20261212-162541-729323.json에서 오류 0건을 확인했다. combo-clean과 combo-post에서 기존 액터 9개와 갤러리만 미저장 상태임을 확인했다.

## 2026-12-12 해수면 하늘 6종의 수평선

052·058·061·062·063·083은 M_WW_SkyOcean을 사용하는 Cover가 있다. 052에서 HorizonFade를 0.04에서 0.08 이상으로 넓히면 메시 하단이 계단처럼 노출됐다. sea6-trial에서 확인했다. 상단만 조정하도록 HorizonUpperFade를 추가하고 smoothstep의 하한은 -HorizonFade, 상한은 max(HorizonFade, HorizonUpperFade)로 계산했다. 기본값 0은 기존의 양수 폭을 유지한다. sea6-upper에서 0, 0.08, 0.12, 0.16, 0.20, 0.24를 비교해 정오의 경계와 상단 무늬 변화, 자정의 밝기 변화를 고려해 0.12를 선택했다. 이 값은 프로젝트에서 정한 근삿값이다.

ww-signs-sea6-master와 sea6-save에 마스터 및 인스턴스 6개 저장을 기록했다. sea6-final은 재실행 후 각 MID의 저장값과 0을 비교한 768×320 이미지 96장이다. 피치 5도, 요 0·90·180·270도, 자정과 정오에 촬영했다. sea6_measure.py는 y=118~209에서 다음 행과의 RGB 절대차를 가로와 채널에 대해 평균했다. 24개 시점 중 최대치는 정오 8.909에서 5.152로 감소했고 자정 2.096에서 2.144로 늘었다. 맨 위 90행의 평균 절대차 최댓값은 정오 0.1038, 자정 0.0075였다. 수평선 밖의 모든 픽셀이 같은 것은 아니다. ww-gallery-20261212-162938-241525.json에서 구조 오류 0건, sea6c-clean 및 sea6-end에서 임시 카메라 제거와 기존 미저장 맵 유지를 확인했다.

## 2026-12-12 시작 시 구름 조명 연결과 즉시 전환

ww-signs-autoday-before에서 09시의 갤러리 주기는 활성 상태였지만 CloudLightController는 비어 있었다. BP_WW_SourceTODCycle.BeginPlay에 TryAutoConnectCloudLight를 연결했다. 기존 지정과 DisableAutomaticCloudLight를 우선하고 컨트롤러가 정확히 한 개일 때 ConnectCloudLight를 호출한다. autoday-live에서 자동 연결을 확인했다. autoday-guards에서는 비활성화와 단일 컨트롤러 검증 후 Python의 지연 생성 API가 없어 중단됐다. 별도로 두 번째 컨트롤러를 임시 배치해 autoday-many에서 자동 선택 방지와 명시적 연결 유지를 확인하고 autoday-clean에서 제거했다.

15시에 007로 즉시 전환한 직후 Cover의 방향이 기본값으로 남아 있다가 다음 갱신에 바뀌었다. autoday-instant와 autoday-later에 기록했다. BP_WW_WeatherController.CacheCloudLight에서 방향과 사용 여부를 보관하고 두 슬롯의 가중치 적용 시 함께 반영한다. DisconnectCloudLight 시 캐시 사용을 끈다. autoday-wc 및 autoday-tod에서 컴파일 오류와 경고는 0건이었다.

autoday-cached-instant로 같은 조건을 재검증했다. autoday-all에서 오전 9시, 오후 3시, 오전 6시, 오후 9시와 연결 해제 상태로 매번 149개를 순회했다. 각 조건에서 방향 입력이 있는 97개 프리셋의 표시 레이어 122개가 다음 틱을 기다리지 않고 예상 벡터와 거리 0.0001 미만으로 일치했다. 머티리얼 입력값 검사이며 렌더링 비용은 측정하지 않았다. autoday-transition에서 두 슬롯의 시각별 방향과 시계 제어를 검사했다. ww-gallery-20261212-163455-926325.json의 구조 오류는 0건이었다. autoday-handoff에서 기존 미저장 맵과 시점을 확인했다.

## 2026-12-12 수동 시각 변경 시 배경과 구름 동기화

ww-signs-sync-before에서 Tick을 멈추고 SetSkyHour로 시각을 다섯 번 바꿨다. 배경 시간만 바뀌고 구름은 09시로 남았다. BP_WW_SkyController.SetSkyHour에서 ResetTODClock 뒤 한 개의 활성 주기 액터를 확인하고 ApplySourceTODCycle을 호출한다. 액터 검색은 시각 지정 시에만 추가했다. sync-weather에서 정오를 거쳐 6.6시로 이동하면 날씨 56개 조건 중 51개에서 AtmoLightScale이 0.6으로 남았다. sync-gap에서 직접 시각을 바꿀 때 SelectIsolatedWeather와 같은 MPC 기본값 0을 먼저 적용했다. 외부에서 직접 변경한 대기광 값도 초기화된다.

sync-hours2는 일시 정지와 재생 중 15분 간격의 시각, 날짜 경계, 비활성화 해제 후 갱신을 포함한 201개 조건에서 시간·곡선·두 슬롯 조명을 검사했다. sync-weather2는 55개 날씨와 해제 상태를 9개 시각으로 검사해 순서에 따른 MPC 불일치가 504개 중 0개였다. sync-many에서는 주기 액터 두 개를 둔 상태에서 어느 쪽도 즉시 호출하지 않았다.

sync-render에서 007·016·039·087의 9시, 15시, 6.6시, 22시를 피치 35도와 요 135도로 촬영했다. 768×320으로 저장한 16쌍에서 SetSkyHour 직후와 수동 갱신 직후의 RGB 평균 절대차가 모두 0이었다. 오전 9시와 22시의 차이는 27.60~44.39였다. sync-clean, sync-render-clean, sync-handoff에서 임시 액터 제거와 기존 미저장 상태를 확인했다. ww-gallery-20261212-163846-736377.json의 구조 오류는 0건이었다.

## 2026-12-12 오전 8시 대기광 전환

ww-signs-dawn-before에서 자동 시계의 Tick을 순서대로 실행하자 7.99시의 AtmoLightScale은 0이고 8.01시는 0.7이었다. 프로젝트에 저장된 C_WW_TODCycle_AtmoLightScale_Value는 7시부터 8시까지 선형으로 증가한다. BP_WW_SourceTODCycle의 AtmoWritten 조건을 변경해 이 구간도 기본으로 평가한다. HoldDawnAtmosphere를 켜면 기존처럼 6.01시 초과 8시 미만에 대기광을 쓰지 않는다. 이 보간은 프로젝트의 선택이다. 날씨별 대기광이 있으면 곡선 다음에 적용한다.

dawn-weather에서 55개 날씨와 해제 상태, 12개 시각, 두 옵션의 총 1,344개 조건을 검사했다. 직접 시각 지정 결과가 예상값과 일치했고 6시에서 지정 시각까지 수동으로 Tick을 진행해도 같았다. 서로 다른 시뮬레이션에서 촬영한 007과 038은 같은 시각에도 차이가 있어 같은 프레임에서 옵션을 전환해 다시 비교했다. dawn-ab/delta.json은 피치 35도, 요 135도, 480×240으로 촬영한 72장의 결과다. 7.99시에서 8.01시까지 RGB 평균 절대차는 007에서 0.48645에서 0.21683으로, 016에서 0.55729에서 0.35589로, 038에서 0.36493에서 0.03648로 감소했다. 039와 087은 차이가 작고 147은 0.81099에서 0.81497로 소폭 늘었다. 7시와 8.01시의 두 옵션은 여섯 프리셋 모두 RGB 값이 같았다. dawn-clean과 dawn-handoff에서 임시 카메라 제거와 기존 미저장 상태를 확인했다. ww-gallery-20261212-164127-140827.json에서 구조 오류는 0건이었다.

## 2026-12-12 수면 캡처 연결 해제

BP_WW_WaterCapture의 입력 깊이가 사라진 뒤에도 구름 MID에 이전 출력과 WaterViewportUV 1이 남았다. 첫 실험은 에디터 속성 변경 알림으로 캐시가 초기화됐다. ww-signs-unwater-b2에서는 속성 알림을 끈 상태로 런타임 입력 손실을 재현했다. 여섯 마스터의 기본 텍스처가 Engine Black임을 unwater-probe에서 확인했다.

ReleaseWaterPreset은 MID의 현재 출력이 WaterOutputCache와 같을 때만 해당 슬롯을 기본값으로 되돌린다. ReleaseWaterPresets는 두 프리셋을 해제하고 캐시를 비운다. StopWaterCapture는 자동 갱신도 중단한다. 입력·출력 누락, 동일 타깃, 프리셋 교체 경로를 연결했다. unwater-save에서 컴파일 오류와 경고 0건을 확인했다.

unwater-all에서 149개를 순회해 여섯 마스터의 양쪽 슬롯을 중복 포함 934회 확인했다. 타깃 누락·동일 타깃·다른 출력 유지·중복 중단을 검사했다. unwater-switch에서 단일 액터 전환과 타깃 변경을 확인했고 unwater-fade에서 중단 및 재연결 전후 전환율이 0.116667로 유지됐다. 검사는 MID와 컨트롤러 상태를 대상으로 했다. unwater-clean3과 unwater-handoff에서 임시 액터 2개를 제거하고 기존 미저장 갤러리 상태를 유지했다. ww-gallery-20261212-164610-272280.json에서 구조 오류는 0건이었다.

## 2026-12-12 수면 가림 수동 연결과 화면 복원

ww-signs-wm-before에서 BindWaterPreset 직후 StopWaterCapture를 호출해도 이전 출력과 WaterViewportUV 1이 남았다. BP_WW_WaterCapture에 WaterManualCache 및 PrepareManualWater를 추가했다. wm-save에서 컴파일 오류와 경고가 없었으며 wm-after에서 해제 후 이전 출력이 분리되고 WaterViewportUV가 0으로 돌아왔다.

첫 비교에서는 수동 연결을 해제하기 전 상태를 가림이 없는 기준으로 사용해 실패했다. wm-render2에서는 각 시점 전에 명시적으로 중단한 뒤 같은 출력의 중앙 태그 10을 유지했다. 여섯 마스터에서 네 방향, 일곱 상태를 촬영한 320×160 이미지 168장을 wm_delta.py로 비교했다. wm-render2/metrics.json에서 가림 전 구름이 보인 22개 시점은 가림과 재연결 후 배경과 일치했고, 중단과 깊이 입력 손실 후에는 가림 전과 일치했다. 049a2f42와 4c881b06의 피치 45도·요 270도에서는 처음부터 배경만 보였다. 화면을 덮는 프록시를 쓴 실험이며 실제 수면의 경계 정합성은 별도 검증 대상이다.

wm-live에서 수동 액터 교체, 다른 출력 소유자 보존, 기존 자동 슬롯 유지를 확인했다. wm-all에서 프리셋 149개와 양쪽 슬롯 중복 포함 934개 연결을 확인했다. wm-clean 및 wm-handoff에서 기존 갤러리 상태를 확인했다. ww-gallery-20261212-164932-205751.json의 구조 오류는 0건이었다.

## 2026-12-12 수면 일부 가림과 해상도 불일치 처리

BP_WW_WaterCapture.UpdateWaterDepth에서 SceneCapture2D 입력과 PackedTarget의 SizeX·SizeY를 대조한다. 크기가 다르면 기존 연결을 해제하고 다음 유효한 갱신에서 다시 연결한다. shore-bad에서 320×320 입력과 320×180 출력 사용 시 예상 평면과 최대 8,917픽셀이 달랐다. ww-signs-shore-edit에서 컴파일 경고와 오류 없이 저장했다.

카메라보다 100cm 높은 수평 평면을 500×280cm로 두고 아래쪽에서 바라봤다. 카메라 피치·요·수평 시야각 조합은 (18,0,90), (36,25,70), (28,-42,108), (49,80,86)이다. 첫 분석에서 긴 축을 기준으로 잡은 세로 화면 계산을 수정했다. shore_horizontal.py에서 가로 픽셀 수로 광선을 계산해 평면과의 교차를 검사했다. 320×180, 427×239, 181×321의 네 방향을 합산하면 실제 태그와 교차 계산의 차이는 각각 경계의 1·2·0픽셀이었다. 경계 이외 불일치는 없었다.

후처리가 포함된 최종 색상은 별도 촬영한 두 이미지의 단순 합성과 달랐다. 따라서 shore-recover, shore-odd2, shore-tall에서는 후처리 전 SCS_SCENE_COLOR_HDR를 RGBA8 타깃으로 읽었다. 6개 마스터의 72개 조합에서 가림 마스크로 선택한 배경 또는 구름 색상과 실제 RGB가 일치했다. 그중 67개에서 가림 영역에 구름 기여가 있었다. shore_check.py의 별도 96개 비교에서는 가로·세로·양쪽 크기 불일치 시 가림 전 화면과 같았고 복구 시 정상 가림 화면과 같았다. 수평 프록시와 고정된 투영 조건에 대한 검증이다. 반투명 수면이나 원본 렌더 패스와의 일치 여부는 미확인이다. shore-handoff에서 미저장 갤러리와 카메라를 확인했고 ww-gallery-20261212-165257-996220.json에서 구조 오류는 0건이었다.

## 2026-12-12 반투명 수면과 구름 가림 연결

BP_WW_WaterSurface에 직접 작성한 M_WW_WaterSurface와 M_WW_WaterDepthProxy를 적용했다. ww-signs-tide-materials에서 픽셀 명령 수는 각각 189와 91이었다. tide-wire에서 컴파일 오류·경고 0건을 확인했다. tide-live에서 BeginPlay 자동 등록 후 첫 시점의 태그 10 영역은 23,763픽셀이었다.

기존 갤러리 시뮬레이션에서 수면은 위치 (200,25,1100)cm, 크기 500×280cm, 카메라는 (0,0,1000)cm로 설정했다. tide-live/horizontal.json에서 320×180 네 시점의 깊이 마스크가 이전 평면과 일치했다. 여섯 마스터의 단일 레이어를 비교한 24개 조합 중 22개는 가림 영역에 구름이 보였다. 가림 후에는 24개 모두 마스크 안은 수면과 배경, 밖은 기존 합성 화면과 일치했다. 후처리 전 8비트 RGB에서 태양 주변 25픽셀이 흰색으로 포화되어 tide-live/hdr.json에서 RGBA16F로 다시 확인했다. 수면 표시 전후 RGB가 달라진 영역과 깊이 마스크가 네 시점 모두 일치했다. 합산 135,385픽셀이다.

tide-owner에서 임시 액터에 Only Owner See를 적용하면 깊이 태그가 0개여서 이 옵션은 저장하지 않았다. 다른 캡처에서는 DepthProxy를 따로 숨겨야 한다. 일반 플레이어 화면, 굴절과 파도에 따른 정점 변위, 원본 네이티브 패스는 검증 범위에 포함하지 않았다. tide-clean 및 tide-handoff에서 임시 액터 세 개를 제거하고 갤러리 상태를 유지했다. ww-gallery-20261212-165700-955698.json에서 수면 구성을 포함한 구조 오류는 0건이었다.

## 2026-12-12 프리셋 전환 반복과 대상 교체

배경 전용 24개의 hidden-check/metrics.json을 다시 대조했다. 강제 표시 시 차이가 난 네 레이어는 기본 Anomalies 3개와 DA_NotRender의 BigShape다. 기본 표시 상태를 유지했다. prefab-shader-scan은 서브오브젝트 핸들 중복을 포함하므로 고유 레이어 수는 audit_gallery.py를 따른다.

ww-signs-prefab-probe에서 완료된 Hidden을 반복하자 불투명도가 1로 돌아갔다. 시퀀스 상수 -0.2는 정방향 NaN과 역방향 1.2를 만들었다. BP_WW_CloudPrefabTransition에서 시퀀스 입력을 0~1로 제한했다. 첫 수정은 종료 시에만 액터를 기록해 시퀀스 중단 후 다른 대상에 진행률이 넘어갔다. prefab-fix2에서는 StartTransition이 시작 시간을 결정한 직후 대상을 기록한다. 동일한 대상은 진행률을 유지하고 새 대상은 방향에 맞는 시작값을 사용한다. 컴파일 오류와 경고는 0건이었다.

prefab-final에서 149개 프리셋의 일반 전환을 양방향으로 실행했다. 반복 호출 후 종료 상태, 반전 시 중간값과 별도의 WeatherOpacity를 확인했다. prefab-final/metrics.json에서 숨김 후 5방향 745장과 배경의 RGB 차이가 0이었다. prefab-sweep에서 전환 중 대상 변경, 상수 9개 및 CurveFloat의 양방향 48개 값을 검사했다. prefab-clean3와 prefab-handoff에서 임시 액터 제거와 기존 갤러리 상태를 확인했다. ww-gallery-20261212-170237-010968.json에서 두 전환 입력을 포함한 구조 오류가 0건이었다.

## 2026-12-12 볼륨 구름 시간대 색상

vtime-before에서 112번 배경에 볼륨 구름을 합성했다. 갤러리 방향광이 피치 -45도·요 60도, 강도 10으로 고정되어 자정에도 구름이 밝았다. M_WW_VolumetricCloud의 CloudAlbedo에 MPC_WW_Sky.TimeOfDay, WW_Source_C_CloudsUpperColor와 WW_Source_C_CloudsLowerColor를 연결했다. 색상은 상단 70%, 하단 30%를 섞어 최댓값으로 정규화했다. 태양 고도의 사인값이 -0.32에서 0.70으로 증가할 때 반사율을 밤 배율에서 1까지 보간한다. 색상 비율, 고도 구간, 기본 밤 배율 0.16은 이 프로젝트에서 정한 값이다. 뇌우 발광과 밀도 계산은 유지했다. ww-signs-vtime-save에서 인스턴스 10개의 픽셀 명령 수가 각각 372였다. GPU 시간은 측정하지 않았다.

vtime-ab/metrics.json에서 384×216, 피치 32도·요 110도, 노이즈 이동 시각 0초로 고정하고 기본 볼륨과 10종을 6시각에 걸쳐 촬영해 볼륨 숨김, 기존 반사율, 시간대 보정을 비교했다. 198장 중 오전 9시와 정오의 두 반사율 설정은 일치했다. 구름량 0인 3종은 6시각 모두 차이가 없었다. 35001의 자정 화면 평균 RGB는 (105.21,111.25,125.25)에서 (11.78,25.65,55.44)로 바뀌었다. vtime-flash에서 35004의 4.12초 발광을 켜고 끈 12장 중 6쌍 모두 차이가 있었다. vtime-clean2 및 vtime-handoff에서 임시 액터와 시뮬레이션을 정리하고 미저장 맵과 기존 시점을 유지했다. ww-gallery-20261212-170610-400314.json에서 구조 오류는 0건이었다.

## 2026-12-12 배경 해·달과 방향광 동기화

ww-signs-cel-probe에서 배경 태양은 (cos(a),0,sin(a)), 달은 반대편이며 갤러리 방향광은 회전 (-45,60,0)과 강도 10으로 고정돼 있었다. BP_WW_SourceTODCycle에 선택적 연결, 갱신, 복원 함수를 추가했다. 광선의 진행 방향은 천체를 바라보는 방향의 반대다. 강도는 천체 고도 사인 절댓값을 sin(7.5도)로 나누고 0~1로 제한한 뒤 기존 밝기와 밤 비율을 곱한다. 밤 비율과 교대 구간은 프로젝트 설정이다. cel-save에서 컴파일 오류와 경고가 없었다.

cel-test2에서 0~24시 5분 간격 289개 강도와 비영점 방향을 대조했다. 첫 검사의 Rotator.equals 호출을 축별 비교로 수정해 복원도 확인했다. cel-advanced2와 cel-stationary에서 비활성, 고정 조명 거부, 비율 제한을 확인했다. 첫 자동 재생 확인은 스크립트 들여쓰기 오류로 실행되지 않았다. cel-live2에서 실제 자동 재생 1.333334시 방향 (0.342020,0,-0.939693), 강도 2와 해제 후 10 복원을 확인했다.

cel-render에서 배경 112와 볼륨 35001을 고정하고 11시각의 연결 전후 22장을 비교했다. 자정의 평균 RGB 채널값은 30.9572에서 2.9209로 낮아졌다. 5.99시, 6시, 6.01시의 연동값은 3.0297, 3.0852, 3.1481이었다. 직접광 변화와 기존 볼륨 보정의 중첩을 고려해 기본 자동 연결은 하지 않는다. cel-clean과 cel-final에서 임시 액터 정리와 미저장 맵 유지를 확인했다. ww-gallery-20261212-171028-460107.json 구조 오류 0건.

## 2026-12-12 방향광 연동 시 볼륨 구름의 간접광

BP_WW_SourceTODCycle의 ConnectCelestialLight와 DisconnectCelestialLight가 MPC_WW_VolumeLight.CelestialLightLinked를 1과 0으로 설정한다. M_WW_VolumetricCloud는 구름 색상과 소광 계수를 곱한 값을 발광에 더한다. 방향광을 연결한 동안에만 적용하며 기존 뇌우 발광은 별도로 합산한다. bounce-trial 및 bounce-high에서 0~1의 여러 강도를 비교했다. 최종 VolumeSkyFill 기본값은 0.8이고 태양 고도 사인값 0~0.38에서 부드럽게 줄인다. 이 설정은 갤러리의 어두운 시간대를 보완하기 위해 선택한 근사값이다.

bounce-final/metrics.json은 112번 배경, 피치 32도, 요 110도, 384×216에서 11개 설정과 7시각에 방향광과 보정을 각각 켜고 끈 308장 비교다. 미연결 77쌍과 오전 9시·정오의 연결 화면, 구름량 0인 3종은 보정 전후 RGB가 같았다. 35001의 채널 평균은 자정 2.92에서 17.55, 6시와 18시 3.09에서 31.82, 7시 59.84에서 74.45로 바뀌었다. bounce-lightning에서 35004의 4.12초 발광은 7개 시각 모두 화면에 반영됐다. bounce-clean2 및 bounce-handoff에서 미저장 맵과 기존 조명 상태를 확인했다. ww-gallery-20261212-171450-496225.json은 컬렉션 연결과 기본값을 포함해 구조 오류 0건이다.

## 2026-12-12 방향광 연결 자동 해제

BP_WW_SourceTODCycle에서 연결에 성공한 경우에만 조명을 복원하도록 했다. 기존에는 자정에 Enabled를 끄거나 액터를 제거하면 밝기가 2로 남았다. 수정 후 두 경우 모두 밝기 10, 회전 (-45°, 60°, 0°), CelestialLightLinked 0으로 복원됐다. 광원을 먼저 삭제한 경우에도 연결 상태가 해제됐다. 갤러리 시뮬레이션에서 5분 간격으로 289개 시점의 광량을 확인하고 광량이 0에 가까운 시점을 제외해 방향을 비교했다.

검증 기록은 cubeless/records/verification의 ww-signs-sunlife-{before,edit,after,289,invalid,handoff}.json과 ww-gallery-20261212-171826-813998.json이다. 컴파일 오류와 경고는 없었으며 갤러리 레벨은 저장하지 않았다.

## 2026-12-12 공통 배경의 지평선 경계

edges-new의 배경 단독 화면에서 지평선에 가는 선이 보였다. M_WW_SkyBackground의 고도 혼합 가중치 z^0.42를 시선 높이 성분 0~0.08에서만 양 끝의 값과 기울기가 이어지는 3차식으로 연결했다. 0.08은 화면 비교를 위해 선택한 값이다. 해와 달의 가림 계산은 유지했다. ww-signs-grad-save.json에서 픽셀 셰이더 명령 269개와 저장 성공을 확인했다.

grad-before와 grad-after에서 시각 10종 × 방위 3종, FOV 100도, 768×512로 배경을 비교했다. grad_verify.py에서 x 100~667, y 217~259 구간의 인접 행 평균 RGB 절대차 최댓값은 30쌍 모두 줄었고 전체 최대는 5.20에서 2.90으로 감소했다. y 0~199, 280~511의 채널별 평균 절대차 최대는 0.053 미만이고 단일 채널 최대 차이는 22였다. 픽셀 단위 동일성은 확인되지 않았다.

오전 9시에 프리셋 149개와 배경 단독을 수평 네 방향과 천정에서 각각 320×320으로 촬영했다. edges-new와 grad-final의 1,500장 중 완전히 검은 화면은 없었다. 모든 시각의 특수 효과나 원본 동등성을 검사한 결과는 아니다. ww-gallery-20261212-172320-008951.json 구조 오류 0건. grad-clean과 grad-handoff에서 임시 카메라 제거와 갤러리 복귀를 확인했다.

## 2026-12-12 배경 별빛의 서브픽셀 필터링

M_WW_SkyBackground에서 기존 1200×600 격자와 별 선택 함수를 사용한다. 각 픽셀의 UV 미분값으로 폭을 정하고 주변 3×3 셀에 걸쳐 가우스 필터를 적용한다. 경도 양끝은 서로 이어지도록 처리했다. 별빛이 없거나 시선이 지평선 아래면 필터를 생략하도록 분기를 넣었다. ww-signs-star-save.json에서 저장을 확인했다. 에디터 픽셀 셰이더 명령 수는 269에서 327로 늘었다. GPU 실행 시간은 측정하지 않았다.

자정 배경만 384×192 HDR로 촬영했다. pitch 35도에서 FOV별로 yaw를 FOV/2304도씩 12회 샘플링하고 각 시점에서 별 색을 0으로 바꾼 화면과의 RGB 양의 차를 합했다. star-before와 star-after-final의 pixels.json 기준으로 별빛 합의 변동계수는 FOV 25도에서 6.42% → 0.44%, 50도에서 12.73% → 0.33%, 90도에서 19.38% → 0.51%였다. 각 평균은 46.74 → 42.71, 38.73 → 37.86, 39.90 → 39.08이다. 한 픽셀의 최고 밝기도 줄었다. 전체 밝기 변동을 검사한 결과이며 개별 별의 모든 움직임을 보장하지 않는다.

star-light-final에서 768×384의 오전 9시 별 기여 픽셀은 0개, 자정에는 842개였다. ww-gallery-20261212-172550-511701.json의 구조 오류는 0건이다. star-handoff에서 기존 액터와 뷰포트 복귀를 확인했고 갤러리는 저장하지 않았다.

## 2026-12-12 갤러리 장면 전환 통합

BP_WW_GalleryCloud.ApplySkyScene에서 컨트롤러 수, 주기 설정, 날씨 ID를 확인한 뒤 RequestPresetByIndex, SetLinkedWeather, SetSkyHour를 호출한다. scene-edit 컴파일 오류와 경고는 0건이었다. scene-test에서 149개 프리셋 각각에 순환 시각과 날씨를 조합해 적용하고 활성 클래스, 시계, EvaluatedHour, 볼륨 머티리얼, WeatherIndex와 LastAppliedIndex를 대조했다. 잘못된 요청 8개에서 진행 중인 전환 상태를 보존했고 정상 요청으로 즉시 전환했다.

scene-compare에서 480×270 렌더를 22장 저장했다. 날씨 10종과 초기화 1종에서 개별 호출과 통합 호출의 RGB가 모두 일치했다. 이후 같은 스크립트의 중복 액터 생성은 Python API 부재로 실패했다. 기존 갤러리에서 EditorActorSubsystem.duplicate_actor로 각각 한 종류씩 복제해 scene-reject1~3에서 중복 거부를 따로 확인했다. scene-finish와 scene-handoff에서 임시 액터를 정리하고 기존 9개 액터와 갤러리의 미저장 상태를 유지했다. ww-gallery-20261212-172933-765846.json의 구조 검사 오류는 0건이다. 모든 조합이나 장시간 재생을 검증한 결과는 아니다.

## 2026-12-12 갤러리 시작 프리셋과 시각

BP_WW_GalleryCloud의 InitialPresetIndex 기본값은 -1이고 InitialHour는 9다. 기존 날씨만 지정하는 경로를 유지했다. 장면을 지정하면 DelayUntilNextTick 이후 ApplySkyScene의 결과를 InitialSceneApplied에 기록한다. startup-edit에서 지연 노드의 출력 이름을 확인하고 startup-resume에서 then으로 연결했다. 컴파일 오류와 경고는 0건이었다.

startup-legacy에서 기존 35004 단독 설정으로 1km 구름층과 날씨 39번을 확인했다. startup-check1과 startup-hold에서 52번, 오전 9시, 비가 유지됐다. startup-check2~3에서 0번과 148번을 지정했고 -2시는 22시, 30시는 6시로 적용됐다. startup-check4~5의 149번과 날씨 35008은 각각 실패로 반환됐고 시각 9시와 날씨 -1이 유지됐다. startup-clean과 startup-handoff에서 임시 액터를 제거하고 기존 갤러리 미저장 상태를 확인했다. ww-gallery-20261212-173227-416781.json의 구조 오류는 0건이다.

## 2026-12-12 구름 가장자리의 시간대별 미리보기

기록된 다섯 시각 키를 이용해 BP_WW_SourceTODCycle.UpdateCloudEdgeClock이 MPC_WW_CloudCard.SDFTime에 0시 0, 5시 2, 19시 2, 23시 0, 24시 0을 선형 보간한다. 최초 시도는 세 번째 컬렉션 연결로 컴파일에 실패했다. 기존 컬렉션을 사용하는 방식으로 수정해 픽셀 셰이더 명령 431개와 하위 인스턴스 62개 리소스를 확인했다. edgeclock-resume에서 값을 재조회해 HasClockEdgeCurve가 6개에만 켜지고 ClockEdgePreview는 62개 모두 0임을 확인했다. 야간 가장자리에 적용하는 방식은 독자적인 실험이다.

edgeclock-after의 하루 289개 시점 검사와 edgeclock_diff.py의 384×384 RGB 비교를 수행했다. 23, 53~57, 59, 60번의 세 방향과 일곱 시각에서 MotionScale을 0으로 고정했다. 기본값 전후 168쌍이 일치했다. 켰을 때 6종은 0, 2.5, 21, 23시에 차이가 있었고 5, 12, 19시에는 일치했다. 59와 60은 모든 비교에서 일치했다.

## 2026-12-12 같은 프리셋에서 장면 변경

edgeclock-repeat에서 23번과 52번을 다시 선택했을 때 시간과 날씨가 갱신되지 않았다. BP_WW_WeatherController.SelectScenePreset을 추가해 ApplySkyScene에서 호출한다. scene-select와 scene-route에서 컴파일 오류와 경고는 없었다. repeat-all2에서 149개 프리셋의 반복 선택과 개별 호출의 중복 거부, 잘못된 요청 8건을 확인했다. repeat-queue에서 전환 중 예약을 취소하고 동일 액터의 가중치를 0과 1로 설정했다. repeat-startup-check에서 시작 프리셋 23번에 비 날씨를 적용했다. repeat-clean과 repeat-handoff2에서 임시 액터 정리와 미저장 갤러리 유지를 확인했다. ww-gallery-20261212-174020-930325.json 구조 검사 오류 0건.

## 2026-12-12 비행 시 구름 고도 추적

BP_WW_WeatherController.UpdateDomePosition에서 FollowCameraZ를 켜면 카메라 높이에 DomeHeightOffset을 더한다. 기본값은 false와 0cm다. altitude-edit 컴파일 오류와 경고는 0건이다. altitude-sim-mid에서 전환 중 높이 추적을 바꿔도 액터와 가중치가 유지됐다. altitude-all에서 카메라 Z 1,201,000cm와 오프셋 -1,000cm로 149개 프리셋의 양쪽 슬롯 위치와 회전, 컴포넌트 654개의 이동 가능 여부를 검사했다. altitude-negative에서 카메라 -65,000cm를 따라간 후 높이 추적을 끄자 컨트롤러 Z 720cm로 돌아왔다.

altitude-base와 altitude-live는 별도 SIE여서 106번의 동일 위치 렌더에도 차이가 났다. altitude-pair에서 같은 호출 안에 384×216으로 세 방향을 비교했다. altitude_confirm.py에서 65, 23, 52, 106, 126, 70, 98번의 직접 배치와 자동 추적 21쌍은 RGB가 모두 일치했다. 카메라를 3km 올렸을 때 최초 화면과의 세 방향 평균 절대 RGB 차이는 23번 20.51 → 0.08, 65번 18.73 → 2.73, 106번 12.24 → 0.001 미만이었다. 월드 고도에 따른 차이를 없애지는 않는다. ww-gallery-20261212-174352-790667.json 구조 오류 0건. altitude-pair-clean과 altitude-pair-handoff에서 임시 액터 제거와 기존 갤러리 유지를 확인했다.

## 2026-12-12 돔 중심 기준 구름 높이

BP_WW_WeatherController.SetDomeLocalHeight와 UseDomeLocalHeight를 추가했다. 높이 가중치에 월드 Z를 쓰는 구름 머티리얼 13개에서 옵션을 켜면 ActorPositionWS의 Z를 뺀다. 기존 높이 기준을 보존하도록 기본값은 0이다. height-status-rest와 height-save에서 모든 대상 인스턴스 554개의 리소스와 기본값을 확인했다. 에디터 통계에서 각 머티리얼의 픽셀 셰이더 명령은 5개 늘었다. GPU 시간은 측정하지 않았다.

height-controller의 컴파일 경고와 오류는 0건이었다. height-all에서 149개 프리셋을 순회하며 두 슬롯의 파라미터를 검사했다. height-mid에서 전환 도중 다음 프리셋이 예약된 상태로 세 차례 전환해도 액터와 가중치, 예약이 유지됐다.

height-final0~4에서 오전 9시, 384×216, 세 방향, 배경과 활성 프리셋만 표시하고 MotionScale을 0으로 설정했다. 각 시야에서 카메라 높이 10m와 3,010m를 비교했다. 높이 추적의 오프셋은 -1,000cm였다. height_summary.py로 1,341장을 비교한 결과 프리셋별 평균 절대 RGB 차이의 전체 평균이 1.28756에서 0.000020으로 감소했다. 0.001 초과 감소 92개, 0.001 초과 증가 0개였다. 별도 볼륨 구름, 수면이나 실제 비행 중 연속 영상은 이 검사에 포함되지 않았다.

height-final-clean과 height-handoff에서 임시 액터를 제거하고 기존 액터 9개와 미저장 갤러리를 유지했다. ww-gallery-20261212-174910-447542.json의 구조 오류는 0건이다.

## 2026-12-12 뇌우 시 볼륨 구름과 카드 조명

flash-trial에서 35004를 선택한 뒤 기존 ThunderEmission과 PartialThunderEmission은 0이었다. MPC_WW_CloudCard에 LinkedStormLight를 추가했다. 이때 엔진이 변경한 머티리얼 53개 모두 해당 컬렉션 참조와 컴파일 리소스를 확인하고 저장했다. 기본 구름과 흐름형 머티리얼 7개, 다층 머티리얼 15개에 표시 연산을 추가했다. 총 517개 인스턴스가 이 계열을 사용한다. 원본 게임의 번개와 일치하는지는 확인되지 않았다.

flash-link에서 BP_WW_VolumetricCloud 컴파일 오류 및 경고 0건. flash-cleanup-test에서 날씨 10종과 해제, 잘못된 요청, 단독 볼륨 선택, 비활성화 및 액터 삭제를 검사했다. flash-final의 100장 비교에서 23, 65, 70번은 4.12초, 4.5초와 22.21초에 카드가 기여했고 4초와 5초에는 차이가 없었다. 39번의 다층 구름을 추가한 뒤 flash-full2로 자정, pitch 32도, yaw 110도에서 149개 프리셋을 384×216으로 447장 촬영했다. 볼륨을 숨기고 같은 35004 설정에서 카드 조명만 바꿨다. flash_all_metrics.py에서 4.12초에 99개 프리셋의 RGB가 달라졌고 5초에는 149개 모두 카드 발광을 끈 화면과 일치했다. 39번의 발광 시 평균 차이는 1.435/255였다. 배경 전용 112번은 같았다. 실제 연속 재생 중 동기 오차와 GPU 비용은 측정하지 않았다.

두 번째 촬영 시 기존 테스트 액터가 남아 있어 추가 배치를 중단하고 기존 두 액터의 이름을 확인해 재사용했다. flash-done 및 flash-handoff에서 임시 액터를 정리하고 기존 갤러리 미저장 상태를 유지했다. ww-gallery-20261212-175738-326849.json 구조 오류 0건.

## 2026-12-12 뇌우 연속 재생 검사

시뮬레이션에서 자정의 35004 날씨를 선택하고 두 발광 시계를 게임 시간으로 유지했다. pulse-record는 1초 동안 표본이 네 개에 그쳐 정량 비교에서 제외했다. pulse-slow와 pulse-multi는 발광 전후에만 시뮬레이션의 전역 시간 배율을 0.05로 설정했다. 각 표본에서 카드와 볼륨 모두 발광, 볼륨만 발광, 둘 다 끈 상태로 192×108 캡처 세 장을 읽었다. 인접 조건의 평균 절대 RGB 차로 각각의 신호를 구했다. 카메라는 pitch 32도, yaw 110도였다.

| 프리셋 | 발광 예정 게임 시각 | 표본 수 | 최대 표본 간격 | 시작·최대·마지막 1% 초과 시점 차이 | 밝기 상관계수 |
| --- | ---: | ---: | ---: | --- | ---: |
| 65 | 4.000초 | 86 | 16.68ms | 0 / 0 / 0ms | 0.99991 |
| 39 | 22.090초 | 85 | 16.67ms | 0 / 0 / +16.67ms | 0.99966 |

각 신호의 최대 밝기 1%를 기준으로 카드 시각에서 볼륨 시각을 뺀 값이다. 39번 표본 69에서 카드가 최대의 1.10%, 볼륨이 0.73%였다. 두 검사 모두 마지막으로 차이가 남은 표본은 양쪽 모두 71번이었다. 이 결과만으로 셰이더 시계의 지연을 판단하거나 표본 간격보다 작은 오차를 배제할 수 없다. 시각 오프셋은 수정하지 않았다. GPU 비용과 일반 속도의 프레임 처리량을 측정한 결과는 아니다.

프로젝트 루트에서 `python cubeless/studies/wuthering-waves-sky/check_storm_sync.py cubeless/records/operations/wuthering-sky-20261211/pulse-slow cubeless/records/operations/wuthering-sky-20261211/pulse-multi`로 다시 계산한다. pulse-status-a와 pulse-status-b에서 배율 1.0과 원래 볼륨 머티리얼 복원, 렌더 타깃 분리를 확인했다. pulse-clean과 pulse-handoff에서 임시 액터 제거와 미저장 갤러리 유지를 확인했다.

## 2026-12-12 별 궤적과 갤러리 참조 범위

sky-closure.json에서 두 갤러리의 게임용 패키지 참조를 따라갔을 때 기존 선택 액터 6종과 M_WW_StarTrails가 모두 제외돼 있었다. BP_WW_StarTrails에 충돌과 그림자가 없는 구체 및 기존 별 궤적 머티리얼을 연결했다. trail-wire 컴파일 경고와 오류는 0건이었다. trail-render에서 입력 -1, 0.5, 2를 0~1로 제한하고 꺼진 경우 숨김을 확인했다. 512×288로 시각 5종과 방향 3종을 비교한 45장 중 정오의 세 방향에서 강도별 RGB 차이가 없었다. 자정, 5.9시, 18시, 22시에는 강도에 따라 차이가 증가했다.

feature-refs에서 BP_WW_WeatherController의 클래스 기본값에 선택 액터 7개를 소프트 참조로 추가했다. feature-closure.json에서 스카이 갤러리 1,218개와 볼륨 갤러리 1,214개 패키지에 도달했고 양쪽에서 149개 프리셋과 7개 선택 기능을 확인했다. Study 전체 1,414개 패키지에서 외부로 향하는 직접 게임용 및 관리 참조 11개 중 MCP와 Toolset 모듈·마운트는 발견되지 않았다. 외부 패키지 내부까지 검사한 결과는 아니다. 두 맵에서 도달하지 않는 자산 195개는 Source 122개, SourceMeshes 50개, Curves 12개, Materials 11개다. 실제 쿠킹과 MCP 비활성 패키지 실행은 미검증이다.

audit_gallery.py에서 선택 클래스의 순수 소프트 참조와 기본값을 검사한다. ww-gallery-20261212-180554-468725.json 오류 0건. trail-clean과 feature-handoff에서 임시 액터를 제거하고 기존 레벨의 미저장 상태를 유지했다.

## 2026-12-12 특수 날씨 레이어의 표시와 전환

BP_WW_ExtremeWeather의 충돌과 그림자를 끄고 기존 M_WW_ExtremeWeather를 연결했다. extreme-wire에서 경고와 오류 없이 컴파일했다. extreme-render에서 Dissolve가 0에서 0.01로 넘어갈 때 표시가 급격히 달라져 보간 양끝을 보정했다. 자정과 정오에 pitch 0, 45, 90도, yaw 90도로 촬영했을 때 extreme-final의 해당 변화량은 최대 평균 절대 RGB 차이 3.2026에서 0.1397로 감소했다. 기존 0.25, 0.5, 0.75의 측정값은 유지됐다.

extreme-layers는 정오 pitch 30도, yaw 90도, 512×288에서 149개 프리셋의 배경과 카드에 특수 날씨를 합성했다. 배치 전, 강도 0.5와 1, 강도 0을 각 한 번씩 촬영해 596장을 비교했다. extreme_stats.py에서 모든 프리셋의 강도 1 화면은 배치 전과 차이가 있었고 0에서는 일치했다. 특수 날씨의 MotionScale은 0으로 고정했다. 원본 장면 일치와 연속 재생은 이 검사의 범위에 포함되지 않는다.

extreme-closure.json에 두 갤러리에서 특수 날씨 액터와 머티리얼로 연결되는 참조를 기록했다. ww-gallery-20261212-180944-379609.json의 선택 클래스 8종과 갤러리 구조 검사 오류는 0건이다. extreme-clean과 extreme-handoff에서 임시 액터 제거와 기존 미저장 레벨 유지를 확인했다.

## 2026-12-12 특수 날씨 시간 전환

BP_WW_ExtremeWeather의 BlendExtremeWeather는 시작할 때 현재 강도, 소멸, 발광을 저장하고 경과 비율 t에 대해 t²(3−2t)로 보간한다. 첫 xblend-test에서 산술 노드의 비어 있는 상수 때문에 25% 시점에서 값이 바뀌지 않았다. xblend-fix에서 상수 3과 2를 다시 확인한 뒤 저장했다. xblend-test2에서 1초를 1, 4, 60, 240단계로 나눠 검사했고 즉시 적용과 음수 시간, 범위 밖 입력도 확인했다.

xblend-turn에서 실제 전환이 37.04% 진행된 시점에 다른 목표를 지정했다. 강도 0.30991, 소멸 0.69009, 발광 0.07748이 유지됐다. xblend-render에서 최종값 (0, 1, 0)과 Tick 정지를 확인했다. 별도 2초 전환에서는 MotionScale을 0으로 고정하고 정오에 수동 Tick으로 33개 시점을 촬영했다. 같은 시점의 기대값을 즉시 설정한 화면과 384×216 RGB가 모두 일치했다. xblend-clean과 xblend-handoff에서 테스트 액터 제거와 미저장 갤러리 유지를 확인했다. ww-gallery-20261212-181316-727200.json 구조 오류 0건.

## 2026-12-12 갤러리 자동 순회

BP_WW_WeatherController에 StartPresetTour, AdvancePresetTour, StopPresetTour와 시작 설정을 추가했다. 기본값은 자동 시작과 반복이 꺼져 있다. SelectScenePreset으로 한 장면을 적용할 때마다 다음 호출을 위한 일회성 게임 타이머를 등록한다. RequestWeather와 SelectScenePreset이 성공한 경우와 EndPlay에서 기존 타이머를 해제한다. tour-wire에서 PinID의 이름 조회가 실패해 tour-prev에서 입력에 연결된 출력을 확인하고 tour-resume에서 노드 연결을 마쳤다. 컴파일 오류와 경고는 0건이었다.

tour-all에서 AdvancePresetTour를 수동으로 호출해 149개 번호별 목표 액터 클래스, 가중치 1, 마지막 정지, 반복, 잘못된 번호와 간격 거부를 확인했다. tour-status에서 게임 타이머가 146번부터 148번까지 진행하고 정지했다. tour-auto에서 시작 번호 147, 간격 1초, 반복으로 실행한 별도 액터가 7번까지 순회했다. 148번에서 2초 간격으로 다시 시작한 뒤 tour-manual에서 3번에 도달한 것을 확인했다. 수동 140번 선택 후 타이머 잔여 시간이 -1로 바뀌었고 tour-hold에서도 같은 화면을 유지했다. 149개 전체를 실제 5초 간격으로 녹화한 검사는 아니다.

tour-clean 및 tour-handoff에서 임시 액터 제거와 기존 갤러리의 미저장 상태를 확인했다. ww-gallery-20261212-181731-158347.json 구조 오류 0건.

## 2026-12-12 자동 순회 화면 검증

[갤러리](tour.html)는 로컬 tour-live 폴더의 촬영 결과를 참조한다. tourfull-live에서 오전 9시로 고정하고 StartPresetTour(0, 0.4, false)를 한 번 호출했다. 에디터의 프레임 간격 때문에 실제 전환 간격은 약 0.67초였다. 0~148번이 순서대로 표시된 뒤 타이머가 해제됐다. 매번 두 슬롯 외에 남은 프리셋은 숨겨진 WW_Preset_Preview 하나였다.

각 전환 직후 480×270 화면을 세 번 촬영했다. 전체 화면과 이전 프리셋을 숨긴 화면은 149쌍 모두 RGB가 같았다. 두 슬롯을 모두 숨긴 화면과 비교하면 124개에서 차이가 있었고 배경 전용 24개는 동일했다. 87번 ShiWangBiAn은 해당 방향에서 차이가 없어 여섯 방향을 추가 촬영했고 네 방향에서 차이가 있었다. check_preset_tour.py로 기록을 재검사할 수 있다. 프레임 사이의 깜박임이나 원작과의 외관 일치 여부는 이 검사로 판단할 수 없다.

tourfull-clean과 tourfull-handoff에서 임시 카메라 제거, 기존 액터 9개와 미저장 레벨 및 시점 유지를 확인했다. ww-gallery-20261212-182236-681926.json 구조 오류 0건.

## 2026-12-12 자동 순회 장면 전환

tf-wire에서 BP_WW_WeatherController.AdvancePresetTour에 TourBlendSeconds 설정을 추가했다. 기본값 0, 음수, 직전 전환 미완료, 전환 요청 거절 시 기존 즉시 선택 경로를 이용한다. 양수는 간격의 80%로 제한한다. 첫 선택은 즉시 표시하며 RequestPresetByIndex에서 성공 시 기존 타이머가 취소되므로 순회 번호, 활성 상태, 일회성 타이머를 다시 설정한다.

tf-play에서 3초 간격과 12초 요청으로 146 → 147 → 148 → 0의 화면 35개와 실제 2.4초 가중치를 확인했다. tf-default에서 기본 즉시 순회 149개를 확인했다. tf-all에서 ReceiveTick의 DeltaSeconds만 바꿔서는 게임 시계가 바뀌지 않았고 tf-all-clock에서 StartTime은 인스턴스 편집 불가였다. 같은 SIE에서 에디터 속성을 반복 편집한 뒤 두 액터 참조가 사라져 해당 세션을 종료했다. 원인은 확정하지 않았다. 시뮬레이션 시작 전에 구성한 테스트 액터를 사용했다. runtime2 기록은 다른 검사로 전역 변수가 변경돼 70번 이후 중단됐다.

tf-watched에서는 Python 실행 범위를 분리했다. 0.95초 간격, 0.55초 전환으로 한 바퀴를 돌고 0번에 도착했다. tour-fade/runtime3.json에서 149개 전환마다 시작, 중간, 끝 시점을 확인했고 전체 450개 표본의 표시 레이어 불투명도 1,419회 비교에서 오차 0.0001 초과 사례가 없었다. check_tour_blend.py로 확인할 수 있다. tf-stopmid와 tf-after에서 중지 후 진행 중이던 전환 완료, 수동 선택 후 예약 취소를 확인했다. tf-clean2 및 tf-handoff에서 임시 액터 삭제와 기존 갤러리 상태 보존을 확인했다. ww-gallery-20261212-183114-762985.json 구조 오류 0건.

## 2026-12-12 순회 실행 중 설정 변경

tfix-repro에서 SIE 도중 set_editor_property로 TourBlendSeconds를 한 번 수정했다. SourceActor와 TargetActor가 None, WeatherBlend와 StartTime이 0, PresetTourActive가 false로 초기화됐다. 이전 액터 두 개는 유효했고 예약에는 30초가 남았다. UE 5.8.4의 ActorEditor.cpp에서 PostEditChangeProperty가 RerunConstructionScripts를 호출하고 ActorConstruction.cpp의 ResetPropertiesForConstruction이 조건에 맞는 비편집 변수를 기본값으로 초기화하는 경로를 확인했다.

tfix-wire에서 BP_WW_WeatherController에 ConfigurePresetTour 함수를 저장했다. 기존 SIE 편집 동작은 유지하며 런타임에 Blueprint 변수만 설정한다. tfix-live에서 잘못된 인수 3건을 거절하고 50번 연속 변경 후에도 두 슬롯, 재생 상태와 타이머가 같았다. 147번으로 2초 전환 중 2초 간격, 1초 전환, 반복 켜기를 적용해 진행 중인 2초 전환과 3초 예약이 유지됐다. tfix-follow에서 148번을 지나 1번으로 진행한 상태와 전환 시간 1초를 확인했다. 전환을 0초로 바꾸고 반복을 끈 뒤 tfix-done에서 148번에 정지했고 남은 타이머가 없었다. tfix-handoff에서 갤러리 미저장 상태와 카메라를 확인했다. ww-gallery-20261212-183326-199467.json 구조 오류 0건.

## 2026-12-12 능선 하단 개구부 보정

ridgebase-test에서 카메라 피치 -18도, 수평 시야각 100도일 때 고도 -25도에서 능선이 끝나 하늘이 보였다. SM_WW_StudyRidges의 가장 가까운 띠 하단을 같은 색의 삼각형 2,048개로 닫고 create_study_ridges.py도 갱신했다. ridgebase-check에서 기존 삼각형 12,288개의 위치와 방향이 모두 유지됐으며 추가된 삼각형만 하단 평면에 있음을 확인했다. 원본 산 메시 및 기본 표시 설정은 유지했다.

ridgebase-verify에서 52, 58, 61, 62, 63, 83, 84번을 자정과 정오에 수평 네 방향(피치 -18도)과 수직 아래로 640×480 촬영했다. 미리보기 화면 하단 100행의 RGB 채널 최댓값은 변경 전 52, 84번 정면에서 220, 변경 후 전체 70장에서 16이었다. 구름 움직임 때문에 다른 시점의 상단 픽셀은 동일하지 않았다. 같은 프레임의 미리보기 전과 해제 후 화면 70쌍은 RGB가 같았다. [52번 이전](../../records/operations/wuthering-sky-20261211/ridgebase-test/52_12_on_0.png) · [52번 수정 후](../../records/operations/wuthering-sky-20261211/ridgebase-verify/52_12_on_0.png)

ridgebase-clean2에서 임시 촬영 액터 제거 후 레벨 액터 9개와 빈 선택을 확인했다. 이후 ridgebase-handoff와 ridgebase-state에서 시점 변경과 WaterCapture 선택을 확인해 그 상태를 보존했다. 갤러리는 미저장 상태다. ww-gallery-20261212-183649-349507.json 구조 오류 0건.

## 2026-12-12 저장된 두 맵의 게임용 참조 확인

audit_gallery.py에서 각 맵으로부터 에디터 전용 및 관리 참조를 제외하고 하드·소프트 참조를 추적한다. 레지스트리 등록과 실제 파일 존재 및 크기를 별도로 확인한다. 최초 검사에서 두 맵 모두 M_WW_SkyBackground를 요구해 볼륨 갤러리에 누락 1건이 나왔다. create_volume_gallery.py 및 직접 참조를 확인한 결과 볼륨 갤러리는 SkyAtmosphere와 볼륨 구름을 사용한다. 일반 갤러리의 배경과 시간·날씨 컨트롤러, 볼륨 갤러리의 볼륨 Blueprint와 머티리얼을 각각 직접 참조로 요구하도록 수정했다.

ww-gallery-20261212-184006-078649.json에서 일반 갤러리는 필수 824개 중 824개, 볼륨 갤러리는 필수 823개 중 823개를 참조했다. 도달 가능한 Study 패키지 각각 1,220개, 1,216개에서 파일 누락이나 레지스트리 누락이 없었다. 외부 참조는 /Engine과 /Script 아래에 있었고 MCP·Toolset 참조는 검출되지 않았다. Windows 기본 맵은 Lvl_ThirdPerson 그대로다. 실제 Cook 및 MCP 없이 실행하는 검사는 not_run이다.

## 2026-12-12 천정 별빛 투영

M_WW_SkyBackground의 절차적 별에 Lambert 방위 등적 투영을 추가했다. 고도 50도 이하에서는 기존 경위도 격자, 70도 이상에서는 천정 중심의 평면 격자를 사용한다. 사이에서는 두 결과를 부드럽게 혼합한다. 평면 격자의 중심 (300,460)은 기존 가시 반구의 격자와 겹치지 않도록 정했다. 중간 실험에서 (600,600)은 천정의 별빛 총량이 과도하게 증가했고 정수 해시 버전에서는 픽셀 셰이더 명령 수가 412로 늘었다. 최종 버전은 기존 해시를 유지했다. zen-save에서 저장 및 명령 수 345개를 확인했다. 이전 기록은 327개였다. 혼합 구간에서는 두 번 계산하며 GPU 실행 시간은 측정하지 않았다.

zen-base와 zen-alt의 pixels.json은 자정에 별을 켜고 끈 384×192 HDR 배경 차이를 FOV 25도에서 각 방향당 6번 측정한 값이다. 피치 90도에서 별빛 최대 RGB 합은 0.501에서 2.030으로 바뀌고 평균 화면 합은 34.60에서 31.18로 줄었다. 별빛 RGB 합이 0.005를 넘는 픽셀은 평균 404개에서 90개로 줄었다. 피치 60도에서는 두 투영이 섞여 평균 화면 합이 41.52에서 54.60으로 늘었다. 피치 35도에서 yaw 90도 및 180도의 측정값은 전후가 같았다. zen-wide에서 천정으로 향한 카메라를 조금씩 기울인 12회 표본의 화면 합 변동계수는 FOV 25/50/90도에서 각각 0.50%, 1.25%, 0.74%였다. 원작 별 배치와의 일치 검사는 아니다.

zen-post에서 기존 갤러리의 미저장 상태, 선택 및 시점을 확인했다. ww-gallery-20261212-184338-592750.json 두 맵 참조 검사 오류 0건.

## 2026-12-12 은하 배경의 경도 경계

자정에 별빛을 끄고 M_WW_SkyBackground만 384×192, 386×192 HDR로 촬영했다. 수평 FOV의 절반 각도에 대한 탄젠트를 화면 너비에 비례시켜 중앙 광선을 맞췄다. 이 방식은 화면 중앙에서 2×2 픽셀 미분 그룹의 위치를 한 픽셀 바꾼다. neb-test에서 경도 경계 두 열의 RGB 합이 주변 열보다 크게 변했다. 은하 텍스처 샘플링을 Texture2DSampleGrad로 바꾸고 경도 한 바퀴를 뺀 기존 별 격자 미분을 UV 단위로 환산해 전달했다. 텍스처와 밝기는 유지했다.

중앙 두 열에서 각각 RGB 합의 절대 차이를 192행에 걸쳐 평균한 뒤 큰 값을 비교했다. 40도 FOV에서 yaw 180도, 피치 18/40/65/80도 순서로 0.022342/0.009021/0.002282/0.002154가 neb-after에서 0/0/0/0.000011로 줄었다. neb-wide의 90도 FOV 일곱 방향은 최대 0.000017이었다. neb-stars에서 이전 zen-alt의 36개 표본과 비교한 별빛 합과 최고값의 상대 오차는 0.01% 이내였다. check_nebula_seam.py에서 저장된 표본을 재검사한다.

neb-save에서 머티리얼을 저장했다. 에디터 픽셀 셰이더 명령 수는 345에서 347로 늘었고 GPU 시간은 측정하지 않았다. neb-post에서 미저장 갤러리와 카메라 및 선택을 확인했다. ww-gallery-20261212-184527-902875.json에서 두 맵 참조 검사 오류 0건.

## 2026-12-12 배경 달 원반의 별빛 가림

moonocc-base에서 야간 배경만 3.6도 시야각으로 256×256 HDR 촬영했다. 달 중심에서 UV 반경 0.24 부근에 밝기 급감이 있어 원반 반경을 0.245로 추정했다. M_WW_SkyBackground에서 픽셀 미분으로 원반 가장자리를 부드럽게 처리하고 달의 가시도와 색 강도에 따라 배경의 절차적 별과 은하 기여를 줄였다. 다른 액터의 레이어에는 적용하지 않는다.

moonocc-after에서 02시 달 안쪽 별빛 최대 RGB 합은 4.00543에서 0으로 내려갔다. 21시 빛무리 속 별빛은 5.6188로 유지됐다. moonocc-sweep에서 18시 15분부터 다음날 05시 45분까지 15분 간격으로 달과 별을 각각 켜고 끈 47개 시점을 측정했다. UV 반경 0.23 미만에서 달을 끄면 별빛 최대 RGB 합이 0.01을 넘는 시점이 6개였다. 달을 켜면 모두 0이었다. 반경 0.26 이상은 반경 구간별 별빛 최대값 차이가 0.002 미만이었다. moonocc-seam의 7개 방향 경도 경계 검사도 통과했다. check_moon_occlusion.py로 기록을 확인할 수 있다.

moonocc-save에서 저장했다. 픽셀 셰이더 명령 수는 347에서 359로 늘었고 GPU 시간은 측정하지 않았다. moonocc-post에서 갤러리 미저장 상태와 카메라, 선택을 확인했다. ww-gallery-20261212-184805-109109.json 구조 오류 0건.

## 2026-12-12 일출과 일몰의 원반 필터링

M_WW_SkyBackground에서 태양 근처 픽셀에만 4×4 표본을 사용한다. 각 표본의 시선과 태양 방향 차이의 제곱으로 원반을 계산하고 같은 위치에서 지평선에 가려지는 면적을 반영한다. 산란광과 달에는 기존 처리를 유지했다. solar-small의 2×2 방식은 384픽셀 조건에서 일출 변동계수 1.33%였고 4×4 내부 반복을 유지한 solar-final은 0.78%였다. solar-save에서 저장했다. 픽셀 셰이더 명령 수는 359에서 381로 늘었으며 반복 실행을 포함한 GPU 시간은 측정하지 않았다.

solar-base와 solar-final은 90도 시야각의 가로 384, 768, 1920픽셀에 해당하는 중심 64×64 HDR 표본을 촬영했다. 태양색을 흰색과 검정으로 바꿔 얻은 적색 채널 차이에서 빛무리 상한 0.15를 뺀 양수 합을 비교했다. 카메라를 대각선으로 12번 이동한 06시 변동계수는 각각 14.77→0.78%, 3.09→0.33%, 1.29→0.13%였다. 09시와 18시를 포함한 9개 조건에서 평균 신호 차이는 1% 미만이었다.

solar-cross의 12초 간격 25개 시점에서 원반이 지평선을 지나는 구간의 신호는 일출 시 증가하고 일몰 시 감소했다. 완전히 떠오른 뒤 최댓값과 마지막 표본의 차이는 0.05% 미만이었다. solar-night의 야간 10개 시점에서 별빛 통계는 유지됐다. check_solar_disk.py로 기록을 재검사할 수 있다. solar-post에서 선택과 갤러리 미저장 상태를 확인했다. 검사 도중 바뀐 뷰포트 시점은 그대로 두었다. ww-gallery-20261212-185042-625891.json 구조 오류 0건.

## 2026-12-12 여섯 시간대의 전체 프리셋 촬영

첫 daystrip 촬영에서는 정오의 해가 화면을 벗어나 strip-final에서 정오와 자정의 피치를 69도로 맞췄다. sky-hours에 149개 프리셋의 여섯 시각 화면과 공통 배경 6장을 저장했다. 각 프리셋을 선택한 뒤 SetSkyHour로 시각을 바꾸고 현재 시각과 TOD 평가 시각이 일치하는지 확인했다. 480×270, 수평 시야각 90도다. 6시와 18시, 9시와 21시, 12시와 0시가 각각 같은 고도다. 일몰은 반대 방향에서 촬영했다.

check_sky_hours.py에서 최종 900장의 크기와 비어 있지 않은 RGB, 목록 순서, 배경과의 차이를 확인했다. 125개에서 적어도 한 방향·시점의 차이가 있었고 24개는 여섯 장 모두 배경과 일치했다. 모든 레이어가 항상 표시됨을 뜻하지 않는다. strip_ui.cjs에서 Node 모의 DOM으로 시간대별 경로, 기존 비교 모드, 검색과 필터, 반복 이동 및 배경 전환을 확인했다. 실제 브라우저 레이아웃은 검증하지 않았다. strip-clean, strip-post에서 임시 카메라 제거, 기존 액터 9개, 선택과 시점, 미저장 상태 유지를 확인했다.

## 2026-12-12 시간대별 갤러리의 실제 브라우저 검사

sky_browser.cjs에서 설치된 Chrome을 오프라인으로 열고 1440×900, 390×844, 320×640 화면을 검사했다. 처음에는 가장 좁은 화면의 첫 프리셋 제목이 네 줄로 갈라지고 비교 창을 스크롤하면 조작부가 사라졌다. 작은 화면에서는 제목을 별도 행에 배치하고 비교 창 상단에 조작부를 고정했다. 320픽셀 화면의 목록 검색 영역 높이를 180픽셀에서 100픽셀로 줄였다.

수정 후 세 크기에서 각각 149개 프리셋의 여섯 시간대 이미지와 여섯 배경 이미지를 디코딩했다. 검색, 배경 전용 필터, 0번에서 148번으로 이동 및 복귀, 배경 전환 시 스크롤 위치 유지, 프리셋 전환 시 상단 복귀, Escape로 닫기를 확인했다. 실제 휴대전화 기기에서의 검사는 아니다.

## 2026-12-12 어두운 장면의 선택형 자동 노출

갤러리의 WW_PreviewExposure는 수동 노출 0으로 설정돼 있다. BP_WW_GalleryExposure에 무한 범위의 PostProcessComponent를 추가하고 우선순위 10, 히스토그램 방식, 노출 보정 -0.5, 최소와 최대 EV100 -10과 -1, 밝기 적응 속도 5와 3을 설정했다. exp-saved에서 기본값과 저장을 확인했다. exp-link에서 WeatherController의 Optional Sky Actors에 소프트 클래스 참조를 추가했다. 기본 레벨과 기존 프리셋은 수정하지 않았다.

초기에 SIE에서 에디터 속성을 설정한 뒤 컴포넌트 참조가 무효화됐다. 이후 현재 컴포넌트를 다시 조회했다. 프레임 수에 따른 검사는 프레임 간격의 영향을 받아 exp-seven에서 게임 시간으로 기준을 변경했다. 480×270 고정 노출과 자동 노출 적용 4초 후 화면의 8비트 평균 명도는 50번 정오 1.27→8.69, 123번 정오 0.98→17.07, 126번 자정 0.09→9.31, 0번 오전 9시 104.62→73.31, 1번 정오 92.12→62.68이었다. 구름 애니메이션이 진행되는 시점의 관찰값이며 원작 노출 측정값이 아니다.

exp-clean3에서 임시 액터 제거 후 기존 9개 액터를 확인했다. exp-post에서 선택 상태와 미저장 레벨을 확인했고 바뀐 시점을 유지했다. ww-gallery-20261212-190258-760638.json의 두 맵 참조 검사 오류 0건. sky_browser.cjs에서 세 가지 화면 크기로 비교 사진 10장과 기존 갤러리 로딩을 확인했다.

## 2026-12-12 자동 노출의 밝은 장면 보정

이전 exp-seven은 실행 중에 속성을 변경한 표본이다. 같은 설정으로 저장된 Blueprint를 새 시뮬레이션에서 배치한 ev-ranges에서는 0번과 1번이 고정 노출보다 오히려 밝아졌다. 이전 표본으로 저장본의 밝기를 판단하지 않는다. 차이의 정확한 원인은 확정하지 않았다. 노출 보정값과 EV100 상한이 같은 후보를 시험한 뒤 둘 다 0으로 설정했다. EV100 하한은 -10으로 유지한다. 별도 곡선을 추가하지 않았다.

ev-next-ev_save에서 저장한 BP_WW_GalleryExposure를 새 시뮬레이션에 배치하고 ev-validate에서 기본 설정을 확인했다. 고정 노출과 자동 노출 적용 4초 이후 평균 명도는 50번 정오 1.27→14.22, 123번 정오 0.98→31.28, 126번 자정 0.09→16.31, 0번 오전 9시 105.25→105.05, 1번 정오 92.09→92.05였다. check_exposure.py에서 저장본의 캡처를 확인하고 tour.html의 비교 사진을 ev-saved로 갱신했다. sky_browser.cjs에서 세 가지 창 크기로 재검사했다. 이 결과는 해당 구도와 시각에 한정한다.

ev-clean2 및 ev-post에서 임시 액터 제거와 기존 갤러리 미저장 상태, 시점 및 선택 유지를 확인했다. ww-gallery-20261212-190618-815796.json에서 두 맵 참조와 노출 컴포넌트 검사 오류 0건.

## 2026-12-12 전환 중 야간 구름 가장자리 설정 유지

BP_WW_WeatherController에 ClockEdgePreview와 SetClockEdgePreview를 추가했다. 두 슬롯에 즉시 강도를 전달하고 WeatherOpacity를 다시 설정할 때 같은 값을 적용한다. 기본값은 0이다. edgepersist-all에서 149개 프리셋을 순회해 HasClockEdgeCurve가 켜진 표시 레이어가 23번과 53~57번뿐임을 확인했다. 범위 밖 입력과 전환 중 설정 변경도 검사했다. edgepersist-mid에서 55번 전환 진행률 약 35%일 때 56번을 예약하고 강도를 0.625로 변경했다. edgepersist-render에서 56번 전환 완료 및 양쪽 슬롯의 강도 유지를 확인했다.

8개 프리셋 × 3개 방향 × 7개 시각에서 끄기, 컨트롤러로 켜기, 개별 머티리얼로 켜기를 촬영했다. check_edge_preview.py에서 두 활성화 방식의 RGB가 168쌍 모두 같았다. 효과가 나타난 72개는 여섯 대상의 야간 표본뿐이었다. edgepersist-clean과 edgepersist-post에서 임시 카메라 제거, 미저장 갤러리, 시점과 선택 유지를 확인했다. ww-gallery-20261212-190944-542893.json의 구조 오류 0건.

## 2026-12-12 배경 전용 장면으로 전환

cloud-build-manifest.json과 presets.csv를 대조했다. 배경 전용 24개 중 19개는 네 레이어가 black_mask_no_preset_input이고 특수 컴포넌트가 없다. 17번 Top은 UV와 속도 선택이 있지만 앞서 확인한 검정 마스크가 적용된다. 67, 77, 82번의 Anomalies와 112번의 BigShape는 숨김이며 원작 활성화 조건은 확인되지 않았다. 112번은 Top, Cover, Mountain에 명시적인 빈 메시가 있다. 현재 표시 설정을 유지했다.

blankfade-plan.json에서 각 표시 프리셋의 여섯 촬영본 중 배경과 평균 RGB 차이가 가장 컸던 구도를 골랐다. 125개 출발 프리셋에서 배경 전용 24개를 차례로 순환하며 각각 0.45초 전환했다. blankfade-live에서 시작, 진행 중, 종료, 두 프리셋을 모두 숨긴 기준 화면을 320×180으로 촬영했다. check_background_fade.py에서 125회 모두 출발 화면은 배경과 달랐고 중간 가중치가 있었다. 전환 종료 시 같은 프레임의 기준 배경과 RGB가 모두 일치했다. 전체 3,000개 조합이나 다른 시야의 잔상은 검증하지 않았다.

tour.html의 배경 전용 카드에서 하루 비교를 열면 해당 설정 근거와 전환 예시를 볼 수 있다. sky_browser.cjs에서 Chrome 창 크기 세 가지로 24개 카드의 전환 화면을 확인했다. blankfade-clean, blankfade-post에서 임시 촬영 액터 제거, 미저장 갤러리와 시점 및 선택 유지를 확인했다.

## 2026-12-12 구름 방향 동기화

heading-before에서 컨트롤러를 월드 Yaw 17도에서 112도로 돌린 뒤 전환하자 출발 액터는 17도, 도착 액터는 112도였다. BP_WW_WeatherController의 RequestWeather 성공 경로에 SyncDomeRotation을 연결하고 SetDomeYaw를 추가했다. heading-after에서 같은 전환의 양쪽이 112도가 됐다. 컨트롤러를 외부에서 직접 돌리면 함수 호출 또는 요청 수락 시점에 반영한다. 별도 Tick은 추가하지 않았다.

heading-all에서 149개 프리셋과 654개 메시의 상대 회전 보존, 음수와 360도 초과 입력, Pitch 7도와 Roll -3도 보존을 확인했다. heading-mid에서 27.78% 진행 중 87번 예약과 카메라 고도 추적을 켜고 370도를 적용했다. heading-done에서 87번 완료 후 두 슬롯의 10도와 카메라 대비 Z -1000cm를 확인했다. 이어진 반복 검사는 0.55초 전환이 켜져 있는데 즉시 완료를 기대해 실패했다. heading-loop와 heading-finish에서 148→0 전환 시작과 종료를 구분해 150도 유지를 확인했다. heading-clean2와 heading-post에서 테스트 액터 제거와 기존 레벨 미저장 상태 및 선택, 시점을 확인했다. ww-gallery-20261212-191629-491779.json 구조 오류 0건.

## 2026-12-12 구름 중심과 크기 동기화

dpos-base에서 컨트롤러 위치를 (50,80,720)에서 (750000,-170000,6000)으로 바꾸고 균일 배율을 1.25로 설정했다. 전환할 때 출발 액터가 이전 위치와 크기에 남았다. BP_WW_WeatherController에 SyncDomeTransform을 추가해 양쪽의 월드 변환을 일치시킨 뒤 UpdateDomePosition을 호출했다. dpos-after에서 두 액터의 위치·회전·크기가 일치했다.

dpos-mid에서 진행률 약 43.67%에 다음 장면을 예약한 뒤 직접 동기화해 현재 두 액터와 가중치, 시작 시각 및 예약이 유지됐다. dpos-repeat에서 예약 완료 후 같은 프리셋을 다시 선택하는 경로가 위치 변경을 반영하지 않아 dpos-same에서 해당 경로를 수정했다. dpos-last에서 149개 프리셋의 선택 및 재선택을 추적 비활성, 카메라 XYZ 추적과 -720cm 오프셋 두 조건으로 검사했다. 총 596회 위치·회전·균일 배율 검사를 통과했다. dpos-clean3과 dpos-post에서 테스트 액터 제거와 기존 미저장 레벨, 시점 및 선택을 확인했다. ww-gallery-20261212-191945-409127.json의 구조 오류 0건.

## 2026-12-12 자정 경계와 시간 동기화

midnight-live에서 149개 프리셋과 배경을 피치 40도, 요 0도, 수평 FOV 90도에서 320×180으로 촬영했다. 24시와 0시, 24시에서 1/1024시간을 뺀 값과 -1/1024시간의 RGB가 각각 같았다. 자정 직전 1/1024시간에서 자정까지의 화면당 평균 절대 RGB 차이는 최대 0.001962였다. 단위는 8비트 채널 값이다.

midnight-play에서 구름 조명을 연결한 뒤 수동 Tick과 TOD 갱신으로 0·6·12·18시에 도달한 화면과 SetSkyHour 직후 화면을 같은 프레임에서 대조했다. 596쌍이 일치했다. 별도로 midnight-run에서 하루를 6초로 설정하고 수동 갱신 없이 실제 40개 Tick을 기록했다. 자정 두 번을 지나며 시계와 TOD 평가 시각, 컬렉션의 시각 차이는 최대 0.000000954시간이었다. check_clock_wrap.py로 촬영본과 시각을 검사했다. 이 결과는 모든 시야와 시각에서의 일치를 보장하지 않는다.

midnight-clean과 midnight-post에서 임시 카메라 제거와 미저장 레벨, 선택, 시점 유지를 확인했다. 재현된 이상이 없어 런타임 에셋은 변경하지 않았다.

## 2026-12-12 장면과 볼륨 날씨 동기화

coupled-csv에서 [check_scene_matrix.py](check_scene_matrix.py)로 프리셋 149개와 날씨 10종 및 초기화 값의 1,639개 조합을 검사했다. 액터 클래스, 시각, 볼륨 머티리얼과 레이어 높이, 날씨 인덱스가 일치했다. coupled-live에서는 잘못된 날씨 35002가 순회를 중지하지 않고 같은 프리셋에 유효한 장면을 적용하면 순회가 중지되는 것을 확인했다.

전환 시작 프레임에는 가중치가 0이어서 예약을 검사할 수 없었다. coupled-frames에서는 실제 프레임이 지나 가중치가 0과 1 사이일 때 다음 프리셋을 예약한 뒤 현재 목표에 ApplySkyScene을 호출했다. 110번까지 진행을 확인한 뒤 90초 제한으로 중단되어 coupled-tail에서 90~148번을 재검사했다. 모든 번호에서 다음 프레임에 예약이 비어 있고 시각과 날씨가 유지됐다. 마지막 장면에서는 6초간 예약이 재실행되지 않았다. 화면 비교와 패키지 실행은 이번 검사에 포함하지 않았다.

coupled-clean과 coupled-post에서 임시 액터 제거 후 기존 액터 9개와 선택, 시점, 미저장 갤러리 상태를 확인했다. 런타임 에셋을 수정하지 않았다.

## 2026-12-12 지평선 부근 달의 밝기 변동

M_WW_SkyBackground에서 화면상 달 텍스처 내부의 픽셀을 네 구역으로 나눠 각 중심의 달빛과 지평선 위에 보이는 비율을 반영했다. 텍스처의 밉 선택에는 원래 픽셀의 UV 미분값을 사용했다. lunar-save에서 저장했다. 에디터의 픽셀 셰이더 명령 수는 381에서 397로 늘었다. 달 영역의 반복 텍스처 조회를 포함한 GPU 실행 시간은 측정하지 않았다.

[check_lunar_disk.py](check_lunar_disk.py)는 90도 시야의 가로 384·768·1920픽셀에 해당하는 64×64 HDR 표본을 사용한다. 카메라를 대각선으로 한 픽셀 이내에서 12번 이동하며 달 색상을 흰색과 검정으로 변경해 적색 채널의 양수 차이를 합했다. lunar-base와 lunar-final을 비교하면 384픽셀 기준 06시 변동계수는 4.61%에서 0.74%, 18시는 5.00%에서 0.72%, 21시는 1.21%에서 0.52%가 됐다. 세 해상도와 세 시각의 평균 신호 변화는 각 0.3% 미만이다. lunar-occ의 별빛 가림 47개 시각을 검사했고 lunar-sun의 태양 측정값은 solar-final과 같았다.

## 2026-12-12 넓은 맵의 수평 투영

BP_WW_WeatherController.SetDomeLocalXY와 M_WW_SkyOcean_Source96 및 M_WW_XWY_Source의 UseDomeLocalXY를 추가했다. 기본값은 false이고 켜면 수평 투영 좌표에서 액터 중심 XY를 뺀다. farview-toggle에서 93번과 99번 사이 전환 중 네 차례 켜고 끄면서 두 슬롯의 파라미터와 전환 상태를 확인했다.

[check_dome_translation.py](check_dome_translation.py)에서 farview-run과 farview-test를 검사했다. 오전 9시, FOV 100도, 256×144에서 프리셋마다 두 방향으로 돔과 카메라를 함께 수평 100km 또는 수직 3km 이동했다. 각 실행의 원점과 이동 화면을 비교했다. 보정 전 84번과 93~99번의 수평 이동에서 평균 절대 RGB 차이가 0.1을 넘었다. 전체 596쌍 중 최댓값은 8비트 채널 기준 66.71345에서 0.0000543으로 줄었다. 독립 실행 사이의 애니메이션 위상은 비교하지 않았다.

bgfollow-base에서는 정적 배경이 X축 499km까지 네 시각에서 같은 픽셀별 최대 채널 값을 유지했으나 501km에서는 화면이 잘렸다. 배경 반경은 유지했다. farview-save에서 세 에셋을 저장하고 farview-post에서 기존 선택과 시점, 미저장 레벨을 확인했다. ww-gallery-20261212-193714-250203.json의 구조 오류는 0건이다.

## 2026-12-12 배경의 카메라 추적

M_WW_SkyBackground의 World Position Offset에 CameraPositionWS에서 ObjectPositionWS를 뺀 벡터를 연결했다. Max World Position Offset Displacement를 100,000,000cm로 정해 축별 이동량과 렌더링 경계를 함께 설정했다. 픽셀 셰이더의 기존 코드와 레벨을 유지하고 skybounds-save에서 머티리얼을 저장했다.

[check_background_tracking.py](check_background_tracking.py)에서 00·06·12·21시 320×180 HDR 화면을 원점과 X축 499·501km, 각 축 양방향 1,000km, 대각선 두 곳에서 비교했다. skybounds-base에서 501km 이상 36건 모두 검은 픽셀이 있었고 skybounds-final에서 44건 모두 없었다. 원점 대비 RGB 절대 차이 합을 원점 RGB 합으로 나눈 최댓값은 2.91×10⁻⁷ 미만이었다.

skybounds-cmp에서 일반 장면과 배경 격리 촬영은 06시 원점에서 10.73% 차이가 있었다. 해당 위치에서 일반 장면의 WPO 연결을 해제했다가 복구한 skybounds-ab의 차이는 1.03×10⁻⁸ 미만이었다. 촬영 방식 간 차이의 원인은 미확인이다. skybounds-post에서 기존 시점·선택과 미저장 레벨을 확인했다. ww-gallery-20261212-194030-568156.json의 구조 오류는 0건이다.

## 2026-12-12 오전 6시 원점의 촬영 차이 해결

ww-signs-water-sie-start.json에서 생성한 임시 StaticMeshActor_8(WW_SIE_Proxy_1339)이 에디터 원점 부근 카메라 앞에 남아 있었다. EditorActorSubsystem.get_all_level_actors()에는 포함되지 않아 기존 정리와 격리 촬영에서 빠졌다. GameplayStatics.get_all_actors_of_class로 조회했다. suncompare-actor에서 이 큐브만 추가로 숨기자 오전 6시 원점의 RGB 상대 차이가 0.107293644에서 0으로 줄었다. suncompare-game에서 해당 액터가 시뮬레이션 월드에 없음을 확인했다.

suncompare-clean에서 생성 기록, 레벨, 이름, 위치, 메시와 이동성을 확인한 뒤 큐브만 제거했다. 현재 선택된 BP_WW_WaterCapture_C_1과 미저장 레벨은 유지했다. suncompare-final에서 일반 장면의 다른 액터를 가린 화면과 배경만 지정한 화면이 네 시각과 열한 위치 모두에서 일치했다. 두 촬영 방식의 비교를 [check_background_tracking.py](check_background_tracking.py)에 포함했다.

## 2026-12-12 배경 전용 프리셋과 양방향 전환

audit_gallery.py에서 Blueprint별 실제 표시 레이어 수를 presets.csv의 VisibleLayers와 대조하도록 했다. ww-gallery-20261212-194431-576427.json에서 149개 모두 일치했다. 미연결 인스턴스는 81번 BigShape와 112번 Mountain으로 두 슬롯 모두 명시적으로 메시가 비어 있다.

layervis-live에서 구름이 있는 125개와 배경 전용 24개를 순환해 125쌍을 구성하고 양방향으로 전환했다. 각 전환에서 실제 가중치가 0과 1 사이인 프레임에 출발·도착 액터의 컴포넌트 이름과 표시 상태를 감사 보고서와 대조했다. 이어서 SelectScenePreset으로 즉시 전환을 마치고 도착 액터를 다시 확인했다. [check_transition_layers.py](check_transition_layers.py)에서 양방향 250회, 중간 상태 2,142개 컴포넌트 검사를 확인했다. 기존 125개 전환 촬영본의 check_background_fade.py도 다시 통과했다. 이 실험으로 원본의 숨긴 레이어 활성화 시점을 확정할 수 없어 표시 기본값은 유지했다. layervis-post에서 미저장 갤러리와 시점, 선택을 확인했다.

## 2026-12-12 하늘 수면의 수평선 투영과 반사

M_WW_SkyOcean_Source96에서 평행 광선과 중심점, 0인 투영 단위의 분모를 보호했다. 수정 전에도 70장의 HDR 표본에 비유한 값은 없었다. rays-guard는 컴파일 직후 여러 인스턴스가 동일하게 보인 표본이라 제외했다. 인스턴스 7개의 셰이더 통계를 확인한 뒤 재촬영한 rays-safe는 기존 RGB와 같았다.

rays-save에서 OceanSpecularFilter를 기본 1로 저장했다. 노멀의 두 화면 미분 제곱합에 0.25를 곱해 0.015625로 제한하고 거칠기의 네제곱에 더한다. 보정 거칠기는 0.2 이상이다. 픽셀 셰이더 명령 수는 1962에서 1972로 늘었다. GPU 시간은 미측정이다.

[check_ocean_filter.py](check_ocean_filter.py)에서 모션을 멈추고 161×91, 요 0·90도와 피치 -0.01·0·0.01·30·90도를 검사했다. 필터를 끈 70장의 RGB는 수정 전과 동일했다. 수평선 주변 세 피치의 픽셀별 2차 차분 절댓값 최댓값은 94·95·96·98번에서 90% 이상 줄었다. 84번은 0.00146에서 0.01025로, 97번은 0.02028에서 0.04529로 늘었다. 93번은 동일했다. 96번의 전체 표본 RGB 합은 2.02% 증가했다. 96번의 641×361 추가 10쌍에서 단일 채널 최고값은 2880에서 323.25로 줄었다. 시간축 애니메이션 전체를 측정한 결과는 아니다. rays-post에서 기존 갤러리 미저장 상태와 선택, 시점을 확인했다. ww-gallery-20261212-195112-591510.json 구조 오류 0건.

## 2026-12-12 84·97번 하늘의 반사 변동

glint-sweep에서 네 방향과 피치 0·30·60·90도에 대해 중심에서 ±0.01도씩 촬영했다. 이전의 요 0·90도와 피치 0도에 한정한 측정에 비해 반대편 시야에서 강한 반사 변동이 관찰됐다. glint-floor에서 거칠기 다섯 값을 비교했다. M_WW_SkyOcean_Source96에 OceanFilterBaseRoughness를 추가하고 84번 및 97번의 Cover 인스턴스에서만 0.30으로 지정했다. 기존 Roughness 값은 유지했다. 픽셀 셰이더 명령 수는 1972에서 1973으로 늘었다.

[check_ocean_glints.py](check_ocean_glints.py)에서 glint_low의 161×91 네 방향, glint_high의 481×271 두 방향과 피치 0·60도에서 비교했다. 2차 차분의 절댓값 최댓값은 84번에서 각각 16.364→0.605 및 4.977→1.264로, 97번은 14.813→2.740 및 21.666→3.117로 줄었다. 97번의 높은 해상도 표본 RGB 합은 3.14% 감소했다. 작은 해상도에서 추가 보정만 끈 경우와 전체 보정을 끈 경우는 각 96장 모두 변경 전 대응 표본과 일치했다. 고정된 파도에서 시선만 바꾼 결과다.

glint-save에서 세 에셋을 저장하고 glint-post에서 기존 미저장 갤러리와 선택, 시점 유지를 확인했다. ww-gallery-20261212-195446-261918.json에서 구조 오류 0건.

## 2026-12-12 일몰 세로 경계와 갤러리 갱신

sky-hours-v2의 87번과 배경 18시 촬영본에서 같은 세로 경계를 확인했다. M_WW_SkyBackground에서 경도 UV 양 끝 0.015 구간만 반대편 표본과 섞었다. [check_longitude_blend.py](check_longitude_blend.py)에서 별빛을 끄고 일몰 방향 중앙 두 열의 HDR RGB 합 차이를 측정했다. 피치 18도에서 행 평균이 0.005971에서 0.00007566으로 줄었다. 40·65·80도도 각각 70% 이상 감소했고 피치 40도에서 방위각 0도와 90도의 비교 영역은 같았다. 자정의 미분 그룹 경계 검사도 통과했다. seam-save에서 저장했다. 픽셀 셰이더 명령 수는 397에서 409로 증가했다. GPU 시간은 미측정이다.

sky-hours-v3에서 149개와 배경의 6개 시각을 다시 촬영했다. [시간대별 갤러리](tour.html)의 대표 시각은 각 시각의 배경과 비교해 평균 절대 RGB 차이가 가장 큰 구도다. 배경 전용 24개는 09시를 사용한다. check_sky_hours.py로 900장과 대표 시각을 대조했다. sky_browser.cjs에서 Chrome 너비 1440·390·320으로 여섯 시간대와 대표 시각을 검사했다. 이전 순회와 전환 예시는 기존 촬영본을 유지했다. fresh2-post에서 미저장 갤러리 상태와 선택, 시점을 확인했다. ww-gallery-20261212-195925-028893.json의 구조 오류는 0건이다.

## 2026-12-12 패키징 설정과 외부 의존성

ww-gallery-20261212-200141-459584.json에서 두 갤러리가 참조하는 외부 콘텐츠 패키지 각 14개를 디스크 레지스트리에서 확인했다. MapsToCook와 DirectoriesToNeverCook는 비어 있고 DirectoriesToAlwaysCook는 /NNEDenoiser만 있다. 두 맵의 게임용 의존성 중 명시적으로 쿠킹에서 제외된 패키지는 없었다. 상대 경로와 마운트 경로, 이름이 비슷한 폴더, 빈 항목을 별도로 검사했다. 프로젝트 전체 쿠킹 규칙은 변경하지 않았다. cook_executed는 false이며 패키지 실행 검증이 남았다.

## 2026-12-12 비교용 화면과 자료 범위

프로젝트의 Study 기록과 게임 Client/Saved에서 프리셋, 시각 및 시야를 대조할 수 있는 게임 촬영본을 확인하지 못했다. tour.html에서 각 시간대의 구름 포함 화면과 동일 구도의 배경을 슬라이더로 겹쳐 볼 수 있게 했다. 브라우저에서 로컬 참고 이미지를 선택하면 현재 창의 Object URL만 사용하며 비교를 종료할 때 해제한다.

sky_browser.cjs에서 오프라인 Chrome 1440·390·320픽셀 너비로 시간대 선택, 키보드 이동, 로컬 이미지 로딩, 프리셋 전환, 초기화와 잘못된 파일 처리를 검증했다. 모바일에서 배경 모드 전환 시 버튼 높이로 인한 스크롤 위치 변화를 수정했다. 파일 입력 테스트에는 자체 96번 18시 렌더링을 사용했다. 실제 게임 화면의 일치도 검증은 남아 있다.

## 2026-12-12 현재 메시와 이전 부호 보정 대조

frame-recheck에서 기존 보정 대상 14개와 ww-gallery-20261212-200141-459584.json의 프리셋 메시 22개를 합쳐 중복을 제거한 32개의 LOD0을 읽었다. [check_mesh_frames.py](check_mesh_frames.py)로 frame-recheck.json, uv-frames-local-confirmed.json과 초기 백업 SHA256을 대조했다. 보정 대상 14개 속성 해시와 86,433개 코너의 통계가 이전 결과와 같았다. 원래 파일에서 변경된 대상은 13개다. 이 중 14개 대상 전체와 149개 프리셋이 참조하는 메시 목록이 겹치는 수는 4개다. 선택형 액터의 참조는 이 집계에서 제외했다.

32개에서 SourceModel과 RenderData의 코너 108,951개를 각각 확인했다. 두 표현의 메시별 부호 통계가 일치했다. 기존 14개 밖의 SM_Lau_Sky_05AS 420개와 SM_Com2_Sky_13AH 5,220개 코너에서 프로젝트 UV0 기준은 음수이고 저장 부호는 양수다. mesh-source-sign-inventory.json의 인덱스 22와 30은 각각 90개와 959개 정점 모두 양수다. frame-usage에서 147번과 100번 커버가 각각 해당 메시를 참조하며 두 재질 모두 Unlit이고 Normal 입력 연결이 없었다. 정점 법선과 바이탄젠트 부호는 별개다. 두 메시의 부호는 유지했다. 이 검사는 탠전트 공간 노멀 맵을 쓰는 다른 재질에 해당 두 메시를 적용해도 된다는 보장이 아니다.
