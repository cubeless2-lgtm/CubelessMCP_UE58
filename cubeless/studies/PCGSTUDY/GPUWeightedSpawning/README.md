# 같은 PCG 점 1,024개 중 GPU가 560개만 그린 이유

`/Game/Study/PCGSTUDY/GPUWeightedSpawning/L_GPUWeightedSpawning`에서 32×32 후보 네 벌을 비교한다. 녹색은 큐브, 파란색은 평면이며 두 메시의 가중치는 1:1이다. 정면 기준 위쪽 두 판은 GPU 스포너, 아래쪽은 GPU에서 점을 읽은 뒤 실행한 CPU 스포너다. 왼쪽은 점 위치로 만든 시드, 오른쪽은 모든 점의 시드를 71로 고정했다. 설정 시드는 13,579, 컴포넌트 시드는 42다. [에디터 전체 화면](../../../../Saved/Screenshots/PCGSTUDY/GPUWeightedSpawning.png)

| 점 시드와 스포너 | 그래프 출력 점 | 녹색이 보인 칸 | 파란색이 보인 칸 | 빈 칸 |
|---|---:|---:|---:|---:|
| 고정 / CPU | 1,024 | 0 | 1,024 | 0 |
| 위치별 / CPU | 1,024 | 495 | 529 | 0 |
| 고정 / GPU | 1,024 | 0 | 560 | **464** |
| 위치별 / GPU | 1,024 | 495 | 529 | 0 |

일반 조명 캡처에서는 색과 그림자가 배경과 비슷한 칸이 있어 임계값에 따라 결과가 달라졌다. 두 번째 측정은 각 판을 640×640 정사영으로 캡처하고 GBuffer Base Color에서 20×20픽셀 단위 칸의 중앙과 모서리를 비교했다. 대비 임계값 8·12·18·25에서 표의 값이 모두 같았다. CPU 판은 인스턴스 컴포넌트를 직접 읽어 같은 수가 나왔다. 각 그래프의 마지막 점 배열도 읽었다. GPU 판의 `PointAudit`는 스포너 뒤에 붙인 관측용 다운로드 노드다. [렌더 판독 원본](../../../records/verification/pcg-study-20261130/weighted-basecolor-occupancy.json) · [그래프 출력과 CPU 인스턴스](../../../records/verification/pcg-study-20261130/weighted-point-output.json) · [Base Color 캡처 네 장](../../../../Saved/Screenshots/PCGSTUDY/GPUWeightedSpawning/BaseColor/)

## 가중치와 버퍼 크기가 따로 결정되는 지점

가중치 선택 경로의 CPU 준비 단계는 각 메시 확률을 `p`, 전체 점 수를 `N`이라 두고 `min(N, ceil(Np) + ceil(3√(Np(1−p))))`개 자리를 잡는다. 이 레벨은 메시당 512+48=560개다. 이후 GPU는 점·설정·컴포넌트 시드를 결합해 메시를 뽑는다. 모든 점의 시드가 같으면 한 메시를 1,024번 고른다. 560번째까지 쓴 뒤 나머지 464점에는 해당 메시의 빈 인스턴스 자리가 없다. 점 출력 경로는 인스턴스를 쓰는 조건문 밖에서 입력 속성을 복사하므로 여기서는 1,024점이 그대로 읽힌다. [5.9 할당 코드](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Source/PCG/Private/Compute/DataInterfaces/Elements/PCGStaticMeshSpawnerDataInterface.cpp) · [5.9 스포너 셰이더](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Shaders/Private/Elements/PCGStaticMeshSpawner.usf)

위 표는 UE 5.8.4 에디터에서 측정했다. 스포너 셰이더 파일은 5.8.4와 5.9 Preview 2에서 같은 Git blob(`204bda6`)이다. 두 버전의 데이터 인터페이스 파일을 비교하면 데이터 접근 두 곳이 달라지며 위 가중치 할당 식은 같다. 서울 발표에서 소개한 GPU 그래프의 데이터 전송 경계를 공부하면서 만든 독립 시험이다. [서울 발표 GPU 처리](https://epiclounge.co.kr/v3/unrealfest2026/replay_pdf/d1-t1-s2.pdf#page=65)

## 한 시드를 여러 장식에 복사하면

아래는 엔진 실측과 별도로 계산한 모형이다. 1,024점을 같은 크기의 그룹으로 나누고 그룹 안에서 시드를 공유한다. 각 그룹의 두 메시 선택은 독립이며 확률은 각각 0.5라고 가정했다. 두 메시의 할당량을 각각 560개로 고정하고 그룹별 이항분포에서 초과 개수를 직접 적분했다.

| 같은 시드를 쓰는 점 수 | 한 곳이라도 초과할 확률 | 기대 누락 개수 |
|---:|---:|---:|
| 1 | 0.24% | 0.012 |
| 4 | 11.80% | 1.86 |
| 16 | 38.17% | 16.61 |
| 64 | 80.36% | 61.97 |
| 1,024 | 100% | 464 |

이 결과는 GPU로 복사한 자식 점들이 부모 시드를 공유할 때, 가중치가 정확해도 실제 장식 밀도가 달라질 수 있는 이유를 설명한다. 실제 에셋에서는 먼저 메시별 선택 수, 같은 시드를 공유하는 점 수, 최종 그려진 수를 비교한다. [계산 코드](correlated_seeds.py) · [확률·가중치별 결과](../../../records/verification/pcg-study-20261130/weighted-seed-correlation.json)


## 점 개수에 따라 어느 노드의 시간이 늘어나는가

같은 바닥에서 피치를 100·50·25cm로 줄여 1,024·4,096·16,384점을 만들었다. 크기와 실행 순서를 섞고 CPU·GPU 그래프를 짝지어 각각 7회씩, 총 42회 측정했다. 매번 캐시를 비운 뒤 그래프 출력을 내려받아 점 수를 확인했다. 표에는 엔진의 `pcg.LogProfilingData`가 `Weighted` 노드에 기록한 단계별 중앙값을 적었다.

| 입력 점 | CPU 준비 | CPU 실행 | CPU 후처리 | GPU 실행 | CPU / GPU 노드 출력 크기 |
|---:|---:|---:|---:|---:|---:|
| 1,024 | 0.259ms | 0.214ms | 0.016ms | 0.016ms | 0.231 / 0.076MiB |
| 4,096 | 0.811ms | 0.533ms | 0.023ms | 0.018ms | 0.910 / 0.299MiB |
| 16,384 | 3.119ms | 1.687ms | 0.046ms | 0.027ms | 3.761 / 1.189MiB |

이 장면에서는 CPU의 준비 작업이 점 수에 따라 크게 늘었다. GPU 노드 시간은 입력 업로드, 그래프 뒤의 다운로드, 실제 메시 렌더링까지 포함한 프레임 비용과 구분해야 한다. 피치를 100cm로 되돌린 뒤 두 그래프에서 각각 1,024점을 다시 확인하고 프로파일링 콘솔 값도 원래대로 복구했다. [42회 노드별 원자료](../../../records/verification/pcg-study-20261130/weighted-node-profiles.json) · [재현과 표 파싱](profile_nodes.py)
