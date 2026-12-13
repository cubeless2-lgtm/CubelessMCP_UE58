# 물 깊이 버퍼 통합 조건

원본 스카이돔의 물 가림 처리를 현재 Study에 연결하기 위한 확인 항목이다. 생성식의 수치 일치만으로 렌더 패스 재현을 완료했다고 판단하지 않는다.

## 반투명 수면과 구름을 함께 표시하기

아래 절차로 BP_WW_WaterCapture를 설정한 뒤 `Blueprints/BP_WW_WaterSurface`를 배치한다. Details의 Water Capture에 해당 캡처 액터를 지정하고 플레이를 시작한다. BeginPlay에서 DepthProxy가 지정한 캡처의 Show Only 목록에 등록된다. 레벨에 따라 수면의 위치와 크기는 액터 단위로 조정한다. 기본 크기는 100×100cm다. 갤러리에는 저장하지 않았다.

WaterSurface는 양면 반투명이고 DepthProxy는 캡처 전용 양면 불투명 평면이다. 두 메시 모두 충돌과 그림자를 껐다. M_WW_WaterSurface에서 WaterOpacity, RippleSpeed, RippleScale, RippleStrength를 조절한다. 물결 효과는 색과 투명도에만 적용한다. 정점 위치를 바꾸는 경우 두 메시의 형상을 함께 맞춰야 한다.

다른 SceneCapture2D가 전체 장면을 촬영한다면 해당 캡처에서 `HideComponent(DepthProxy)`를 호출하거나 Show Only에 WaterSurface만 포함한다. Visible in Scene Capture Only는 특정 촬영 카메라를 구분하지 않는다. 수면 액터 전체를 숨기면 반투명 표면도 사라진다. Only Owner See는 이 구성에서 깊이 캡처까지 차단하므로 사용하지 않는다.

## UE 5.8.4 전용 캡처 사용법

2026-12-12에 표준 SceneCapture2D 기반의 BP_WW_WaterCapture와 M_WW_PackCaptureDepth를 추가했다. 원본의 렌더 패스 구성은 여전히 미확인이다. 이 방식은 별도의 깊이 캡처와 Canvas 그리기 비용이 발생하므로 갤러리에서 기본 활성화하지 않았다.

1. BP_WW_WaterCapture의 FollowPlayerCamera를 켜고 PlayerIndex를 지정하면 UpdateWaterDepth에서 해당 플레이어의 카메라 위치, 회전, 수평 FOV를 읽는다. 기본값은 수동 카메라이며 PlayerIndex는 0이다. 화면비와 근평면 거리는 직접 맞춘다. 기본 근평면은 10cm다. 역 Z 무한 원근 투영을 가정한다.
2. CaptureComponent2D의 TextureTarget에 R32F 깊이 타깃을, PackedTarget에 별개의 RGBA32F 타깃을 지정한다. 두 타깃은 같은 해상도와 Nearest 필터를 사용한다. Show Only 목록에는 깊이를 쓰는 수면 프록시만 넣는다. 반투명 표면이 실제 깊이를 쓰는지 확인해야 한다.
3. 카메라를 동기화한 뒤 UpdateWaterDepth를 호출하거나 AutoCapture를 켠다. 기본 AutoCapture는 꺼져 있다. EnableWater가 0이면 다음 갱신에서 모든 태그를 지운다. MaxDistance는 기본 5,000,000cm다. 두 타깃이 모두 유효하고 서로 다른 객체이며 가로와 세로 픽셀 수가 각각 일치해야 캡처한다. 화면비만 같고 해상도가 다르면 캡처하지 않는다.
4. 전환을 사용할 때는 WeatherController에 WW_WeatherController를 지정한다. 첫 UpdateWaterDepth가 끝날 때 출발과 도착 프리셋 양쪽에 연결한다. 이후 두 액터 또는 PackedTarget이 바뀌면 다음 갱신에서 다시 연결한다. 컨트롤러가 없으면 SkyPreset으로 지정한 단일 액터를 사용한다. 연결 대상이 같은 상태에서 머티리얼 자체만 교체한 경우에는 SkyPreset을 지정해 BindWaterPreset을 호출한다.
5. 지원 마스터 6개를 사용하는 스태틱 메시의 0번 슬롯에서 동적 인스턴스의 SourcePackedWater에 PackedTarget을 연결하고 WaterViewportUV를 1로 설정한다. 기본 0은 씬 버퍼 좌표를 사용한다. 여러 카메라가 같은 MID를 공유하면 마지막 연결만 적용된다.
6. 캡처를 중단하거나 액터를 제거하기 전에 `StopWaterCapture()`를 호출한다. 자동 갱신을 끄고 UpdateWaterDepth가 기억하는 두 프리셋과 BindWaterPreset으로 직접 연결한 최근 프리셋 한 개의 연결을 해제한다. AutoCapture 설정을 유지한 채 연결만 해제하려면 `ReleaseWaterPresets()`를 사용한다. 다음 유효한 갱신에서 다시 연결한다.

UpdateWaterDepth에서 타깃이 없거나 동일한 객체이거나 해상도가 다르면 이전 연결을 해제한다. 프리셋 또는 출력 타깃이 바뀌어도 기존 연결을 먼저 해제한다. 해제할 때는 현재 SourcePackedWater가 해당 캡처의 이전 출력과 같은 MID에만 Engine Black과 WaterViewportUV 0을 적용한다. 타깃의 픽셀은 지우지 않는다. 여러 캡처가 출력 타깃 자체를 공유하면 소유자를 구분할 수 없다.

카메라의 수평 시야각과 화면비도 출력 화면에 맞춘다. 세로 화면도 가로 픽셀 수를 기준으로 수평 시야각을 계산한다. UpdateWaterDepth는 타깃 간 크기만 검사한다. 실제 뷰포트와의 정합성, 형식, 필터는 별도로 맞춰야 한다. BindWaterPreset을 단독 호출하면 이미 생성한 출력을 연결하며 깊이 입력의 크기는 검사하지 않는다.

BindWaterPreset을 직접 호출하면 SkyPreset을 수동 연결로 기억한다. 같은 출력에서 다른 프리셋을 지정하면 이전 수동 연결은 해제되며 자동 전환 슬롯에 있는 프리셋은 유지된다. UpdateWaterDepth가 새 프리셋 조합이나 다른 출력으로 다시 연결할 때는 수동 연결도 초기화된다. 별도 액터를 다시 표시하려면 해당 액터를 SkyPreset에 지정하고 BindWaterPreset을 호출한다.

전용 캡처의 깊이를 24비트로 양자화하고, Canvas 출력은 매번 알파 1인 검정으로 지운 뒤 유효 픽셀의 Opacity를 245/255로 기록한다. 이전 실험에서 0으로 지운 경우의 알파 소실을 해결했다. UE의 별도 캡처 방식은 원본 attachment 포맷이나 동작을 입증하지 않는다.

## 확보한 근거

- 원본 BasePass PS `6961423989AA9EAFDADE2CC4631FF8DC8273CB5F`는 `SV_Position.z`를 RGB24 식으로 인코딩하여 `SV_Target2`에 기록한다. 같은 material map의 다른 BasePass PS 세 개에서도 확인했다.
- 원본 `View[276].x == 1`이면 alpha는 0이고, 그렇지 않으면 `10/255`다. 이 View 필드의 의미는 미확인이다.
- 소비자 PS `76301025A37F0739CA4E96DA72A85A125B46563C`의 `t2`는 `TranslucentBasePass` resource54, 깊이 입력 `t1`은 resource52다. 두 입력은 resource68의 `s1`을 공유한다. UB layout hash는 `0x18161b73`이다.
- 실제 RT 저장 후 Study 디코더로 읽은 84사례에서 RGBA32F는 28개 모두 원래 깊이와 일치했다. RGBA16F는 19개, RGBA8은 12개가 달랐다. 이 결과는 저장 형식의 영향이며 원본 형식을 특정하지 않는다.
- AlphaComposite 머티리얼을 Canvas로 그린 실험에서는 RGB는 생성식과 일치했지만 alpha가 0으로 남았다. 이 경로를 완성된 원본 MRT writer로 사용할 근거가 없다.

## 네이티브 분석에서 확인할 연결

| 확인 대상 | 필요한 직접 근거 | 현재 상태 |
| --- | --- | --- |
| `SV_Target2` 할당 | 픽셀 포맷, 크기, 샘플 수, clear 값 및 render target 배열의 인덱스 | 미확인 |
| resource54 공급 | 실제 텍스처 객체를 UB에 넣는 코드와 생산 attachment의 연결 | 미확인 |
| 중간 처리 | 복사·resolve·포맷 변환의 존재 여부와 실행 순서 | 미확인 |
| resource68 sampler | filter, address, mip 동작 | 미확인 |
| resource52 깊이 | 원본 깊이 텍스처의 공급 객체와 device-Z 변환 | 미확인 |
| `View[276].x` | 필드의 공급 코드, 유효 tag를 억제하는 조건 | 미확인 |
| 화면 좌표 | viewport 크기·offset·screen percentage와 UV 계산의 관계 | 미확인 |
| 물 표면 범위 | 어느 물 material/pass가 이 버퍼에 기록되는지 | 확인한 한 material map 외에는 미확인 |

`r.GBufferFormat=1`은 원본 설정 파일의 명시값이다. 이것만으로 custom attachment 형식을 확정하지 않는다. Android 전용 물 관련 CVar를 Windows 활성값으로 적용하지 않는다.

## 구현과 검증

위 연결을 확인한 뒤 현재 프로젝트에서 지원하는 표준 런타임 기능으로 구현 가능한지 판단한다. 불가능하여 실제 프로젝트 C++가 필요하다면 정확한 파일·동작 범위를 제시하고 프로젝트 규칙의 승인을 받아야 한다. MCP 플러그인에는 런타임 렌더 패스를 넣지 않는다.

통합 검증에는 실제 기하가 기록한 RGBA, 물 앞뒤의 구름 가림, 물이 없는 픽셀, tag 무효 조건, 카메라 이동 및 viewport 변화가 포함되어야 한다. 원본 형식에 따른 양자화 결과를 보존하며, 더 작은 수치 오차만을 이유로 다른 형식으로 교체하지 않는다. 생산 버퍼를 실제 소비 material에 바인딩하고 저장·재로드 및 MCP 없는 실행을 확인하기 전까지 통합은 미완료다.

## 근거 위치

`cubeless/records/operations/wuthering-sky-20261211/`의 다음 기록을 사용한다.

- `packed-water-basepass-writer-evidence.json`, `packed-water-source-encoder.hlsl`
- `packed-water-resource-bindings.json`
- `packed-water-actual-buffer-storage.json`, `packed-water-buffer-writer-probe.json`
- `packed-water-source-config-evidence.json`

전체 목표는 모든 스카이돔의 재현이다. 이 문서는 그중 물 깊이 연결만 다루며, 나머지 View 입력·특수 하늘·시간/날씨·시각 대조·독립 실행 검증의 완료를 대신하지 않는다.
