# 해안 관측실 유리

[샘플 레벨](../../../Content/Study/GlassTest/L_GlassObservatory.umap)을 열고 Play를 누르면 관측실 안에서 창을 바라본다. 월드 아웃라이너의 Inspection 폴더에는 정면과 사선 카메라가 있다. 창에는 MI_Glass_Observatory_ProceduralSurface를 적용했고, 민트색에 먼지가 많은 예시인 MI_Glass_SeaMist도 Materials 폴더에 저장했다. 창밖의 해안은 원경용 일러스트다.

## 통유리의 색과 베이크 패턴

앞 방의 `Gallery single glazing` 슬롯 0은 전용 마스터 `M_Glass_Panorama`를 부모로 둔 `MI_Glass_Observatory_Panorama`를 사용한다. 노멀과 러프니스는 같은 베이크 결과를 사용한다. 절차식 사각형 생성기와 기존 선택 스위치 두 개는 전용 마스터에서 제거했다. 원래 분할창과 실험용 인스턴스는 공유 마스터를 계속 사용한다.

- **00 - Glass Transparency → GlassTransparency**는 0~1이며 높일수록 배경이 더 잘 보인다. 통유리의 저장값은 0.86으로 이전 불투명도 0.14와 같은 결과다. [실제 Details](../../../Saved/GlassStudyQA/TransparencyQA/Details.png) · [0.20 / 0.86 / 0.97 비교](../../../Saved/GlassStudyQA/TransparencyQA/Transparency_Comparison.jpg)
- **02 - Glass Color**에서 RGB 틴트를 조절한다. 베이스 텍스처의 A가 유리 영역을 정한다. `GlassTintMultiplier`의 최종 선형 RGB는 (0.82, 1.00, 1.06)이고 중립값은 (1, 1, 1)이다. 베이스 RGB에 곱하고, 두께를 켠 현재 창에서는 줄인 채널에 맞춰 투과광도 약하게 감쇠한다. 블러는 꺼져 있다.
- **01 - Baked Pattern**에서 `BakedPatternTilingX`와 `BakedPatternTilingY`를 독립 조절한다. 기본은 1×1이다. 세 데이터 맵은 연속적인 타일 좌표와 Wrap 샘플러를 공유한다. 각 맵의 실제 형상 영역은 896×224이고, 대각선 방향을 따라 양끝을 이어 준 여유 영역까지 포함해 1024×256이다. UV를 샘플 직전에 잘라 mip 미분이 튀는 처리를 피했다. 전체 창 기준 시선, 실제 오른쪽 창틀의 보정, 두께, 베이스와 먼지는 원래 좌표계를 사용한다.
- 원래 1306×340.5cm 판, 시드 4, 10배 크기의 중앙 띠 2개와 보조면 12개에서 베이크했다. `T_PanoramaTile_Pair`는 중앙 띠와 절삭 마스크, `T_PanoramaTile_Facets`는 각도별 보조면과 겹침량, `T_PanoramaTile_Shoulders`는 끝의 보정과 띠의 폭 방향 위치 및 중앙 여백을 담는다. 최종 차집합과 시점별 노멀·러프니스는 실시간으로 계산한다. 소스 갱신에는 [베이크 생성식](Sources/bake_panorama.py) 다음 [타일 소스 생성식](Sources/tile_panorama_bake.py)을 사용한다.

동일 노출의 PIE에서 정면·좌우 사선·근접으로 색만 바꾼 후보와 불투명도 0.08, 0.14를 비교했다. 1×1 동등성은 새·옛 방식 모두 불투명도 0.028로 비교했고, 2×1, 2×2, 1.5×1.25와 180cm 옆이동 13개 위치도 확인했다. [색과 불투명도](../../../Saved/GlassStudyQA/HybridTileQA/Final/Transmission.jpg) · [타일링](../../../Saved/GlassStudyQA/HybridTileQA/Final/Tiling.jpg) · [옆이동](../../../Saved/GlassStudyQA/HybridTileQA/Final/Slide.webp)

기존 베이크 대비 데스크톱 대표 픽셀 셰이더 명령 수는 2509에서 2503, 버텍스는 344에서 389, 샘플러 수는 13에서 11이다. 패턴의 논리적 조회 3회와 전체 픽셀 텍스처 조회 추정 9회는 타일 배율에 관계없이 같다. 모바일용 Android_ASTC 셰이더 캐시 컴파일이 완료됐다. 모바일 프레임 시간은 측정하지 않았다.

## 같은 관측실의 분할창과 통유리

PIE 시작 위치에서 창 쪽으로 조금 다가가 오른쪽의 PANORAMA 출입구로 들어간다. 복도를 따라 두 번 꺾으면 원래 창에서 전방으로 14m 떨어진 통유리 전시실에 도착한다. 원래 유리인 Observation glazing은 653 × 227cm이고, Gallery single glazing은 1306 × 340.5cm 한 장이다. 분할창에는 MI_Glass_Observatory_ProceduralSurface, 통유리에는 전용 MI_Glass_Observatory_Panorama를 적용했다. 해안 그림과 반사광 방향은 같다.

MI_Glass_Observatory_ProceduralSurface의 Procedural Surface 그룹에서 ProceduralBandSpacingCm을 조절한다. 162는 띠에 수직으로 잰 기준 간격(cm)이다. 값을 낮추면 띠가 촘촘해지고, 0이면 기존 정규화 UV 방식으로 돌아간다. 로컬 XY 평면의 UV0가 전체 폭·높이를 한 번 덮는 메시를 기준으로 로컬 바운드에 액터 스케일을 곱한다. 창을 가로 두 배로 키워도 같은 간격을 쓴다. 분할창에서는 넓은 띠와 가는 띠의 짝이 반복되며 간격과 가장자리 전이는 완만하게 변한다. 통유리 컴포넌트의 Custom Primitive Data 0은 1로 설정해 12mm 유리의 절단면을 바깥 테두리에만 표시한다.

이전 절차식 통유리 실험에서 PanoramaBandIsolation은 1이었다. 창 가운데를 지나는 넓은 띠 하나를 남기고, 가는 띠는 길이 방향의 짧은 구간에서만 나타나도록 노멀 기울기를 감쇠했다. 0으로 두면 이전의 반복 구성을 볼 수 있다. 고정 정면 전경의 유리 내부 영역에서 평탄 노멀보다 8비트 휘도가 4 이상 높은 픽셀은 12.6%에서 2.7%로 줄었다. 카메라를 옆으로 112cm 움직여 다섯 지점에서 촬영했다. [전경 전후](../../../Saved/GlassStudyQA/PaneSparse_Compare.jpg) · [근접 전후](../../../Saved/GlassStudyQA/PaneSparse_NearCompare.jpg) · [옆이동](../../../Saved/GlassStudyQA/PaneSparse_Slide.jpg)

이전 타일링 시험에서는 같은 거리·노출에서 일반 창, 가로 두 배, 가로 두 배와 높이 1.5배를 PIE로 비교했다. 가로만 늘린 경우는 PIE 안의 임시 시험 크기다. 비교판의 흑백 영상은 평탄 노멀 기준을 뺀 휘도 차이를 8배 확대한 것이다. [통유리 전경](../../../Saved/GlassStudyQA/GlassGallery_Gallery_Corner_Cm.png) · [원래 UV와 cm 간격](../../../Saved/GlassStudyQA/GlassGallery_Tiling.jpg) · [정면·사선·근접](../../../Saved/GlassStudyQA/GlassGallery_Views.jpg) · [동일 위치의 가는 띠 확대](../../../Saved/GlassStudyQA/GlassGallery_Profile.png)

### 통유리의 시드별 직사각 하이라이트

앞방 통유리의 MI_Glass_Observatory_Panorama에서 Procedural Surface 그룹을 연다. PanoramaExtraStripCount는 중앙 두 줄 이외의 보조 띠 수(0~12), PanoramaStripWidthSpread는 보조 띠 간 폭 차이(0~1), PanoramaShapeSeed는 배치와 비율을 정하는 정수다. 현재 값은 각각 12, 1, 4다. 6개 구역에 보조 띠를 3·2·1·3·2·1개 배치하고, 시드마다 끝 위치와 폭·길이를 달리한다. Pane-local cm 좌표를 사용한다.

PanoramaStripEndFade의 기본값은 0.23이다. 각 끝에서 길이의 약 23%에 걸쳐 노멀 기여를 부드럽게 없애며, 띠에 따라 실제 비율이 조금씩 다르다. 0에서는 짧은 가장자리 전이만 남는다. 중앙 쌍의 PanoramaOverlapCut은 1이다. 왼쪽에서는 A에서 B를, 오른쪽에서는 B에서 A를 빼며, 절삭에 쓰는 띠의 끝에도 같은 페이드를 적용한다. 0으로 바꾸면 각도별 전환은 유지하면서 차집합만 해제된다. 보조 띠끼리는 겹쳐 보일 수 있다.

동일 노출의 PIE 정면·양쪽 사선·근접, 시드 4·9·20과 좌우 32도 사이 17개 시점을 비교했다. [네 개였던 버전과 전후](../../../Saved/GlassStudyQA/GlassFade_Compare.jpg) · [끝 페이드 대조](../../../Saved/GlassStudyQA/GlassFade_EndFade.jpg) · [좌우 절삭 대조](../../../Saved/GlassStudyQA/GlassFade_Cut.jpg) · [옆이동](../../../Saved/GlassStudyQA/GlassFade_ViewSweep.webp) · [시드 비교](../../../Saved/GlassStudyQA/GlassFade_Seeds.jpg)

현재 큰 창의 PanoramaRectScale은 10이다. 1이면 위 14개 띠의 이전 크기로 돌아간다. 크기를 올리면 각 면의 길이와 폭이 함께 증가한다. 큰 배율에서는 군집 안의 끝 위치도 일부 벌어지고, 겹친 면은 기울기의 방향에 작은 차이를 주어 경계를 구분한다. 분할창에는 배율 1을 사용한다. 시드 4의 1cm 격자 추정에서 끝 페이드가 절반 이상인 두 형상 이상이 겹치는 유리 면적은 1배 0.9%, 10배 93.8%였다. 이 수치는 실제 반사의 밝기나 픽셀 점유율과 별개다. [근접·정면·사선 전후](../../../Saved/GlassStudyQA/GiantFinal_BeforeAfter.jpg) · [좌우 절삭 켬·끔](../../../Saved/GlassStudyQA/GiantFinal_Cut.jpg) · [좌우 이동](../../../Saved/GlassStudyQA/GiantFinal_Motion.webp) · [중첩 추정도](../../../Saved/GlassStudyQA/GiantFinal_OverlapMap.png)

10배 통유리의 GlassSpecular는 0.17이다. 직전 값은 0.32이며 분할창은 0.49다. 같은 노출에서 0.22와 0.17을 비교하고, 창 앞 하늘과 바다에서 넓은 면이 옅게 겹치는 0.17을 선택했다. [편집기 전후](../../../Saved/GlassStudyQA/GlassEase_EditorCompare.jpg) · [PIE 근접과 정면·좌우 사선](../../../Saved/GlassStudyQA/GlassEase_ViewCompare.jpg)

큰 통유리의 정면 노멀 유지값(ProceduralFrontNormalRetention)은 0.83이다. 직전 값은 0.77이며 GlassSpecular는 0.17을 유지한다. [정중앙 전후](../../../Saved/GlassStudyQA/FrontGlass_CenterAB.jpg) · [사선 전후](../../../Saved/GlassStudyQA/FrontGlass_SidesAB.jpg)

큰 창의 좌우 반사는 PanoramaLeftFaceReduction(0.25)과 PanoramaRightTipFocus(1.0)로 조절한다. 둘 다 0이면 직전 상태다. 오른쪽 보정은 유리 폭의 오른쪽 25% 안에서 서서히 적용되며, 사각 끝의 노멀 방향, 끝 페이드 중간 강도 및 국소 러프니스를 조절한다. [좌우와 정면 전후](../../../Saved/GlassStudyQA/GlassBalance_LeftRightAB.jpg) · [오른쪽 창틀 확대](../../../Saved/GlassStudyQA/GlassBalance_RightJambAB.jpg)

현재 통유리는 PanoramaFarJambFocus를 0으로 명시해 마을 쪽 먼 창틀에도 공통 노멀과 러프니스를 사용한다. 아래 이동 검증과 [국소 보정 비교](../../../Saved/GlassStudyQA/JambSoftQA/SavedResult/RedCircleCloseAB.jpg)는 전용 보정이 켜져 있던 시점의 기록이다.

먼 창틀의 노멀 방향과 국소 러프니스가 서로 다른 속도로 변하도록 관찰각 응답을 조정했다. 약 19~27도에서 보이던 급변은 FarJambFocus를 끄면 줄었고, OverlapCut만 껐을 때는 남았다. 12.6m 왕복 PIE에서 15cm 간격의 동일 유리 좌표와 평탄 노멀을 대조했다. 마을 쪽 고정 구역에서 인접 시점의 최대 휘도 변화(RMS)는 10.7에서 3.0으로 줄었다. [왕복 전후 영상](../../../Saved/GlassStudyQA/ArcBlendQA/GlassPane_RoundTrip.mp4) · [먼 창틀 각도별 비교](../../../Saved/GlassStudyQA/ArcBlendQA/FarJambSequence.jpg) · [기존 빨간 원 시점](../../../Saved/GlassStudyQA/ArcBlendQA/RedCircleCompare.jpg)

### 통유리 중앙 하이라이트 크기

MI_Glass_Observatory_Panorama에서 PanoramaMainHighlightScale을 1.50으로 설정했다. 1.00으로 되돌리면 이전 폭과 길이가 된다. 이 값은 넓은 주 띠의 폭과 길이 방향 감쇠만 조절한다. 1600×900 정중앙 PIE에서 평탄 노멀 기준의 휘도 차이를 평균한 단면의 반치폭은 1.00에서 45.6px, 1.30에서 57.0px, 1.50에서 63.5px였다. 길이 방향 감쇠가 적용되기 전의 구간은 프로파일 계산상 290cm에서 435cm로 늘었다. 분할창의 배율은 1.00이다. [세 배율 비교](../../../Saved/GlassStudyQA/PanoSize_Candidates.jpg) · [정면·사선·근접 전후](../../../Saved/GlassStudyQA/PanoSize_Comparison.jpg) · [같은 구도 확대](../../../Saved/GlassStudyQA/PanoSize_Detail.jpg)

### 통유리에 비치는 실내 경계

통유리 전용 정적 스위치 EnablePanoramaAccent를 켜고 PanoramaCueStrength를 1로 설정했다. 유리 중심을 기준으로 현재 방의 뒤벽까지 992cm, 천장까지 228cm, 양쪽 벽까지 809cm와 850cm인 치수를 사용한다. 시선의 반사 방향이 닿는 벽을 계산해 천장 접합부와 측벽 일부에서 실제 절차 노멀의 기울기를 조절한다. 이 방식은 고정된 관측실을 위한 형상 근사이며, 움직이는 소품은 반영하지 않는다. 추가 장면 캡처나 반사 텍스처 샘플은 없다. 해당 스위치를 끄면 한 줄의 대각선 표현으로 돌아간다.

먼저 유리에 고정된 비대칭 결 두 곳을 더한 안과, 방의 넓은 면을 비추는 안을 같은 PIE 구도로 비교했다. 첫 안은 사선에서 또 다른 띠로 읽혔고 두 번째 안은 창틀 가까이에서 하늘이 넓게 밝아졌다. 최종안은 천장 면의 기여를 줄이고 경계 중 일부에 집중했다. 1600×900 창틀 근접 이미지의 하늘 영역(x 590~1499, y 60~349)에서 원본보다 8비트 휘도가 4 넘게 밝은 픽셀이 첫 실내 근사의 85.5%에서 최종 3.4%로 줄었다. 정면·양쪽 사선·근접 및 3.6m 옆이동을 검사했다. [두 후보 비교](../../../Saved/GlassStudyQA/GalleryCue_Candidates.jpg) · [최종 전후](../../../Saved/GlassStudyQA/GalleryCue_FinalComparison.jpg) · [근접 전후](../../../Saved/GlassStudyQA/GalleryCue_FinalClose.jpg) · [옆이동](../../../Saved/GlassStudyQA/GalleryCue_Lateral.webp)

## 현재 데모 창의 반사

Observation glazing의 슬롯 0에는 MI_Glass_Observatory_ProceduralSurface가 적용되어 있다. UseProceduralPaneNormal을 켜면 평면 UV의 넓고 가는 두 띠에서 계산한 접선 공간 노멀이 실제 Normal에 들어간다. 기울기 ProceduralNormalSlope는 0.32이고 패킹된 G 러프니스에는 0.14를 더했다. 기울기를 0으로 두면 같은 러프니스에서 평탄 노멀과 대조할 수 있다. ReflectionStrength와 CameraGGXStrength는 모두 0, 독립 R 채널 EmissionStrength는 0.6이며 배경 블러는 꺼져 있다.

### 현재 창의 각도 보정과 외곽

ProceduralFrontNormalRetention은 정면에서 남길 노멀 기울기를 조절한다. 창 인스턴스 값은 0.77이고 1이면 이전 각도 응답으로 돌아간다. 창 중심에서 카메라로 향하는 방향과 평면 노멀 사이의 각도가 8° 이하이면 정면 감쇠를 적용하고, 8~34°에서 점차 풀어 준다. 정면에서는 중앙과 시선 차이가 큰 창 양끝의 기울기도 추가로 줄인다.

현재 설정은 같은 노출의 정중앙 PIE에서 0.72와 0.77을 비교해 선택했다. 강한 설정 1에서 평탄 노멀보다 밝았던 중앙 띠 픽셀의 평균 휘도 차이는 19.67이었다. 직전 0.55에서는 2.79, 후보 0.72에서는 7.50, 선택한 0.77에서는 9.56이었다. [정면 후보 비교](../../../Saved/GlassStudyQA/FM_CenterComparison.jpg) · [정면과 양쪽 사선·근접 전후](../../../Saved/GlassStudyQA/FM_Angles.jpg)

직전 0.55 설정에서는 같은 노출의 1600×900 PIE에서 무늬 없는 평탄 노멀과 대조했다. 중앙 475×250픽셀에서 조정 전 띠가 평탄 기준보다 6 이상 밝은 픽셀을 선택했다. 이 픽셀들의 평균 표시 휘도 차이(0~255)는 19.68에서 2.78로 줄었다. 같은 방식으로 좌우 약 37°와 근접 사선 구도의 반사 영역에서는 조정 전 대비 99.7~100.3%였다. [정중앙 확대와 평탄 기준](../../../Saved/GlassStudyQA/FQ_CenterDetail.jpg) · [정면·좌우·근접 사선 전후](../../../Saved/GlassStudyQA/FQ_Angles.jpg) · [편집기 정면 화면](../../../Saved/GlassStudyQA/FQ_Editor_Center.png)

ProceduralViewTilt 기본값은 이 창에서 0.94다. 0으로 내리면 같은 띠 위치와 러프니스에서 고정된 기울기를 비교할 수 있다. 눈에서 표면으로 향하는 방향과 창 중심 방향을 접선 공간에서 조합하고, 재질 내부의 고정된 측면 기준 방향을 사용해 띠 부위의 기울기를 제한적으로 보정한다. 실제 조명의 회전이나 카메라 좌표로 UV를 이동시키지 않는다. ProceduralBandPhase는 -0.19로 고정해 정중앙에서 넓은 띠가 산등성이와 바다에 걸친다.

ProceduralEdgeDefinition은 0.88이다. 0이면 양쪽이 동일한 가우시안 전이로 돌아간다. 띠 양쪽의 전이 폭은 길이 방향으로 천천히 변하며 픽셀 미분으로 최소 폭을 확보한다. 먼지 강도는 0이다. ProceduralSurfaceSoftening 1에서 표면용 G/B만 더 넓은 밉으로 읽고, 원본 G에 섞인 먼지 성분을 분리해 깨끗한 유리에서 잔점이 남는 현상을 줄였다. R 발광은 원래 샘플을 사용한다.

정면 정중앙, 양쪽 사선, 근접, 높은 위치와 낮은 위치를 PIE에서 촬영했다. 정면 고정 카메라로 광원의 yaw를 -71°, -53°, -35°로 바꾸고 비교한 뒤 -53°로 돌려두었다. 각도에 따라 세기는 달라지지만 양쪽 18° 회전에서도 가운데 반사가 남았다. 6cm씩 두 번 움직인 화면에서도 결의 이동을 확인했다. [다각도](../../../Saved/GlassStudyQA/ViewTilt_Final_Angles.jpg) · [정중앙과 조명 회전](../../../Saved/GlassStudyQA/ViewTilt_Final_Center_Light.jpg) · [정면·사선 외곽 확대](../../../Saved/GlassStudyQA/ViewTilt_Final_Edge_Crops.jpg) · [표면 세부와 작은 이동](../../../Saved/GlassStudyQA/ViewTilt_Final_SurfaceMotion.jpg)

### 판유리 두께와 굴절률

Observation glazing은 653×227cm의 엔진 기본 평면이다. Plate Optics 그룹의 정적 스위치 EnablePaneThickness를 켜고 PaneIOR를 1.52, PaneThicknessCm을 1.2로 설정했다. 평면의 거시 노멀로 공기에서 유리 안의 진행 방향을 구하고, 두 번째 면을 떠나는 평행 광선이 불투명 배경 깊이에서 만나는 위치를 화면 공간에서 추정한다. 절차 노멀은 하이라이트에만 사용한다. 엔진 기본 Refraction은 None으로 두어 왜곡 패스를 중복 적용하지 않는다. [평행판의 측방 변위](https://wp.optics.arizona.edu/jcwyant/wp-content/uploads/sites/13/2016/08/03-BasicAberrations_and_Optical_Testing.pdf#page=53) · [Epic의 평면 굴절 샘플링 설명](https://dev.epicgames.com/documentation/en-us/unreal-engine/refraction-using-pixel-normal-offset-in-unreal-engine)

처음에는 얇은 물체의 뒤쪽 깊이가 갑자기 바뀌는 곳에서 한쪽 윤곽만 더 움직였다. 짧은 출사 경로를 따라 앞쪽 깊이를 다시 찾도록 수정했다. 최종 1600×900 근접 사선에서 창 밖에 임시로 둔 막대의 좌우 윤곽 중앙값은 끔 599/661px, 12mm 594/654px, 30mm 588/648px였다. 막대는 PIE 검증에만 사용했다. 배경 패치의 수평 이동 추정치는 정면 중앙 약 0.01px, 근접 사선 원경 약 0.68px였다. [두께 끔/켬 구도](../../../Saved/GlassStudyQA/Plate_Proof_Angles.jpg) · [근접 막대 확대](../../../Saved/GlassStudyQA/Plate_Proof_Gauge.jpg)

PaneCutEdgeStrength 0.75는 관측실의 두 세로 창살과 외곽에서 광선이 유리 단면을 통과하는 좁은 구간의 흡수를 조절한다. 다른 크기의 창에서는 이 값을 0으로 두거나 해당 창 치수에 맞춰 단면 위치를 수정한다. IOR 1과 두께 0은 모두 굴절과 단면 흡수를 끈다. 흐림을 켠 경로는 굴절 위치에서 배경을 흐리며 앞의 창틀을 깊이로 제외한다. 화면 밖이나 전경을 가리키는 조회는 원래 픽셀로 되돌리고, 숨겨진 배경과 다른 반투명 물체는 복원하지 않는다. 큰 이동은 내부 렌더 해상도 기준 12px로 제한했다. [근접 창틀과 블러 대조](../../../Saved/GlassStudyQA/Plate_Proof_Controls.jpg) · [최종 편집기 정중앙 화면](../../../Saved/GlassStudyQA/Plate_Proof_Editor.png)

### 이전 고정 기울기 비교

Glazing reflection key는 창의 조명 채널 1에만 작용하는 0.8 lux 방향광이다. 확산광, 간접광, 볼류메트릭 산란과 그림자를 껐고, 채널 0의 기존 방 조명은 그대로 사용한다. 같은 조명 아래 평탄 노멀과 절차 노멀을 비교하면 사선에서 오른쪽 바다와 등대 방면에 곧은 반사 띠가 드러난다. 이전의 발광을 끈 일반 노멀은 MI_Glass_Observatory_NoFakeEmission, 최초 텍스처 반사는 MI_Glass_Observatory다. 당시의 조명을 재현하려면 Glazing reflection key도 끈다. [정면·사선 평탄/절차 노멀 비교](../../../Saved/GlassStudyQA/PaneNormal_Final_Comparison.jpg) · [사용자 편집 시점](../../../Saved/GlassStudyQA/PaneNormal_Editor_Final.png)

MI_Glass_Observatory의 SkyReflectionTexture에서 [T_Glass_SkyReflection 원본](Sources/T_Glass_SkyReflection.png)을 교체할 수 있다. 선형 Masks 텍스처의 R이 넓고 부드러운 반사와 가는 빛띠의 세기를 정한다. 검은 영역에서는 반사 기여가 0이다. Default Lit, Surface ForwardShading, AlphaComposite 조합으로 배경을 투과시키고 반사색을 더한다. UseProceduralPaneNormal이 꺼진 기본 분기에서는 T_Glass_Normal을 사용한다. 굴절 모드는 None이다.

| 인스턴스 입력 | 용도 |
| --- | --- |
| GlassTintCoverage RGB / A | 유리색 / 유리와 반사의 적용 영역 |
| EmissionRoughnessDust R / G / B | 독립 발광 / 표면 러프니스와 반사 마스크의 밉 바이어스 / 먼지에 의한 반사 감쇠 |
| FrontReflection / GrazingReflection | 정면 0.18, 사선 0.34. 유리 노멀과 시선 각도에 따라 보간 |
| ReflectionStrength / ReflectionColor | 텍스처 반사의 전체 세기와 색 |
| ReflectionTiling / ViewShift | 텍스처 반복과 시점 변화에 따른 UV 이동량 |
| GlassOpacity / DustAmount | 기본 불투명도 0.028과 먼지 강도 |
| EmissionStrength / EmissionColor | R 채널 발광의 세기와 색 |

사용자가 보던 가까운 역방향 사선에서 이전 유리를 숨기자 왼쪽 하늘의 검은 띠가 사라졌다. 유리를 숨겨도 남았던 하늘과 풀의 세로 늘어짐은 원경 UV가 이미지 가장자리에 고정된 결과였다. 상단은 원화의 하늘색으로 이어지게 하고 하단과 좌우는 원화 안쪽을 다시 샘플링하도록 바꿨다. 최종 PIE에서 같은 구도로 반사만 끈 경우와 유리 전체를 숨긴 경우를 각각 촬영했다.

- 편집기에서 본 [수정 전](../../../Saved/GlassStudyQA/Reflect_Old_EditorClose.png)과 [수정 후](../../../Saved/GlassStudyQA/Glass_PaintedSky_Editor.png)
- PIE [정면](../../../Saved/GlassStudyQA/Glass_PaintedSky_Front.png), [사선](../../../Saved/GlassStudyQA/Glass_PaintedSky_Oblique.png), [근접 역방향 사선](../../../Saved/GlassStudyQA/Glass_PaintedSky_Reverse.png)
- 같은 카메라의 [반사 끔](../../../Saved/GlassStudyQA/Glass_PaintedSky_ReflectionOff.png), [유리 숨김](../../../Saved/GlassStudyQA/Glass_PaintedSky_GlassOff.png)

### 대각선 하이라이트의 직선도

반사 텍스처의 띠 위치를 결정하던 두 사인파를 제거했다. 노멀과 시선에 따른 밝기는 픽셀별로 계산하고, 좌표 이동은 창 중심에서 카메라를 향하는 방향으로 창 전체에 동일하게 적용한다. 원본 1024 텍스처에서 같은 가는 띠의 반높이 양쪽 경계로 중심선을 구했다. 행마다 직선에서 벗어난 가로 거리의 RMS가 10.35픽셀에서 0.04픽셀로 줄었고 평균 폭은 10.00픽셀에서 9.89픽셀로 바뀌었다.

- 동일 편집기 구도의 [수정 전](../../../Saved/GlassStudyQA/Straight_User_Before.png), [텍스처만 수정](../../../Saved/GlassStudyQA/Straight_User_TextureOnly.png), [최종](../../../Saved/GlassStudyQA/Straight_User_After.png)
- 최종 PIE [정면](../../../Saved/GlassStudyQA/Straight_Front.png), [사선](../../../Saved/GlassStudyQA/Straight_Oblique.png)

### 카메라 각도에 따른 GGX 광택

데모 창은 기존 반사 텍스처 위에 카메라 각도에 따른 광택을 더한다. 유리의 접선 공간에서 시선으로 가상 입사 방향을 정하고, 실제 유리 노멀과 G 채널 러프니스로 GGX 분포, Smith 가시성, Schlick 프레넬을 계산한다. 기여량은 반사 텍스처 R, 베이스 A, 먼지 B로 제한한다. 넓은 띠와 가는 띠의 좌표는 그대로 쓴다. [Epic Games의 GGX 모델 설명](https://cdn2.unrealengine.com/Resources/files/2013SiggraphPresentationsNotes-26915738.pdf#page=3)

| MI_Glass_Observatory의 Camera GGX 파라미터 | 값 | 용도 |
| --- | --- | --- |
| CameraGGXStrength | 0.21 | 추가 광택의 전체 강도. 0으로 두면 직전 텍스처 반사만 남는다. |
| CameraGGXFront | 0.16 | 정면에서 적용하는 각도 가중치. 텍스처와 먼지 마스크는 계속 적용된다. |
| CameraGGXRoughnessBias | 0.30 | 추가 GGX를 계산할 때 G 채널 러프니스에 더하는 값. |

PIE에서 카메라와 노출을 고정하고 새 광택만 켜고 껐다. [네 구도 비교](../../../Saved/GlassStudyQA/GGX_FourViews.jpg)에서 왼쪽은 끈 화면, 오른쪽은 켠 화면이다. [실내 조명 이동 비교](../../../Saved/GlassStudyQA/GGX_LightComparison.jpg)에서는 사선 카메라를 고정한 상태로 포인트 라이트를 Y축으로 330cm 옮겼다. 두 조명 위치에서 추가 광택이 같은 띠 위에 남았으며, 머티리얼 그래프에서 해당 계산까지 입력을 역추적해 실제 조명 방향을 참조하지 않음을 확인했다.

### 유리 너머 배경 블러

MI_Glass_Observatory 계열 인스턴스의 **Background Blur** 그룹에서 `EnableBackgroundBlur`를 오버라이드하고 체크하면 켜진다. 기본값은 꺼짐이다. 같은 폴더의 MI_Glass_Observatory_Frosted는 이 스위치를 켜 둔 자식 인스턴스다. `BackgroundBlurRadiusPx`는 내부 렌더 해상도의 샘플 반경이며 기본값은 6, 범위는 0~14다. `BackgroundBlurAmount`는 원래 투과 배경과 흐린 배경의 혼합량으로 기본값은 1, 범위는 0~1이다.

UE 5.8.4 데스크톱 디퍼드 렌더러에서 SceneColor 노드로 불투명 장면의 복사본을 요청한다. 켠 분기에서는 중심과 주변 48곳을 대상으로 가우시안 가중치를 적용하며, 화면 밖이나 유리보다 앞에 있는 깊이의 샘플은 제외하고 가중치를 다시 정규화한다. AlphaComposite 출력에서 원래 투과량 중 블러로 교체할 비율만큼 배경색을 더하고 같은 양만큼 원본 배경 투과를 줄인다. 유리의 반사와 GGX는 별도로 합성한다. 다른 반투명 물체와 화면 밖 풍경은 이 복사본에 포함되지 않는다. [Epic의 SceneColor API](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UMaterialExpressionSceneColor?application_version=5.8)

끄고 켠 인스턴스의 스태틱 값을 조회하고, 스위치 입력을 역추적해 SceneColor와 블러 계산이 True 쪽에만 연결되어 있음을 확인했다. [정면·근접 사선 PIE 비교](../../../Saved/GlassStudyQA/Blur_Compare.jpg)에서 창틀과 실내 계기판은 선명하게 남았다. [앞뒤 메시 겹침 비교](../../../Saved/GlassStudyQA/Blur_3D_Overlap.jpg)는 PIE에서만 창 앞에 세로 막대, 창 뒤에 가로 막대를 두고 촬영했다. 뒤쪽 막대의 외곽만 흐려졌다.

#### 강도와 비용

Frosted 인스턴스로 만든 동일한 MID에서 반경 6을 고정하고 `BackgroundBlurAmount`를 0, 0.5, 1로 바꿨다. 이 방에서는 0.5일 때 등대 창문과 지붕이 읽히면서 잔디테일이 부드러워진다. 게임 내에서는 Create Dynamic Material Instance의 반환값에 Set Scalar Parameter Value를 호출해 조절할 수 있다. 블러를 장시간 쓰지 않는 창에는 스태틱 스위치가 꺼진 인스턴스를 할당한다. [강도 3단계와 등대 확대](../../../Saved/GlassStudyQA/Blur_Strength_Comparison.jpg)

RTX 5060 Laptop GPU, D3D12 SM6, 1401×675 정면 PIE 뷰포트에서 UE CSV Profiler로 각 조건을 72프레임씩 두 번 측정했다. 앞 8프레임과 끝 4프레임을 제외한 각 회차 중앙값으로 GPU/Translucency는 스태틱 Off 0.235~0.245ms, On·강도 0은 0.604~0.643ms, On·강도 1은 0.604~0.626ms였다. 이는 뷰 전체 반투명 패스의 측정치다. 스태틱 On은 장면색 복사본과 최대 색상 49탭·깊이 48탭을 쓰며, 화면 밖과 전경은 일찍 제외한다. 탭 수는 소스에서 센 상한이다. 넓은 창이 여러 겹 겹치면 처리하는 픽셀이 늘어난다. Android/iOS 설정의 모바일 디퍼드 선택은 확인했고 모바일 기기·패키지 비용은 측정하지 않았다.

### 프로시듀럴 노멀 실험

Materials의 M_Glass_ProceduralStudy는 평면 UV의 `2u+v`로 넓은 띠와 가는 띠의 기울기를 계산해 실제 Normal 핀에 연결한다. 샘플링 텍스처는 유리색·영역과 표면 마스크 두 장이다. MI_Glass_ProceduralNormal은 Emissive Color가 0인 기본 PBR 결과다. MI_Glass_ProceduralViewGGX는 같은 절차 노멀과 평탄 노멀에서 평가한 카메라 기준 GGX의 차이로 밝기를 더한다. 비교하려면 Observation glazing의 재질 슬롯 0에 원하는 인스턴스를 할당한다. 원래 창의 인스턴스는 MI_Glass_Observatory다.

[정면·사선 비교](../../../Saved/GlassStudyQA/Procedural_Comparison.jpg)에서 기본 실내 조명만으로는 순수 노멀의 띠가 거의 보이지 않았다. [정렬된 포인트 라이트와 평탄 노멀 대조](../../../Saved/GlassStudyQA/Procedural_Light_Aligned.jpg)에서는 반점이 대각선 기울기를 따라 갈라졌다. 가상 GGX 변형에서는 방의 조명을 옮기지 않아도 직선 띠가 나타났다. 통상 데스크톱 게임에서는 현재 반사 텍스처를 기준으로 사용하고, 패턴 텍스처를 줄이면서 띠의 가독성을 확보해야 하는 창에는 가상 GGX 변형을 선택할 수 있다. 두 실험 인스턴스는 하이라이트 비교용으로 배경 블러를 포함하지 않는다.

## 최초 제작과 검수

UE 5.8.4 Development Editor에서 MaterialEditingLibrary로 그래프와 인스턴스를 생성하고, 사용자 맵과 별개의 월드 에셋에 엔진 기본 액터를 배치해 저장했다. 기존 에디터의 미저장 레벨을 유지하면서 PIE 세션에서 저장된 맵으로 이동했다. 기본 폰 생성과 렌더링을 확인하고 두 카메라에서 1600×900 게임 화면을 촬영했다.

첫 렌더에서 정면의 넓은 띠가 희미했고 사선 오른쪽 끝 배경의 픽셀이 늘어났다. 띠의 밀도와 대비를 조절하고, 먼지 영역이 띠를 가로지르게 배치했으며, 원경의 수평 투영을 수정했다. 최종 렌더에서 배와 등대의 윤곽을 확인했다. 같은 사선 카메라에서 PIE 전용 동적 인스턴스의 DustAmount를 0으로 바꾸자 끊겼던 선이 다시 이어졌다.

- [정면](../../../Saved/GlassStudyQA/Glass_Front.png)
- [사선](../../../Saved/GlassStudyQA/Glass_Oblique.png)
- [같은 카메라에서 먼지를 끈 대조 화면](../../../Saved/GlassStudyQA/Glass_Oblique_NoDust.png)

캡처는 이 개발 머신의 Saved 폴더에 있다. 에셋 레지스트리에서 샘플 패키지 17개의 직접 종속성을 조회해 MCP 참조가 없음을 확인했다. 패키징과 모바일 기기 성능은 검증 범위 밖이다.

## 이전 방향성 노멀 버전

데모 창에서 밝은 띠를 제거하고 정면에서는 배경이 먼저 읽히도록 조정했다. 기존 노멀에 대각선 기울기를 합성하고, G 채널 러프니스와 B 채널 먼지 감쇠를 적용한다. 평판의 버텍스 노멀과 픽셀 노멀의 차이에 반응하는 굴절을 사용했다. 사선의 해안선이 번져 보인 첫 시도에서 굴절값을 1.055에서 1.032로 낮췄다. [Epic Games의 Pixel Normal Offset 설명](https://dev.epicgames.com/documentation/en-us/unreal-engine/refraction-using-pixel-normal-offset-in-unreal-engine)

PIE에서 이전 정면·사선 카메라와 동일한 구도로 1600×900 화면을 촬영했다. 중간 시점도 검수했다. 사선의 방향성 노멀만 0으로 만든 비교 화면에서는 오른쪽 작은 창의 해안선 주변에서 미세한 차이가 보인다. 이전 렌더는 위에 보존했다.

- [정면](../../../Saved/GlassStudyQA/Glass_Subtle_Front.png)
- [중간 시점](../../../Saved/GlassStudyQA/Glass_Subtle_Mid.png)
- [사선](../../../Saved/GlassStudyQA/Glass_Subtle_Oblique.png)
- [사선에서 방향성 노멀만 끈 대조](../../../Saved/GlassStudyQA/Glass_Subtle_Oblique_NormalOff.png)


