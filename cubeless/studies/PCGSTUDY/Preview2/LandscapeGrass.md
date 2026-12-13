# 지형 식생 마스크와 풀 종류 목록을 연결하기

스톡홀름의 위쳐 4 런타임 PCG 사례를 공부하면서, 지형에서 식생의 종류를 알아내는 단계와 각 위치에서 그 식생이 얼마나 자랄지 읽는 단계를 구분했다. 5.9 Preview 2의 `Get Landscape Grass Types`는 전자를 맡는다. 아래는 Epic의 해당 버전 소스를 확인한 결과다. [스톡홀름 발표](https://www.youtube.com/watch?v=icIFFlOyob4) · [5.9 노드 구현](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Source/PCG/Private/Elements/PCGGetLandscapeGrassTypes.cpp)

`Landscape` 핀에 연결한 랜드스케이프 데이터를 순회하면서, 로드된 프록시의 컴포넌트마다 `UpdateGrassTypes()`로 목록을 갱신한다. 이름이 비었거나 Grass Type 오브젝트가 없는 항목을 버린 뒤, 처음 본 **재질 쪽 이름**마다 한 행을 만든다. 출력은 하나의 Attribute Set이다. 기본 열은 이름 타입의 `GrassName`과 에셋 경로 타입의 `GrassType`이다. 이 두 열에는 위치·가중치·식생 인스턴스 수가 들어 있지 않다. [이름·에셋 유효성 검사](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Source/Runtime/Landscape/Private/LandscapeUtils.cpp) · [핀 속성과 캐시 정책](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Source/PCG/Public/Elements/PCGGetLandscapeGrassTypes.h)

| 입력 컴포넌트의 선언 예 | 노드에서 예측되는 결과 |
|---|---|
| A의 `Meadow → LGT_Grass`, B의 `Meadow → LGT_Fern` | 먼저 방문한 컴포넌트의 `Meadow` 한 행을 보존한다. |
| `Meadow → LGT_Grass`, `Verge → LGT_Grass` | 같은 에셋을 쓰더라도 두 이름이 서로 다르므로 두 행이 나온다. |
| 빈 이름 또는 빈 에셋 | 해당 선언을 건너뛴다. |
| 유효한 선언을 찾지 못함 | 두 속성을 만들고 실제 엔트리가 0개인 출력 데이터 하나를 내보내는 코드 경로가 있다. |

이 표는 입력 사례에 판정식을 적용한 예시다. 컴포넌트 열거 순서가 여러 번 같은지를 검증한 결과는 없다. 두 지역의 같은 이름이 서로 다른 풀을 가리킨다면, 지역마다 결과를 읽고 어느 쪽에서 얻은 경로인지 보존해야 한다.

`Get Landscape Grass Types`의 행 번호를 텍스처 배열의 슬라이스 번호로 바로 쓰면 순서에 따른 오류를 검출하기 어렵다. 직접 마스크를 베이크할 때 풀의 이름과 슬라이스 번호를 함께 기록하고, 읽을 때 이름으로 연결하면 한쪽 순서를 바꾸는 시험을 할 수 있다. 밉에서 가느다란 금지 구역이 사라지는 사례는 별도의 실제 픽셀 시험에 있다. [배열·마스크 실험](TextureReadback.md)

