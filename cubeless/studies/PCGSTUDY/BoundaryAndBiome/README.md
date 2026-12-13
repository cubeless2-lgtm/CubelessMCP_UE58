# 식생 구역의 오목 경계와 GPU 마스크

`/Game/Study/PCGSTUDY/BoundaryAndBiome/L_BoundaryAndBiome`를 연다. 황갈색 직사각형은 식생이 들어오면 안 되는 중정이다. 아래 두 패널은 동일한 8개 점과 125cm 샘플 간격을 사용한다. 카메라에서 보이는 왼쪽은 볼록 껍질, 오른쪽은 작성자가 정한 순서로 연결한 경계다. 위 패널은 GPU에서 마스크와 높이를 계산한다.

![실습 레벨](../../../../Saved/Screenshots/PCGSTUDY/BoundaryAndBiome.png)

## 점의 순서가 경계에 주는 영향

표본은 22×18m 대지와 입구 폭 8m, 깊이 12m인 중정으로 구성했다. 각 포인트의 높이는 30cm다. 두 그래프 모두 닫힌 선형 스플라인을 만든 뒤 `Spline Sampler`의 `OnInterior`와 `Treat Spline As Polyline`으로 내부를 채운다. 검사는 스포너가 만든 ISM의 월드 좌표에서 패널 오프셋을 뺀 다음, 중정의 엄격한 내부에 들어온 위치를 센다.

| 5.8.4에서 실행한 그래프 | 실측 인스턴스 | 중정 내부 | 같은 위치 중복 |
|---|---:|---:|---:|
| PCG_OrderedBoundary | 185 | 0 | 0 |
| PCG_ConvexBoundary | 255 | 70 | 0 |

볼록 껍질이 외곽 네 모서리를 연결하면서 안쪽으로 파인 면적까지 채웠다. 두 결과의 차이 70개가 모두 중정 내부에 있었다. 순서를 알고 있는 점에 적용한 선형 스플라인이 기준 형상이다. 점군에서 경계 순서를 추정하는 경우에는 기준 형상과 따로 비교해야 한다.

## GPU에서 마스크와 높이 계산하기

`PCG_GPUCourtyard`는 CPU에서 셀 중심 22×18개를 만들고 `Custom HLSL`의 Point Processor로 보낸다. `CS_CourtyardMask`에서 중정의 밀도를 0으로, 나머지를 1로 쓴다. 높이는 `85 + 40 sin(x/270) cos(y/310)`cm다. `Download From GPU` 뒤에서 밀도 0.5~1을 통과시켜 구를 배치한다. 출력 좌표의 Y에 2,600cm를 더해 세 번째 패널로 옮긴다. 원본 커널은 [CourtyardMask.hlsl](CourtyardMask.hlsl)에 있다.

CPU 기준식은 후보 396개 중 96개를 제외한다. 실제 UE 5.8.4 인스턴스 300개의 XY 위치가 기준 집합과 전부 일치했다. 최대 Z 오차는 0.000021cm 미만이었다. 검사를 위해 readback을 넣었으므로 이 결과에서 GPU 상주 스폰의 성능을 추정할 수 없다. [Epic GPU PCG 문서](https://dev.epicgames.com/documentation/unreal-engine/using-pcg-with-gpu-processing-in-unreal-engine)

## 5.9 Preview 2의 경계 노드

Epic 소스 태그 `5.9.0-preview-2`에서 에디터 표시명은 `Find Concave Hull 2D`, 입력과 출력은 Point다. 스플라인이 필요하면 그 뒤에서 만든다. 기본 `Fitness`는 1이다. 각 변은 주변 두 변보다 자신에게 더 가까운 내부 점을 후보로 모은다. 기존 경계와 교차하는 후보를 걸러낸 뒤, 변 길이와 점까지의 거리의 비가 Fitness보다 **클 때** 점을 삽입한다. XY를 기준으로 판정하며 선택된 입력 점의 속성을 결과에 복사한다. 후보 탐색에는 포인트 옥트리와 확장되는 3차원 영역을 쓴다. 따라서 높이가 제각각인 점군이나 거리 동률은 독립적인 평면 모형만으로 결과를 단정하기 어렵다. [릴리스 노트](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-5-9-release-notes) · [Epic 구현](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Source/PCG/Private/Elements/PCGConcaveHull.cpp)

5.9에서는 Custom HLSL 설정의 Blueprint 함수로 본문과 보조 함수 텍스트를 읽고 쓸 수 있다. 현재 5.8.4에서는 공식 그래프 도구가 `ShaderSource` 직접 쓰기를 거절했다. 노드가 추가되지 않은 것을 먼저 확인한 뒤, 에디터가 지원하는 `PCGComputeSource` 에셋의 `Source`에 같은 코드를 넣고 `Kernel Source Override`로 연결해 위 결과를 얻었다. [Epic 5.9 Custom HLSL 설정](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Source/PCG/Private/Compute/Elements/PCGCustomHLSL.h)

## 발표와 실험의 연결

독립 평면 모형의 256개 시드와 368,640개 조건을 [점군 경계 실험 결과](HullResults.md)에 정리했다. 1m 간격에 좌표 편차가 있는 대지에서 Fitness 1은 256개 중 192개가 형상 유효성·중정 침범·대지 피복 조건을 함께 통과했다. 이 통계를 에디터의 5.9 노드 실측치로 사용할 수는 없다.

Chris Murphy의 언리얼 페스트 서울 2026 세션은 5.8의 그래머, Biome Core, Niagara Data Channels 및 MCP 워크플로를 다룬다. 스톡홀름 발표는 위쳐 4 기술 데모에서 오프라인과 런타임 PCG를 함께 사용한 사례다. 이 실습의 중정과 수치 기준은 발표에서 가져온 데이터가 아니라 직접 설계한 입력이다. [서울 발표 소개](https://epiclounge.co.kr/unrealfest2026/session.php?id=d1-t1-s2) · [스톡홀름 발표](https://www.youtube.com/watch?v=icIFFlOyob4)

실행 환경은 UE 5.8.4 CL 58902052이다. [에디터 측정 원본](../../../records/verification/pcg-study-20261130/)에 에디터 식별 정보, 그래프 구조, 생성 명령 및 ISM 관측 기록이 있다. 실험마다 같은 레벨과 인스턴스에서 실제로 바뀐 결과를 확인한다.

