# RXSkySystem 구름 작업

구름의 음영 단계와 하늘색 혼합은 [음영 커브 사용법](Cubeless/Curves/README.md)을 참고합니다.

VDB 구름 제작과 베이킹 기능의 실제 에셋·실행 코드를 이 폴더 아래로 이동했습니다.

| 작업 | 경로 (`/Game/RXSkySystem` 아래) |
| --- | --- |
| 구름 위치·크기 편집 | `CloudAuthoring/Studies/Study_03_AnvilCrown/L_Study_03_AnvilCrown` |
| 구름 제어 BP·밀도장 머티리얼 | `CloudAuthoring/VolumetricCloud/LiveEditing` |
| 실제 사용한 VDB 원본 | `VDB` |
| 베이킹 레벨 | `Baking/Maps/L_RXSkyBaking` |
| 베이킹 중간 결과 검수 | `Baking/Maps/L_RXSkyBaking_Preview` |
| 새 구름을 적용한 최종 RX 검수 | `Cubeless/Maps/L_RXSkySystem_Cubeless` |
| 원본 RX 검수 | `Maps/L_RXSkySystem_Preview` |

실행 코드는 `Content/RXSkySystem/Python`에 있습니다. `Content/Python/init_unreal.py`는
시작 시 이 경로를 등록하는 역할만 더하며, `import rxsky_baking`,
`import cubeless_cloud_authoring` 같은 기존 호출 이름은 유지합니다.
베이킹은 명시적으로 실행할 때만 시작됩니다.

Study03 아웃라이너의 `RXSkySystem/Archive_VDB_Sources`에는 보관용 원본 36개
(VDB 28개·그룹 7개·이전 렌더러 1개)가 그룹별로 정리되어 있습니다.
이 액터들은 에디터 시작 시 숨기도록 저장했습니다. 실제 편집은 `CLOUD_…`와
`GROUP_…` 액터를 사용합니다. 보관본을 다시 보려면 해당 폴더의 액터를 선택하고
Visibility → Show Selected at Startup 및 Show Selected를 사용합니다.

VDB 교체는 `CLOUD_…` 액터의 `SourceVolume`에서 합니다. `Bounds Reference Volume`
(`BoundsReferenceVolume`)의 복셀 크기·원점·해상도로 배치 범위를 계산하므로,
새 VDB는 기존 바운딩 박스 안에 맞춰집니다. 액터 위치·회전·스케일은 유지됩니다.
기준값이 비어 있으면 처음 활성화되는 SourceVolume을 기준으로 기록합니다.
기준값을 None으로 초기화하면 현재 VDB의 원본 범위를 새 기준으로 사용합니다.
VDB를 잠시 None으로 비워도 이미 기록한 기준은 유지됩니다. 복제한 액터도 기준을
물려받습니다. 기존 28개 구름의 기준은 교체 전 소스로 설정했습니다.

이 보정은 VDB의 전체 바운딩 박스를 맞춥니다. 내부의 빈 공간·밀도 분포가 다르면
보이는 실루엣 크기는 달라질 수 있으며 `Density`, `EdgeCut`, `DetailMip`는 자동으로
바꾸지 않습니다. 기준 VDB 참조는 크기 계산용이고 실제 밀도 샘플은 SourceVolume을
사용합니다. 이 계산은 네이티브 BP에 있어 실행 시 Python/UnrealMCP가 필요 없습니다.

사용하지 않은 VDB 라이브러리와 미완료 실험 자료는 기존 폴더에 남깁니다.
이동 과정의 리디렉터 13개는 예제 레벨 9개의 참조를 갱신한 뒤 제거했습니다.
최종 RX 하늘은 제작용 VDB·베이킹 시스템·UnrealMCP에 의존하지 않습니다.

구름 배치 편집 → 검수한 배치를 새 이름으로 고정 → 베이킹 → RX 채널 패키징 →
Cubeless 검수 레벨 적용 순서로 사용합니다. 기존 베이크를 덮어쓰지 않고 새 버전을
만든 뒤 `Cubeless/active_package.json`과 머티리얼 인스턴스의 적용 대상을 전환합니다.

2026-09-15 품질 베이크: `Cubeless_RXPair4K_20260915`를 기존 Cubeless 검수 레벨에
적용했습니다. 2K 큐브 면 × 8회 누적 × 11패스(528회)를 캡처한 뒤 4K RX
채널로 투영·패키징합니다. 완성된 2K 이미지의 업스케일은 사용하지 않습니다.
안정화된 Cubeless SVT 캡처 샘플 설정은 유지합니다. 최종 HDR 텍스처 두 장은
4096², 선형 RGBA, 전체 밉 상주이며 기존 2K 대비 텍스처 메모리가 약 4배입니다.
이전 2K 결과는 보존되어 있으며 `active_package.json`의 `previous_outputs`로 확인할 수 있습니다.
