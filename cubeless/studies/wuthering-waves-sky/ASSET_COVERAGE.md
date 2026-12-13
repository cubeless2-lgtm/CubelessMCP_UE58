# 원본 에셋 확보 및 변환 범위

2026-12-11 설치본에서 읽은 자료와 현재 프로젝트의 import 기록을 기준으로 작성했다. 여기서 ‘확보’는 원본 패키지의 직렬화 데이터·픽셀·메시를 읽고 변환한 상태를 뜻한다. 원본 게임과 동일한 셰이더 및 모든 지역의 최종 화면을 재현했다는 뜻은 아니다.

## 입력과 도구

- 원본: `D:/Game/Wuthering Waves Game`의 콘텐츠 PAK 83개. 원본 파일을 수정하거나 게임을 실행하지 않았다.
- 출력: [WutheringSkyTools](D:/ReverseEngine/WutheringSkyTools/README.md). 격리한 .NET SDK 10.0.405와 CUE4Parse/CUE4Parse-Conversion `1.2.2.202611`, `GAME_WutheringWaves` 프로파일을 사용했다. 전역 PATH를 변경하지 않았다.
- 공개 파일 형식 프로파일: [wuwa-keys](https://github.com/yarik0chka/wuwa-keys). PAK 헤더 GUID와 일치하는 공개 프로파일만 사용했다. 로컬 메모리·계정 인증정보를 조사하지 않았다. 출처와 해시는 [public-profile-source.json](D:/ReverseEngine/WutheringSkyTools/public-profile-source.json)에 기록했다.
- 대상: `D:/Git/CubelessMCP_UE58/UnrealMCP5_8_3.uproject`, UE `5.8.4-58902052+++UE5+Release-5.8`. 프로젝트 에셋은 `/Game/Study/WutheringWavesSky/Source` 및 `SourceMeshes` 아래에 있다.

## 범위와 실제 수량

| 항목 | 확인한 범위 | 근거 |
| --- | --- | --- |
| PAK 목록 | 83개 마운트 및 목록 확보 | `content-pak-public-profile.json` |
| 이름 기반 하늘 후보 | 7,195개 | `sky-path-candidates.json`; 이름 후보이며 모두 하늘 에셋으로 확정한 수량이 아님 |
| 고유 UObject JSON 패키지 | 973개 | `owned-extraction-summary.json`의 `assetJsonFiles` |
| 실제 `PD_CloudPrefab_C` 프리셋 | 149개 | `cloud-prefab-catalog.json`; CDO 제외 |
| 프리셋 참조 추적 | game package 563개, 추출 가능한 누락 0개 | `cloud-recursive-reference-status.json`; 직렬화된 ObjectPath/AssetPathName 기준 |
| Texture2D | 351개 PNG 확보 | `decoded-texture-types.json`, `texture2d-import-properties.json` |
| TextureCube | 9개 DDS 확보 및 import·저장 | `dimensional-textures/manifest.json`, 프로젝트 dimensional-import 기록 |
| VolumeTexture | 14개 DDS 및 14개 atlas PNG 확보, DDS import·저장 | 동일 manifest 및 import 기록 |
| StaticMesh | 36개 GLB export 성공 및 import·저장 | `mesh-export-index.json`, 프로젝트 imported-meshes 기록 |
| 기타 텍스처형 | CurveLinearColorAtlas 3개, TextureRenderTarget2D 1개 | 타입을 일반 Texture2D로 합산하지 않음 |
| 날씨 설정 | DB 75행 중 유효 DA 경로 74개 확보 | `wuthering-sky-20261211-weather-manifest.json`; ID8002의 경로 `1`은 에셋 경로가 아님 |

Texture2D import 기록은 초기 107개와 추가 244개로 총 351개 저장을 확인했다. 마지막 `T_Cloud_SDF`는 초기 G8 변환 누락을 재추출한 뒤 import·저장했다. [마지막 실행 기록](../../records/verification/wuthering-sky-20261211-texture-delta-7.json)을 보존한다.

### 독립적인 import 설정 검토

원본 명시 속성, import manifest 및 실행 스크립트를 읽기 전용으로 대조했다. [전체 351개 검토 결과](../../records/verification/wuthering-sky-20261211-texture-settings-audit.json)는 실제 Editor 속성 readback과 구분한다.

- 초기 107개 중 원본에 명시된 SRGB 60개와 CompressionSettings 76개는 import manifest 값과 모두 일치한다. 원본에 없는 값은 추정/default에 해당하며 원본 native 기본값이 확인된 것은 아니다.
- 초기 importer는 AddressX/AddressY를 적용하지 않았다. 원본이 두 축 모두 TA_Clamp인 `T_skybox_01_top`, `01286-1233416283-nebula`, `T_Moon_02` 세 개에서 명시값 적용 누락을 찾았다. 추가 244개에는 명시된 address 속성이 없다.
- 두 importer는 명시된 LODGroup 307개, NeverStream 5개, Filter 1개도 적용하지 않았다. Filter 해당 에셋은 `T_Foliage_Noise_Mip`의 `TF_Trilinear`이다.
- 후속 Editor 보정은 원본 명시값과 현재 속성을 비교하여 304개 텍스처를 변경·저장했다. enum 매핑 누락은 0개였다. 따라서 위의 적용 누락은 현재 보정 완료 상태이며 초기 진단 기록을 보존한다. [실행 증거](../../records/verification/wuthering-sky-20261211-texture-settings.json), [개별 변경·저장 결과](../../records/operations/wuthering-sky-20261211/texture-settings-reconciled.json). 보정 스크립트의 값 비교·설정·저장은 확인했으나 별도 저장 후 전체 속성 readback은 이 문서 작성자가 수행하지 않았다.
- CompressionSettings enum 탐색은 이름이 없으면 조용히 건너뛴다. 소스/manifest의 값 일치는 최종 적용된 UE enum을 읽은 증거가 아니므로 전체 속성 readback을 수행하기 전에는 설정 완전 일치를 주장하지 않는다.

## 픽셀과 정밀도

PNG는 원본 cooked 텍스처를 디코딩한 픽셀을 보존한다. BC1/BC3/BC7 등의 원래 압축 전 제작 이미지가 복구된 것은 아니다. 원본 cooked 압축 블록은 별도로 보존한 raw `.uasset`·`.uexp`·`.ubulk`에 남는다. 명시된 SRGB·CompressionSettings 등을 [texture2d-import-properties.json](D:/ReverseEngine/WutheringSkyTools/texture2d-import-properties.json)에 기록했으며, 직렬화되지 않은 속성을 확인된 기본값으로 간주하지 않았다.

마지막 `T_Cloud_SDF`는 `PF_G8`, 256×256, `SRGB=false`, `TC_Grayscale`이다. [sdf-g8-manifest.json](D:/ReverseEngine/WutheringSkyTools/sdf-g8-manifest.json)에 재추출 경로가 있다. HDR 문제는 아니었으며 현재 G8 decoder로 정상 PNG를 생성했다.

큐브맵 9개 중 6개는 RGBA16F DDS로 저장했다. `T_cubemap_01_CUBE`의 최대값 1417.0, `T_cubemap_02_CUBE`의 407.75 등 HDR 값을 8bit로 잘라내지 않았다. 모든 float sample의 NaN/Inf 수는 0이며 Cube 9개 모두 원본에 `SRGB=false`가 명시되어 있다. 나머지 큐브맵과 모든 volume은 디코딩된 RGBA8/BGRA8 DDS이다.

DDS는 최고 사용 가능 mip 하나의 픽셀을 그대로 담는다. 23개 모두 payload 바이트 및 SHA256을 검증했다. Volume atlas는 원본 slice 순서를 `z = tile_y * columns + tile_x`로 배치하며, 14개 atlas의 모든 타일을 PNG 왕복 후 디코딩 픽셀과 대조했다. DDS/atlas 생성 시 회전·반전·리샘플링을 하지 않았다. 하위 원본 mip 체인은 내보내지 않았고, 원본 게임 화면과 큐브 face 방향의 시각적 비교는 수행하지 않았다.

설치된 UE 소스의 `EditorFactories.cpp:3289`에서 DDS→TextureCube/VolumeTexture 생성을, `DDSFile.cpp:1292`에서 RGBA16F 지원을 확인했다. 이후 프로젝트의 실제 Editor에서 23개를 올바른 UE 클래스로 import하고 저장했다. [실행 기록](../../records/verification/wuthering-sky-20261211-dimensional-import.json)과 [개별 저장 결과](../../records/operations/wuthering-sky-20261211/imported-textures-delta-dimensional.json)를 보존한다.

## 메시 좌표와 UV

GLB의 좌표는 `glTF XYZ = source XZY / 100`이며 노드 transform은 없다. 원본 UE cm와 GLB m의 대응을 `CloudTop`, `CloudBigShape`, `CloudCover`에서 실제 BIN POSITION과 원본 bounds로 비교했다. 오차는 각각 약 0.0000365 / 0.0000163 / 0.0000275 cm였다. 원본 UV 채널은 각각 3 / 1 / 2개이며 exporter가 추가한 빈 채널과 구분했다. CloudCover UV0의 V는 1.998738, UV1의 U는 1.999400까지 있어 0~1로 clamp하면 원본 의미가 달라진다. 자세한 통계는 [glb-bounds-uv-verification.json](D:/ReverseEngine/WutheringSkyTools/glb-bounds-uv-verification.json)에 있다.

GLB import가 만든 임시 기본 머티리얼 인스턴스는 복구한 원본 머티리얼이 아니다. import 결과의 객체 수 72개에는 메시 36개와 이러한 부속 객체가 함께 포함되어 있어 메시 수로 합산하지 않는다.

## 복구하지 못한 정보와 판정 한계

- 조사한 cooked Material에는 CachedExpressionData와 파라미터·참조가 남았지만 원본 MaterialExpression 그래프가 남아 있지 않았다. 새 stock 머티리얼은 원본 입력을 사용하는 재작성이며 원본 셰이더 복원과 구분한다.
- `PD_CloudPrefab_C`의 부모는 `/Script/KuroRenderingRuntimeBPPlugin.KuroPDCloudPrefab`이다. CDO에서 확인한 PrefebBP, CloudBigShape.Mesh, CloudAnomalies.Mesh 외의 생략된 native 구조체 기본값은 복구하지 못했다. 참조 누락 0개가 native 기본값 완전 복구를 뜻하지 않는다.
- 149개는 실제로 확인한 cloud prefab 집합이다. 모든 게임 지역·퀘스트·Niagara·후처리·동적 연출 전체를 포괄한다는 판정은 하지 않았다.
- import·저장 성공은 원본과의 화면 동등성, 에셋별 reload, cook/package 및 MCP 없는 독립 실행을 증명하지 않는다. 이러한 검증은 별도 기록과 구분한다.
- 도구의 float cube `texture-decode-failed` 로그는 기존 PNG 출력 경로의 포맷 제한이다. 후속 `.pixels.bin` 및 DDS 생성·import는 성공했으며 실패 기록을 삭제하지 않았다.

## 149개 재작성 프리셋의 최종 독립 집계

[독립 검토 기록](../../records/verification/wuthering-sky-20261211-preset-weather-independent-review.json)은 생성 스크립트와 완료 receipt를 읽기 전용으로 검토한 결과다. 검토자는 Editor를 호출하지 않았다. 실제 `PD_CloudPrefab_C` catalog의 이름 집합과 생성 결과가 일치하며 빠진 이름이나 추가 이름은 없다.

| 항목 | 최종 수량·상태 |
| --- | --- |
| 프리셋 Blueprint | 149개 모두 `compiled_saved` |
| 검토한 layer 정의 | 745개 |
| 원본 component 부재로 geometry를 만들지 않은 정의 | 91개 |
| 생성한 StaticMeshComponent | 654개, 이 중 표시하도록 설정된 component 256개 |
| 저장한 프리셋 MaterialInstance | 651개 |
| 파라미터 할당 readback | 10,678건, 불일치 0건 |

원본에 명시된 `MilkWayTex=None`은 재작성에서 Engine Black을 연결하여 임의의 기본 이미지를 억제했다. 원본 null은 metadata에 남으며 원본 native fallback이 Black이었다는 뜻은 아니다. 지원하지 않는 원본 파라미터는 receipt의 `unsupported_source_parameters`에 남는다. 전체 파라미터 의미와 원본 셰이더를 모두 구현했다고 해석하지 않는다.

SkyBackground·CloudLayer와 나머지 7개 surface master의 `Hour`, `AutoTime`, `DaySeconds`는 모두 글로벌 MPC에 연결되었다. [추가 7개 연결 실행 기록](../../records/verification/wuthering-sky-20261211-global-time-families.json)에서 모두 저장됨을 확인했다. MI에 남은 로컬 TimeOfDay=9/AutoTime=0 값은 이 연결을 덮어쓰지 않는다. 초기 독립 검토에서 지적한 글로벌 시간 연결 범위는 후속 보정 완료 상태다.

날씨 컨트롤러는 BeginPlay에서 선택한 두 프리셋을 생성하고 10/1/0초의 메시 opacity 전환을 수행하도록 작성했다. 생성 후 class 선택을 바꿔 자동 재생성하거나, VolumeTexture 기반 구름·안개·광원의 상태까지 보간하는 기능은 이 컨트롤러에 없다. source color texture가 linear-color 기본 parameter를 대체하는 사례는 존재하나 현재 수집된 MI 컴파일 경고는 없으며, 대표 화면의 시각 검증과 구분한다. Blueprint 컴파일·저장 및 파라미터 readback은 실제 PIE 전환 결과를 대신하지 않는다.

## 재현 절차

1. 원본 인벤토리에서 대상 package와 PAK를 selection JSON으로 지정한다.
2. 격리한 dotnet으로 `PakInventory.dll extract <selection.json> public-wuwa-keys.json <새 출력 폴더>`를 실행한다. 원본은 읽기만 하고 결과는 도구 폴더에 저장한다.
3. `merge_source_index.py`로 중복 package를 제거한 인덱스를 갱신한다. 실행 횟수별 중복 export 수를 고유 에셋 수로 사용하지 않는다.
4. `build_dimensional_dds.py`로 Cube/Volume DDS와 volume atlas 및 검증 manifest를 만든다.
5. Editor 소유 작업자가 해당 프로젝트에 import·속성 적용·저장하고 개별 결과를 `cubeless/records`에 남긴다. 이 문서 작성 및 원본 변환 담당은 Editor를 호출하지 않았다.
