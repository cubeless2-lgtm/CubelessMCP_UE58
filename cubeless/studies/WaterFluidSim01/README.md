# 서드퍼슨 캐릭터의 수면 파장 스터디

## 직접 플레이하는 스터디

`/Game/Study/언리얼워터심/L_UnrealWaterSim`을 열고 Play를 누른다. 기본 서드퍼슨 캐릭터가 얕은 수면에서 시작한다. WASD로 이동하고, 멈춘 뒤 마우스로 옆을 보면 지나온 경로의 물결이 계속 퍼지다 잦아든다.

| 스터디 에셋 | 구현 |
|---|---|
| `L_UnrealWaterSim` | 기본 서드퍼슨 GameMode와 PlayerStart, 한 변 20.48 m인 수면, 수면 아래 14 cm의 보행 바닥, 가장자리 데크를 배치했다. 수면에는 충돌을 끄고 바닥에서 보행을 처리한다. |
| `BP_CharacterWaterSim` | 일반 `Actor`가 엔진 기본 Plane 한 장과 런타임 RT 두 장을 소유한다. `InitializeRipple`은 BeginPlay에서 RT와 동적 재질 두 개를 만든다. Tick은 `UpdateFootstep`과 `StepRipple`을 순서대로 호출한다. |
| `M_RippleStep` | 이전 RT의 R에서 중심과 상하좌우의 높이를 읽고, G에서 중심의 수직 속도를 읽는다. 이웃 높이 차로 속도를 갱신하고 감쇠를 적용한 뒤 새 높이와 속도를 다음 RT에 쓴다. 가장자리 일곱 셀에는 추가 감쇠를 준다. |
| `M_RippleSurface` | 표시할 RT의 높이 차에서 수면 노멀을 구해 조명과 반사에 사용한다. 캐릭터의 이동으로 발생한 물결이 타일 위에서 보인다. |

**이동 입력.** 플레이어가 수면 범위 안에서 지면을 밟고 수평 속도가 4 cm/s를 넘을 때, 마지막 입력 위치에서 42 cm 넘게 이동하면 캐릭터 중심 XY에 한 번 파동을 넣는다. `UpdateFootstep`에서 직전 입력을 먼저 0으로 지우고 조건을 만족하는 프레임에만 세기 −2.8을 전달한다. 입력 모양은 24 cm를 기준으로 한 방사형 함수다. 캐릭터가 멈춘 뒤에도 이미 생긴 물결이 퍼지므로 솔버는 계속 Tick한다.

**전파와 표시.** 풀의 폭은 2,048 cm이고 상태 RT는 각각 384×384 RG16f다. `M_RippleStep`의 전파 속도 계수는 108 cm/s, 속도 감쇠 계수는 2.4/s다. 스텝은 프레임 경과 시간을 사용하며, 수치 안정성을 위해 셀 크기에서 구한 상한을 적용한다. 프레임이 오래 걸리면 시뮬레이션 시간이 실제 시간보다 천천히 흐를 수 있다. 스텝이 끝날 때마다 표시 재질이 새 출력 RT를 받고 BP가 두 RT의 읽기·쓰기 역할을 교환한다.

**PIE 확인.** 실제 `/Game/Input/Actions/IA_Move` 입력으로 캐릭터가 약 4.35 m 이동했다. 캐릭터 주변 111×111 영역에서 높이 절댓값의 최대치는 이동 전 0, 이동 중 0.913, 정지 후 0.664 → 0.302 → 0.00147이었다. 마지막 입력 위치는 정지 후 고정됐고 모든 표본에서 표시 재질이 최신 RT를 참조했다. 측정은 RG16f 상태를 시간 스텝 0으로 RGBA16f 측정용 RT에 복사해 R 채널을 읽었다. 측정용 RT는 레벨에 포함되지 않는다. [로컬 PIE 화면](../../../Saved/WaterRippleStudyQA/Standalone/Wake.png) · [로컬 측정 기록](../../../Saved/WaterRippleStudyQA/Standalone/verified.json)

**의존성 확인.** 저장된 생성 클래스의 부모는 `/Script/Engine.Actor`다. Asset Registry에서 레벨과 스터디 에셋의 하드·소프트 패키지 참조를 재귀 조회한 171개 항목에 Water 플러그인 참조가 없었다. 아래 내용은 설계 참고용으로 조사한 엔진 예제의 기록이다.

## 원본 블루프린트

UE 5.8.4 Water 플러그인의 `/Water/FluidSimulation/Blueprints/BP_FluidSim_01`을 2026-12-02에 실행 중인 프로젝트 에디터에서 읽었다. 이 액터는 월드 위치에 들어온 포스를 2D 텍스처에 기록하고, 솔버가 갱신한 결과를 WaterBody의 수면 재질에 전달한다. 물체가 수면에 닿았다는 사실을 게임 쪽에서 어떻게 알아내는지와, 그 접촉으로 생긴 물결을 어떻게 그리는지는 별개의 단계다.

## 물방울 하나가 수면에 보이기까지

1. 호출자가 `Apply Fluid Force Impulse`에 월드 위치, 반경, 세기를 담은 `Fluid Force Impulse`를 넘긴다. 실제 예제 `BP_Fluid_Impulse_Repeating`은 첫 번째 시뮬레이션 액터를 찾아 자신의 위치로 호출한다. 반복 주기는 예제의 `Impulse Every N Seconds`가 결정한다.
2. 액터는 코스메틱 이벤트 실행 가능 여부, 현재 임펄스 개수, 그리드 중심으로부터의 XY 거리를 검사한다. 통과하면 `ImpulseForces`에 넣는다. 물방울 후속 효과가 켜져 있고 자리가 남으면 시작 지연·수명·재질이 별도인 항목을 하나 더 넣는다. 임펄스 함수에는 충돌 검사나 수면 Z 검사가 연결되어 있지 않다.
3. 활성 Tick에서 `Update Dynamic Forces`가 `ForcesRT`를 지운다. 이어서 임펄스, 일반 동적 포스, 투사체를 차례로 같은 RT에 그린다. 각 목록은 Canvas를 열고 닫으며, 각 항목은 필요한 사각형에만 재질을 그린다. [Epic의 Canvas 렌더 타깃 API](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UKismetRenderingLibrary/BeginDrawCanvasToRenderTarget?application_version=5.8)
4. `Convert Force Position`의 연결식을 정리하면 `UV.xy = 0.5 + (WorldPosition.xy - GridCenter.xy) / SimulationWorldSize`다. 두 Draw 함수가 쓰는 Sine Bob은 0이다. 예를 들어 기본 폭 2,048 cm에서 그리드 중심은 UV (0.5, 0.5), 중심에서 X로 512 cm 떨어진 점은 (0.75, 0.5)다. 임펄스가 차지하는 폭은 전체 폭의 `2 × ForceRadius / SimulationWorldSize`다. 등록 거리 검사는 `거리² ≤ SimulationWorldSize²`로, UV 안쪽을 판정하는 사각형보다 넓다.
5. 기본 Ripple 솔버는 과거 두 장의 텍스처에서 새 물높이를 계산해 세 번째에 쓴다. 노멀 재질은 주변 높이 차에서 표면 기울기를 구한다. WaterBody의 수면 MID는 이 결과를 `NormalAndHeight`로, 원래 입력을 `Forces`로 받는다. MID는 실행 중 파라미터를 바꿀 수 있는 동적 머티리얼 인스턴스다.

## 포스 종류와 입력값

| 입력 | 등록과 보관 | 그리는 값 |
|---|---|---|
| 단발·유한 수명 임펄스 | `Apply Fluid Force Impulse` → `ImpulseForces` 배열 | 기본 재질 `M_Fluid_Sim_Force_Impulse`의 `F = ForceStrength`. 반경은 그릴 면적을 정한다. 수명이 0인 항목도 그 프레임의 Draw 후 수명 갱신에서 제거된다. |
| 지연 물방울 | 임펄스의 `TimedWaterDropSplashes`에서 별도 항목을 생성 | 기본 재질 `M_Rain_01_Inst`. 시작 시각을 넘으면 `F = Strength × pow(clamp((ElapsedTime - StartOffset) / Lifetime, 0, 1), StrengthOverLifePower)`와 `DropDensity`를 전달한다. 이 식은 후속 효과에 적용된다. |
| 일반 컴포넌트 | `Register Dynamic Force` → 추적 컴포넌트를 키로 하는 `DynamicForces` 맵. `Remove Dynamic Force`로 해제 | `P`는 중심, `R`은 등록 반경, `F = 길이(이번 위치 − 이전 위치) × ForceStrength`. 컴포넌트가 유효하면 회전축 X/Y/Z도 전달한다. 갱신 위치는 컴포넌트 바운드 중심이다. |
| 스켈레탈 메시 | 같은 등록 함수에서 소켓 시작점과 끝점의 위치·변위 맵을 구성 | 재질에 `p0a/p0b` 등의 벡터를 전달한다. RGB는 소켓 위치, A는 변위 크기와 Z 방향 부호, 세기를 곱한 값이다. `CapsuleWidth`에는 설정 반경의 제곱이 들어가며 `WaterZ`도 따로 전달한다. |
| 투사체 | `Register Projectile Force`와 `Remove Projectile Force`가 별도 `ProjectileForces` 맵을 사용 | 일반 동적 포스와 같은 Draw 함수를 호출한다. 투사체의 프레임별 위치 갱신 스위치에는 단순 컴포넌트 분기만 연결되어 있다. |

동적 포스가 저장하는 이름은 `ComponentVelocity`지만 연결식에는 Delta Seconds로 나누는 연산이 없다. 같은 월드 속도라도 갱신 간격이 바뀌면 프레임 변위가 달라질 수 있다. 단순 컴포넌트는 등록할 때 월드 위치를 저장하고 다음 갱신부터 바운드 중심을 사용하므로 피벗과 바운드 중심이 떨어진 메시의 첫 변위에는 그 차이도 들어갈 수 있다.

일반 동적 포스는 기본 지형 모드에서 시뮬레이션 액터의 Z를 수위로 저장하고, 나머지 모드에서는 호출자가 전달한 WaterLevel을 사용한다. 투사체 등록의 수위 핀 기본값은 0이다. 투사체 등록 개수 검사도 실제 핀은 `DynamicForces.Length`에 연결되고 추가 대상은 `ProjectileForces`다. 두 맵 각각에 동일한 개수 제한이 적용된다고 가정하면 실제 그래프와 다르다.

## Ripple의 전파 계산

`Cycle Render Targets`에서 Passes를 p라 할 때, 출력은 `RippleRTs[p % 3]`, 직전 입력 RT는 `RippleRTs[(p+2) % 3]`, 그 이전 입력 RT2는 `RippleRTs[(p+1) % 3]`다. RT와 RT2를 설정하는 노드의 타깃에는 RippleSimMID와 RenderNormalsMID가 함께 연결되어 있다. 노멀 재질은 RT의 높이를 샘플한다. 따라서 Ripple에서 노멀 패스가 읽는 높이는 그 스텝에 새로 쓴 출력보다 한 스텝 앞선 기록이다.

기본 Constant Water Depth에서 생성하는 `M_Fluid_Sim_01_NoTerrain`은 `M_Fluid_Sim_01`의 인스턴스다. `Enable Water Terrain Texture`와 `Enable Foam Forces`는 이 인스턴스에서 꺼져 있다. 부모 재질의 높이 경로를 식으로 정리하면 다음과 같다. h는 직전 중심 높이, hOld는 그 이전 중심 높이, N은 직전 상하좌우 높이의 합이다.

```text
전파 항 = (0.5 × (4h + TravelSpeed × (N − 4h)) − hOld)
          × saturate(1 − FluidDamping)
```

이후 재질은 `Forces.R`을 높이 입력에 더하고 마스크를 적용한다. 별도의 거품 경로에는 `abs(Forces.G)`가 더해지며 `Forces.A`는 임계값 마스크에 쓰인다. 기본 노멀 재질 `M_RT_Normals`는 양쪽 이웃 높이 차로 접선 두 개를 구성하고 외적을 정규화한다. 출력 R/G는 노멀 X/Y, B는 중심 높이 RT.R이다.

**잔물결의 간격을 바꾸고 싶다면** 입력 반경, 반복 간격, 전파를 따로 보면 된다. `ForceRadius`는 한 번 건드리는 면적, `ForceStrength`는 입력 세기, `Travel Speed`는 이웃 높이 차의 가중치, `Damping`은 전파 항의 감쇠다. 기본 Ripple BP에는 월드 단위 파장 하나를 직접 지정하는 변수가 없다. 반복 입력으로 생기는 마루 사이의 간격은 입력 주기와 실제 전파 속도의 영향을 함께 받는다.

## 시작, Tick, 지형과 표시

- **시작** — Construction Script가 `FixedStep = 1 / Virtual FPS`와 거리 검사용 제곱값을 계산한다. BeginPlay에서 Water 확장성 변경 이벤트를 바인딩한다. Water 시뮬레이션과 코스메틱 이벤트가 허용되면 0.5초 지연 뒤 RT 할당·초기화, 지형 조회, MID 설정, WaterBody 연결, RT 유효성 검사를 거친다. 정상·실패 분기에서 각각 `Set Actor Tick Enabled(true/false)`를 호출한다. `Enabled`의 클래스 기본값 하나로 실제 Tick 상태를 판정할 수 없다.
- **Tick** — 플레이어 포스 확장 함수 → 유휴 여부 판정 → 옵션 성능 테스트 → 입력 갱신과 그리기 → 그리드 이동과 솔버 → 노멀 출력 → 임펄스 수명 갱신 → 옵션 Wave Foam 순서다. 기본 `Frames until Simulation Idle = 0`이면 카운터가 −1이 되어 매 Tick에 시뮬레이션 분기를 탄다. 양수로 설정하면 세 목록 중 하나라도 비어 있지 않을 때 카운터가 0으로 돌아간다. 유휴 여부는 등록 목록을 기준으로 하므로 정지한 등록 컴포넌트도 영향을 준다.
- **플레이어 추적** — `Follow Player`가 켜져 있으면 플레이어 0의 카메라에서 전방으로 시뮬레이션 폭 절반 떨어진 지점의 XY를 쓰고 Z는 카메라 Z − 128로 설정한다. 꺼져 있으면 액터 위치가 중심이다. 그리드가 움직일 때 이전 두 중심의 오프셋으로 과거 텍스처의 샘플 위치를 보정한다. Tick에서 포스 그리기가 그리드 갱신보다 먼저다.
- **Shallow Water** — `ShallowWaterSimComponent`는 높이와 속도 RT를 각각 번갈아 읽고 쓴다. 한 반복에서 높이 이류 → 속도 이류 → 속도 발산을 이용한 높이 보정 → 중력 가속에 따른 속도 갱신 순으로 네 번 그린다. 반환한 높이 RT를 노멀 MID에 연결하며, WaterBody에는 속도 텍스처도 연결한다.
- **Wave Foam** — 별도 `WaveFoamSimComponent`가 WaterBody의 Gerstner 파 정보를 읽는 경로, 파봉 렌더링, 거품 확산, 현재·이전 프레임 합성을 갖는다. `Simulate Wave Foam`이 Tick에서 이 추가 패스를 제어한다. 본체 Construction Script에도 이 컴포넌트의 초기화 호출이 있다.
- **지형** — `Get LandscapeWaterInfo`는 첫 WaterZone의 Water Info Texture Array를 받고 Landscape 재질에 파라미터를 연결한다. Scene Capture 거리장 경로는 깊이 캡처 → 경계 마스크 → Jump Flood → 거리 변환을 두 월드 크기에서 수행해 `WaterDistanceField`에 합성한다. 이 경로는 캡처 전후로 Water Mesh 렌더링 콘솔 값을 0과 1로 설정한다.
- **표시 범위** — `Set Waterbody MID Params`는 월드의 모든 WaterBody를 열거한다. 기본 수면 MID에 `NormalAndHeight`와 `Forces`, 유효한 River-to-Ocean/Lake 전이 MID에 `NormalAndHeight`를 연결한다. Shallow Water 분기는 속도도 연결한다. 이 범위와 전역 `MPC_Water` 사용을 고려하면, 여러 시뮬레이션 액터를 배치할 때 같은 수면 파라미터를 갱신할 수 있다.

## 설치본의 주요 기본값

| 항목 | 클래스 기본값 또는 관측값 | 해석 |
|---|---|---|
| Solver / Terrain Mode | Ripple Solver / Constant Water Depth | 기본 수심 50 cm |
| Simulation World Size / Resolution | 2,048 cm / 1,024 | 기본 영역 한 변 20.48 m. MPC의 FluidTexelSize는 2048 / (1024 − 1), 약 2.002 cm |
| Travel Speed / Damping | 0.95 / 0.05 | 위 전파 식의 가중치와 감쇠 |
| Virtual FPS / Fixed Time Step | 90 / 꺼짐 | 생성 시 FixedStep은 약 0.01111초. 고정 스텝을 켜면 Tick 매크로의 Max Substeps는 2 |
| Follow Player / Show Simulation Mesh / Show Cross Section | 켜짐 / 꺼짐 / 꺼짐 | 기본 그리드는 카메라를 추적하고 디버그 표시 메시는 생성하지 않는다 |
| Simulate Wave Foam / Generate SceneCapture DistanceField | 둘 다 꺼짐 | Wave Sim World Size 15,000 cm, Wave Foam Resolution 1,024 |
| RT 형식 | Ripple 3장 RG16f, NormalRT·ForcesRT 각 1장 RGBA16f | 기본 해상도에서 이 다섯 장의 픽셀 데이터는 총 28 MiB. 드라이버 할당량과 GPU 시간은 미측정 |
| 실행 중인 에디터 CVar | EnableShallowWaterSimulation 1, MaxDynamicForces 6, MaxImpulseForces 3, RenderTargetSize 1,024 | 정확한 이름은 각각 `r.Water.EnableShallowWaterSimulation`, `r.Water.ShallowWaterMaxDynamicForces`, `r.Water.ShallowWaterMaxImpulseForces`, `r.Water.ShallowWaterRenderTargetSize`. 본체의 Allocate RTs 이벤트는 BP의 Resolution으로 할당에 진입하며, CVar에서 Resolution을 설정하는 별도 노드에는 시작 실행선이 없다. |

## 전체 그래프 색인

| 그래프 | 역할 |
|---|---|
| EventGraph | BeginPlay, Tick, 초기화·해제, 확장성 변경, 에디터용 커스텀 이벤트를 연결한다. |
| UserConstructionScript | 고정 스텝, 거리 제곱, 거품 초기화, 선택적 디버그 메시와 단면을 설정한다. |
| Cycle Render Targets | Ripple의 과거 프레임 두 장을 연결하고 이번 쓰기 대상을 반환한다. |
| Convert Force Position | 그리드 기준 월드 위치를 시뮬레이션 좌표로 변환한다. |
| SetupDisplayMIDs | 디버그 수면과 단면 메시의 재질·절단 위치를 설정한다. |
| Setup SimMID and MPC Values | 솔버·지형에 맞는 재질, 공통 MPC 값, 포스 재질 캐시를 초기화한다. |
| GridMovement | 중심을 옮기고 두 이전 프레임의 오프셋과 MPC 위치를 갱신한다. |
| Get Force MID | 부모 재질을 키로 MID를 찾아 재사용하고, 없거나 무효면 생성한다. |
| Get LandscapeWaterInfo | WaterZone의 Water Info와 Landscape를 찾아 텍스처를 연결한다. |
| Apply Fluid Force Impulse | 거리와 개수를 검사하고 임펄스와 선택적 후속 물방울을 등록한다. |
| Update Impulse Lifetimes | 경과 시간을 누적하고 수명이 남은 항목으로 배열을 갱신한다. |
| Draw Impulse Force | 월드 위치와 반경을 캔버스 사각형으로 변환하고 임펄스 재질을 그린다. |
| Update Dynamic Forces | ForcesRT를 지우고 컴포넌트·소켓·투사체의 위치 차이를 갱신한다. |
| Register Dynamic Force / Remove Dynamic Force | 추적 컴포넌트를 키로 일반 동적 포스를 등록·해제한다. |
| Draw Dynamic Force | 거리 검사 후 단순 컴포넌트와 소켓 쌍을 서로 다른 파라미터로 그린다. |
| GetLocalPawn | 플레이어 0 컨트롤러의 Pawn을 반환한다. |
| Set Waterbody MID Params | 월드의 수면과 전이 재질에 결과 텍스처를 연결한다. |
| Validate RTs | Ripple 배열과 노멀·포스 RT를 검사하고 전체 성공 여부를 반환한다. |
| GetPlayerPawnForces | 진입 노드만 있다. 자식 BP에서 플레이어 포스를 공급할 수 있는 확장 지점이다. |
| Register Projectile Force / Remove Projectile Force | 별도 투사체 맵에 등록·해제한다. |
| Clear Sim from Waterbody MIDs | 수면·전이 재질의 시뮬레이션 텍스처를 검정 또는 빈 참조로 바꾼다. |
| Get Frames Since Last Active Force | 세 등록 목록과 임계값에서 유휴 카운터를 갱신한다. |
| Create or Update RT | 기존 RT의 유효성과 크기를 검사하고 필요한 경우 새 RT를 할당한다. |
| WorldPosition to  UV | 입출력 터널만 있고 연결선은 0개다. 실제 포스 좌표식은 Convert Force Position에 있다. |
| Optional Debug String | 디버그 설정에 따라 문자열을 출력한다. |
| GetJumpFloodRT | 반복 횟수의 홀짝에 따라 결과·작업 RT를 고른다. |
| Allocate JumpFlood RT and MIDs | 거리장용 깊이·경계·중간 RT 및 재질을 옵션에 따라 준비한다. |
| Allocate Perf RT | Perf Test Mode에서 4×4 RT를 준비한다. |
| Allocate Ripple RTs | Ripple 배열 세 장, 노멀 RT, 포스 RT를 준비한다. |
| Generate Distance Fields | Scene Capture와 두 차례의 Jump Flood 결과를 거리장에 합성한다. |

## 확인 방법과 범위

실행 중인 UE 5.8.4 에디터에서 공식 MCP를 통해 `BlueprintEditorLibrary.list_graph_names`, `InspectBlueprintGraphCallTopology`, `InspectBlueprintDefinition`을 사용하고 생성 클래스 기본 객체의 프로퍼티 값을 읽었다. 본체는 그래프 32개, 노드 1,347개, 링크 1,627개, 자체 변수 68개, SCS 컴포넌트 5개다. 노드·링크 반환이 잘린 그래프는 없었다.

두 시뮬레이션 컴포넌트와 호출 예제 세 개를 대조했다. 재질은 `MaterialEditingLibrary`로 입력 노드·출력 채널·정적 스위치를 확인했다. 분석 종료 시 원본 BP 패키지는 clean이었다. 이 기록은 설치본의 그래프와 기본값 분석이다. PIE 수면 반응, 프레임률별 파속과 파장, GPU 시간은 측정하지 않았다.
