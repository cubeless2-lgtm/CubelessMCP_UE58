# 같은 전환 거리에서 두 표현이 함께 사라지는 조건

PCG가 가까운 나무와 먼 대체 메시를 같은 배치점에 찍어도, 두 메시에서 렌더러가 사용하는 바운드 중심은 다를 수 있다. 5.9 Preview 2의 Nanite 셰이더에는 인스턴스 중심까지의 거리를 검사하는 식과, 반지름을 더하거나 뺀 보수적인 식이 따로 있다. 어느 한쪽 메시의 중심만 바꾸면 거리 15m라는 숫자가 월드의 서로 다른 위치를 가리키게 된다. [Epic의 정확한 판정과 보수적인 판정](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Shaders/Private/Nanite/NaniteCullingCommon.ush)

원본 파일의 Git blob을 대조한 뒤 두 식을 그대로 추출해 RTX 5060 Laptop GPU에서 실행했다. 가까운 표현의 최대 거리와 먼 표현의 최소 거리는 모두 15m다. 카메라는 먼저 X축을 따라 접근한다. 그림에 쓰이는 정점과 재질은 이 시험의 입력에 포함하지 않았다. 다음 표는 1cm 간격의 **거리 판정** 결과다.

| 가까운 중심 / 먼 중심 | 두 표현 모두 정확 판정을 통과 | 둘 다 통과하지 않는 거리 | 반지름 1.4m일 때 두 보수 판정이 모두 통과 |
|---|---|---|---|
| 같은 중심 | 15.00m 한 지점 | 없음 | 13.60~16.40m |
| 가까운 중심이 카메라 쪽 1m, 먼 중심은 반대쪽 1m | 14.00~16.00m | 없음 | 12.60~17.40m |
| 가까운 중심이 반대쪽 1m, 먼 중심은 카메라 쪽 1m | 없음 | 14.01~15.99m | 14.60~15.40m |

최소·최대가 모두 포함 판정이라 같은 중심과 같은 문턱에서는 정확히 15.00m인 두 표현이 동시에 통과했다. 카메라 진행 방향을 X에서 Y로 돌리면 ±1m 중심 오프셋이 거리의 횡방향 성분이 되어, 두 중심까지의 길이가 같아진다. 이 경우 같은 1cm 표본에서 넓은 겹침이나 빈 구간은 사라졌다.

![카메라 접근 방향에 따른 겹침과 공백](BoundsDirection.png)

거리 배수 0.5·1·2와 15° 간격 24방향, 중심 배치 3종으로 총 **173,016개 입력**을 비교했다. 정확 판정에서 통과한 쪽을 보수 판정이 탈락시킨 사례는 0개였다. CPU 배정밀도 기준과 GPU 결과가 다른 84개 입력은 모두 이상적 경계에서 0.00005cm 이내였다. 이 실험은 D3D11 픽셀 패스에서 해당 셰이더 산술을 독립 실행했다. 실제 레벨에서 어떤 표현이 최종 픽셀과 물리 쿼리에 남는지는 별도 PIE 장면에서 검사한다. [GPU 실험](nanite_distance.py) · [입력별 구간과 GPU 정보](../../../records/verification/pcg-study-20261130/nanite-distance-gpu.json)

엔진에서 같은 판정이 호출되는 위치도 확인했다. 5.9의 일반 인스턴스 드로 명령 셰이더도 이 공통 함수를 호출한다. 기본 ISM 프록시는 종료 거리 값이 0보다 클 때 최소·최대 거리 쌍을 제공한다. HISM 프록시는 클러스터 경로에서 이미 거리 컬링을 수행한다는 이유로 이 경로에 거리 쌍을 제공하지 않는다. 따라서 메시 디스크립터에 같은 숫자를 써도 실제 컴포넌트 종류를 함께 기록해야 한다. [일반 인스턴스 드로 명령](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Shaders/Private/InstanceCulling/BuildInstanceDrawCommands.usf) · [ISM 프록시](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Source/Runtime/Engine/Private/InstancedStaticMesh.cpp) · [HISM 프록시](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Source/Runtime/Engine/Private/HierarchicalInstancedStaticMesh.cpp)
