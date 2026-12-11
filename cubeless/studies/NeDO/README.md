# Dryad 스켈레탈 치마 데모

[8초 걷기 영상 (MP4)](Dryad_Skeletal_Skirt.mp4)

1. Windows에서 UE 5.8과 Unreal C++ 빌드 도구를 설치한 뒤, 저장소의 `UnrealMCP5_8_3.uproject`를 엽니다. 처음 열 때 에디터가 프로젝트 모듈 빌드를 요청하면 빌드합니다.
2. 콘텐츠 브라우저에서 `/Game/ThirdPerson/NeDO/L_DryadGarment` 맵을 열고 **플레이**를 누릅니다. 카메라 앞에서 Dryad가 걷기 동작을 반복합니다.
3. `BP_NeDODryad`의 `NeDOSkirt` 컴포넌트에서 `Iterations`를 조절할 수 있습니다. 저장된 예시는 3회입니다. `DA_DryadSkirt`는 Manny용 `SK_Skirt`의 본 가중치와 시뮬레이션 대상 섹션을 담습니다.

### 측정한 GPU 비용

RTX 5060 Laptop GPU에서 Win64 Development 패키지를 DX12 SM6, 1280×720으로 실행했습니다. 아래 값은 같은 걷기 장면에서 설정마다 두 번 실행해 얻은 400프레임의 중앙값입니다.

| 설정 | 솔버 | 전체 GPU 프레임 |
|---|---:|---:|
| 기본 스키닝 | — | 6.10 ms |
| NeDO 1회 | 1.08 ms | 7.61 ms |
| NeDO 2회 | 1.85 ms | 8.32 ms |
| NeDO 3회 | 2.63 ms | 9.14 ms |
