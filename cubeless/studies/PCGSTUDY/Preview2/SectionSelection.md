# 지형 단면이 겹칠 때 5.9가 선택하는 데이터

PCG로 포장도로, 공터, 건물을 같은 지역에 배치하면 어느 공간 데이터를 다음 그래프의 입력으로 삼을지 정해야 한다. Epic의 City Sample은 도로의 풋프린트를 부지 그래프에서 다시 쓰고, 랜드마크 풋프린트를 제외 영역으로 공유한다. 여기서는 5.9 Preview 2의 `Get Mesh Terrain Section`이 구역 경계에서 어떤 메시 지형 단면을 고르는지 소스로 확인했다. [City Sample의 부지와 도로 의존 관계](https://dev.epicgames.com/documentation/unreal-engine/city-sample-pcg-for-unreal-engine?lang=en-US) · [5.9 노드 구현](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/Experimental/PCGMeshPartitionInterop/Source/PCGMeshPartitionInterop/Private/Elements/PCGGetMeshTerrainSection.cpp)

| 5.9 설정 | 소스에서 확인한 판정 |
|---|---|
| `Emit Multiple Sections` 켜짐·기본값 | 겹침 검사를 통과한 후보를 모두 출력한다. 각 데이터는 선택된 단면 액터를 가리킨다. |
| 꺼짐 | 생성 바운드와 단면 바운드가 겹치는 **3차원 부피**가 가장 큰 후보 하나를 출력한다. 비교 연산은 엄격한 `>`이므로 부피가 같으면 먼저 본 후보가 남는다. |
| `Selected Build Variants` | 게임 월드에서 컴파일된 단면의 `BuildVariantName`과 대조한다. 기본 제외 모드와 빈 목록의 조합에서는 변형 이름 때문에 빠지는 단면이 없다. 포함 모드와 빈 목록을 함께 쓰면 통과하는 이름이 없다. |
| 에디터 프리뷰 단면 | `ForAllPreviewSections` 경로에서 미리보기 메시의 바운드로 겹침을 구한다. 이 경로에는 게임 월드의 컴파일된 변형 이름 대조가 없다. |

가령 생성 범위 안에서 넓은 도로 단면이 100m² × 0.2m, 좁은 암벽 단면이 20m² × 2m 겹친다면, 단면 하나를 출력하는 설정은 암벽을 고른다. 겹침 부피가 각각 20m³와 40m³이기 때문이다. 두 후보가 동률일 때 열거 순서가 세션 간에 유지된다는 보장은 소스에서 확인되지 않는다. 이 숫자는 판정식을 보여 주는 계산 예시다.

## PIE가 어떤 경로를 검증하는지

`Get Mesh Terrain Section`은 `World->IsGameWorld()`를 본다. 반면 5.9 신규 `Editor Switch`의 활성 핀은 에디터 지원 여부와 활성 타깃 플랫폼의 에디터 전용 데이터 지원 상태로 결정한다. 일반적인 PIE에서는 에디터 빌드의 `With Editor` 핀이 활성일 때도 월드는 게임 월드일 수 있다. 따라서 에디터 전용 분기로 묶은 디버그 표시와, 게임용으로 컴파일한 지형 단면 조회의 조건을 독립적으로 확인해야 한다. [Editor Switch 판정](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Source/PCG/Private/Elements/ControlFlow/PCGEditorSwitch.cpp) · [단면 필터의 기본값](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/Experimental/PCGMeshPartitionInterop/Source/PCGMeshPartitionInterop/Private/Elements/PCGGetMeshTerrainSection.h)

5.9로 실제 프로젝트를 검증할 때는 프리뷰·PIE·쿠킹한 게임에서 선택된 단면 액터와 변형 이름을 각각 기록한다. 이 스터디에서는 이 노드의 세 환경 실행 결과를 측정하지 않았다.

같은 지형 플러그인의 기본 조회 그래프에서는 핀 연결을 유지하면서 요청 채널의 기본 배열을 바꿨다. [5.9 원본 패키지와 사용자 파라미터 대조](StockPackages.md)
