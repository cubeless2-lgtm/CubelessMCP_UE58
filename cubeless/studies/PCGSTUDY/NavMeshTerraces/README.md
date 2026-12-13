# 복층 보행면에서 경로의 끝과 연결성을 구분하기

`/Game/Study/PCGSTUDY/NavMeshTerraces/L_NavMeshTerraces`를 열고 P 키로 내비게이션 메시를 표시한다. 24m 길이의 두 지상 통로는 서쪽에서 10m 떨어져 있고 동쪽 끝에서 연결된다. 남쪽 통로 일부 위에는 3.5m 높은 데크가 있다. 5.9의 Navigation Mesh Sampler가 섬과 경계 방향을 구할 때 필요한 원본 지형을 UE 5.8.4의 실제 Recast에서 조사한 레벨이다. [5.9 샘플러와 연결 탐색 범위](../Preview2/NavMeshSampler.md) · [레벨을 만든 스크립트](stage.py)

![연결로를 설치한 상태와 내린 상태의 Recast 투영·경로](RecastTerraces.png)

| 검사 | 동쪽 연결로 설치 | 연결로를 내림 |
|---|---:|---:|
| 지상에 투영된 격자 위치 | 545 | 470 |
| 중간 높이 1.75m에 투영된 위치 | 0 | 0 |
| 상부 데크에 투영된 위치 | 105 | 105 |
| 서쪽 남측 → 서쪽 북측 | 목표 도달, 경로 45.53m | 부분 경로 1.01m |
| 데크 위 동서 4m 이동 | 목표 도달 | 목표 도달 |

격자 간격은 50cm, 질의 범위는 가로 각 ±5cm와 높이 ±75cm다. 이 표의 수는 투영에 성공한 격자 위치의 개수다. Recast 에이전트 반지름은 35cm, 높이는 144cm였다. 연결로를 원위치로 되돌린 후 세 층의 투영 좌표와 경로 배열이 모두 처음과 일치했다. [연결 상태](../../../records/verification/pcg-study-20261130/nav-terraces-joined.json) · [끊긴 상태](../../../records/verification/pcg-study-20261130/nav-terraces-gap.json) · [복구 후](../../../records/verification/pcg-study-20261130/nav-terraces-restored.json)

## 계단이 없는 데크로 올라갈 수 있을까

같은 XY의 지면과 데크에 투영하면 Z가 각각 10cm와 360cm다. 두 점 사이의 경로는 `IsValid=true`이고 반환된 배열의 마지막 점도 목표와 일치했다. 그러나 `IsPartial=true`였으며 두 층을 연결하는 이동 경로는 없었다. 도달 판정에는 유효성, 부분 경로 여부, 마지막 점과 목표 사이의 거리 세 가지를 함께 사용했다. 타일이 아직 준비되기 전에는 빌드 플래그가 꺼진 상태에서도 모든 점이 투영에 실패한 경우가 있어, 실제 바닥과 연결로의 투영 상태를 확인한 후 측정했다. [질의와 판정](observe.py) · [변경·복구 실험](measure.py)

5.9 레시피 `PCG59_NavTerraces`는 이 레벨에 PCG 볼륨을 더해 사용할 수 있다. 독립 계산으로 확인한 연결 여유에 따른 섬 ID 변화와 여기서 Recast로 확인한 보행 가능성은 서로 다른 관측이다. 5.9 에디터에서 네이티브 샘플러의 점·섬 ID를 읽는 검증은 남아 있다. [그래프 레시피](../Preview2/native_graphs_59.py)
