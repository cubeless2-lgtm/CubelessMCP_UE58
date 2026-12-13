# 카메라가 정지한 상태에서 시야각을 넓히면 PCG도 따라올까

`L_RuntimeGrids`에서 플레이어의 뷰 타깃을 같은 카메라로 유지했다. 위치와 방향을 고정한 채 수평 시야각(FOV)을 35°에서 125°로 넓힌 뒤 3°와 6° 회전했다. 매번 실제 플레이어 카메라의 위치·방향·FOV를 확인하고 메시 인스턴스가 존재하는 32m·8m 셀의 월드 중심을 기록했다. 관측 대상은 런타임 PCG의 생성 셀이다. 난수 순서로 조건마다 새 PIE 월드를 세 번 열었다.

| 8m 셀, 생성 반경 | 35°로 진입 | 정지 후 125° | 3° 회전 | 6° 회전 | 동쪽으로 돌아와 35°로 축소 |
|---|---:|---:|---:|---:|---:|
| 프러스텀 컬링 켬, 변화 감지 켬, 15m | 5 | 5 | 5 | 11 | 11 |
| 프러스텀 컬링 켬, 변화 감지 끔, 15m | 5 | 11 | 11 | 11 | 7 |
| 프러스텀 컬링 켬, 변화 감지 켬, 37.5m | 14 | 14 | 14 | 38 | 38 |
| 프러스텀 컬링 켬, 변화 감지 끔, 37.5m | 14 | 38 | 38 | 38 | 16 |
| 거리만 사용, 37.5m | 89 | 89 | 89 | 89 | 89 |

세 번 모두 셀 좌표 집합까지 일치했다. 37.5m 반경에서 정지 상태로 줌을 풀면 변화 감지가 켜진 경우 24셀이 바로 생기지 않았다. 마지막 스캔 방향에서 3° 돌아도 그대로였고, 6° 돌아간 뒤 38개가 됐다. 거리만 쓰는 대조군에서는 렌즈와 방향을 바꿔도 89개를 유지했다. [15회 시행별 좌표](../../../records/verification/pcg-study-20261130/lens-summary.json)

![시야각과 회전에 따라 실제 생성된 셀](FrustumCells.png)

## 렌즈가 바뀐 것과 셀을 다시 검사한 것은 별개다

UE 5.9 Preview 2의 플레이어 생성 소스는 실제 뷰포트 투영행렬로 프러스텀을 만든다. 거리·방향 스케줄링 정책은 프러스텀과 셀 바운드의 교차를 검사한다. 그 앞에서 컴포넌트별 변화 감지기는 마지막 스캔의 위치와 방향을 저장하고, 거리가 임계값을 넘거나 방향 벡터의 내적이 0.997 미만일 때 새 스캔을 요청한다. 방향 조건은 수평 회전에서 약 4.44°에 해당한다. 이 검사에는 렌즈 각도가 없다. 셀 스캔을 건너뛰면 새 투영행렬만으로 생성 집합이 바로 갱신되지 않는다. [플레이어 생성 소스](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Source/PCG/Private/RuntimeGen/GenSources/PCGGenSourcePlayer.cpp) · [변화 감지기](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Source/PCG/Private/RuntimeGen/PCGRuntimeGenChangeDetection.cpp)

시야각을 다시 좁혀도 새로 진입했을 때보다 두 셀이 더 남았다. 정책은 정리할 때 셀의 반너비에 최소 `GenerateBoundsModifier + 0.1`을 곱한다. 이번 설정은 생성·정리 입력값을 모두 1로 줬어도 실제 정리 배수가 1.1이었다. 거리 정리 반경도 생성 반경의 1.3배다. 이미 존재하는 셀을 유지하는 조건과 새 셀을 생성하는 조건을 분리해 모델링했다. [5.9 정책 구현](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Source/PCG/Private/RuntimeGen/SchedulingPolicies/PCGSchedulingPolicyDistanceAndDirection.cpp)

독립 검산기는 수평 프러스텀의 좌우·근접 평면, 셀 AABB, 유한 볼륨과의 교집합을 사용했다. 첫 관측 집합을 시작점으로 각 자세에서 직전 관측에 판정식을 한 번 적용했다. **15회 × 이후 13개 자세 × 2계층 = 390회** 모두 예측 셀 좌표가 실제와 같았다. 첫 외부 위치 X=−285m에서 8m 셀은 모두 사라졌지만, 거리만 쓰는 2.5배 반경의 32m 계층에는 서쪽 셀 4개가 남았다. 큰 계층에도 빈 초기 상태를 가정하면 그만큼 수치가 틀어진다. [평면·거리 검산기](frustum_reference.py) · [차집합 결과](../../../records/verification/pcg-study-20261130/lens-plane-reference.json)

이 결과는 현재 프로젝트의 UE 5.8.4 PIE에서 수평 카메라로 측정했다. 원근 투영의 이 경로에 관여하는 5.9 Preview 2 플레이어 소스 및 거리·방향 정책도 함께 비교했다. 수직으로 기울어진 카메라, VR 양안 투영, 프레임 시간은 이번 측정 범위 밖이다.
