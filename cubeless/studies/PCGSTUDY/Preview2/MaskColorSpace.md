# 밀도 마스크와 색상 텍스처를 같은 방식으로 평균내면 생기는 차이

0과 255가 두 개씩 있는 2×2 체크무늬를 1×1로 줄였다. 5.9 Preview 2의 원본 다운샘플 픽셀 셰이더를 RTX 5060 Laptop GPU에서 실행했을 때, 선형 8비트 데이터로 읽고 쓴 빨간 채널은 **127**, 같은 바이트를 sRGB 색상 뷰로 읽고 쓴 대조군은 **188**이었다. 식생을 배치하는 임계값이 160이면 두 결과가 서로 다른 결정을 내린다. [5.9 셰이더](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Shaders/Private/PCGTexureDownsample.usf)

![모든 8비트 입력 쌍에서 측정한 평균과 임계값 경계](MaskThreshold.png)

## 어떤 경로를 비교했나

태그의 `PCGDownsampleTexture.cpp`는 출력 텍스처를 만들 때 입력의 픽셀 형식을 복사하고 ShaderResource·UAV·RenderTargetable·TargetArraySlicesIndependently 플래그를 명시한다. 이 목록에 sRGB 플래그는 없다. 뒤에서 호출하는 렌더러는 출력 텍스처에 `TexCreate_SRGB`가 있는지 보고 셰이더 조합을 고른다. 소스 텍스처의 임포트 체크박스만 보고 이 노드가 사용할 텍스처 뷰를 단정할 수 없다. [노드의 출력 리소스 생성](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Source/PCG/Private/Elements/PCGDownsampleTexture.cpp) · [렌더러의 조합 선택](https://github.com/EpicGames/UnrealEngine/blob/3d1e8f9edfce2c8a8c397e448aa82c0e0858146a/Engine/Plugins/PCG/Source/PCGCompute/Private/PCGTextureDownsample.cpp)

두 실험 모두 원본 셰이더의 비-sRGB 조합을 사용했다. 선형 데이터에서는 RGBA8 UNORM을 쓰고, 대조군에서는 SRV가 RGB를 선형 광량으로 디코딩하고 RTV가 sRGB로 인코딩하도록 지정했다. 알파에는 색상 전달함수를 적용하지 않는다. 5.9 에디터의 텍스처 임포트부터 렌더 그래프까지 실행한 결과는 아니다. 판정은 저장된 8비트 코드를 기준으로 했다. [재현 코드](mask_color_space.py)

| RTX에서 비교한 조건 | 실측 |
|---|---:|
| A·B 입력 코드 조합 수 | 65,536 |
| Average의 빨간 채널 코드가 달랐던 조합 | 60,648 |
| Average에서 임계값 160의 판정이 달랐던 조합 | 8,462 (12.91%) |
| Min / Max에서 같은 판정이 달랐던 조합 | 0 / 0 |
| Sum에서 같은 판정이 달랐던 조합 | 7,520 |
| Average의 빨간 채널 최대 코드 차이 / 알파 최대 차이 | 61 / 1 |

WARP에서는 같은 평균·임계값에서 8,468개가 달랐다. 기하학적 평균 127.5처럼 양자화 경계에 놓인 입력은 장치와 뷰에 따라 한 단계 차이 날 수 있다. 흑백 예에서 관측한 61단계 차이는 이 반올림 차이보다 훨씬 크다. 위 백분율은 가능한 정수 코드쌍을 하나씩 사용한 결과다. 실제 아트 마스크에서 얼마나 많은 식생이 옮겨지는지는 그 텍스처의 값 분포를 따로 읽어야 한다. [GPU 원자료](../../../records/verification/pcg-study-20261130/mask-colour-space-hardware.json) · [WARP 원자료](../../../records/verification/pcg-study-20261130/mask-colour-space-warp.json)
