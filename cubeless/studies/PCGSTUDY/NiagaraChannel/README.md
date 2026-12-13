# PCG 배치점을 Niagara Data Channel로 전달하기

서울 발표에서는 PCG가 효과 위치를 데이터 채널에 쓰고, Niagara가 같은 영역의 이벤트를 받아 처리한다. 이를 재현할 때 **PCG가 반환한 점**, **게임에서 읽을 수 있는 채널 행**, **Niagara가 생성한 입자**를 각각 센다. PCG 노드는 입력 데이터를 그대로 출력하고 채널에 별도로 기록한다. 그래프 끝에 점 6개가 있어도 어떤 독자에게 6행이 전달됐는지는 그 수만으로 알 수 없다. [서울 발표 46쪽](https://epiclounge.co.kr/v3/unrealfest2026/replay_pdf/d1-t1-s2.pdf#page=46) · [5.9 PCG 채널 쓰기 구현](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/Experimental/PCGInterops/PCGNiagaraInterop/Source/PCGNiagaraInterop/Private/Elements/PCGWriteToNiagaraDataChannel.cpp)

## 생산자와 독자가 공유하는 값

`Visible`과 `CPUOnly` 생산자는 각각 6개 점을 만든다. 점마다 안정적인 이벤트 번호와 생성할 입자 수가 있다. 두 생산자는 X 위치의 부호가 다르므로 실제 입자 좌표만으로도 어느 쪽의 이벤트인지 구별할 수 있다.

| Niagara 필드 | PCG 입력 | 시험 데이터 |
|---|---|---|
| Position | 점 위치 | X 절댓값 100~500cm, Y는 0 또는 170cm |
| EventID | `$Seed` | 200~205 |
| Strength | `$Density` | 0.125~0.75 |
| Velocity | `$Scale` | (1, 1, 1) |
| SpawnCount | `$Index` | 0~5 |

`Visible`은 게임 독자와 CPU 시뮬레이션에 모두 공개한다. `CPUOnly`는 CPU 시뮬레이션에만 공개한다. `SpawnCount`만큼 입자가 생긴다면 두 조건 모두 15개이며 EventID 200의 위치에는 입자가 없어야 한다. 게임에서 조회한 행과 Niagara Sim Cache로 읽은 CPU 입자 좌표를 동시에 기록했다. [생산자](build.py) · [채널 필드 관측](probe.py) · [입자 좌표와 이벤트 번호 관측](probe_particles.py)

## 섬의 위치는 누가 결정하는가

PCG 쓰기 노드는 입력 데이터 한 묶음마다 실행 대상 액터의 루트 컴포넌트를 검색 인자에 넣어 채널 Writer를 얻는다. 그다음 각 행의 `Position`과 나머지 필드를 쓴다. 채널이 공간적으로 나뉠 때는 생산자 위치와 각 행에 담긴 효과 위치를 따로 시험해야 한다. 같은 여섯 월드 좌표를 서쪽 생산자와 동쪽 생산자가 차례대로 보내고, 양쪽 생산자 위치·행 근처·빈 위치에서 읽는 대조군을 구성했다. [섬 구성](build_islands.py) · [검색 위치와 시간별 관측](probe_islands.py)

## 이전 프레임과 현재 프레임 구분하기

생산자를 시작한 관측 틱, 처음 행이 보인 틱, 현재 및 이전 프레임에서 행이 보인 구간을 기록한다. 이때 관측 틱은 에디터의 Slate 콜백이 기록한 순서다. PCG 노드가 실행된 정확한 게임 틱이나 GPU 타임스탬프로 해석할 수 없다. 이전 프레임 데이터를 보관하는 설정을 바꿀 때는 이전 프레임을 읽도록 작성된 Niagara 소비자의 결과와 게임 측 이전 프레임 조회 결과를 구분한다. [독립 PIE 시행](run_frames.py) · [소비자의 스택 구성](build_reader.py)


## 레벨에서 확인한 행과 실제 입자

`L_NiagaraChannel`의 `NS_SiteReader`는 버스트를 제거한 CPU 스프라이트 이미터다. Emitter Spawn에서 이전 프레임을 읽는 채널을 바인딩하고, Emitter Update에서 각 행의 `SpawnCount`에 따라 입자를 생성한 뒤, Particle Spawn에서 그 행의 위치를 읽는다. 효과를 다시 실행하려면 레벨을 PIE로 연 뒤 해당 PCG 볼륨의 Generate를 호출한다. 기본 생산자는 Generate On Demand로 설정돼 있다.

| 생산자 | 게임에서 확인한 이벤트 | Sim Cache 입자 최고 수 | 세 번의 독립 시행 |
|---|---|---:|---|
| 생성하지 않음 | 없음 | 0 | 유효한 빈 캡처를 매번 확인 |
| CPUOnly | 없음 | 15 | X가 양수인 다섯 위치에서 각 1·2·3·4·5개 |
| Visible | 200~205 | 15 | X가 음수인 다섯 위치에서 각 1·2·3·4·5개 |

![전역 채널의 조회 틱과 이벤트별 입자 수](ChannelEvents.png)

입자 수가 처음 15개가 된 유효 샘플에서 기대 위치까지 최대 오차는 0.066cm였다. 이벤트 200의 위치에는 입자가 없었다. 게임 측에서는 다섯 필드를 모두 읽었다. 입자 캐시에는 사용자 정의 정수 필드가 남지 않아 개별 입자를 판별할 때 실제 좌표와 위치별 개수를 사용했다. [9회 측정](../../../records/verification/pcg-study-20261130/ndc-particles-summary-repaired.json)

전역 채널은 별도의 PIE 5회에서 가시 생산자의 첫째·둘째 펄스 모두 호출 후 관측 틱 +2에 현재 데이터, +3에 이전 데이터가 보였다. 이전 프레임 보관을 잠시 끈 5회에서는 +2의 현재 데이터만 남았다. 시험을 마친 뒤 채널 설정을 원래 값으로 되돌렸다. [보관 켬](../../../records/verification/pcg-study-20261130/ndc-summary-global.json) · [보관 끔과 설정 복원](../../../records/verification/pcg-study-20261130/ndc-retention-comparison.json)

정적 섬을 한 변 4m로 설정하고 동일한 효과 좌표를 X=−14.1m와 +14.1m의 PCG 볼륨에서 각각 발행했다. 독립 PIE 5회 모두 여섯 행은 발행한 볼륨의 섬에서만 보였다. 효과 좌표 부근에서 선택한 두 검색점은 다른 섬에 있었고 두 곳 모두 0행이었다. 이전 프레임 보관은 전역·섬 채널 모두 켜져 있었지만 이 조회 순서에서는 섬의 이전 프레임 행을 관측하지 못했다. [위치별 행](../../../records/verification/pcg-study-20261130/ndc-summary-islands.json)

**그래프가 컴파일돼도 채널 연결은 따로 확인해야 한다.** 최초 소비자는 에디터에서 Niagara 컴파일 오류가 0개였으나 실제 시스템 인스턴스의 `BindEventChannel → DataChannel`이 비어 있었다. 컴포넌트가 곧바로 멈췄고 유효한 Sim Cache 프레임도 없었다. Epic 스택 입력 도구로 이 슬롯을 `NDC_SiteEvents`에 바인딩하고 다시 컴파일·저장하자 위 결과를 얻었다. 따라서 음성 대조군에서도 활성 시스템의 유효한 빈 프레임을 요구한다. [인스턴스 입력 설정](bind_channel.py) · [입자 검산](run_particles.py)

## GPU 이미터가 15개를 생성하고도 좌표를 잃는 조건

`NS_SiteReaderGPU`의 시뮬레이션 타깃을 GPUComputeSim으로 지정하고 GPU Sim Cache를 읽었다. 네 가지 생산자 설정과 자동 업로드 켬·끔을 각각 새 PIE에서 세 번씩 시험했다. 24회 모두 유효한 캡처 40개를 얻었다. 게임 측 가시성은 네 생산자 모두 꺼 둔 상태였다.

| PCG 생산자가 공개한 대상 | 자동 업로드 켬 | 자동 업로드 끔 |
|---|---|---|
| 없음 | 0개 | 0개 |
| Niagara CPU | 15개, 다섯 위치에 정확히 분포 | 15개, 모두 원점 부근 |
| Niagara GPU | 0개 | 0개 |
| Niagara CPU·GPU | 15개, 다섯 위치에 정확히 분포 | 15개, 다섯 위치에 정확히 분포 |

이 소비자의 Emitter Update가 CPU 채널 행을 읽어 생성할 수를 정한다. Particle Spawn은 GPU에서 위치를 읽는다. `fx.Niagara.DataChannels.AutoUploadGPUSpawnData`를 끄면 CPU에만 공개한 행으로도 15개가 생성되지만 GPU에서 이벤트 위치를 복원하지 못한다. Niagara GPU에만 공개하면 이 소비자의 생성 단계는 0개를 요청한다. 첫 정상 프레임에서 좌표 오차는 최대 0.058cm였다. 시험 뒤 자동 업로드 값이 처음과 같은 1인지 다시 읽었다. [24회 GPU Sim Cache](../../../records/verification/pcg-study-20261130/ndc-gpu-matrix.json) · [생산자와 GPU 소비자 시험](run_gpu.py)

## 정적 섬의 이전 프레임을 다시 찾는 순서

동일한 이벤트 6개를 전역 채널과 섬 채널에 동시에 발행했다. 각 조건을 새 PIE에서 다섯 번씩 시험했다. 전역 채널에서는 모든 시행에서 관측 틱 +2에 현재 행, +3에 이전 행이 보였다. 아래 표는 같은 시각에 섬 채널에서 읽은 결과다.

| 한 틱 안에서 조회한 섬의 순서 | +2 현재 | +3 이전 |
|---|---:|---:|
| 생산자 섬만 조회 | 6행 | 6행 |
| 다른 섬을 먼저, 생산자 섬을 마지막에 조회 | 6행 | 6행 |
| 생산자 섬을 먼저, 다른 섬을 마지막에 조회 | 6행 | 0행 |
| 전역 이전 행을 확인한 뒤 처음으로 생산자 섬을 조회 | 조회하지 않음 | 0행 |

같은 프레임에 어느 섬을 마지막으로 조회했는지가 다음 조회 결과를 바꿨다. 이 시험은 별도의 상주 시뮬레이션이 없는 정적 섬에서 수행했다. 이전 프레임 보관 옵션만으로 다음 틱의 공간 조회 결과를 예측하기 어려운 사례다. [독립 PIE 20회](../../../records/verification/pcg-study-20261130/ndc-island-reader-order.json) · [조회 순서](reader_order_probe.py)

두 PCG 볼륨에서 같은 프레임에 쓸 때는 각 생산자의 고유 ID까지 확인한다. [두 생산자의 공유 버퍼와 행별 검증](MultiWriter.md)
