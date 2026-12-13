# 대규모 월드에서 GPU Copy Points가 보존하는 간격

서울 언리얼 페스트에서는 셀 단위로 준비한 조각을 GPU에서 여러 위치에 복사한다. 점의 수와 시드가 모두 보존돼도 이웃 점들의 좌표가 서로 달라야 촘촘한 어셈블리를 복원할 수 있다. 같은 길이의 점 배열을 월드 원점에서 점점 먼 위치에 놓고, X좌표의 고유 개수를 검사한다. [서울 발표의 GPU 복사 그래프 25쪽](https://epiclounge.co.kr/v3/unrealfest2026/replay_pdf/d1-t1-s2.pdf#page=25) · [Epic의 큰 월드 좌표와 상대 좌표 설명](https://dev.epicgames.com/documentation/unreal-engine/large-world-coordinates-rendering-in-unreal-engine-5?lang=en-US)

5.9 Preview 2의 PCG 패커는 CPU 점의 `FTransform`에서 위치를 읽은 뒤 X·Y·Z를 각각 단정도 `float`로 변환해 전송한다. GPU 데이터 인터페이스는 이 위치를 `float3`로 읽고, Copy Points 셰이더도 타깃 위치에 소스 변위를 단정도로 더한다. 세 파일 모두 줄바꿈을 정규화한 뒤 설치된 5.8.4 파일 전체와 일치했다. 이 비교는 PCG 점의 해당 경로를 대상으로 한다. 엔진의 다른 렌더링 기능에는 큰 월드 좌표용 표현이 별도로 있다. [5.9 PCG 패커](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Source/PCG/Private/Compute/Packing/PCGDataCollectionPacking.cpp#L722) · [5.9 Copy Points 셰이더](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Shaders/Private/Elements/PCGCopyPoints.usf#L68) · [세 파일의 버전 대조](../../../records/verification/pcg-study-20261130/world-precision-source.json)

`gpu_absolute`은 월드 좌표를 처음부터 GPU에 올린다. `gpu_world_add`는 작은 로컬 변위와 월드 기준점을 따로 올린 뒤 GPU에서 합친다. `gpu_local_cpu_world`는 로컬 값만 GPU에서 처리하고 내려받은 뒤 CPU에서 월드 기준점을 더한다. 비교 기준은 원래 배정밀도 위치와, 같은 입력을 IEEE 754 단정도로 반올림한 위치다. [에디터 실험 그래프 구성](world_precision_probe.py) · [독립 GPU 검산](world_precision59.py)


## 1.25mm 간격의 점 32개를 복사한 결과

한 번의 PIE마다 원점 11곳에 시드가 서로 다른 점을 32개씩 놓았다. 네 가지 좌표 경로를 각각 세 번 실행했다. GPU에 월드 좌표를 올리는 방법과 GPU에서 월드 기준점을 더하는 방법은 12회 실험 중 해당하는 여섯 번 모두 단정도 반올림 예측과 모든 좌표가 일치했다. CPU에서 배정밀도로 배치하거나 GPU에서 로컬 좌표만 처리한 뒤 CPU에서 월드 위치를 더하면 모든 위치에서 32개가 구분됐다. [12회 PIE의 점별 대조 결과](../../../records/verification/pcg-study-20261130/world-precision-matrix.json)

| X 기준점 | GPU 월드 좌표의 고유 위치 수 | 가장 큰 X 오차 |
|---|---:|---:|
| 0, 0.1, 1, 10km | 32 | 0cm |
| 50km | 9 | 0.25cm |
| 100km | 5 | 0.5cm |
| +167.77216km | 3 | 1cm |
| −167.77216km | 5 | 0.5cm |
| 500km | 2 | 2cm |
| 1,000km, 10,000km | 1 | 3.875cm |

![월드 위치와 합성 경로별로 남은 고유 X좌표 개수](WorldPrecision.png)

±167.77216km는 센티미터로 정확히 ±2²⁴이다. 배열은 항상 +X 방향으로 펼쳤다. 양의 기준점에서 다음 단정도 수까지는 2cm이고, 음의 기준점에서 0에 가까워지는 쪽의 간격은 1cm여서 두 결과가 다르다. 좌표가 겹친 뒤에도 시드와 점 개수는 정상으로 보인다. 섬세한 조립물을 검사할 때는 점 개수와 함께 이웃의 실제 좌표 간격도 비교할 필요가 있다.

RTX 5060 Laptop GPU에서 같은 5.9 셰이더의 위치 합성식을 별도로 실행했다. 원점 11곳, 입력 간격 5종, 좌표 경로 3종, 조합당 512점으로 총 84,480개 출력을 비교했다. 이 검산은 위치 연산을 대상으로 하며 에디터의 PCG 노드 실행 결과는 위 PIE 기록에서 확인할 수 있다. 로컬 공간에서 보존한 좌표라도 다시 단정도 절대 좌표 버퍼에 올리는 단계가 있으면 그 지점에서 같은 문제가 생긴다. [GPU 검산 원자료](../../../records/verification/pcg-study-20261130/world-precision-59-gpu.json)

## 두 번째 정밀도 경계는 ISM을 렌더링할 때 생긴다

같은 PIE 레벨에서 실제 PCG 점의 X좌표에 폭 0.05cm짜리 메시 32개를 놓았다. 월드 위치 5곳에서 배치 방식 4개를 비교했고, 새 PIE로 한 번 더 반복했다. 카메라는 5cm 너비를 512픽셀로 읽고, 화면 중앙선을 따라 분리된 띠의 수를 셌다. 아래 그림은 실제 캡처의 중앙 부분이다. [원본 PNG 20장](../../../records/verification/pcg-study-20261130/world-render-0/) · [두 번의 실측값](../../../records/verification/pcg-study-20261130/world-render-matrix.json)

![네 가지 좌표 경로의 실제 메시 캡처](WorldRender.png)

100km에서 CPU가 만든 점을 월드 원점에 있는 ISM에 넣은 경우, `GetInstanceTransform`으로 읽은 32개의 월드 위치는 모두 달랐는데 캡처에는 다섯 줄만 나왔다. 같은 CPU 점을 100km 위치의 ISM에 로컬 변위로 넣으면 32줄 모두 보였다. 반대로 PCG GPU 단계에서 이미 다섯 좌표로 줄어든 점은 셀 원점의 ISM에 넣어도 다섯 줄이었다. 1,000km와 10,000km에서도 GPU 로컬 좌표를 CPU에서 월드 위치로 합성한 뒤 가까운 ISM 원점에 상대 배치한 경우 32줄을 보존했다.

5.9 Preview 2의 일반 ISM은 인스턴스 변환을 렌더링용 갱신 목록으로 모은다. 배정밀도 행렬을 받는 `FRenderTransform` 생성자는 이동 성분을 세 개의 `float`로 변환한다. 이 변환과 인스턴스 갱신 파일은 설치된 5.8.4 파일과 줄 단위로 일치했다. 다른 씬 프록시 파일은 버전 간 변경점이 있으므로 5.9에서 최종 화면까지 같은지는 해당 에디터에서 별도로 확인해야 한다. [5.9 ISM 갱신 목록](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Source/Runtime/Engine/Private/InstancedStaticMesh/ISMInstanceUpdateChangeSet.cpp#L20) · [렌더 변환의 이동 성분](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Source/Runtime/RenderCore/Public/RenderTransform.h#L50) · [버전별 호출 위치](../../../records/verification/pcg-study-20261130/world-render-source.json)

### 월드 위치와 컴포넌트 원점을 따로 움직인 대조 실험

CPU에서 만든 같은 배열을 월드 원점, 100km, 10,000km에 놓았다. 각 배열을 기준으로 ISM의 원점만 옮겼다. 12.5cm 폭의 카메라에서 부품과 ISM 원점의 상대 거리가 0·10·50·100·+167.77216·−167.77216·500·1,000km일 때 보인 줄 수는 차례로 **32·32·9·5·3·5·2·1**이었다. 월드 위치 세 곳과 두 번의 PIE에서 같은 수를 얻었다. 500km 조건은 캡처 폭 5cm에서 한 줄이 화면 밖으로 나갔고, 12.5cm로 넓히자 두 줄이 확인됐다. [원점 이동과 좁은 캡처](../../../records/verification/pcg-study-20261130/world-render-anchor-matrix.json) · [넓은 캡처](../../../records/verification/pcg-study-20261130/world-render-anchor-wide-physics-matrix.json)

각 부품 중심과 부품 사이의 중간 위치에 세로 광선을 한 번씩 쐈다. 반복을 포함한 88개 배치에서 광선 5,632개를 검사했다. CPU 점을 월드 원점 ISM에 넣은 1,000km 조건에서는 화면에 한 줄만 보였어도 32개 중심에서 각각 다른 인스턴스에 맞았고, 사이의 32개 광선은 전부 빗나갔다. PCG GPU 단계에서 좌표가 이미 한 개로 겹친 조건은 원래 중심 32곳 가운데 한 곳에서만 충돌했다. 100km의 GPU 절대 좌표가 만든 다섯 위치는 0·1·2·3·4cm였는데, 원래 중심의 범위가 0~3.875cm여서 이 검사의 중심 광선은 네 곳만 맞혔다. [광선별 인스턴스 번호](../../../records/verification/pcg-study-20261130/world-render-wide-physics-matrix.json) · [반복 일치와 캡처 폭 검산](../../../records/verification/pcg-study-20261130/world-render-audit.json)

![1,000km에서 화면과 중심 충돌의 차이](WorldPhysics.png)

직접 재현하려면 거리 교대 레벨을 먼저 열고 이 폴더의 `run_precision_render.py --wide --physics`를 실행한다. `--anchor-sweep`를 추가하면 ISM의 원점만 바꾸는 대조 실험을 실행한다. 원점별 PCG 출력은 먼저 `run_world_precision.py`로 생성할 수 있다. 이 스크립트는 Niagara 채널 실습 레벨에서 임시 그래프를 만든다. 렌더링 실험으로 돌아올 때는 다시 거리 교대 레벨을 연다.

### Nanite에서 부품이 아예 보이지 않는 경우

같은 좌표 실험을 Nanite 메시로 바꿨더니 첫 캡처의 모든 픽셀이 검정이었다. 원점에서 0.05cm 폭의 가는 막대부터 한 변 100cm의 큐브까지 다섯 형상을 놓고 직교·원근 카메라로 각각 두 번 찍었다. 일반 메시에서는 20장 모두 형상이 보였다. Nanite로 바꾼 뒤 원래 머티리얼을 유지하면 20장 모두 배경만 나왔고, 종료 컬링 거리를 0에서 15m로 바꿔도 같았다. 에디터 로그에는 원래 머티리얼 `M_Ordered`의 Nanite 사용 플래그가 빠졌다는 경고가 있었다.

Nanite 사용 플래그가 켜져 있고 표면이 있으면 녹색을 출력하는 `M_BandFadeReadout`으로 교체했더니 20장 모두 형상이 보였다. 이 머티리얼로 원점 실험까지 다시 실행하자 40개 표본에서 일반 ISM과 보이는 줄 수가 모두 일치했다. Nanite와 대체 메시를 함께 끄면 같은 40개 표본에서 표면 픽셀이 0이었다. 머티리얼 교체는 셰이더 출력도 바꾸므로, 이 비교만으로 두 머티리얼 사이의 모든 차이를 한 가지 플래그에 귀속시킬 수는 없다. [형상·투영·머티리얼 대조 기록](../../../records/verification/pcg-study-20261130/world-render-nanite-controls.json) · [Nanite 켜짐과 실제 좌표별 결과](../../../records/verification/pcg-study-20261130/world-render-wide-physics-fade-nanite-on-matrix.json)

녹색 채널이 20을 넘는 픽셀만 골라 일반 ISM과 Nanite의 실루엣도 비교했다. 512×512 캡처 40쌍에서 서로 다른 픽셀은 0개였다. 두 머티리얼은 색을 다르게 출력하므로 여기서 비교한 대상은 표면이 차지한 픽셀 위치다. [표본별 픽셀 수와 교집합 비율](../../../records/verification/pcg-study-20261130/world-render-nanite-silhouette.json)
