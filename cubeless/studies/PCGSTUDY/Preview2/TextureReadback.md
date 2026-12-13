# GPU의 바이옴 마스크를 CPU로 읽을 때 슬라이스와 밉을 보존하기

서울 발표는 GPU 노드를 연속해서 배치하고 전송 경계를 줄이는 방법을 제안한다. CPU가 마스크를 꼭 읽어야 한다면, 여러 장의 지형 마스크가 어느 슬라이스에서 왔는지와 밉의 값이 보존되는지도 확인해야 한다. 이 실습에서는 Epic의 **5.9 Preview 2 픽셀 셰이더 진입점을 직접 컴파일하고 실행**해 이 경계를 검사했다. [서울 발표 65쪽](https://epiclounge.co.kr/v3/unrealfest2026/replay_pdf/d1-t1-s2.pdf#page=65) · [Epic GPU PCG 문서](https://dev.epicgames.com/documentation/unreal-engine/using-pcg-with-gpu-processing-in-unreal-engine)

## 버전과 실행 환경

공식 태그 `5.9.0-preview-2`의 Git blob ID를 확인한 세 파일을 사용했다. 시험한 선형 색상 조합에는 엔진 공용 선언이 필요 없어 공용 헤더 include만 제거했다. 픽셀 셰이더 함수 본문은 그대로 두었다. 오프스크린 D3D11 장치에 소스 텍스처와 렌더 타깃을 만든 뒤, 그려진 픽셀을 스테이징 텍스처에서 읽어 NumPy 기준값과 비교했다. 아래의 첫 실측은 Windows 소프트웨어 래스터라이저 WARP에서 얻었다. OpenGL ES 3.1 단말 동작과 5.9 에디터의 렌더 그래프 연결은 별도 검증 대상이다. [실행 스크립트](texture_pass_trials.py) · [픽셀 패스 실행기](d3d11_pixels.py)

| 시험한 경로 | WARP 시험 수 | 기준과의 최대 차이 |
|---|---:|---:|
| R8 마스크를 서로 다른 아틀라스 위치에 읽기 | 1,536 | 0단계 / 255 |
| 배열의 지정한 슬라이스·밉·원점 오프셋을 복사 | 1,536 | 0 |
| 최소·최대·합으로 밉 축소 | 각각 1,024 | 0 |
| 선형 필터로 평균 밉 축소 | 1,024 | 0.001876 미만 |

홀수·짝수 해상도, 비정사각형 마스크, 여러 시드의 패턴을 포함한 총 7,168회 결과다. 평균의 기준은 출력 텍셀 중심에서 양선형 샘플을 계산한 값이다. 홀수 크기에서는 고정된 네 입력 텍셀의 단순 평균과 값이 달라질 수 있다. 합 모드는 1을 넘는 값도 표현할 수 있도록 부동소수점 타깃에 검증했다. [시험별 기록](../../../records/verification/pcg-study-20261130/texture-passes-warp.json)

## 한 줄짜리 금지선이 마지막 밉에도 남을까

같은 7,168개 시험을 NVIDIA GeForce RTX 5060 Laptop GPU에서도 실행했다. R8 아틀라스, 배열 슬라이스 복사, Min·Max·Sum은 모든 텍셀에서 기준과 일치했고 평균 밉의 최대 절대 차이는 0.004275 미만이었다. 아래의 연속 밉 마스크 예도 같은 최종 판정을 냈다. [하드웨어 픽셀 대조](../../../records/verification/pcg-study-20261130/texture-passes-hardware.json) · [연속 밉 대조](../../../records/verification/pcg-study-20261130/mip-chain-hardware.json)

한 장의 오른쪽 경계 열 전체 또는 오른쪽 아래 텍셀 하나만 1로 만든 뒤, 5.9 픽셀 셰이더를 원본 크기부터 1×1까지 연속 적용했다. 각 단계는 실제 렌더 타깃을 읽어 다음 단계의 입력으로 사용했다. 이 시험은 WARP의 선형 RGBA32F 텍스처를 사용했다. [연속 축소 시험](mip_chain.py) · [레벨별 기록](../../../records/verification/pcg-study-20261130/mip-chain-warp.json)

| 입력과 판정 | 1×1 최종 실측 | 해석 |
|---|---|---|
| 8×8의 오른쪽 경계, Max | 1 | 경계의 배치 금지 표시가 남았다. |
| 13×9의 오른쪽 경계, Max | 0 | 첫 6×4 축소에서 13번째 열과 9번째 행을 읽지 않았다. |
| 96×96 전체에 1, Sum | 4,096 | 원본 합은 9,216이다. 96→48→24→12→6→3→1 중 3→1에서 마지막 축의 한 칸씩을 제외했다. |
| 16×8 전체에 1, Min | 0 | 2×1→1×1 단계에서 존재하지 않는 두 번째 행을 Load할 때 관측한 0이 최소값에 들어갔다. |
| 96×96 오른쪽 경계를 128×128로 패딩, Max | 1 | 같은 입력에서 바깥을 중립값으로 채워 두 축 모두 끝까지 2로 나누면 금지선이 남았다. |

거친 밉을 읽어 “이 영역에는 배치 금지선이 전혀 없다”고 판정할 때 특히 중요한 차이다. 원본의 리덕션 범위와 패딩, 연산의 중립값까지 입력 계약에 포함해야 한다. 표의 결과는 단계별로 온전한 2×2 블록을 읽는 이 셰이더와 D3D11에서 측정했다. 에디터에서 모든 종류의 텍스처가 이 경로로 밉을 생성한다는 의미로 확대할 수 없다. [5.9 밉 크기 계산과 샘플러 설정](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Source/PCGCompute/Private/PCGTextureDownsample.cpp)

## 배열을 한 번에 읽는 과정

RTX에서 아틀라스 112개 조합을 재검사했을 때 원본과 일치한 텍셀은 222,009개였고, 실제 행 패딩이 있는 조합은 84개였다. 13×9 텍셀 7장의 아틀라스는 한 행의 내용이 624바이트였고 드라이버가 반환한 행 간격은 640바이트였다. [하드웨어 row pitch 기록](../../../records/verification/pcg-study-20261130/texture-atlas-hardware.json)

1. 5.9 구현은 읽을 슬라이스 수가 `N`일 때 열 수를 `ceil(sqrt(N))`, 행 수를 `ceil(N/열 수)`로 잡는다. 텍스처 배열 한 장의 폭·높이에 이 격자 크기를 곱한 2D 아틀라스를 만든다. 첫 슬라이스가 유효하고 남은 장수보다 많이 요청하면 사용 가능한 장수까지 줄인다.
2. 각 슬라이스는 셰이더 리소스 뷰 전체를 공유한다. 픽셀 셰이더가 현재 아틀라스 칸의 원점 오프셋을 빼서 UV를 복원하고, 인자로 전달받은 슬라이스를 읽는다. 이전 칸을 보존하면서 다음 칸에 그린다. [5.9 readback 구현](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Source/PCGCompute/Private/PCGTextureReadback.cpp)
3. CPU에서는 잠근 리소스의 실제 행 간격으로 주소를 계산하고, 결과를 `슬라이스 → Y → X` 순서로 재구성한다. 단위 테스트처럼 모든 행이 정확한 폭으로 맞아 보이는 환경만 사용하면 패딩 처리 실수를 발견하기 어렵다.
4. `UPCGTexture2DArrayData`는 CPU 색상 데이터가 준비됐을 때 `폭 × 높이 × 슬라이스 수`개의 점을 만든다. 모든 슬라이스는 같은 XY 평면에 놓이고 `ArraySlice` 정수 속성으로 구분한다. 기본 밀도는 1이고 색은 텍셀에서 읽으며, 시드는 X·Y·슬라이스에서 계산한다. 5.8.4의 같은 배열 데이터 변환 함수는 점을 할당하지 않은 채 결과를 반환한다. [5.9 배열 데이터 구현](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Source/PCG/Private/Data/PCGTexture2DArrayData.cpp)

슬라이스·행·열 번호를 서로 다른 색 채널에 넣고 HDR 채널에는 음수와 1 초과 값을 넣었다. 같은 타깃에 여러 장을 차례로 그리는 112개 조합에서 222,009개 텍셀이 원본과 일치했다. 마지막 행의 빈 칸이 최초 값으로 남는지도 확인했다. 이 WARP 실행에서는 행 패딩이 관측된 조합이 0개였다. [아틀라스 시험](array_atlas.py) · [조합별 크기와 실제 row pitch](../../../records/verification/pcg-study-20261130/texture-atlas-warp.json)

행 패딩을 넣은 대조군도 따로 만들었다. 13×9 텍셀 7장을 3×3칸에 놓으면 RGBA32F 한 행의 픽셀 데이터는 624바이트다. 행 간격을 768바이트로 만들어 읽었을 때 실제 간격을 사용하면 819개 텍셀이 모두 일치했다. 624바이트로 잘못 읽으면 780개가 달라졌다. 768바이트는 이 시험에 주입한 값이다.

Epic의 구현 주석은 ES 3.1의 R8 이미지 쓰기, 0 이외의 밉 레벨에 대한 UAV 바인딩, 단일 슬라이스 뷰 제약을 경로 변경의 근거로 든다. 이 실습의 Windows 픽셀 대조는 PCG 마스크 내용과 주소 계산을 검사한다. 모바일 기기에서의 지원 여부·속도·메모리 사용량은 측정하지 않았다. [픽셀 셰이더](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Shaders/Private/PCGTextureReadback.usf) · [밉 처리](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Source/PCGCompute/Private/PCGTextureDownsample.cpp)
