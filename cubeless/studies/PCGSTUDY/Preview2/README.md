# UE 5.9 Preview 2에서 결과가 달라지는 조건

기준은 Epic 태그 `5.9.0-preview-2`다. 다음 항목은 태그의 구현과 테스트를 읽어 확인했다. 현재 프로젝트 UE 5.8.4에서 얻은 측정값은 각 항목에 따로 적었다. GitHub의 Epic 소스 링크를 열려면 해당 저장소를 읽을 수 있는 계정이 필요하다. [공개 릴리스 노트](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-5-9-release-notes)

## 2D 런타임 셀과 공중 카메라

5.9에서 `pcg.RuntimeGeneration.Use3DDistanceFor2DGrids`의 소스 기본값은 1이다. 2D 셀을 쓰더라도 생성 소스와 유한한 PCG 볼륨 사이 높이 차가 반경 계산에 들어간다. 5.8.4는 이 경로에서 소스의 Z를 바운드의 최저 Z로 맞춘 뒤 거리를 계산한다. 평평한 지도에서 잘 맞던 생성 범위가 비행 카메라나 지하층에서 달라질 수 있다. [5.9 스케줄러](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Source/PCG/Private/RuntimeGen/PCGRuntimeGenScheduler.cpp)

이 스터디의 `L_RuntimeGrids` 볼륨 상단은 Z=2,000cm다. 중앙에서 작은 셀의 생성 반경은 1,500cm, 큰 셀은 4,600cm다. **새로 진입하는** 카메라가 Z=4,000cm이면 가장 가까운 점까지 높이 차가 2,000cm다. 5.9의 기본 판정식에서 8m 셀은 반경 밖이고 32m 셀은 일부가 반경 안에 든다. 같은 자리에 이미 생성된 셀의 제거에는 정리 반경과 스케줄러 틱을 적용하므로 실험은 바깥에서 시작해 각 고도에 새로 진입시킨다.

## 스플라인의 가장 가까운 점과 진행률

`Find Closest Point On Spline`에는 Point와 Spline을 넣는다. 입력 포인트의 위치를 그대로 유지하면서 가장 가까운 `InputKey`, `Alpha`, 월드 좌표 `Location`을 속성으로 쓴다. 스플라인 데이터가 하나면 여러 포인트 데이터에 공유하고, 여럿이면 양쪽 **데이터 묶음 수**가 일치해야 한다. 서로 다른 여러 스플라인 중 전역 최단 스플라인을 찾으려면 후보 선택 단계를 별도로 정의해야 한다. [Epic 노드 구현](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Source/PCG/Private/Elements/PCGFindClosestPointOnSpline.cpp)

길이 100cm와 900cm인 두 직선 구간을 이어 첫 접합점을 조사하면 차이를 볼 수 있다. 구현은 `(구간 인덱스 + 구간 내 비율) / 구간 수`로 Alpha를 쓴다. 접합점의 Alpha는 0.5지만 누적 거리 비율은 100/1000=0.1이다. 도보 경로에 100m마다 표지판을 놓으려면 누적 거리가 필요하다. 구간마다 색을 한 단계씩 바꾸려면 이 노드의 Alpha가 적합하다.

## 오목 다각형을 실제 메시로 덮기

`Trapezoidal Decomposition`의 기본 `Out` 핀은 원래 스플라인 또는 2D 폴리곤을 내보낸다. 배치용 점은 `DecomposedPoints` 핀에서 읽는다. `ShapeType` 1은 직각삼각형, 2는 직사각형이다. 점 위치는 모서리 피벗이며 로컬 +X와 +Y가 두 변이다. 두 변 길이는 포인트 스케일에 `UnitMeshSize`를 곱하면 복원된다. 중심 피벗 메시를 사용하면 꼭짓점이 목표 경계에서 벗어난다. 선형 스플라인은 세그먼트 추가 분할 없이 꼭짓점을 그대로 쓸 수 있다. [Epic 분해 노드](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Source/PCG/Private/Elements/Spline/PCGTrapezoidalDecomposition.cpp)

수치 교정용 U자형 대지의 참면적은 300m²다. 세 타일로 이 면적을 덮은 입력이 검사기를 통과했다. 오른쪽 타일을 왼쪽 위치에 다시 놓은 음성 대조군은 합산 면적 오차가 여전히 0이었지만 중복 84m²와 누락 84m²가 검출됐다. 내부 구멍이 있는 부지와 서로 회전된 직각삼각형 두 개도 검사했다. 이 값은 독립 검산기의 실행 결과다. [검산기](validate_tiles.py)

### 대지 회전과 가느다란 타일

월드 축을 고정한 뒤 대지만 0.25°씩 돌렸다. U자 중정, 내부에 구멍이 있는 대지, 좁고 비스듬한 대지에서 각각 720개 각도를 비교했다. 5.9의 교차선 편향, 꼭짓점 병합과 짧은 변 제거 조건을 독립 Python 모형에 적용하고 타일의 합집합을 GEOS로 검사했다. 300m² 중정은 축이 맞으면 직사각형 3개로 덮을 수 있었다. 같은 중정을 45° 돌리자 직사각형 8개와 직각삼각형 22개가 나왔다. 누락 면적은 14.4cm²였다. `OrientedBounds`는 외곽의 최소 면적 경계 상자 장축을 기준으로 작업 축을 고르므로 월드에 비스듬히 놓인 부지에서 별도로 대조할 수 있다. [각도별 자료](../../../records/verification/pcg-study-20261130/trapezoid-orientations.json) · [모형 코드](strip_layout.py)

![대지 회전과 분할 타일 수](TrapezoidFootprints.png)

최소 변 길이는 이 소스에서 `min(1cm, 부지 최대 폭 × 0.001)`이다. 20×10m 바닥 윗변에 길이 10m·폭 0.99cm인 돌출부를 붙이면, 모형은 그 돌출부와 바로 아래의 바닥을 한 줄로 묶은 뒤 그 타일을 제외했다. 누락 면적은 돌출부 자체의 두 배인 **1,980cm²**였다. 폭을 1.00cm로 늘리면 타일이 살아나 누락이 0이 됐다. 면적 오차가 작아도 출입구, 배수로 같은 좁은 위치는 별도로 검사할 필요가 있다. [Epic 타일 생성·제거 조건](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Source/PCG/Private/Elements/Spline/PCGTrapezoidalDecomposition.cpp)

### 기울어진 부지에서 Spline과 Polygon2D의 차이

같은 직사각형도 입력 자료형에 따라 다른 평면에 투영된다. `Polygon2D`는 데이터 트랜스폼의 로컬 X·Y축을 사용한다. 스플라인의 `Projection Axis = Auto`는 월드 AABB의 세 변 중 가장 짧은 방향을 지운다. `Oriented Bounds`는 이렇게 정한 평면 안에서 축을 돌리므로 앞 단계에서 잃은 기울기는 복원하지 못한다. [5.9 분해 구현](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Source/PCG/Private/Elements/Spline/PCGTrapezoidalDecomposition.cpp)

20×1m 직사각형을 월드 Y축 주위로 10° 기울인 예를 보자. 월드 X·Y·Z 폭은 각각 약 19.70m, 1m, 3.47m다. 스플라인의 Auto가 Y를 지우면 폭 전체가 사라져 투영 면적이 0이 된다. 같은 좌표를 로컬 평면을 가진 Polygon2D로 표현하면 20m²가 보존된다. 이 형상에서 두 값이 달라지는 원리를 4,585개 수치 사례로 확인했다. 아래 곡선은 입력 평면 계산을 재현한 결과다. 5.9 에디터에서 생성된 타일 수를 나타내지는 않는다. [계산 코드](projection_axes.py) · [수치 결과](../../../records/verification/pcg-study-20261130/projection-axes.json)

![경사와 종횡비에 따른 투영 면적](ProjectionAxes.png)

## NavMesh 위에서 배치 후보 고르기

`Navigation Mesh Sampler`는 기본 Recast NavMesh의 보행 가능 다각형을 읽는다. 점 밀도는 m²당 개수다. `CustomAgentRadius`는 최종적으로 확보하려는 총 반경이므로 NavMesh 에이전트 반경을 뺀 양의 차이만 추가로 침식한다. 예를 들어 NavMesh 반경 34cm에 Custom 50cm면 추가 여유는 16cm다. `NavIslandID`와 `NavIslandArea`를 쓸 때는 연결 탐색 여유 `ConnectivityMargin`도 기록해야 한다. 탐색이 닿지 않은 연결 통로 때문에 지역별 섬 판정이 달라질 수 있다. [Epic 샘플러](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Source/PCG/Private/Elements/PCGNavigationMeshSampler.cpp)

Epic 테스트에는 경계 내부 샘플링, 같은 시드 재생성, 밀도 0에서의 스키마, 섬의 면적, 에지 거리와 방향, 에이전트 반경 및 게임 스레드 접근 범위를 확인하는 사례가 있다. `Pins` 같은 인터페이스 테스트와 실제 바닥을 구축하는 동작 테스트를 구분해 읽을 수 있다. [Epic 테스트 원본](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Source/PCG/Private/Tests/Elements/PCGNavigationMeshSamplerTest.cpp)

## 경고 뒤에 기본 출력이 남는 경우

5.9 Epic 테스트 정의를 읽으면 후속 그래프가 놓치기 쉬운 조건이 보인다. `Find Concave Hull 2D`는 입력점 두 개의 경우 경고를 내고 원래 포인트 데이터를 전달한다. `Find Closest Point On Spline`도 스플라인이 없으면 입력을 전달한다. `Trapezoidal Decomposition`에 열린 스플라인을 넣으면 기본 출력에는 원래 스플라인이 남고 분해 단계는 건너뛴다. 생성 성공을 판정할 때는 기본 핀에 데이터가 있는지만 볼 수 없다. 경계에는 유효 꼭짓점 수, 스플라인 질의에는 결과 속성, 분해에는 `DecomposedPoints` 핀과 면적을 검사한다. [경계 테스트](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Tests/Private/Elements/PCGConcaveHullElementTests.cpp) · [스플라인 질의 테스트](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Tests/Private/Elements/PCGFindClosestPointOnSplineElementTests.cpp) · [분해 테스트](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Tests/Private/Elements/Spline/PCGTrapezoidalDecompositionElementTests.cpp)

## 그래프 편집 스크립트의 연결 검증

UE 5.8.4의 네이티브 `USplineComponent`에도 열린 선 4,099개, 닫힌 선 4,101개의 최근접점 질의를 수행했다. 선분 기하 기준과 비교한 위치 오차는 최대 0.000208cm, 누적 길이 오차는 최대 0.000302cm였다. 길이가 1m와 9m인 두 선분의 접점에서 `InputKey=1`을 얻었다. 이 키로 구한 5.9 노드의 Alpha는 0.5이고, 접점까지 이동한 거리는 전체 길이의 0.1이다. [에디터 측정](../../../records/verification/pcg-study-20261130/spline-native.json)

5.9 에디터용 [네이티브 그래프 생성 스크립트](native_graphs_59.py)에 경계·타일·도로·내비게이션 실습 네 가지를 담았다. `build()`는 `/Game/Study/PCGSTUDY/Preview2`에 그래프를 만든다. 기존 이름이 있으면 덮어쓰기 전에 멈춘다. 현재 5.8.4 프로젝트에서 실행한 부분은 독립 계산 함수 `nearest_reference()`이며, 5.9 그래프 생성·실행은 아직 검증하지 않았다.

| 그래프 | 입력과 대조할 값 |
|---|---|
| `PCG59_CourtyardHull` | 순서를 섞은 8개 점을 `Find Concave Hull 2D`로 잇는다. 결과가 단순 다각형인지와 8×12m 중정의 침범 면적을 따로 확인한다. |
| `PCG59_CourtyardTiles` | 닫힌 U자형 스플라인과 `DecomposedPoints` 핀을 연결한다. 출력 타입, 회전과 스케일로 타일을 복원한 뒤 겹침·누락·외부 면적을 대조한다. 기준 부지 면적은 300m²다. |
| `PCG59_NearestRoad` | 12m·1m·7m 도로에 다섯 점을 질의한다. 입력 (1250,40)cm의 최근접점은 (1200,40)cm, 키는 1.4다. 5.9 소스 식의 Alpha는 1.4/3≈0.4667이고, 길이 진행률은 12.4/20=0.62다. |
| `PCG59_NavTerraces` | 두 층의 Recast NavMesh 위에 1개/m²로 점을 뽑는다. PCG 볼륨이 출력 영역을 정한다. 생성 범위 밖으로 50m까지 연결성을 조사하고, 경계 방향에는 수직 허용값 125cm를 쓴다. |

네이티브 에디터 Python에서 `get_node_data_view`는 첫 호출에 인스펙션을 켜고 생성을 요청할 수 있다. `pending`이면 에디터 틱을 진행한 뒤 다시 읽는다. `selection_required`는 루프나 서브그래프 실행 스택을 선택해야 한다는 뜻이다. `unavailable`은 캡처가 없다는 상태다. 캡처가 완료되어 실제 빈 배열을 반환한 경우와 따로 기록한다. 호출 시에는 PCG 컴포넌트나 해당 셀의 실행 소스를 넘긴다. [Epic 에디터 서브시스템](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Source/PCGEditor/Internal/PCGEditorSubsystem.h)

그래프 클래스의 `ValidateEdge`와 `TryAddEdge`는 소유 그래프, 핀, 타입과 순환 여부를 검사한다. 해당 클래스의 메서드에는 `ScriptNoExport`가 붙지만, 5.9 에디터 서브시스템은 `PythonCallable` 래퍼를 별도로 제공한다. 위 스크립트가 호출하는 대상은 이 서브시스템이다. 기존 연결을 다시 요청하면 중복을 만들지 않는다. 변환을 허용하려는 작업은 `ConnectNodePins`에서 실제로 추가된 변환 노드와 최종 그래프 구조를 확인한다. [그래프 API](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Source/PCG/Public/PCGGraph.h) · [에디터 래퍼](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Source/PCGEditor/Internal/PCGEditorSubsystem.h)


## 스플라인의 월드 스케일과 최근접 거리

동일한 꺾은선에 2,049개 쿼리를 놓고, 컴포넌트 변환에 스케일을 둔 경우와 같은 월드 좌표를 스플라인 꼭짓점에 직접 반영한 경우를 비교했다. 스케일 6종과 회전 2종을 조합했다. 로컬 UE 5.8.4의 `FindInputKeyClosestToWorldLocation`은 XY 스케일이 (0.25, 4)일 때 월드 공간의 선분과 가까운 쪽이 다른 534개 쿼리를 반환했다. 이때 200cm 거리 제한의 포함 여부가 546개에서 달랐다. (4, 0.25)에서는 포함 여부가 519개에서 달랐다. 같은 변환을 꼭짓점에 직접 반영하면 두 비균일 스케일 조건에서 월드 선분 기준과 사실상 일치했다.

등방 스케일 (1, 1)에서도 정확히 200cm에 걸친 쿼리 하나는 부동소수점 오차로 포함 여부가 달랐다. 같은 쿼리의 좌표 오차와 월드 거리 오차, 선택한 선분 번호를 별도로 기록했다. 에디터 스플라인의 최근접 키를 월드 거리 제한으로 사용하는 PCG 도구에서, 비균일 스케일로 길게 늘인 구간을 시험할 이유가 여기에 있다. [변환별 네이티브 결과](../../../records/verification/pcg-study-20261130/spline-scaled-native.json) · [최근접 선분 독립 계산](spline_scaled_queries.py)

## GPU 점의 큰 월드 좌표

PCG 그래프가 서로 다른 점 32개를 반환해도 월드 위치를 GPU에 올리는 단계나 ISM을 그리는 단계에서 여러 점이 한곳에 모일 수 있다. 각 단계의 좌표, 실제 화면, 개별 인스턴스 충돌을 함께 비교했다. [월드 기준점·셀 원점·픽셀 비교](WorldPrecision.md)
