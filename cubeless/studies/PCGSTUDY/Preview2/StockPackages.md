# 5.9 Preview 2에서 달라진 기본 PCG 그래프 찾기

기본 예제를 열었을 때 어떤 내용을 5.9에서도 그대로 확인할 수 있을까? Epic의 5.8.4 Release와 5.9 Preview 2 배포 매니페스트에서 이름이 `PCG`로 시작하는 플러그인의 `Content` 아래에 있는 `.uasset`과 `.umap`을 비교했다. 전체 1,300개 중 **1,290개는 파일 내용이 동일했고 10개는 달랐다.** 이 범위에 추가되거나 빠진 경로는 없었다. 설치된 5.8.4 파일도 같은 방법으로 읽어 1,300개 모두 5.8.4 매니페스트와 대조했다. [두 태그와 패키지별 SHA-1](../../../records/verification/pcg-study-20261130/pcg-stock-assets.json) · [검사 코드](stock_assets.py)

| 기본 콘텐츠 | 조사한 패키지 | 바뀐 패키지 |
|---|---:|---:|
| PCG | 311 | 8 |
| PCGPrimitives | 483 | 0 |
| PCGBiomeCore 및 PCGBiomeSample | 364 | 0 |
| PCGPrimitives_MeshPartitionInterop | 120 | 1 |
| PCGToolset | 8 | 1 |
| PCGGeometryScriptInterop 및 PCGExternalDataInterop | 14 | 0 |

따라서 [시카고 도시 예제](../CityBlocks/CitySample.md)에서 읽은 일곱 그래프와 레벨, Biome Core의 전역·로컬·런타임 그래프는 이 5.9 태그가 배포하는 패키지와 바이트 단위로 같다. 실행은 엔진 코드, 플랫폼, 프로젝트 설정에 영향을 받으므로 같은 에셋에서도 버전을 바꾸면 결과가 달라질 수 있다. [Epic 5.9 배포 매니페스트](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Build/Commit.gitdeps.xml)

## 파일이 바뀌었는데도 핀 연결이 같은 사례

변경된 10개는 매니페스트에 지정된 Epic CDN의 압축 팩에서 읽었다. 압축 길이, 압축 해제한 팩의 길이와 해시, 파일 구간의 해시까지 확인한 뒤 로컬 에디터에 로드하지 않고 직렬화된 패키지를 판독했다. 9개는 PCG 그래프이고 하나는 도구용 블루프린트였다. 9개 그래프 모두 노드 수와 핀 연결 관계가 유지됐다. `PCG_ActorTagger_PreviewGraph`에서는 같은 설정 클래스의 Select 노드 하나가 저장된 이름을 바꿔, 양쪽 핀을 대조할 때 해당 이름을 대응시켰다. [에셋별 변경 기록](../../../records/verification/pcg-study-20261130/pcg-changed-packages.json) · [판독과 해시 검증](changed_packages.py)

`Get_MeshTerrain_CoreProcess`는 두 버전 모두 **13개 노드, 12개 연결**이다. 하지만 그래프의 기본 사용자 파라미터 `Channels`는 `[None]`에서 `[]`로 바뀌었다. 전자는 이름이 `None`인 원소 하나를 가진 배열이다. `Channels` 파라미터는 두 버전 모두 `MegaMeshQuery_1`의 `Channels` 핀에 직접 연결돼 있다.

5.9 소스에서 지형의 충돌 메타데이터를 만들 때는 요청 채널을 순회하고, 채널 값을 채울 때는 배열이 비어 있으면 UV 처리 결과를 반환한다. 실제 이름인 `Grass`나 `Wet`을 명시적으로 요청하는 경우와 기본값을 그대로 쓰는 경우를 따로 비교해야 한다. 위 검사는 저장된 기본값과 코드 경로를 확인했다. 지형을 로드해 계산한 픽셀 값이나 프레임 시간은 이 실험의 측정 대상에 포함하지 않았다. [채널 적용 코드](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/Experimental/PCGMeshPartitionInterop/Source/PCGMeshPartitionInterop/Private/Data/PCGMeshPartitionData.cpp) · [지형 단면 선택 실습](SectionSelection.md)

