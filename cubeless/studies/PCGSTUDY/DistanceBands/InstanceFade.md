# 인스턴스가 그려지는 거리와 머티리얼 페이드 값

Epic의 Foliage Mode 가이드에서는 인스턴스 머티리얼에 `PerInstanceFadeAmount`를 연결해 클러스터가 사라지기 전에 식생을 얇게 보이도록 만드는 과정을 설명한다. PCG의 Static Mesh Spawner에서도 메시 디스크립터에 시작·종료 거리를 넣을 수 있다. 이 실험에서는 녹색 채널을 1로 고정하고 빨간색 채널에 페이드 값을 기록한다. 녹색만 남으면 표면은 여전히 그려지지만 페이드 값이 0이다. 검은색 배경이면 그 위치에는 표면이 그려지지 않았다. [Epic Foliage Mode의 Culling Settings](https://dev.epicgames.com/documentation/unreal-engine/foliage-mode-in-unreal-engine?lang=en-US) · [진단 머티리얼](fade_material.py)

## 5.9 Preview 2 식을 GPU에서 실행한 결과

5.9 버텍스 팩토리의 페이드 식과 머티리얼의 조회 함수를 고정된 Git blob에서 추출해 D3D11 픽셀 패스로 실행했다. 시작·종료 거리 다섯 쌍, 거리 스케일 0.5·1·2에서 총 99,105개 거리 표본을 검사했다. RTX 5060 Laptop GPU에서 두 인스턴싱 경로의 출력은 모두 같았고 배정밀도 기준 계산과의 최대 절대 오차는 0.000000237이었다. 아래 값은 거리 스케일 1에서 얻었다. [원본 버텍스 팩토리](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Shaders/Private/LocalVertexFactory.ush) · [5.9 머티리얼 조회 함수](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Shaders/Private/MaterialTemplate.ush)

| 시작 / 종료 거리 | 12m | 15.0025m | 15.0075m | 이유 |
|---|---:|---:|---:|---|
| 9 / 15m | 0.5 | 0 | 0 | 6m 구간에서 선형 감소 |
| 15 / 15m | 1 | 0.75 | 0.25 | 페이드 식의 역구간 길이가 1/cm |
| 15 / 9m | 1 | 0.75 | 0.25 | 종료가 양수이면서 시작 이하일 때 같은 식 사용 |
| 15 / 0m | 1 | 1 | 1 | 종료 0에서 역구간 길이 0 |
| 0 / 15m | 0.2 | 0 | 0 | 배치점 중심부터 선형 감소 |

시작·종료가 같은 설정에서 식이 만드는 1cm 구간을 화면에서 그대로 볼 수 있다고 가정하면 안 된다. 종료 거리에서 형상이 먼저 컬링되면 그 뒤의 페이드 값은 픽셀에 기록될 기회가 없다. 머티리얼 조회 함수에서 인스턴스 컬링 경로를 끈 대조군은 모든 표본에서 1을 반환했다. [5.9 프록시의 거리 변환](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Source/Runtime/Engine/Private/InstancedStaticMesh.cpp) · [GPU 측정값](../../../records/verification/pcg-study-20261130/fade-shader-59.json) · [재현 코드](fade_shader59.py)


## 같은 PCG 배치점의 실제 픽셀

5.8.4 PIE에서 거리 시작 9m·종료 15m를 지정하고, 표면 중앙의 Base Color를 부동소수점 타깃에서 읽었다. 각 시행에서 물리가 있는 근거리 셀은 고정 카메라로 유지했다. 캡처 카메라만 이동시켜 메시 생성·제거의 영향을 배제했다. 아래 값은 빨간색 페이드 값이다. ‘배경’은 녹색 존재 표시까지 사라진 경우다.

| 컴포넌트와 실제 렌더 설정 | 6m | 12m | 15m | 16m |
|---|---:|---:|---:|---:|
| 일반 ISM | 1 | 0.503906 | 0 | 배경 |
| HISM | 1 | 0.503906 | 0 | 0, 표면은 여전히 그려짐 |
| Nanite 메시·Nanite 켬 | 1 | 1 | 1 | 배경 |
| 같은 Nanite 메시·Nanite 끔·대체 메시 끔 | 배경 | 배경 | 배경 | 배경 |

![실제 컴포넌트의 페이드와 독립적인 표면 확인](InstanceFade.png)

일반 ISM과 HISM에서 12m의 이론값은 0.5였다. Nanite ISM은 표면이 그려진 마지막 거리까지 페이드가 1이었지만, 거리 컬링은 실제로 일어났다. Nanite를 끄고 대체 메시도 끈 음성 대조군에서만 가까운 거리의 표면까지 사라졌다. 3종 × Nanite 켬·끔 × 3회, 총 18회에서 그래프와 렌더 설정을 원래 값으로 복원했다. 이 실측은 PCG가 만든 컴포넌트와 이 머티리얼의 결과다. [18회 측정 데이터와 설정 복원](../../../records/verification/pcg-study-20261130/bands-fade-matrix.json) · [실제 픽셀 읽기](fade_probe.py)
