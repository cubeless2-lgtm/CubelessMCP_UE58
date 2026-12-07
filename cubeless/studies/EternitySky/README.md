# 영원의 하늘 · EternitySky

Asperitas 구름의 아랫면을 올려다보는 스카이돔이다. 넓게 접히는 구름 덩어리 위로 밝은 붓결이 굴곡을 따라 흘러간다. [RX 원화 자료](https://app.notion.com/p/nexoncompany/RX-423dadb56b2f8141926ddc6813a83559)

## 사용

[샘플 레벨](../../../Content/Study/EternitySky/L_EternitySky.umap)을 열고 플레이하면 흐름을 볼 수 있다. 다른 레벨에는 [BP_EternitySkyDome](../../../Content/Study/EternitySky/BP_EternitySkyDome.uasset)을 배치하고 카메라를 돔 안에 둔다. 돔은 반지름 약 2 km이며 충돌과 그림자는 꺼져 있다. 샘플 레벨에는 미리보기용 노출 설정이 있다.

플레이하면 500m × 500m 격자 바닥 중앙에서 3인칭 캐릭터로 시작한다. WASD로 이동하고 마우스로 시선을 돌려 구름을 볼 수 있다.

[Layered](../../../Content/Study/EternitySky/Materials/MI_EternitySkyLayered.uasset)는 새 돔의 기본 인스턴스다. [SilverFold](../../../Content/Study/EternitySky/Materials/MI_EternitySkySilverFold.uasset)는 아래 설정을 상속하며 샘플 레벨에서 사용한다.

| 매개변수 | Layered 값(반올림) | 효과 |
| --- | ---: | --- |
| Spacing | 1.1984 | 원화의 수직 투영 배율 |
| Bend | 1.014 | 원화가 지나가는 경로가 휘는 정도 |
| PaintingStrength | 0.7208 | 원화의 표시 강도. 0에서는 하늘의 기본색과 하단 안개만 보인다. |
| Detail | 0.5744 | 구름의 잔 붓결 강도 |
| HighlightFilamentStrength | 0.55 | 밝은 구름 면의 움직이는 잔결 강도. 0이면 기존 원화와 흐름을 비교할 수 있다. |
| HighlightFilamentThreshold | 0.59 | 잔결이 나타나기 시작하는 구름 밝기. 이 값부터 0.14 폭으로 부드럽게 섞이며, 높일수록 밝은 능선에 집중된다. |
| HighlightFilamentTile | [T_EternityHighlightFilaments](../../../Content/Study/EternitySky/Textures/T_EternityHighlightFilaments.uasset) | 256×256 선형 그레이스케일 잔결. 중간 회색이 중립값이며 원화의 두 흐름 좌표에서 밉맵과 함께 읽는다. |
| Contrast | 1.8 | 명암 대비 |
| Speed | 2.4 | 구름이 흐르는 속도. 0으로 설정하면 정지한다. |
| FlowVariation | 1.0 | 구름 골을 따라 흐름의 속도와 방향이 달라지는 정도. 0이면 기존 가로 흐름, 1이면 흐름 맵을 완전히 적용한다. |
| FarLayerDensity | 4.0 | 지평선에서 가장 얇고, 고도가 올라가는 즉시 간격이 넓어진다. 넓은 구름으로 돌아오는 높이는 방위와 흐름에 따라 달라진다. |
| ZenithCapTightness | 1.0 | 천정 투영으로 넘어가는 시야 고도 범위가 약 40–58°에서 58–71°로 이동한다. |
| MidBankBlend | 0.74 | 중저고도에서 같은 원화의 넓고 둥근 윗구름을 위치별로 섞는다. |
| HorizonStormShade | 0.42 | 먼 구름의 그늘을 청회색으로 짙게 하고, 고도 23°까지 서서히 약해진다. |
| Phase | 0 | 흐름의 시간 오프셋. Speed가 0일 때 정지 구도를 고를 수 있다. |
| HorizonFadeDegrees | 36° | 구름이 하단 안개로 사라지는 각도 폭. 기본값에서는 수평선 위 12.6°에서 시작해 아래 23.4°에서 마무리되고, 안개색은 돔 바닥까지 서서히 어두워진다. |

## 제작과 이음새 처리

### 머터리얼 그래프

[M_EternitySky](../../../Content/Study/EternitySky/Materials/M_EternitySky.uasset)의 주석 상자를 왼쪽부터 따라가면 시선과 시간, 수평층·천정 투영, 지평선 페이드, 밉 레벨, 흐름 샘플링, 잔결과 색, 출력 순으로 계산을 확인할 수 있다. 각 함수 노드를 더블클릭하면 일반 머터리얼 노드로 구성한 내부 그래프가 열린다.

| 조정할 계산 | 머터리얼 함수 |
| --- | --- |
| 시선, 고도, 흐름의 큰 굴곡 | `MF_EternityView`, `MF_EternityMotion` |
| 거리별 구름 간격, 수평층·천정 UV | `MF_EternityBankProfile`, `MF_EternityBelt`, `MF_EternityZenith` |
| 밉 레벨과 지평선 안개 | `MF_EternityMipLevels`, `MF_EternityHorizon` |
| 밝은 부위의 잔결, 명암, 최종 색 | `MF_EternityHighlight`, `MF_EternityComposite` |

`Cloud flow | conditional texture sampling` Custom 노드는 플로우 맵으로 두 시점의 UV를 변형하고, 명시적인 밉 레벨로 원화와 잔결을 읽어 섞는다. 중간층 혼합이나 잔결 강도가 0일 때 해당 텍스처 읽기를 건너뛴다.

천정 혼합값이 0이면 수평층만, 1이면 천정만 샘플링한다. 두 투영이 겹치는 구간에서는 양쪽을 읽어 기존 가중치로 섞는다. 플로우 맵과 잔결을 모두 사용할 때 한쪽 투영을 생략하면 픽셀당 텍스처 샘플 7회를 줄인다.

### 밝은 구름의 잔결 텍스처

`09 - Highlight Filaments`의 `HighlightFilamentTile`에서 [512×512 수증기 잔결](../../../Content/Study/EternitySky/Textures/T_EternityHighlightFilamentsWisps512.uasset)을 선택할 수 있다. ImageGen으로 생성한 결을 선형 그레이스케일로 임포트했다. 타일의 평균은 8비트 기준 128이며, 가로 반복과 세로 미러 주소 모드 및 평균 밉맵을 사용한다.

<details>
<summary>512 잔결 생성 프롬프트</summary>

A seamless square grayscale microdetail map for the illuminated undersides of flowing asperitas clouds, designed to read at 512x512. Fill the tile edge to edge with many fine, softly feathered vapor filaments, mostly horizontal and locally bending into shallow arcs. Wisps taper, briefly fork and dissolve into quieter midgray gaps; irregular spacing and thickness, roughly 45–70 small folds across the height. Natural vapor diffusion, local light and shadow in soft pairs, neutral midgray average, moderate contrast. Uniform illumination and detail density across the tile, matching opposite edges. Flat single-channel material texture with no perspective, horizon, sky composition, large cloud masses, ocean ripples, fabric, hair strands, dots, borders, or text.

</details>

### SilverFold 원화와 플로우 맵

현재 레벨의 `MI_EternitySkySilverFold`는 `Painting`에 [수평층 원화](../../../Content/Study/EternitySky/Textures/T_EternityAsperitasLayered.uasset)를 사용한다. 전용 플로우 맵과 512 잔결 타일을 조합하며, 잔결 강도는 0.5488, 밝기 임계값은 0.5892, 지평선 페이드 폭은 4°다. SilverFold용으로 그린 [별도 원화](../../../Content/Study/EternitySky/Textures/T_EternityAsperitasSilverFold.uasset)도 선택할 수 있다.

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
