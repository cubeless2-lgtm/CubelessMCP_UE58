# 두 PCG 생산자가 같은 Niagara 채널에 동시에 쓸 때

서울 언리얼 페스트의 채널 예제를 제작 현장에 옮기면, 서로 다른 PCG 볼륨이 같은 프레임에 이펙트 이벤트를 쓰는 상황이 생긴다. 이때 채널에서 읽은 행 수, 고유 이벤트 번호의 집합, 각 위치의 스폰 수를 함께 검사한다. 행이 열둘이라는 사실만으로 두 생산자가 쓴 여섯 행씩을 온전히 전달했다고 판단할 수 없다. [서울 발표 자료 46쪽](https://epiclounge.co.kr/v3/unrealfest2026/replay_pdf/d1-t1-s2.pdf#page=46)

## 버퍼를 공유하는 조건

5.9 Preview 2의 Niagara 채널은 게임·CPU·GPU 가시성 플래그 조합별로 대기 중인 쓰기 버퍼를 갖는다. 누적 쓰기가 켜져 있고 새 요청이 기존 여유 공간에 들어가면 두 요청이 버퍼 하나를 공유한다. 새 버퍼를 만들 때 처음 확보하는 행 수는 `max(128, 요청한 행 수)`다. 서로 다른 요청이 항상 같은 버퍼를 공유하는 것은 아니다. 공간이 부족하면 앞 버퍼를 발행하고 새 버퍼를 사용한다. [5.9 대기 버퍼 선택](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/FX/Niagara/Source/Niagara/Private/NiagaraDataChannelData.cpp) · [행 예약 구현](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/FX/Niagara/Source/Niagara/Private/NiagaraDataChannelGameData.cpp)

Niagara 작성기는 기존 행 수를 `StartIndex`에 보관하고 새 행을 확보한다. 일반적인 `WriteInt` 등은 이 시작값을 더한 뒤 쓴다. PCG interop의 쓰기 노드는 각 PCG 입력의 로컬 인덱스를 템플릿 함수 `WriteData`에 직접 전달한다. 그 함수는 전달받은 인덱스로 변수 버퍼에 쓴다. 두 요청이 버퍼를 공유하면 로컬 인덱스 0이 앞 요청의 첫 행을 다시 가리킬 수 있다. PCG 쓰기 구현, Niagara 작성기 구현 및 헤더는 설치된 5.8.4와 5.9 Preview 2에서 줄바꿈을 정규화한 해시가 일치했다. [PCG 쓰기 노드](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/Experimental/PCGInterops/PCGNiagaraInterop/Source/PCGNiagaraInterop/Private/Elements/PCGWriteToNiagaraDataChannel.cpp) · [작성기](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/FX/Niagara/Source/Niagara/Private/NiagaraDataChannelAccessor.cpp) · [템플릿](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/FX/Niagara/Source/Niagara/Public/NiagaraDataChannelAccessor.h) · [버전별 해시](../../../records/verification/pcg-study-20261130/ndc-source-versions.json)


## 128행 경계의 실제 PCG 쓰기

한 생산자는 1~180개의 서로 다른 이벤트 번호를, 다른 생산자는 6개를 보냈다. 같은 위치·가시성 조합의 전역 채널에 쓰고, 각 조건을 새 PIE로 두 번씩 검사했다. 48회 모두 두 데이터 묶음이 같은 관측 틱에 발행됐다. 각 행의 정수 읽기 성공 여부도 확인했다.

| 첫 생산자 + 둘째 생산자 | 누적 쓰기 켬에서 빠진 고유 ID | 누적 쓰기 끔에서 빠진 고유 ID |
|---|---:|---:|
| 1 + 6 | 1 | 0 |
| 6 + 6, 64 + 6 | 각각 6 | 0 |
| 120 + 6, 121 + 6, 122 + 6 | 각각 6 | 0 |
| 123 + 6, 124 + 6, 127 + 6, 128 + 6, 129 + 6, 180 + 6 | 모두 0 | 0 |

122 + 6에서는 게임이 정확히 128행을 읽었지만 6개 행의 번호가 0이었다. 첫 생산자에 행 하나를 더해 123 + 6으로 바꾸자 129개 번호가 모두 보존됐다. 모든 조건에서 빠진 고유 번호의 수와 기본값 0으로 남은 행의 수가 같았다. 이 경계는 현재 버퍼의 남은 공간과 두 요청의 크기에서 정해진다. 콘솔 변수를 원래 값 1로 복원했다. [48회 적중·누락 ID와 발행 틱](../../../records/verification/pcg-study-20261130/ndc-capacity-matrix.json) · [PIE 안에서 만든 독립 PCG 그래프](capacity_probe.py)

## 하나의 데이터로 묶었을 때 행 번호의 의미

`PCG_NDCSecondSource`의 300~305번은 X가 양수이고, 200~205번은 음수다. 각 생산자가 이벤트마다 0·1·2·3·4·5개를 요청하므로 의도한 합계는 30개다. 서로 다른 ID 집합, 실제 위치와 채널 내 인덱스를 구분하여 비교했다. 아래 동작은 각 설정에서 세 번씩 재현됐다.

| 입력 방법 | 게임 채널 결과 | Sim Cache 최고 입자 수 |
|---|---|---:|
| 같은 틱에 두 PCG 컴포넌트, 누적 쓰기 켬 | 12행 중 ID 6개가 0 | 15 |
| 같은 틱에 두 컴포넌트, 누적 쓰기 끔 | 12개 고유 ID | 30 |
| 두 컴포넌트 발행을 12 관측 틱만큼 분리 | 두 번에 걸쳐 12개 고유 ID | 30 |
| 한 번에 12점을 쓰고 `SpawnCount`를 점 인덱스에 연결 | 12개 고유 ID, 스폰 수 0~11 | 66 |
| 한 번에 쓰되 포인트에 저장한 수를 연결 | 12개 고유 ID, 스폰 수 0~5 두 묶음 | 30 |

`PCG_NDCBatchIndexed`와 `PCG_NDCBatchStable`을 나란히 연다. 입력을 합치면 원래 각 묶음에서 0부터 시작하던 인덱스가 0~11로 바뀐다. 후자는 각 포인트에 수를 미리 저장하고 `SpawnCount`가 `$Scale.Z`를 읽도록 했다. 이 좌표 성분은 독립 시험에서 기존 스케일에 의미가 없는 이벤트 점에만 사용했다. 실제 제작 그래프에서는 생성 수를 명시적으로 이름 붙인 정수 속성에 보관하면 병합 후에도 의미를 유지할 수 있다. 전역 콘솔 변수 변경에 따른 성능 차이는 측정하지 않았다. [30회 행·위치·입자 수](../../../records/verification/pcg-study-20261130/ndc-batch-matrix.json) · [두 배치 그래프 구성](build_batch.py)

![생산자 ID별 분포와 128행 경계](MultiWriter.png)

또 다른 20회 PIE에서는 같은 볼륨에 같은 틱에 `Generate(true)`를 두 번 요청해도 시작·완료 델리게이트가 하나씩만 발생했다. 앞 생성이 끝난 뒤 관측 틱 85에 강제로 재생성하면 이벤트 6개를 다시 발행해 입자 최고 수가 30이 됐다. 강제 옵션을 끈 두 번째 요청은 이 변경 없는 그래프에서 새 이벤트를 발행하지 않았다. 별도의 두 볼륨이 실제로 각각 시작·완료를 보고한 경우와 구별할 수 있다. [델리게이트와 발행 프레임](../../../records/verification/pcg-study-20261130/ndc-pulse-study.json)

## 에디터에서 본 그래프

`PCG_NDCBatchStable`에서 생산자별로 부여한 이벤트 번호와 스폰 수를 유지한 12개 점을 한 번에 발행한다. [원본 2604×414 캡처](EditorGraphFull.png)

![PCG_NDCBatchStable 전체 그래프](EditorGraph.png)
