# 영원의 하늘 · EternitySky

Asperitas 구름의 아랫면을 올려다보는 스카이돔이다. 넓게 접히는 구름 덩어리 위로 밝은 붓결이 굴곡을 따라 흘러간다. [RX 원화 자료](https://app.notion.com/p/nexoncompany/RX-423dadb56b2f8141926ddc6813a83559)

## 사용

[샘플 레벨](../../../Content/Study/EternitySky/L_EternitySky.umap)을 열고 플레이하면 흐름을 볼 수 있다. 다른 레벨에는 [BP_EternitySkyDome](../../../Content/Study/EternitySky/BP_EternitySkyDome.uasset)을 배치하고 카메라를 돔 안에 둔다. 돔은 반지름 약 2 km이며 충돌과 그림자는 꺼져 있다. 샘플 레벨에는 미리보기용 노출 설정이 있다.

플레이하면 500m × 500m 격자 바닥 중앙에서 3인칭 캐릭터로 시작한다. WASD로 이동하고 마우스로 시선을 돌려 구름을 볼 수 있다.

[Layered](../../../Content/Study/EternitySky/Materials/MI_EternitySkyLayered.uasset)는 새 돔의 기본 인스턴스다. [SilverFold](../../../Content/Study/EternitySky/Materials/MI_EternitySkySilverFold.uasset)는 아래 설정을 상속하며 샘플 레벨에서 사용한다.

| 매개변수 | 현재 값(반올림) | 효과 |
| --- | ---: | --- |
| Spacing | 1.1984 | 원화의 수직 투영 배율 |
| Bend | 1.014 | 원화가 지나가는 경로가 휘는 정도 |
| PaintingStrength | 0.7208 | 원화의 표시 강도. 0에서는 하늘의 기본색과 하단 안개만 보인다. |
| Detail | 0.5744 | 구름의 잔 붓결 강도 |
| Contrast | 1.8 | 명암 대비 |
| Speed | 2.4 | 구름이 흐르는 속도. 0으로 설정하면 정지한다. |
| FlowVariation | 1.0 | 구름 골을 따라 흐름의 속도와 방향이 달라지는 정도. 0이면 기존 가로 흐름, 1이면 흐름 맵을 완전히 적용한다. |
| FarLayerDensity | 4.0 | 지평선에서 가장 얇고, 고도가 올라가는 즉시 간격이 넓어진다. 넓은 구름으로 돌아오는 높이는 방위와 흐름에 따라 달라진다. |
| ZenithCapTightness | 1.0 | 천정 투영으로 넘어가는 시야 고도 범위가 약 40–58°에서 58–71°로 이동한다. |
| MidBankBlend | 0.74 | 중저고도에서 같은 원화의 넓고 둥근 윗구름을 위치별로 섞는다. |
| HorizonStormShade | 0.42 | 먼 구름의 그늘을 청회색으로 짙게 하고, 고도 23°까지 서서히 약해진다. |
| Phase | 0 | 흐름의 시간 오프셋. Speed가 0일 때 정지 구도를 고를 수 있다. |
| Horizon | 1 | 하단 안개의 청회색 농도. 0이면 하단까지 밝은 지평선 색을 쓴다. |
| HorizonFadeDegrees | 36° | 구름이 하단 안개로 사라지는 각도 폭. 기본값에서는 수평선 위 12.6°에서 시작해 아래 23.4°에서 마무리되고, 안개색은 돔 바닥까지 서서히 어두워진다. |

## 제작과 이음새 처리

### 돔 내부의 근경 구름층과 갈라지는 바람길

현재 레벨은 `MI_EternitySkySilverFold`를 사용한다. 이 인스턴스는 기존 수평층 MI의 흐름 설정을 상속하고 `Painting`에 [AsperitasSilverFold.png](Sources/AsperitasSilverFold.png)를 사용한다. 사용자 참고 사진의 얇은 원경 띠와 중간에서 포개졌다 풀리는 밝은 골을 새로 그린 후, 양쪽 가장자리를 연결하고 평균 색을 기존 원화에 맞췄다. 아래 표는 이전 근경 시안에서 사용한 값이다.

<details>
<summary>SilverFold 원화 제작 프롬프트 (ImageGen)</summary>

Draw an original wide 2:1 Unreal sky-dome cloud painting using the attached cloud photograph as the main morphology and perspective reference, and the second texture only as a reference for cool subdued blue-grey color grading. Fill the entire rectangle with cloud undersides, without land, trees, buildings, a skyline, text or sun. Shape the cloudscape like the photograph: along the bottom, narrowly spaced thin distant horizontal banks. Moving upward, a progression of intermediate thicknesses, with a softly illuminated central fold that locally divides into two overlapping tongues and rejoins the same bank as its shading fades. Above these, large smooth scalloped and concave underside forms run horizontally, with realistically rounded shoulders and small pockets of diffuse light. Vary the width of the pockets and the spacing of the ridges independently along their length. Restrained overcast light, no gold or sunset band, gentle silver-blue tonal variation, soft optical edges and fine uneven vapor texture only where warranted. Keep the upper section airy and broad and the distant lower edge atmospheric. Match left and right edges for a horizontal repeat, preserve the reference's broad lateral orientation. Photographic naturalism.

</details>

SilverFold의 `Current`에는 전용 [SilverFoldCurrent.png](Sources/SilverFoldCurrent.png)를 사용한다. 256×128 선형 맵의 G는 밝은 중간 띠 주변에서 원화의 명암선을 따라간다. 주변 결이 함께 움직이도록 세로보다 가로 방향으로 넓게 평활화한 뒤, 중립값에서 벗어나는 폭을 R(속도 변화) 62%, G(상하 흐름) 56%, B(위상 차이) 68%로 줄였다. 가로 이음매에서는 반복, 세로 가장자리에서는 반사를 적용했다. 전체 이동 속도는 기존 수평층 설정을 상속한다.

이전 Stepped 실험의 [원화](Sources/AsperitasStepped.png)는 보관했다.

<details>
<summary>중간층 원화 편집 프롬프트 (ImageGen)</summary>

Edit this existing 2:1 seamless horizontal Asperitas cloud texture for a closely matched sibling skydome variant. Keep the original muted blue-grey palette, soft broad overhead forms, soft pearl diffuse light, realistic cloudy vapor and quiet horizontally drifting composition. In the middle third of the image, gently separate the thickest large cloud faces into two overlapping, uneven, long shallow folds. Their secondary edges emerge locally, dissolve, and rejoin, with softened low-contrast shadows and no hard lines. Preserve extremely thin distant banks along the bottom edge and a gradual increase in thickness and spacing through the middle to the broad upper forms. Avoid evenly spaced stripes, added foreground objects, ground, vignettes or typography. Left and right edges must tile continuously. Produce the full 2:1 texture.

</details>

배경은 기존 수평층 원화를 사용한다. 근경에는 넓은 아랫면과 얇게 풀리는 가장자리를 따로 그린 2048×1024 원화를 사용한다. 두 층은 같은 흐름 맵의 속도·방향·위상을 읽는다. [근경 원화](../../../Content/Study/EternitySky/Textures/T_EternityAsperitasNearBank.uasset)

주된 구름 골을 따라 두 흐름이 부드럽게 벌어졌다가 다시 만난다. 갈라짐이 큰 일부 구간에서는 세 번째 흐름이 잠깐 나타난다. 배경의 휘어짐과 근경 원화의 합성에는 같은 고도 마스크를 쓴다. 지평선에서 28도까지는 기존 수평층이 보이고, 28도에서 46도 사이에 효과가 서서히 들어오며 천정 부근에서 다시 약해진다. 근경 원화에서 뽑은 국소 명암으로 배경 밝기를 조절해 기존 구름의 색과 넓은 음영을 살린다.

| 수평층 MI의 매개변수 | 적용값 | 조절 효과 |
| --- | ---: | --- |
| NearLayerStrength | 0.68 | 근경 원화의 국소 명암을 섞는 강도 |
| NearLayerSpeed | 1.07 | 배경 대비 근경의 시간 배율 |
| BranchStrength | 0.76 | 앞뒤 구름 골이 벌어지는 폭. 0에서 한 줄기로 흐른다. |

기존 수평층만 비교하려면 `NearLayerStrength`와 `BranchStrength`를 모두 0으로 설정한다.

<details>
<summary>근경 원화 제작 프롬프트 · 내장 ImageGen</summary>

Use the supplied diffuse slate-grey overcast reference as lighting and vapor softness reference only. Make a DIFFERENT continuous photographic 2:1 RGB texture atlas of low asperitas overhead, seen from beneath, no horizon or landscape. A close view of a massive gently hanging asymmetric storm-cloud belly extending sideways into a tapered laminar tail that dissolves into thin horizontal vapor. One broad sweeping overhang and two subordinate broken shoulders rather than evenly repeated parallel lines. Paler gray diffused grazing light at the lip, slate blue-gray rounded shaded underside, articulate soft folds at three scales, smooth thick volumes, localized fine billows. This entire canvas is a continuous cloudy ceiling, not an isolated sprite. Match the reference gray point and the soft low-frequency light; slightly more dimensional modeling and local detail than the distant reference. Continue the cloud shapes and relative brightness across opposite left and right boundaries for horizontal tiling. Broad side-to-side wind direction. Natural meteorological photograph, no sun, no sky holes, no black or transparent background, no hard outline, no ocean waves, no intense contrast, no border, no text.

</details>

### 배경 스카이돔

배치한 돔의 첫 번째 머터리얼 슬롯에서 Layered와 SilverFold를 전환한다. Layered는 마스터 머터리얼을 직접 상속한다. [수평층 원화](../../../Content/Study/EternitySky/Textures/T_EternityAsperitasLayered.uasset)

<details>
<summary>수평층 원화 제작 프롬프트 · 내장 ImageGen</summary>

A new seamless 2:1 landscape RGB cloud painting texture, 2048 by 1024, for an Unreal sky dome. Fill every pixel with the realistically photographed underside of a continuous cool pearl and slate-gray asperitas cloud ceiling. The defining silhouette is a succession of long, almost level cloud banks stacked one above another across the frame, present all the way to the top. Four to six main horizontal overlapping shelves: a broad soft bank with a gently hanging belly, a narrower shelf partly hiding behind it, a distant shallow fold reappearing further along. Extend each main mass laterally over most of the texture width. Low-amplitude shallow undulations, varied thickness and unequal gaps. Give banks real soft vapor thickness with diffused pearl-grey daylight on lips, soft occlusion underneath, occasional fragile horizontal wisps. Quiet broad surfaces, organic and subtle local detail. Preserve a natural overcast photographic sky and moderate contrast. The layers continue at the same heights and illumination across the left and right edges for seamless horizontal wrapping. No perspective convergence, horizon, landscape, visible sun, blue sky holes, curling vortices, waves with deep troughs, regular stripes, hard outlines, text or borders. Single flat sky texture atlas, no mockup.

</details>

구름의 색과 명암은 `Painting` 슬롯의 각 인스턴스의 원화에서 가져온다. Layered의 `Current` 슬롯에 연결한 [T_EternityCurrent](../../../Content/Study/EternitySky/Textures/T_EternityCurrent.uasset)는 256×128 선형 흐름 맵이다. R은 가로 속도 변화, G는 원화의 구름 골을 따르는 상하 방향, B는 국소적인 운동의 위상을 담는다. [M_EternitySky](../../../Content/Study/EternitySky/Materials/M_EternitySky.uasset)는 가로 이동에 이 변화를 더하고, 반 주기 어긋난 두 표본을 혼합한다.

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
