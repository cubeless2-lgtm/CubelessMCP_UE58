# L_RailHouse 식탁 의자와 레일 검수

## 현재 버전 · HUMOTO 203을 참고한 양손 의자 동작

2026년 12월 6일, 같은 원본 레벨의 의자 상호작용을 다시 제작했다. 두 좌석의 초기 위치에서 Quinn이 의자 뒤로 돌아가 양발을 딛고 양손으로 등받이 윗부분을 잡는다. 가슴을 앞으로 기울여 힘을 받은 뒤 의자를 20cm 당긴다. 손을 놓고 의자 앞쪽으로 돌아 앉고, 일어나서 다시 뒤로 돌아가 양손으로 밀고 레일로 복귀한다.

[직전 저장 버전과 같은 카메라에서 비교](../../../../Saved/RailHouseStudy/Humoto203/Chair203_Compare.gif) · [직전 버전 원속도](../../../../Saved/RailHouseStudy/Humoto203/Chair203_Before.gif) · [최종 버전 원속도](../../../../Saved/RailHouseStudy/Humoto203/Chair203_After.gif) · [최종 측면](../../../../Saved/RailHouseStudy/Humoto203/Chair203_Side.gif)

비교 GIF는 속도가 달라진 두 동작을 준비·접촉·착석·기립·이탈 시점에 맞춰 병치했다. 개별 GIF는 각 버전의 PIE 재생 속도다. 왼쪽 기준 영상은 직전 저장 버전의 S5 실촬영 프레임이다. HUMOTO 203에서는 배우가 의자 뒤에서 두 손을 얹고 약 17.8cm 당겼고 당기는 동안 어깨 중심이 골반 쪽으로 돌아왔다. 그 관찰을 Quinn 비율과 현재 의자에 맞춰 별도로 저작했다. [Adobe Research HUMOTO 공개 뷰어](https://adobe-research.github.io/humoto/)

### 식탁 의자의 진입·착석·이탈 기준

S0와 S5의 `BP_DiningSeat`에서 숨겨진 `FixedChair`는 기준용 SkeletalMeshComponent이고, 보이는 의자는 별도 `SlidingChairMesh` 컴포넌트다. `SK_DiningChair`에 속한 SkeletalMeshSocket은 `SeatEntryLeft`, `SeatRoot`, `SeatSurface` 세 개다. [배치된 두 액터의 소켓 소유자와 월드 좌표](../../../../Saved/RailHouseStudy/Humoto203/Nodes/live_socket_inventory.json)

| 단계 | BP_HouseRailStudy의 EventGraph에서 확인한 연결 |
| --- | --- |
| 레일 도착 | `RefreshChairEntryEndpoint`에서 GoalChair의 FixedChair → Get Socket Location(SeatEntryLeft) → TravelPath의 마지막 점이다. [도착 소켓](../../../../Saved/RailHouseStudy/Humoto203/Nodes/09_ArrivalSocket.png) · [마지막 점](../../../../Saved/RailHouseStudy/Humoto203/Nodes/10_ArrivalLastPoint.png) |
| 진입과 착석 | `SnapGoal`이 StudyPhase에 따라 SeatEntryLeft 또는 SeatRoot의 위치·회전을 고른다. SeatRoot는 앉은 캐릭터의 루트 기준이다. [소켓 선택](../../../../Saved/RailHouseStudy/Humoto203/Nodes/11_SeatedSelection.png) · [SeatRoot 읽기](../../../../Saved/RailHouseStudy/Humoto203/Nodes/12_SeatRoot.png) |
| 몽타주 | `PlaySit`에서 SitClip을 DefaultSlot에 재생한다. 기립·복귀는 RiseClip을 같은 슬롯에 재생한다. [PlaySit](../../../../Saved/RailHouseStudy/Humoto203/Nodes/03_PlaySit.png) · [기립](../../../../Saved/RailHouseStudy/Humoto203/Nodes/04_Rise.png) · [ABP_QuinnRail의 슬롯](../../../../Saved/RailHouseStudy/Humoto203/Nodes/05_DefaultSlot.png) · [최종 포즈](../../../../Saved/RailHouseStudy/Humoto203/Nodes/06_OutputPose.png) |
| 레일 이탈 | `RefreshChairExitEndpoint`에서 OriginChair의 FixedChair → Get Socket Location(SeatEntryLeft) → TravelPath의 0번 점이다. 진입·최종 이탈이 동일 위치를 공유한다. 기립 클립의 루트 회전이 이탈 방향을 만든다. [이탈 소켓](../../../../Saved/RailHouseStudy/Humoto203/Nodes/13_DepartureSocket.png) · [0번 점](../../../../Saved/RailHouseStudy/Humoto203/Nodes/14_DepartureFirstPoint.png) · [RailMove](../../../../Saved/RailHouseStudy/Humoto203/Nodes/08_RailMove.png) |

### Kimodo 입력, 플러그인 및 리타깃 진단

| 확인한 단계 | 실제 결과 |
| --- | --- |
| 의자 클립 생성 경로 | 로컬 추론 스크립트가 플러그인 번들의 `kimodo_generate.infer_only`를 호출하고 `bake_quinn.py`로 Quinn FBX를 만들었다. 실제 레벨용 클립은 표준 UE FBX 임포트 뒤 별도로 접촉과 루트를 베이크했다. |
| 에디터 정상 경로 대조 | Slate의 **모션 생성**이 사용하는 `kimodo_native.dispatch("generate")`로 대조군을 끝까지 생성·저장했다. 이 경로는 프롬프트·길이·시드를 받아 `run_58.py`로 전달한다. 독립 스크립트에서 사용한 전신 키와 손·발 생성 목표를 이 버튼에 전달하는 입력란은 없다. UI의 IK 마커는 생성 후 적용한다. 같은 텍스트, 시드 62719, 119프레임, 30스텝, CFG 2/2, SOMA-RP v1.2에서 번들 직접 호출과 에디터 출력 BVH의 SHA-256이 일치했다. |
| NVIDIA 로컬 체크아웃 대조 | 로컬 NVIDIA 코드 `e1c219c`와 같은 체크포인트 `0e3c89024d89`를 오프라인으로 실행했다. 동일 입력에서 전체 119프레임의 루트·팔다리 등 20개 기준점 FK 차이는 최대 0.00085cm였다. 비교에 사용한 프롬프트는 당기기 한 종류다. |
| 생성 원본에서 발견한 문제 | 첫 자세 입력의 당김 34→79프레임에서 손목 간격은 91.4→90.0cm였고 왼쪽 팔꿈치 각도는 82.6→81.6°에 머물렀다. SOMA 기준 자세와 관절 회전, 양손·양발 목표, 준비와 놓기 구간을 정한 14개 키로 다시 생성했다. 새 원본은 37.7→38.9cm, 왼쪽 팔꿈치 100.3→87.2°, 오른쪽 106.1→95.9°였다. 밀기는 반대 방향으로 팔꿈치가 펴졌다. |
| Quinn 변환 | 새 당김 BVH의 손목 간격은 Quinn에서 38.1→39.2cm였다. 양어깨 중심이 골반보다 앞으로 나온 거리는 원본 15.4→7.1cm, Quinn 8.8→0.2cm였다. 약 8cm의 변화는 전달됐고 절대 자세에는 차이가 남았다. 원본과 Quinn의 관절 길이·관절 기준점이 다르다. 따라서 두 값의 차이 전체를 리타깃 결함으로 단정할 수 없다. |
| UE 기본 보정 | 첫 의자 FBX를 고정해 일반 임포트 직후와 플러그인의 `_process_take` 결과를 비교했다. 팔 관절 위치 차이는 최대 0.001cm 미만이고 발볼은 최대 2.63cm였다. 별도의 텍스트 전용 UI 대조군에서는 손목이 최대 4.85cm 변했다. UI 기본 대상은 Quinn Simple이고 연구 맵은 Quinn을 사용한다. UI 결과에는 마지막 유지 키가 한 개 더 있었다. |
| 레벨용 최종 보정 | 직전 PIE 영상의 187프레임을 로컬 Cubeless Body Mocap으로 추적했다. 새 생성본의 골반 회전과 몸통·쇄골·팔 연기를 유지하고 모캡에서 얻은 몸통 자세를 일부 혼합했다. 힘을 쓰는 구간에는 실제 등받이와 발의 위치를 구속하고 접근·이탈에는 루트 이동과 회전을 베이크했다. 좌우 착석 후보가 새 당김 연기를 공유하고 기존 착석·기립 연기는 연결부와 좌판 높이를 조정해 사용했다. |

[첫 생성과 재생성 BVH, Quinn 리타깃의 동일 프레임 비교](../../../../Saved/RailHouseStudy/Humoto203/Kimodo203_Stages.gif) · [관절별 생성·변환 계측](../../../../Saved/RailHouseStudy/Humoto203/generation_metrics.json)

별도 실행에서 5.9 네이티브 보정 옵션을 켰을 때 편집기 보정 서비스 경로가 없어 실패했다. 이번 5.8 비교와 실제 생성은 기본 설정대로 이 옵션을 끄고 실행했다. 프로젝트 C++과 플러그인 소스는 변경하지 않았다.

### 보행과 상호작용 검증

일반 걷기는 GASP의 `M_Relaxed_Walk_Loop_F`에서 파생된 `Q_A_Loop_F`다. UEFN 마네킹의 보행을 Quinn으로 리타깃했고, 레일 진행과 지지발 보정은 애님 BP가 담당한다. 의자 뒤로 돌고 나오는 걸음은 `Q_A_DiningChair_PullSit_L/R`와 `Q_A_DiningChair_RisePush` 내부의 발걸음이다. 보행 위상에 맞춰 GASP 원본, Quinn 시퀀스 FK, PIE 최종 포즈를 비교했다. 발이 들려 발끝 벡터가 거의 수직으로 내려가는 구간에서는 수평 발끝 각도만으로 발이 뒤집혔다고 판단할 수 없다.

실제 의자 접근·이탈에서 굽힌 무릎이 몸의 정면에서 크게 옆으로 향하는 자세가 나왔다. 지지발과 발끝 방향을 보존한 채 두 관절 IK가 무릎을 캐릭터 진행 방향으로 굽히게 조정했다. 무릎 비교의 수정 전 영상은 이번 작업 도중 같은 오른발 후보로 촬영한 중간본이다. 같은 오른발 후보에서 무릎 내각 158° 미만이고 무릎 돌출 방향이 몸 정면에서 75°를 넘은 관찰 수는 접근 11→0, 이탈 5→0였다. 표본 수와 지지·스윙별 허벅지/무릎/발끝 각도는 계측 파일에 있다. 일반 보행과 레일 첫걸음의 같은 기준 초과는 이번 최종 표본에서 각각 0, 0회였다.

[무릎 수정 전 앞·옆 PIE](../../../../Saved/RailHouseStudy/Humoto203/gait_before.gif) · [수정 후 같은 오른발 후보 앞·옆 PIE](../../../../Saved/RailHouseStudy/Humoto203/gait_after.gif) · [최종 보행 계측](../../../../Saved/RailHouseStudy/Humoto203/gait_after_metrics.json)

- 일반 의자·소파 버튼으로 각각 왕복했다. S0·S5의 접근과 기립에서 확인한 당김·밀기 8회 모두 의자가 20cm 움직였다. 힘 동작 중 캡슐과 레일 진행량은 각각 최대 0.000cm, 0.000cm였다. 양발 발볼 이동은 최대 0.009cm, 양손 중지 첫 마디와 각 손의 설계 기준점 차이는 최대 0.015cm였다.
- 착석 대기에서 실제 Quinn 메시와 좌판 사이의 측정 간격은 0.020~0.020cm였다. 힘 동작 메시 표본에서 등받이와 손 표면이 겹친 깊이는 최대 0.213cm였고, 높이 84cm 미만의 몸과 등받이 겹침은 최대 0.000cm였다. 샘플링된 표면 거리이며 물리 접촉 압력 측정은 수행하지 않았다.
- 착석 대기 후 기립하고 의자를 원위치로 되돌렸다. 의자 인계 직후 첫 보행 프레임과 공유 소켓 SeatEntryLeft의 수평 차이는 최대 0.008cm였다. 문의 표시·충돌과 양방향 재생, 소파 복귀도 확인했다. 오른발 후보는 PIE 인스턴스에서만 고정해 별도로 재생했다. 저장 후 원본 레벨을 다시 열어 에디터 상태를 확인했다.

[PIE 경로·전환·접촉 계측](../../../../Saved/RailHouseStudy/Humoto203/metrics.json) · [메시 표면 표본](../../../../Saved/RailHouseStudy/Humoto203/skin.json) · [편집기 최종 상태](../../../../Saved/RailHouseStudy/Humoto203/final_state.json)

## 이전 버전 · 한 손으로 의자를 32cm 옮긴 검수 기록

2026년 12월 6일, UE 5.8.4 원본 프로젝트에서 검수했다. `/Game/Study/RailHouse/L_RailHouse`를 열고 Play한 뒤 **의자에 앉기**를 누르면 Quinn이 중앙 문을 밀고 S5로 간다. S5에서 의자를 당겨 앉고, 일어나 제자리에 밀어 넣은 뒤 S0로 돌아온다. S0에서도 같은 동작을 한다. **소파에 앉기**는 별도의 소파 상호작용을 먼저 실행한다.

## 영상과 검증

[동일 카메라 전후 비교](../../../../Saved/RailHouseStudy/ChairService1206/RailHouse_Chair_Compare.gif) · [수정 전](../../../../Saved/RailHouseStudy/ChairService1206/RailHouse_Chair_Before.gif) · [수정 후](../../../../Saved/RailHouseStudy/ChairService1206/RailHouse_Chair_After.gif) · [문 밀기](../../../../Saved/RailHouseStudy/ChairService1206/RailHouse_door_forward.gif) · [문 당기기](../../../../Saved/RailHouseStudy/ChairService1206/RailHouse_door_reverse.gif)

비교 영상의 왼쪽은 모캡 보정 전 의자 클립을 PIE에서 재생한 장면이다. 오른쪽은 Kimodo 생성과 모캡 보정을 마친 최종 클립이다. 같은 S5 의자, 카메라, 기본 보행 속도로 촬영하고 착석 상호작용 시작 시각을 맞췄다. 영상과 원시 계측 자료는 이 PC의 프로젝트 `Saved/RailHouseStudy/ChairService1206/`에 있다.

| 검수 항목 | 관찰 결과 |
| --- | --- |
| 의자 초기 상태와 이동 | S0·S5 모두 편집기와 PIE에서 좌석 기준보다 32cm 안쪽에서 시작했다. 접근 후 등받이를 잡고 뒤로 32cm 당겼다. 착석 동안 위치를 유지했고 기립 후 다시 32cm 밀어 넣었다. |
| 힘을 주는 구간 | 두 UI 경로에서 8개 구간을 측정했다. 캡슐 이동 거리와 레일 진행량은 0cm였다. 각 구간 첫 프레임에서 양발의 발볼 본이 움직인 거리는 최대 0.21cm였다. |
| 손과 의자 | 오른손 중지 첫 마디와 실제 움직이는 등받이 모서리의 기준점 사이 최대 거리는 0.95cm 이내였다. 손가락 전체 표면의 압력·접촉 면적은 측정하지 않았다. |
| 착석·기립 인계 | 착석에서 대기로 바뀔 때 연속 프레임 사이의 캡슐 이동은 기록 정밀도에서 0cm였다. 기립·의자 복귀 후 첫 레일 프레임의 캡슐과 출구 위치의 수평 차이는 0.01cm 이내였다. 네 번 모두 보행 루프로 이어졌다. |
| 문 | 문 액터의 충돌을 켜고 `PhysicsActor / Query and Physics` 프로필을 확인했다. 밀기와 당기기에서 캐릭터와 문짝을 재생하고 경첩이 약 95° 회전했다. 첫 보행 프레임과 방향별 출구 소켓의 수평 오차는 0.61cm 이내였다. |
| 소파·선택 클립 | 의자와 소파 버튼에서 각각 왕복과 다음 경로 출발을 확인했다. 소파에서 일어나 S5로 가는 구간까지 추적했다. 오른발 지지 착석 후보는 추가 PIE에서 그 후보를 지정해 일반 의자 재생 경로로 착석까지 검증했다. |

## 애니메이션과 에셋

- 기존 문 밀기·당기기 시퀀스는 기존 Kimodo 기반 Quinn 모션을 재사용했다. 새 `Q_AM_DiningDoorPushExit`와 `Q_AM_DiningDoorPullExit` 몽타주는 마지막 0.5초에 문틀 기준 출구 소켓을 Motion Warping 타깃으로 사용한다. 문짝과 Quinn이 각자의 애니메이션을 재생한다.
- 기존 착석 후보는 벤치 진입 모션에서 편집한 좌우 지지발 클립이고, 기립에는 기존 Kimodo 기반 클립이 있었다. 새 `Q_A_DiningChair_PullSit_L`, `Q_A_DiningChair_PullSit_R`, `Q_A_DiningChair_RisePush`는 각각 로컬 Kimodo 추론에서 BVH를 생성하고 Quinn으로 리타깃했다. 손을 잡는 구간과 앉거나 일어나는 구간을 포함한다. 원본 BVH의 SHA-256과 모캡 테이크 이름은 각 에셋의 메타데이터에 기록했다.
- 수정 전 PIE 영상 187프레임을 Cubeless Body Mocap에서 모두 추적했다. 캡처한 몸통·쇄골·자유 팔의 자세를 Kimodo 결과와 혼합했다. 양발의 지지점과 등받이를 잡은 오른손에 접촉 보정을 적용하고, 루트 키와 함께 일반 AnimSequence에 베이크했다. 실사 배우 촬영은 사용하지 않았다.
- `BP_DiningSeat`의 좌석 기준은 레일과 소켓의 기준점으로 유지한다. S0·S5에서 실제 보이는 `SlidingChairMesh`는 몽타주의 현재 재생 위치에 맞춰 이동한다. `BP_HouseRailStudy`는 손이 닿은 뒤부터 의자를 이동시키고, 당김과 밀기 동안 레일을 정지한다. 몸이 이동하는 접근·착석·이탈 구간에는 애니메이션 루트 델타가 캡슐을 이동시킨다.
- 현재 레벨에서 `RoomWalkingOnly`를 끄고 `UseM18`를 켰다. 문 진입은 `PushStart`와 `PushStart_Reverse`, 출구는 `PushExit`와 `PullExit`이다. 의자 진입·이탈은 `SeatEntryLeft`, 착석·기립은 `SeatRoot`를 기준으로 한다. 플레이 종료 후 같은 맵을 다시 열어 문과 의자 초기 상태, 클립, BP 컴파일 상태를 확인했다.

## RX 설계와 배치 레일

[여혜지 님의 HouseCharacter 레일 이동 원문](https://app.notion.com/p/41edadb56b2f80b887c0d400d6541963)

원문에서는 일반 레일 한 개가 서로 다른 두 포인트를 양방향으로 연결한다. 경로에서 고른 레일의 제어점만 순서대로 복사하고 역방향 간선은 거꾸로 읽는다. 이어지는 끝점은 한 번만 넣으며 런타임 스플라인의 탄젠트를 이웃 구간의 방향과 길이로 다시 계산한다. 문에서는 보행을 중단해 상호작용한 뒤 실제 캐릭터 위치에서 보행 루프로 복귀한다. 식탁 의자 연기와 32cm 이동량은 이 샘플에 적용한 요구사항이다.

현재 맵은 플래너 포인트 25개, 중복 없는 양방향 간선 32개, 스플라인 컴포넌트 39개다. 32개 일반 레일 모두 `BP_DiningGuideRail`의 열린 `Guide` 스플라인이며 제어점 형식은 `Curve`다. 양 끝과 플래너 포인트 사이의 최대 오차는 0.001cm였다. `BP_HouseRailPlanner`의 `RelaxEdges`, `AppendEdge`, `FinalizeSpline`에서 양방향 탐색, 순·역순 제어점 병합, 공통 끝점 생략, 탄젠트 재계산을 확인했다. PIE에서 실제로 선택된 경로는 아래와 같다.

- 첫 의자 이동은 `FloorStart → WP_11 → Door_A → WP_13 → S5`, 복귀는 `S5 → WP_13 → Door_A → WP_11 → S0`이었다.
- 소파 이동은 `FloorStart → WP_11 → Door_A → WP_13 → Bench`, 소파에서 일어난 뒤에는 `Bench → S5`였다.
- 두 버튼의 왕복이 끝난 뒤 `S0 → WP_11 → Door_A → WP_13 → S5`가 다시 선택됐다.

### 일반 레일 32개

표에서 현은 두 끝점을 잇는 직선 거리다. 길이와 현의 차이 및 제어점 수로 같은 BP 안에서도 경로가 얼마나 굽는지 비교할 수 있다. ‘사용’은 위 두 버튼으로 테스트한 경로 기준이다. 각 점의 월드 좌표와 양쪽 탄젠트, 좌우 액터 참조는 [전수 조사 JSON](../../../../Saved/RailHouseStudy/ChairService1206/rails.json)에 있다.

| 레일 액터 | 양방향 연결 | 제어점 | 길이(m) | 현(m) | 검수 경로에서 사용 |
| --- | --- | ---: | ---: | ---: | --- |
| Guide 01 | S2 ↔ WP_04 | 6 | 1.74 | 1.46 | 미사용 |
| Guide 02 | S6 ↔ WP_06 | 6 | 1.64 | 1.36 | 미사용 |
| Guide 03 | WP_04 ↔ WP_07 | 6 | 4.35 | 3.92 | 미사용 |
| Guide 04 | WP_04 ↔ WP_08 | 5 | 3.33 | 3.14 | 미사용 |
| Guide 05 | WP_06 ↔ WP_09 | 2 | 0.98 | 0.98 | 미사용 |
| Guide 06 | WP_06 ↔ WP_10 | 6 | 4.21 | 3.79 | 미사용 |
| Guide 07 | WP_08 ↔ WP_11 | 7 | 5.36 | 5.26 | 미사용 |
| Guide 08 | WP_08 ↔ WP_12 | 2 | 1.01 | 1.01 | 미사용 |
| Guide 09 | WP_09 ↔ WP_13 | 7 | 5.39 | 5.30 | 미사용 |
| Guide 10 | WP_09 ↔ WP_14 | 5 | 3.22 | 3.04 | 미사용 |
| Guide 11 | S3 ↔ WP_07 | 6 | 1.74 | 1.46 | 미사용 |
| Guide 12 | WP_07 ↔ WP_16 | 6 | 4.35 | 3.92 | 미사용 |
| Guide 13 | WP_12 ↔ S1 | 6 | 1.74 | 1.46 | 미사용 |
| Guide 14 | WP_12 ↔ WP_18 | 5 | 3.33 | 3.14 | 미사용 |
| Guide 15 | WP_11 ↔ Door_A | 2 | 0.76 | 0.76 | 사용 |
| Guide 16 | WP_11 ↔ WP_18 | 7 | 5.36 | 5.26 | 미사용 |
| Guide 17 | Door_A ↔ WP_13 | 2 | 0.76 | 0.76 | 사용 |
| Guide 18 | WP_13 ↔ WP_20 | 7 | 5.39 | 5.30 | 미사용 |
| Guide 19 | S7 ↔ WP_14 | 6 | 1.64 | 1.36 | 미사용 |
| Guide 20 | WP_14 ↔ WP_20 | 2 | 0.98 | 0.98 | 미사용 |
| Guide 21 | WP_10 ↔ S5 | 6 | 1.64 | 1.36 | 미사용 |
| Guide 22 | WP_10 ↔ WP_01 | 6 | 4.21 | 3.79 | 미사용 |
| Guide 23 | WP_18 ↔ WP_16 | 2 | 1.01 | 1.01 | 미사용 |
| Guide 24 | WP_20 ↔ WP_01 | 5 | 3.22 | 3.04 | 미사용 |
| Guide 25 | WP_16 ↔ S0 | 6 | 1.74 | 1.46 | 미사용 |
| Guide 26 | WP_01 ↔ S4 | 6 | 1.64 | 1.36 | 미사용 |
| M18 Floor Entry Rail | FloorStart ↔ WP_11 | 10 | 9.76 | 9.60 | 사용 |
| M18 Round Table Approach | WP_11 ↔ S0 | 12 | 6.41 | 6.33 | 사용 |
| M18 Sofa Access | WP_13 ↔ Bench | 16 | 6.57 | 5.54 | 사용 |
| M18 Sofa Table Side Access | WP_20 ↔ Bench | 13 | 2.82 | 2.38 | 미사용 |
| M18 Sofa to Dining Chair | Bench ↔ S5 | 26 | 9.54 | 6.22 | 사용 |
| M18 Square Table West Approach | WP_13 ↔ S5 | 20 | 8.91 | 8.03 | 사용 |

### 나머지 스플라인 7개와 경로 표시

| 액터와 컴포넌트 | 배치 상태 | 역할 |
| --- | --- | --- |
| Dining R0_5_CW · Path | 26점, 22.29m | R&D에서 미리 만든 순방향 전체 경로. 사용자 지정 탄젠트를 갖는다. |
| Dining R5_0_CW · Path | 34점, 35.14m | R&D에서 미리 만든 역방향 전체 경로. 순방향과 제어점·길이·형상이 다르다. |
| 두 Dining Route의 GuideControls | 각각 2점, 1m | 경로 BP가 사용하는 편집용 가이드다. 플래너 간선에 등록되지 않았다. |
| Dining Resident · TravelRail | 2점, 1m | 기존 DiningWalker의 작업 스플라인이다. |
| M18 Rail Planner · Path | 2점, 1m | M18 플래너가 선택된 간선의 점으로 다시 만드는 런타임 경로다. |
| M18 Quinn · ResumeRail | 2점, 1m | 캐릭터가 레일을 이탈했다 복귀할 때 필요에 따라 재구성하는 경로다. |

25개 TargetPoint는 일반 웨이포인트 23개와 Bench·FloorStart 각 1개다. 레일 양끝의 참조점으로 쓰인다. 별도의 SplineMeshComponent를 가진 배치 액터는 없었다. 바닥·식탁·좌석 위치용 정적 메시, 디버그 소켓 화살표와 발자국 표시도 플래너 간선에 포함되지 않는다. R&D 전체 경로와 이번에 선택되지 않은 일반 간선을 삭제하거나 통합하지 않았다.

[PIE 계측 요약](../../../../Saved/RailHouseStudy/ChairService1206/metrics.json) · [다시 연 편집기 상태](../../../../Saved/RailHouseStudy/ChairService1206/final_state.json)
