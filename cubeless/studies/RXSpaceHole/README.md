# RXSpaceHole 구현 조사

2026-12-11 · 현재 프로젝트의 설치 엔진은 UE 5.8.4 CL 58902052다. 아래에서 RX의 명시된 동작과 표준 UE에서 재현하는 설계를 구분한다.

## RX에서 연출자가 하는 일

1. 예제 시퀀스 `/Game/zzz/Program/LvSeq/LS_DnBtle_Longan_Burst_End1`을 연다.
2. `RXSpace Hole Actor`를 Sequencer의 Spawnable로 등록하고 Attach 트랙의 부모를 Door 액터로 지정한다.
3. `HoleComponent`에 머티리얼을 지정하고 문에 맞춰 구멍 크기와 깊이를 조절한다. 등장·퇴장 캐릭터는 효과 대상으로 태그한다. 태그의 정확한 이름과 지정 위치는 본문에 기재되어 있지 않다.

배경의 불투명 표면과 배경이 만드는 CSM 그림자에는 구멍을 낸다. 태그된 불투명 메시, RX Outline 및 반투명 오브젝트는 구멍 경계에서 자른다. 화면 전역의 태그 없는 반투명 효과와 태그 오브젝트가 드리우는 그림자의 특수 처리는 최적화를 위해 제외했다. 원문은 RX Outline과 반투명에서 깊이 기반 클립을 쓸 수 없어 드로우 명령에 Primitive UB(프리미티브별 유니폼 버퍼)를 전달한다고 설명한다. 구멍 박스가 없으면 조기 반환하고 정밀 판정은 구멍 근처 픽셀로 한정한다. RX 팀이 공지한 제출 번호는 CL 144527이다. [Notion 원문](https://app.notion.com/p/nexoncompany/RXSpaceHole-432dadb56b2f80d7bf18dcef911e4ba5) · [기능 제출 공지](https://rxbase.slack.com/archives/C0718GA2T32/p1796971890901569)

## UE 5.8에서 재현하는 설계

문 하나, 움직이는 캐릭터 한 명, 머티리얼을 편집할 수 있는 배경을 가정한다. 아래 식은 바닥과 허공에서 같은 연출을 만들기 위한 제안이다. 원본 CL의 셰이더 식은 확인하지 않았다.

| 구성 | 역할 |
| --- | --- |
| `BP_SpaceHole` | Scene Component로 입구 원점과 회전을 정의한다. 문이 열리는 바깥쪽을 로컬 +Z로 둔다. 입구 반너비·반높이, 안쪽 깊이, 활성값을 관리한다. |
| `MPC_SpaceHole` | 구멍 원점, 월드 단위축 세 개, 월드 cm 단위 크기·깊이와 활성값을 공유한다. 하나의 컬렉션에 한 세트만 두면 월드당 동시 구멍 한 개다. 부모 스케일은 크기에 한 번만 반영한다. |
| `MF_SpaceHole` | 각 표면 픽셀을 구멍 좌표로 변환해 배경을 지울 영역과 등장 캐릭터를 남길 영역을 각각 출력한다. |
| 배경·캐릭터·외곽선·FX 머티리얼 | 자신의 용도에 해당하는 출력을 기존 마스크 또는 불투명도와 곱한다. 역할은 머티리얼 인스턴스로 나누거나, 태그를 읽은 BP가 대상 메시의 미사용 Custom Primitive Data 슬롯에 역할 값을 써서 전달한다. |

**입구와 깊이.** 표면 월드 위치를 P, 입구 중심을 O, 단위축을 U/V/N으로 두고, P−O와 각 축의 내적으로 로컬 좌표 x/y/z를 구한다. 사각 입구라면 `abs(x) <= HalfWidth && abs(y) <= HalfHeight`가 입구 단면이다. 머티리얼 그래프에서는 Absolute World Position → Subtract → Dot Product 세 개로 시작한다. 원형이나 불규칙한 문양은 x/y를 0~1 UV로 바꿔 같은 위치에서 형상 마스크를 읽는다.

**배경 Punch.** 입구 단면 안이고 z가 −Depth부터 입구 허용 오차까지이면 해당 배경 픽셀을 버린다. Masked 머티리얼의 Opacity Mask에는 `OriginalMask × (1 − Punch)`를 연결한다. 입구 허용 오차는 바닥의 표면과 입구가 같은 평면일 때 생기는 미세한 오차를 흡수한다. 깊이를 제한하면 아래층까지 지워지는 현상을 피할 수 있다. 카메라 밖에서도 계산되는 월드 좌표식을 써야 조명의 시점에서도 같은 위치에 구멍이 생긴다. 불투명 바닥에 구멍을 내면 그 아래 장면이 보이므로, 연출상 암흑이나 별도 문 내부가 필요하면 깊이 끝에 내부용 메시와 머티리얼을 둔다. [Epic 머티리얼 속성](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-engine-material-properties)

**태그된 캐릭터 Clip.** 바닥에서 올라오는 장면을 가정하면 z≥0인 부분은 원래대로 보인다. z<0인 부분은 깊이 한도 안이고 카메라에서 해당 표면까지의 선분이 입구 단면을 통과할 때만 보이게 한다. 이렇게 하면 허공이나 비스듬한 카메라에서도 입구 옆으로 몸이 새는 문제를 다룰 수 있다. 카메라와 픽셀을 같은 구멍 좌표계에서 C와 P로 표현하면 입구 평면과의 교차 비율은 `t = C.z / (C.z − P.z)`다. 분모가 거의 0이거나 t가 0~1 밖이면 교차가 없다. 나머지는 `lerp(C.xy, P.xy, t)`가 입구 안인지 검사한다. 이 예시는 입구 앞쪽의 원근 카메라를 가정한다. 역할에 따라 배경과 캐릭터에 별도 출력을 써야 몸이 문턱을 넘을 때 자연스럽다. 효과 종료 시 캐릭터의 노출·숨김은 시퀀스가 결정한다.

**외곽선과 FX.** 별도 외곽선 메시를 쓰는 경우 원본 표면 위치 등 일관된 기준으로 캐릭터 가시성 판정을 외곽선 드로우에도 전달한다. 포스트프로세스 외곽선을 쓰는 경우에는 입력 Custom Depth/Stencil 실루엣부터 잘린 상태인지 확인한다. 태그 반투명에는 `OriginalOpacity × CharacterVisibility`를 적용한다. 가산 또는 선곱 알파 합성은 실제 블렌드 모드에 맞춰 사라질 색 기여분을 한 번만 감쇠한다. 전체 화면 먼지에는 함수를 연결하지 않는다.

**그림자와 깊이.** 먼저 Movable Directional Light와 일반 Shadow Maps의 CSM으로 확인한다. 바닥의 Shadow Depth에도 동일한 월드 좌표 Punch가 적용돼야 캐릭터가 구멍 안에서 직사광을 받는다. 캐릭터는 수광자로 유지한다. 캐릭터가 만드는 그림자의 처리 여부는 별개이며, 단순한 연출에서는 캐릭터의 Cast Shadow를 구간별로 제어할 수 있다. 이는 원본의 설정값으로 확인된 내용은 아니다. 데스크톱 VSM을 쓰는 장면에서는 문이 움직이거나 크기가 바뀔 때 캐시된 바닥 그림자가 갱신되는지도 별도로 확인한다. [Epic VSM 캐싱](https://dev.epicgames.com/documentation/unreal-engine/virtual-shadow-maps-in-unreal-engine?application_version=5.9)

**시퀀스 평가.** Door에 붙인 액터가 평가된 시점의 월드 Transform으로 컬렉션을 갱신한다. 런타임 Tick에만 갱신을 맡기면 에디터에서 재생 헤드를 드래그할 때 갱신이 빠질 수 있다. 첫 시제품에서는 고정된 문의 파라미터를 Sequencer의 Material Parameter Collection Track에 직접 키로 넣어 재생과 스크럽을 맞출 수 있다. 움직이는 Door는 Attach 평가 이후의 값을 읽도록 구성하고 정지·중단·역재생·스폰 해제 때 기본 상태로 복원되는지 확인한다. [Epic Sequencer 머티리얼 트랙](https://dev.epicgames.com/documentation/en-us/unreal-engine/animate-materials-in-unreal-engine-cinematic)

## 현재 프로젝트와 엔진에서 확인한 범위

- 디스크에서 `/Game/Study/SquareHole/`의 일곱 에셋을 확인했다. 기존 시제품은 캐릭터를 768×768 렌더 타깃으로 별도 캡처해 합성한다. 당시 PIE 기록에는 지정 캐릭터 하강·복귀와 반투명·가산 테스트가 있다. 기존 카메라 연동 및 타이밍은 비교 대상으로 쓸 수 있다. [기존 조사 및 PIE 기록](../square-hole-mcp/README.md)
- 설치 소스에서 `Engine/Shaders/Private/DepthOnlyPixelShader.usf:96`, `BasePassPixelShader.usf:997`, `MobileBasePassPixelShader.usf:393`에 머티리얼 커버리지/클립 호출이 있고 `ShadowDepthPixelShader.usf:75`에는 그림자용 클립 호출이 있다. `Engine/Source/Runtime/Renderer/Private/DepthRendering.cpp:171`에서는 머티리얼·버텍스 팩토리 조건에 따라 깊이용 픽셀 셰이더가 필요한지 결정한다. 머티리얼을 바꾸지 않은 임의의 Opaque 배경까지 자동 지원하려면 깊이·메인·그림자 패스에서 전용 경로 선택까지 설계해야 한다.
- 원문 프로파일은 중·고사양 약 0.2~0.3ms, 저사양 약 0.8ms이며 S26은 발열에 따른 클럭 하락이 기록됐다. 재현 시에는 같은 기기·해상도·카메라로 효과 꺼짐/켜짐, 구멍의 화면 점유율, 태그 FX 오버드로, 그림자 비용을 비교한다.
- 검증 장면은 정면 바닥 → 경사 카메라 → 허공의 문 순서로 구성한다. 발은 입구 뒤에 있고 머리는 앞으로 나온 프레임에서 몸·외곽선·연기가 같은 경계에 잘리는지, 배경 그림자가 입구에서 열리는지 확인한다. 문 이동 및 시퀀스 종료 후 마스크와 그림자가 남는지도 본다.
- Notion 본문과 제출 공지를 읽었다. 첨부 이미지·영상은 다운로드 접근 오류로 프레임을 확인하지 못했다. 현재 프로젝트 Content 파일명 검색에서 RX 원본 시퀀스와 전용 에셋을 찾지 못했다. 이번 조사는 표준 엔진 소스와 프로젝트의 기존 기록을 대조한 것이며 신규 재현·실행·성능 측정은 수행하지 않았다.
