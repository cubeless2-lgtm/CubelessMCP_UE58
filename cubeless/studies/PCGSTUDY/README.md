# PCGSTUDY

UE 5.9 Preview 2의 PCG를 언리얼 페스트에서 소개한 제작 사례와 대조하는 실습이다. 콘텐츠 브라우저에서 `/Game/Study/PCGSTUDY`를 연다. 이 프로젝트의 실제 에디터는 UE 5.8.4 CL 58902052이며, 버전 차이가 결과를 바꾸는 조건을 각 실험에 표시했다.

처음에는 **`CourtyardGarden/L_CourtyardGarden`**을 연다. 같은 여덟 꼭짓점으로 담장과 식재를 만들지만 꼭짓점 하나를 옮겨 부지가 좁아지면 담장은 길어지고 나무는 줄어든다. 변경 전후 실측값을 보면서 생산자의 경계가 두 소비자 분기로 전달되는 과정을 따라갈 수 있다. [중정 편집 실습](CourtyardGarden/README.md)

런타임에 관심이 있다면 **`DistanceBands/L_DistanceBands`**에서 Play를 누른다. 카메라가 자동으로 왕복하는 동안 표시 메시와 충돌이 서로 다른 거리에서 바뀐다. 이어서 `RuntimeGrids`에서 카메라 이동과 시야각이 셀 생성 시점에 미치는 영향을 조사한다. [메시와 충돌](DistanceBands/README.md) · [프러스텀과 셀 좌표](RuntimeGrids/Frustum.md)

주제별로 문제를 먼저 풀어 보려면 [예측과 검증으로 따라가는 실습](Workshop.md)을 연다. 이미 관심 있는 주제가 있으면 아래 표에서 해당 레벨과 원자료로 바로 갈 수 있다.

![에디터에서 캡처한 중정, 바이옴, 가중치 배치와 파사드 실습](StudyScenes.png)

| 실습 | 열어 볼 레벨 또는 기록 | 확인할 내용 |
|---|---|---|
| 오목한 식생 경계 | `BoundaryAndBiome/L_BoundaryAndBiome` · [측정과 커널](BoundaryAndBiome/README.md) | 같은 8점을 볼록 껍질로 연결하면 중정 안에 70개가 배치된다. |
| GPU 마스크 | 같은 레벨의 `PCG_GPUCourtyard` | CPU 기준과 좌표 집합을 비교한다. 셰이더를 바꾸면 위쪽 파란 패널에 반영된다. |
| 런타임 계층 생성 | [RuntimeGrids 레벨과 주행 기록](RuntimeGrids/README.md) | 32m 셀의 수관 후보를 8m 셀로 넘긴 후 셀 밖의 점을 제외한다. PIE에서 이동하면 근거리 하층 식생이 뒤따라 생성된다. |
| 5.9 도형 출력 검산 | [투영 평면·그래프 예제](Preview2/README.md) · [타일 검사기](Preview2/validate_tiles.py) | 면적의 합, 서로 겹친 면적, 빈 곳과 외부로 나간 곳을 각각 구한다. |
| 생산자·소비자 그래프와 확률 문법 | [GrammarExchange](GrammarExchange/README.md) | 건물 폭 하나를 바꾸거나 필수 모듈을 넣을 수 없는 폭으로 줄여 소비자가 실제로 무엇을 갱신하는지 본다. |
| 지형 재투영과 회전 보존 | [FinalProjection](FinalProjection/README.md) | GPU로 재투영한 점 99개의 방향을 CPU 쿼터니언 기준과 대조한다. |
| 5.9 NavMesh 샘플러 | [연결 통로와 층간 경계](Preview2/NavMeshSampler.md) | 연결 여유 1cm 차이로 두 입구의 섬 판정이 바뀌는 조건과 수직 허용값의 의미를 확인한다. |
| 5.9 마스크 텍스처 배열·밉 | [readback 픽셀 대조](Preview2/TextureReadback.md) | Epic의 5.9 픽셀 셰이더를 직접 실행해 아틀라스, 슬라이스, 밉을 검산한다. |
| 5.9 지형 단면 선택 | [Mesh Terrain Section](Preview2/SectionSelection.md) | 면적·부피의 차이와 에디터 프리뷰·게임 월드의 빌드 변형 필터를 소스에서 비교한다. |
| 5.9 지형 식생 종류 | [Landscape Grass Types](Preview2/LandscapeGrass.md) | 두 랜드스케이프가 같은 이름에 다른 풀을 선언할 때 반환되는 에셋 경로를 소스에서 추적한다. |
| GPU 가중치 메시 배치 | [GPUWeightedSpawning](GPUWeightedSpawning/README.md) | 그래프에서 1,024점이 반환돼도 실제 화면에는 560개만 보이는 조건을 재현한다. |
| 스플라인 내부 밀도와 계산 중복 | [InteriorFalloff](InteriorFalloff/README.md) | 최종 식생 3,743점의 좌표를 유지하면서 Voronoi 계산을 64회에서 1회로 줄인 과정을 Unreal Insights에서 확인한다. |
| 바이옴 우선순위와 장식 밀도 | [BiomePriority](BiomePriority/README.md) | 습지 장식을 6개에서 4개로 줄일 때, 연속 영역을 제외한 숲과 장식 점만 제외한 숲의 변화를 비교한다. |
| 런타임 생성 소스 두 개 | [MultiSource](MultiSource/README.md) | 겹치는 8m 셀의 소유권과 생성 반경 밖에 남은 32m 셀을 실제 좌표로 확인한다. |
| 복층 NavMesh의 실제 연결성 | [NavMeshTerraces](NavMeshTerraces/README.md) | 지상과 데크의 마지막 좌표가 같아 보여도 경로가 부분 경로로 끝날 수 있는 조건을 조사한다. |
| 5.9 분해점으로 실제 메시 배치 | [TileKit](TileKit/README.md) | 같은 300m² 바닥이 3개 또는 30개 메시로 나뉜다. 실제 메시 면을 복원해 피벗과 틈을 확인한다. |
| 오목한 중정의 담장과 식재 | [CourtyardGarden](CourtyardGarden/README.md) | 꼭짓점 하나를 옮겨 담장 길이, 관목·나무 수, 벽과의 거리를 함께 갱신한다. |
| 레이캐스트의 법선과 UV | [GPU 충돌 결과의 좌표계](Preview2/RayHitFields.md) | 원본 5.9 셰이더 수식을 실행해 비균일·반사 스케일에서 경사 판정이 달라지는 이유를 확인한다. |
| 큰 에이전트의 배치 가능 영역 | [Recast 삼각형과 NavIslandID](NavMeshTerraces/CrowdClearance.md) | 레벨에 저장된 20개 삼각형을 복원해 원래 섬 하나가 반지름 판정 후 두 영역으로 갈라지는 조건을 찾는다. |
| 밀도 마스크의 감마와 임계값 | [마스크 색 공간](Preview2/MaskColorSpace.md) | 같은 2×2 체크무늬를 평균냈을 때 127과 188이 나오는 경로를 비교한다. |
| 어셈블리의 시드 상속 | [SeedInheritance](SeedInheritance/README.md) | 16개 장식을 64곳에 복사해 GPU의 빈 칸이 컴포넌트 시드와 함께 어떻게 변하는지 측정한다. |
| 시카고 도시 제작 사례 | [City Sample의 필지 처리](CityBlocks/CitySample.md) | 설치된 예제의 PCG 볼륨 7개를 따라 지구, 필지, 지면, 건물이 무엇을 서로 참조하는지 확인한다. |
| 배포된 Biome Core 어셈블리 | [GPU Copy Points의 매칭 단위](BiomePriority/RuntimeAssembly.md) | 5.9 기본 그래프에서 32m 셀의 타깃과 복사할 소스가 어떤 키로 연결되는지 따라간다. |
| 교량 아래의 지상 필지 | [CityBlocks](CityBlocks/README.md) | 도로 태그를 분리한 뒤 면적 하한·상한과 실제 경계 오차를 측정한다. |
| 물리 충돌과 렌더 씬의 높이 | [RaycastDeck](RaycastDeck/README.md) | 357개 시작점에서 데크의 충돌·표시를 따로 바꾸고 원래 점의 색과 법선·UV를 대조한다. |
| 거리에 따른 시각 메시·충돌 교대 | [DistanceBands](DistanceBands/README.md) | 15m에서 표시 메시가 바뀌고, 같은 32m에서도 접근 방향에 따라 충돌 결과가 달라진다. |
| PCG 이벤트와 Niagara 입자 | [NiagaraChannel](NiagaraChannel/README.md) | 게임 조회가 0행이어도 입자 15개가 생기는 경우와 두 생산자가 쓴 12행에서 고유 번호 6개가 사라지는 경우를 비교한다. |

## 원 발표를 읽는 순서

- 서울 발표 13~15쪽은 모듈을 순서대로 배치하는 규칙, 확률 선택과 우선순위 선택을 같은 문법에서 조합한다. 폭이 서로 다른 모듈을 쓰면 선택 가능 여부가 남은 길이에 따라 달라진다. [공식 슬라이드 14쪽](https://epiclounge.co.kr/v3/unrealfest2026/replay_pdf/d1-t1-s2.pdf#page=14)
- 18~26쪽은 오프라인에서 무거운 공간 계산을 수행한 후 데이터를 다른 그래프에서 받는 구조다. 24쪽에서 메시별로 표면을 샘플링해 출력하고, 25쪽에서 64m 셀 경계를 기준으로 점을 자른 뒤 GPU에서 샘플을 복사한다. [생산자 그래프](https://epiclounge.co.kr/v3/unrealfest2026/replay_pdf/d1-t1-s2.pdf#page=24) · [소비자 그래프](https://epiclounge.co.kr/v3/unrealfest2026/replay_pdf/d1-t1-s2.pdf#page=25)
- 42~48쪽은 PCG에서 Niagara Data Channel에 위치를 쓰고 같은 영역의 시뮬레이션이 효과를 처리하는 방식이다. 필요한 시뮬레이션 수는 채널이 영역을 어떻게 나누는지에 따라 달라진다. [채널 흐름](https://epiclounge.co.kr/v3/unrealfest2026/replay_pdf/d1-t1-s2.pdf#page=46)
- 96~98쪽은 로컬 바이옴 출력을 태그와 함께 모은 다음 우선순위를 적용해 겹침을 제거하고 메시로 변환하는 과정을 설명한다. 같은 위치라도 어느 단계에서 필터를 적용하는지에 따라 결과가 달라진다. [바이옴 결합 순서](https://epiclounge.co.kr/v3/unrealfest2026/replay_pdf/d1-t1-s2.pdf#page=97)
- 넥슨게임즈의 Project DX 발표 39~52쪽은 셀별로 같은 계산이 반복되는 사례를 다룬다. 이 스터디의 InteriorFalloff 레벨에서는 같은 식생 좌표를 유지한 두 그래프를 Unreal Insights로 비교할 수 있다. [Project DX 발표 39쪽](https://files.epiclounge.co.kr/replay/2025/unrealfest/1395-1.pdf#page=39) · [로컬 프로파일 결과](InteriorFalloff/README.md)
- 스톡홀름 발표에서는 위쳐 4 기술 데모의 오프라인 구축과 플레이 중의 런타임 PCG를 함께 설명한다. 이 스터디의 속도, 반경, 인스턴스 수는 로컬 실습 레벨에서 측정한 값이다. [공식 발표 영상](https://www.youtube.com/watch?v=icIFFlOyob4)

## 버전과 측정 기록

5.9 기준은 Epic 소스의 `5.9.0-preview-2` 태그 `3d1e8f9`, 비교 태그는 `5.8.4-release`의 `82f8143`이다. 실험 입력, 호출, 좌표 관측 및 시각은 [검증 기록](../../records/verification/pcg-study-20261130/)에 있다. 5.9 노드의 소스를 읽은 결과, 로컬 에디터 관측, 별도로 작성한 수치 모형은 각각 해당 실습에 표시했다. [Epic 5.9 Preview 릴리스 노트](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-5-9-release-notes)

에디터에서 열어 보는 기본 그래프의 버전도 확인했다. PCG 플러그인 콘텐츠 패키지 1,300개 중 1,290개가 5.9 Preview 2와 같았고, 나머지 10개는 배포본을 직접 대조했다. [기본 에셋의 버전 차이](Preview2/StockPackages.md)

## 제작 도구 없이 다시 연 결과

정상 에디터를 종료한 뒤 같은 프로젝트에서 MCP와 제작 도구 플러그인 33개를 비활성 목록에 넣고 일반 Unreal Editor를 새로 실행했다. 평소에 활성화된 28개가 새 프로세스에서는 모두 꺼져 있었다. 스터디 패키지 76개에 포함된 레벨은 16개, PCG 그래프는 34개였다. 그래프 노드 설정 235개와 전이적으로 도달한 패키지 142개를 검사했다. 도구를 켰을 때와 껐을 때 에셋·노드 클래스·의존성 목록이 같았고, 제작 도구 모듈이나 콘텐츠에 대한 참조는 0건이었다.

- 경계 실습에서 기존 인스턴스를 모두 지우고 다시 생성했다. 순서대로 이은 경계 185개, 볼록 경계 255개, GPU 중정 300개였다. 중정 내부의 엄격한 공백 판정은 각각 0개와 70개였다.
- Niagara 전역 채널에 이벤트 200~205가 도착했고, 독립 PIE의 무발행·CPU 전용·게임 공개 조건에서 실제 입자는 각각 0·15·15개였다.
- 거리 교대 레벨의 자동 카메라가 X=−500cm에서 −4600cm까지 갔다가 되돌아왔다. 왕복 도중 가까운 위치에서 충돌이 생기고 먼 위치에서 사라지는 것을 다시 확인했다.

이 검증은 프로젝트에 설치된 UE 5.8.4의 일반 에디터 PIE에서 수행했다. PCG와 Niagara 사이에는 Epic의 `PCGNiagaraInterop` 플러그인을 사용한다. 5.9 에디터 전체 실행과 패키징은 검증 범위에 포함하지 않았다. [플러그인 비활성 PIE 기록](../../records/verification/pcg-study-20261130/disabled-editor-observation-1795993536316857400.json) · [에셋과 모듈 의존성](../../records/verification/pcg-study-20261130/study-dependencies-disabled.json)

## 큰 월드에서 GPU 조립물의 정밀도

1.25mm 간격으로 나열한 점 32개를 GPU에서 복사하면 원점에서 10km까지는 모두 구분됐다. 100km에서는 고유 위치가 5개, 1,000km에서는 1개였다. 셀 로컬 좌표로 GPU 계산을 끝내고 CPU에서 배정밀도 기준점을 더한 경로는 같은 범위에서 32개를 보존했다. 일반 ISM에서는 화면에 한 줄만 보이면서도 원래 중심 32곳의 충돌이 모두 남는 경우까지 확인했다. [월드 위치별 비교와 실습](Preview2/WorldPrecision.md)
