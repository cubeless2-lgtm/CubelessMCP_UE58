# 영원의 하늘 · EternitySky

Asperitas 구름의 아랫면을 올려다보는 스카이돔이다. 넓게 접히는 구름 덩어리 위로 밝은 붓결이 굴곡을 따라 흘러간다. [RX 원화 자료](https://app.notion.com/p/nexoncompany/RX-423dadb56b2f8141926ddc6813a83559)

## 사용

[샘플 레벨](../../../Content/Study/EternitySky/L_EternitySky.umap)을 열고 플레이하면 흐름을 볼 수 있다. 다른 레벨에는 [BP_EternitySkyDome](../../../Content/Study/EternitySky/BP_EternitySkyDome.uasset)을 배치하고 카메라를 돔 안에 둔다. 돔은 반지름 약 2 km이며 충돌과 그림자는 꺼져 있다. 샘플 레벨에는 미리보기용 노출 설정이 있다.

[MI_EternitySky](../../../Content/Study/EternitySky/Materials/MI_EternitySky.uasset)에서 다음 값을 조절한다.

| 매개변수 | 기본값 | 효과 |
| --- | ---: | --- |
| Width | 2.0 | 밝은 구름 띠의 폭 |
| Spacing | 0.6 | 띠 사이의 간격 |
| Bend | 0.3 | 구름 띠가 휘는 정도 |
| Glow | 0.8 | 밝은 가장자리 주변에 빛이 퍼지는 정도 |
| Detail | 0.45 | 구름의 잔 붓결 강도 |
| Contrast | 1.05 | 명암 대비 |
| Speed | 2.4 | 구름이 흐르는 속도. 0으로 설정하면 정지한다. |
| Phase | 0 | 흐름의 시간 오프셋. Speed가 0일 때 정지 구도를 고를 수 있다. |
| Horizon | 1 | 하단 안개의 청회색 농도. 0이면 하단까지 밝은 지평선 색을 쓴다. |
| HorizonFadeDegrees | 36° | 구름이 하단 안개로 사라지는 각도 폭. 기본값에서는 수평선 위 12.6°에서 시작해 아래 23.4°에서 마무리되고, 안개색은 돔 바닥까지 서서히 어두워진다. |

## 제작과 이음새 처리

WebGL에서 사용하는 원화 아틀라스와 흐름 맵, 초기 구름 높이장, 노이즈를 로컬 `Sources/` 폴더에 보관했다. 텍스처를 선형 색으로 임포트하고, 원화와 흐름 맵의 가로 주소는 반복, 세로 주소는 대칭 반복으로 설정했다. 셰이더 코드는 [M_EternitySky](../../../Content/Study/EternitySky/Materials/M_EternitySky.uasset)의 Custom 노드에 들어 있다. 돔 액터는 엔진의 기본 구체에 이 머터리얼의 인스턴스를 적용한다.

원화 좌표를 흐름 맵으로 두 번 이동시키고 서로 다른 주기의 두 표본을 교차 혼합한다. 화면에 보이는 텍스처의 밉 레벨은 카메라 광선이 한 픽셀에서 차지하는 각도와 구면 투영의 배율로 계산한다. 경도가 한 바퀴를 돌거나 흐름의 위상이 초기화되는 순간에도 선명도가 이어진다. 천정에서는 구면 띠와 평면 투영을 부드럽게 섞는다.

Unreal 버전은 보조 구름층에 초기 높이장을 이동시키며 광선당 최대 16회 적분한다. WebGL은 높이장을 시간에 따라 다시 생성하고 최대 56회 적분한다. 두 버전은 같은 흐름 맵을 사용한다. Unreal의 `MI_EternitySky`는 `Painting`에 [Asperitas 텍스처](../../../Content/Study/EternitySky/Textures/T_EternityAsperitasPainting.uasset)를 사용한다. 이 오버라이드를 초기화하면 부모 머터리얼의 `T_EternityCloudPainting`으로 돌아간다.

<details>
<summary>Asperitas 원화 제작 프롬프트 (ImageGen)</summary>

Paint a single seamless 2:1 landscape texture of Asperitas cloud undersides for an Unreal Engine sky dome. Fill the frame with a continuous opaque cloud deck seen from underneath. Heavy, rounded hanging folds, asymmetric branching troughs, broad slate-blue shadows and soft pearl-gray light grazing the folds. Let several irregular currents meander horizontally at different scales, with finely brushed vapor following their contours. Painterly atmospheric realism, soft diffuse illumination, moderate contrast. Match the flow and luminance at the left and right edges for horizontal tiling. No horizon, land, ocean surface, breaking waves, isolated sun, blue-sky holes, text or borders.

</details>

## 검증

- UE 5.8.4에서 샘플 레벨을 다시 열고 PIE로 재생했다. 돔에 지정된 머터리얼, 고정 카메라에서의 구름 이동, 뒤쪽 경도를 바라본 화면을 확인했다. 머터리얼 재컴파일 오류는 0건이었다.
- WebGL에서 경도 경계의 양쪽과 천정을 확인했다. 같은 시간에 시선을 한 바퀴 돌려 찍은 세 쌍의 화면은 RGB 채널당 최대 1/255 차이였다. 명시적 밉 레벨 확장을 끈 브라우저 경로도 그리기 오류 없이 표시됐다.
- 스터디 에셋 8개의 패키지 참조를 확인했다. 폴더 밖 참조는 엔진 기본 구체와 NavigationSystem이었다. 로컬 검증 자료는 `Saved/EternitySkyQA`에 있다. 모바일 기기 성능과 패키징은 검증 범위 밖이다.
