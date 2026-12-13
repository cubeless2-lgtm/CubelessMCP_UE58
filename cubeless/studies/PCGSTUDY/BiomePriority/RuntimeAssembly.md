# Biome Core는 어떤 어셈블리를 어느 셀에 복사하는가

Epic의 Biome Core는 로컬 그래프에서 준비한 데이터를 전역 그래프가 모으고, 선택적으로 런타임 그래프에 넘겨 카메라 주변의 세부 요소를 만든다. 서울 발표의 GPU 어셈블리 설명과 비교하기 위해 배포본의 셀 크기, 복사 기준과 최종 메시 선택 방식을 실제 핀에서 확인했다. 아래 일곱 그래프는 설치된 5.8.4와 5.9 Preview 2의 공식 패키지 해시가 일치한다. [Epic Biome Core 가이드](https://dev.epicgames.com/documentation/unreal-engine/procedural-content-generation-pcg-biome-core-and-sample-plugins-reference-guide-in-unreal-engine?lang=en-US) · [서울 발표 25쪽](https://epiclounge.co.kr/v3/unrealfest2026/replay_pdf/d1-t1-s2.pdf#page=25) · [버전 확인](../Preview2/StockPackages.md)

| 배포 그래프 | 노드 | 연결 | 조사한 구간 |
|---|---:|---:|---|
| LocalBiomeCore | 102 | 113 | 로컬 캐시, 루트 에셋 표와 생성기 |
| BiomeCore | 75 | 82 | 로컬 결과 수집과 전역 출력 |
| BiomeCore_DifferenceByPriority | 68 | 105 | 실제 `Difference`는 Discrete·Binary, `bDiffMetadata=false` |
| BiomeCore_DifferenceByRecursionLevel | 12 | 15 | 현재 재귀 레벨과 나머지 자식 데이터 |
| BiomeCore_PostDifference_FilterAssemblies | 27 | 36 | 차집합을 적용한 후 어셈블리 필터 |
| BiomeCore_HashRuntimeAssetPath | 24 | 32 | 런타임 에셋 경로를 키로 전달하는 준비 단계 |
| BiomeCoreRuntime_Graph | 109 | 125 | 셀 경계 필터와 실제 GPU 배치 |

## 배치 지점과 복사할 조각은 다른 핀으로 들어간다

`Runtime/BiomeCoreRuntime_Graph`에는 64m 그리드 노드 세 개와 32m 그리드 노드 한 개가 있다. 어셈블리의 **배치 지점**은 32m 그리드에서 `Cull Points Outside Actor Bounds`를 거쳐 `Copy Points.Target`에 들어간다. **복사할 조각들**은 별도의 필터와 Custom HLSL을 거쳐 `Source`에 들어간다. 슬라이드의 64m 사례를 보고 모든 단계가 64m라고 가정하면 이 분기를 잘못 읽게 된다. [그리드·핀·선택기 판독 결과](../../../records/verification/pcg-study-20261130/stock-biome-assembly.json)

`Copy Points`는 GPU에서 두 입력의 정수 속성 `RuntimeAssemblyHashValue`를 비교한다. 다음 GPU `Static Mesh Spawner`의 선택기는 `PCGMeshSelectorByAttribute`이고 속성 이름은 `Mesh`다. 따라서 이 배포 예제는 각 점에 적힌 메시를 사용한다. 두 메시의 확률을 스포너가 정하는 [가중치 스터디](../GPUWeightedSpawning/README.md)는 선택기를 바꿔서 조사한 별도 실험이다. [패키지 판독 코드](stock_graph.py)

## 같은 키를 가진 점이 하나라도 있으면 복사할까

이 태그의 GPU 분석 커널은 **각 소스 데이터와 타깃 데이터의 첫 점**에서 정수 키를 읽는다. 데이터 안에 점이 있고 양쪽 첫 점이 제거 상태가 아닐 때만 비교한다. 키가 같으면 데이터 쌍을 선택한다. 모든 점이 서로 일치하는지 검사하는 조인이 아니다. 입력 데이터마다 키의 타입이 정수인지도 커널 생성 단계에서 확인한다. [5.9 분석 셰이더](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Shaders/Private/Elements/PCGCopyPointsAnalysis.usf) · [속성 타입 검사](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Source/PCG/Private/Elements/PCGCopyPointsKernelShared.cpp)

두 어셈블리가 각각 조각 4개·6개를 가지고, 그 어셈블리를 놓을 자리가 5곳·3곳이라고 하자. 양쪽에서 키별로 데이터를 나누면 4×5 + 6×3 = **38개**가 맞는다. 양쪽을 각각 한 덩어리로 합친 뒤 두 첫 키가 같으면 **80개**, 첫 키가 다르면 **0개**라고 예측할 수 있다. 같은 정수 키를 의도적으로 두 종류에 부여하는 대조군도 포함했다. 이 실험의 좌표는 어떤 조각이 어느 자리에 복사됐는지 결과에서 역산할 수 있도록 정했다. [실습 그래프 제작과 좌표 대조](../SeedInheritance/assembly_matching.py)

![네 가지 입력 분할에서 옳고 잘못된 배치 쌍](../SeedInheritance/AssemblyMatching.png)

### 총개수가 맞는 함정

첫 소스 조각 10개와 첫 타깃 위치 8개의 조합은 80가지다. 둘 다 섞었을 때 38가지 조합에서 80개가 생성되고 42가지에서는 0개가 생성된다. 첫 조각과 첫 위치가 각각 균등하게 선택된다면, 잘못된 구현의 **평균 생성 수는 정확히 38개**다. 같은 위치에 있어야 하는 조각을 기준으로 보면 평균 19.95개가 빠지고 다른 곳에 19.95개가 추가된다. 키 A·B의 타깃 수를 4개씩으로 맞추면 소스만 섞은 경우 **매번** 총 40개가 맞으면서도 배치 쌍은 달라진다. 평균이나 총량만 보는 검증으로는 발견하기 어려운 오류다. [가능한 첫 원소의 완전 열거](../../../records/verification/pcg-study-20261130/assembly-match-order-expectations.json)

### 데이터 쌍 수와 출력 점 수

5.9의 분석 단계는 모든 조합을 비교하도록 설정했을 때 소스 데이터 수 × 타깃 데이터 수만큼 불리언을 만든다. 이후 그래프를 나눠 선택 결과를 읽고, 선택된 쌍에 대해서만 소스 점 수 × 타깃 점 수로 출력 데이터를 잡는다. 따라서 A·B 각각을 분리한 예제는 분석 쌍 4개, 선택 쌍 2개, 출력 점 38개다. 분석 쌍 수와 최종으로 그려질 인스턴스 수는 서로 다른 지표다. 인덱스로 소스와 타깃을 짝짓는 설정에서는 데이터 순서도 맞아야 한다. [분석 결과의 크기](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Source/PCG/Private/Elements/PCGCopyPointsAnalysisKernel.cpp) · [선택 결과를 읽고 출력 크기를 정하는 코드](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Source/PCG/Private/Elements/PCGCopyPointsKernel.cpp)

## 실제 GPU 그래프에서 입력 순서를 바꾸기

`SeedInheritance/L_SeedInheritance`의 `PCG_AssemblyMatchByData`에 다섯 분기를 만들고, 소스와 타깃의 순서·키·수량을 바꾼 8가지 입력을 실행했다. GPU의 점을 다운로드하고 절대좌표로 원래의 조각과 배치 지점을 복원했다. 기준 입력에서 양쪽을 키로 분할하면 38쌍, 소스만 섞으면 50쌍, 타깃만 섞으면 32쌍, 양쪽 모두 섞으면 80쌍이었다. 양쪽 모두 섞은 상태에서 소스 첫 키만 바꾸면 0쌍으로 줄었다. 데이터 인덱스끼리 짝짓는 분기에서도 한쪽 그룹 순서만 뒤집으면 38쌍이 0쌍이 됐다.

타깃을 A·B 각각 4곳으로 맞추면 소스 혼합 분기의 출력은 항상 40쌍이었다. 좌표를 확인하면 첫 키가 A일 때 24쌍, B일 때 16쌍이 원래 예상한 위치에서 빠졌고 같은 수가 잘못 추가됐다. 8가지 입력 × 다섯 분기 모두 GPU 좌표가 **데이터의 첫 원소를 비교하는 규칙**과 일치했다. 기본 입력도 마지막에 다시 실행해 38·50·32·80·38쌍으로 복구했다. [전체 좌표와 누락·과잉 쌍](../../../records/verification/pcg-study-20261130/assembly-match-native.json) · [그래프 재현](../SeedInheritance/assembly_matching.py)
