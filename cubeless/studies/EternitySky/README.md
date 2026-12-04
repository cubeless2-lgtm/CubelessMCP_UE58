# 영원의 하늘 · EternitySky

Asperitas 구름의 아랫면을 올려다보는 스카이돔이다. 넓게 접히는 구름 덩어리 위로 밝은 붓결이 굴곡을 따라 흘러간다. [RX 원화 자료](https://app.notion.com/p/nexoncompany/RX-423dadb56b2f8141926ddc6813a83559)

## 사용

[샘플 레벨](../../../Content/Study/EternitySky/L_EternitySky.umap)을 열고 플레이하면 흐름을 볼 수 있다. 다른 레벨에는 [BP_EternitySkyDome](../../../Content/Study/EternitySky/BP_EternitySkyDome.uasset)을 배치하고 카메라를 돔 안에 둔다. 돔은 반지름 약 2 km이며 충돌과 그림자는 꺼져 있다. 샘플 레벨에는 미리보기용 노출 설정이 있다.

플레이하면 500m × 500m 격자 바닥 중앙에서 3인칭 캐릭터로 시작한다. WASD로 이동하고 마우스로 시선을 돌려 구름을 볼 수 있다.

[MI_EternitySky](../../../Content/Study/EternitySky/Materials/MI_EternitySky.uasset)에서 다음 값을 조절한다.

| 매개변수 | 기본값 | 효과 |
| --- | ---: | --- |
| Spacing | 0.6 | 원화의 수직 투영 배율 |
| Bend | 0.3 | 원화가 지나가는 경로가 휘는 정도 |
| PaintingStrength | 1.0 | 원화의 표시 강도. 0에서는 하늘의 기본색과 하단 안개만 보인다. |
| Detail | 0.45 | 구름의 잔 붓결 강도 |
| Contrast | 1.05 | 명암 대비 |
| Speed | 2.4 | 구름이 흐르는 속도. 0으로 설정하면 정지한다. |
| FlowVariation | 1.0 | 구름 골을 따라 흐름의 속도와 방향이 달라지는 정도. 0이면 기존 가로 흐름, 1이면 흐름 맵을 완전히 적용한다. |
| FarLayerDensity | 1.0 | 수평층 MI에서는 4.0을 사용한다. 지평선에서 가장 얇고, 고도가 올라가는 즉시 간격이 넓어진다. 넓은 구름으로 돌아오는 높이는 방위와 흐름에 따라 달라진다. |
| ZenithCapTightness | 0.0 | 수평층 MI에서는 1.0을 사용한다. 천정 투영으로 넘어가는 시야 고도 범위가 약 40–58°에서 58–71°로 이동한다. |
| MidBankBlend | 0.0 | 수평층 MI에서는 0.74를 사용한다. 중저고도에서 같은 원화의 넓고 둥근 윗구름을 위치별로 섞는다. |
| HorizonStormShade | 0.0 | 수평층 MI에서는 0.42를 사용한다. 먼 구름의 그늘을 청회색으로 짙게 하고, 고도 23°까지 서서히 약해진다. |
| Phase | 0 | 흐름의 시간 오프셋. Speed가 0일 때 정지 구도를 고를 수 있다. |
| Horizon | 1 | 하단 안개의 청회색 농도. 0이면 하단까지 밝은 지평선 색을 쓴다. |
| HorizonFadeDegrees | 36° | 구름이 하단 안개로 사라지는 각도 폭. 기본값에서는 수평선 위 12.6°에서 시작해 아래 23.4°에서 마무리되고, 안개색은 돔 바닥까지 서서히 어두워진다. |

## 제작과 이음새 처리

샘플 레벨의 돔은 수평으로 길게 겹친 구름층을 표시한다. 이 타입은 기존 MI를 부모로 두고 `Painting` 슬롯만 바꾼다. 돔의 첫 번째 머터리얼을 `MI_EternitySky`로 바꾸면 이전의 굴곡진 구름으로 전환된다. [수평층 MI](../../../Content/Study/EternitySky/Materials/MI_EternitySkyLayered.uasset) · [수평층 원화](../../../Content/Study/EternitySky/Textures/T_EternityAsperitasLayered.uasset)

<details>
<summary>수평층 원화 제작 프롬프트 · 내장 ImageGen</summary>

A new seamless 2:1 landscape RGB cloud painting texture, 2048 by 1024, for an Unreal sky dome. Fill every pixel with the realistically photographed underside of a continuous cool pearl and slate-gray asperitas cloud ceiling. The defining silhouette is a succession of long, almost level cloud banks stacked one above another across the frame, present all the way to the top. Four to six main horizontal overlapping shelves: a broad soft bank with a gently hanging belly, a narrower shelf partly hiding behind it, a distant shallow fold reappearing further along. Extend each main mass laterally over most of the texture width. Low-amplitude shallow undulations, varied thickness and unequal gaps. Give banks real soft vapor thickness with diffused pearl-grey daylight on lips, soft occlusion underneath, occasional fragile horizontal wisps. Quiet broad surfaces, organic and subtle local detail. Preserve a natural overcast photographic sky and moderate contrast. The layers continue at the same heights and illumination across the left and right edges for seamless horizontal wrapping. No perspective convergence, horizon, landscape, visible sun, blue sky holes, curling vortices, waves with deep troughs, regular stripes, hard outlines, text or borders. Single flat sky texture atlas, no mockup.

</details>

구름의 색과 명암은 `Painting` 슬롯의 [T_EternityAsperitasRealistic](../../../Content/Study/EternitySky/Textures/T_EternityAsperitasRealistic.uasset)에서 가져온다. `Current` 슬롯의 [T_EternityCurrent](../../../Content/Study/EternitySky/Textures/T_EternityCurrent.uasset)는 256×128 선형 흐름 맵이다. R은 가로 속도 변화, G는 원화의 구름 골을 따르는 상하 방향, B는 국소적인 운동의 위상을 담는다. [M_EternitySky](../../../Content/Study/EternitySky/Materials/M_EternitySky.uasset)는 가로 이동에 이 변화를 더하고, 반 주기 어긋난 두 표본을 혼합한다.

가로 주소는 반복, 세로 주소는 대칭 반복을 사용한다. 밉 레벨은 픽셀의 시야각과 투영 배율로 결정한다. 천정에서는 구면 띠에서 평면 투영으로 전환하고, 지평선 아래에서는 안개로 페이드한다.

<details>
<summary>사실적인 Asperitas 텍스처</summary>

[T_EternityAsperitasRealistic](../../../Content/Study/EternitySky/Textures/T_EternityAsperitasRealistic.uasset)은 기존 Asperitas 원화를 참고해 수증기층의 두께와 확산광을 사진처럼 표현한 2048×1024 텍스처다. MI의 `Painting` 슬롯에서 선택할 수 있다. 제작에는 내장 ImageGen을 사용했다.

Re-create the reference as a natural photographic texture of real asperitas clouds observed from the ground. A single 2:1 landscape cloud atlas, sky filling the frame. Keep the long lateral flow but vary the distance and width between folds: two or three broad diffuse rolling cloud bases interleaved with thinner flatter banks that merge into the next mass. Give the underside real water-vapor volume, shadow fading through the vapor, slate-gray recesses, restrained pearl daylight diffusing through thinner higher patches, delicate irregular turbulent texture. Documentary weather photography, realistic optical softness, neutral cool daylight, moderate contrast. Reinterpret the forms freely to lose the painted strokes and sculpted ocean-wave look. The texture covers a continuous cloudy sky across the entire frame; match the left and right edges for horizontal tiling. No horizon, ground, blue openings, visible sun, text, borders or vignette.

</details>

<details>
<summary>Asperitas 원화 제작 프롬프트 (ImageGen)</summary>

Paint a single seamless 2:1 landscape texture of Asperitas cloud undersides for an Unreal Engine sky dome. Fill the frame with a continuous opaque cloud deck seen from underneath. Heavy, rounded hanging folds, asymmetric branching troughs, broad slate-blue shadows and soft pearl-gray light grazing the folds. Let several irregular currents meander horizontally at different scales, with finely brushed vapor following their contours. Painterly atmospheric realism, soft diffuse illumination, moderate contrast. Match the flow and luminance at the left and right edges for horizontal tiling. No horizon, land, ocean surface, breaking waves, isolated sun, blue-sky holes, text or borders.

</details>

## 검증

- UE 5.8.4에서 샘플 레벨을 다시 열고 PIE로 재생했다. 돔에 지정된 머터리얼, 고정 카메라에서의 구름 이동, 뒤쪽 경도를 바라본 화면을 확인했다. 머터리얼 재컴파일 오류는 0건이었다.
- WebGL에서 경도 경계의 양쪽과 천정을 확인했다. 같은 시간에 시선을 한 바퀴 돌려 찍은 세 쌍의 화면은 RGB 채널당 최대 1/255 차이였다. 명시적 밉 레벨 확장을 끈 브라우저 경로도 그리기 오류 없이 표시됐다.
- 256×128 흐름 맵 재임포트 후 머터리얼을 컴파일했다. 로컬 재생 검증 자료는 `Saved/EternitySkyQA`에 있다.
