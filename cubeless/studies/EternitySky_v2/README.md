# 영원의 하늘 v2

[비교용 돔](../../../Content/Study/EternitySky_v2/BP_EternitySkyDome_Compare.uasset) 하나를 배치하고 돔 안에서 위를 본다. 기존 돔은 함께 표시하지 않는다. 왼쪽은 SilverFold와 같은 계산이고 오른쪽은 v2다. MI_EternitySky_Compare의 OriginalFraction을 0으로 바꾸면 전체가 v2, 1이면 전체가 원본 방식이다. [v2 전용 돔](../../../Content/Study/EternitySky_v2/BP_EternitySkyDome_v2.uasset)은 기본값이 0이다.

기존 영원의 하늘의 불투명 돔, 시선 투영, 함수, 원화와 잔결을 재사용한다. XuanWo Cover의 보조 벡터는 T_EternitySilverFoldCurrent의 RG를 다른 위치에서 한 번 더 읽어 구현했다. T_EternityNoise로 기류를 흔들고 T_EternityAsperitasSilverFold의 밝은 능선을 천정에 회전시켜 더한다. MF_EternityView의 Ray가 YZX 순서여서 y가 고도축이고 zx가 수평면이다. 명조 에셋과 날씨 전환 시스템은 사용하지 않는다.

MI_EternitySky_v2에서 WindStrength(0.065), SecondaryFlow(0.65), TopSpin(0.075), TopStrength(1.35)를 조정한다. Speed를 0으로 두면 전체 흐름을 정지할 수 있다.

UE 5.8.4에서 두 BP 컴파일과 저장, 두 시점의 42°·86° SceneCapture, 원본 28개 파일의 SHA-256 보존을 확인했다. 현재 버전은 [비교 레벨](../../../Content/Study/EternitySky_v2/L_EternitySky_v2.umap)에서 확인한다. PIE와 패키징은 실행하지 않았다.

## 천정 외곽

[L_EternitySky_v2_Full](../../../Content/Study/EternitySky_v2/L_EternitySky_v2_Full.umap)에서 v2 전체 화면을 확인한다. 영원 v2 렌더를 바탕으로 ImageGen으로 [외곽 텍스처](../../../Content/Study/EternitySky_v2/Textures/T_EternityZenithOuter.uasset)를 확장했다. OuterCloud는 천정 중심을 둘러싼 구름에만 섞인다. 붓결의 밝기와 기존 구름의 굴곡에 따라 혼합 폭이 달라진다. 중심은 원형 투영을 유지하고 회전각은 FlowTime × TopSpin × 0.48이다. 외곽에서는 기존 하늘의 비중을 높여 나선이 구름층으로 자연스럽게 이어지도록 했다.

T_EternityZenithOuter의 원화는 에디터에서 PNG로 내보낼 수 있다. 원화 크기는 1254×1254이고 UE 빌드 크기는 2048×2048이다. v2 전용 레벨에서 낮은 밉만 상주할 때 붓결이 흐려져 원본 영원 텍스처와 같이 Never Stream을 켰다. 에디터에서 이 텍스처의 GPU 메모리 사용량은 24 KiB에서 약 21.4 MiB로 늘었다.

현재 외곽 원화는 기존 T_EternityAsperitasLayered를 참고해 부드러운 구름층으로 다시 그렸다. T_EternityZenithOuter만 BC7 선형 색상으로 변경했다. Never Stream과 2048×2048 빌드 크기를 유지한 상태로 이 텍스처의 에디터 GPU 메모리 사용량은 22,413,312바이트에서 5,636,096바이트로 줄었다.

TopFlowStrength는 천정 안쪽 고리와 외곽 원화의 두 위상 흐름 강도를 조절한다. 기본값 1.55에서 T_EternitySilverFoldCurrent의 RG를 접선 및 반경 방향에 적용하고 B로 위상을 바꾼다. 0에서는 나선형 배치와 전체 회전은 유지하고 Top의 국소 흐름은 끈다. TopScale 기본값은 0.85다.
