# Blender Agent Skills v1.4.3 조사

2026-12-10에 공개 저장소의 커밋 `6a3a46fe136f07a00f27ac961d6cb3762057e7a0`을 기준으로 조사했다. Windows에서 발견한 Blender 5.1.1로 저장소의 테스트 씬을 실행했다. 결과는 Blender 안에서 에셋을 만들고 검사하는 단계까지 뒷받침한다. UE 5.8 임포트와 프로젝트 에셋의 품질은 이번 실험 범위 밖이다. [조사 버전](https://github.com/EL4CTEO/blender-skills/tree/v1.4.3)

## 구성과 실행 방식

28개 스킬은 모델링·스컬프팅, UV·재질·베이킹, 리깅·애니메이션·의상·헤어, 지형·날씨·조명, 렌더·영상, 최적화·내보내기·검수를 다룬다. 각 분야의 지시문이 작업 순서와 검사 항목을 제시하고, 세부 작업은 Blender Python API인 `bpy`로 수행한다. 스킬별 `scripts/` 아래에서 공통 모듈 사본인 `_bpyx.py`를 제외하고 Python 파일 42개를 확인했다. 작업 전체를 설명하는 레시피와 개별 파일을 처리하는 스크립트는 역할이 다르다. [목록](https://github.com/EL4CTEO/blender-skills/blob/v1.4.3/README.md) · [작업 레시피](https://github.com/EL4CTEO/blender-skills/blob/v1.4.3/skills/blender-workflow-recipes/SKILL.md)

열린 씬에서는 Blender MCP의 Python 실행 도구를 통해 스크립트를 불러와 `run(...)`을 호출한다. 파일 단위 작업에서는 `run_in_blender.py`가 Blender를 백그라운드로 띄우고 결과를 JSON으로 돌려준다. 기본값은 초기 설정으로 시작하며, `BLENDER_EXE`로 실행 파일을 고를 수 있다. 이번 검증은 후자의 백그라운드 실행 방식을 사용했다. [실행 방식](https://github.com/EL4CTEO/blender-skills/blob/v1.4.3/skills/blender-core/SKILL.md) · [실행기](https://github.com/EL4CTEO/blender-skills/blob/v1.4.3/skills/blender-core/scripts/run_in_blender.py)

## 작업별 판단

| 작업 | 실제로 제공하는 기능 | 적용할 때 확인할 점 |
|---|---|---|
| 메시 검수 | 겹쳐 깜박이는 면, 공중에 분리된 부품, 뒤집힌 노멀, UV 겹침, 누락 텍스처를 검사한다. 여러 각도의 검토 이미지도 만든다. | `ok`는 검사가 실행됐다는 뜻이고 합격 여부는 `pass`가 나타낸다. 기본 30만 tris를 초과하면 겹친 면과 분리 부품 검사를 생략하고 경고를 남긴다. 의도적으로 포갠 UV도 사람이 판정한다. [QA 코드](https://github.com/EL4CTEO/blender-skills/blob/v1.4.3/skills/blender-asset-qa/scripts/qa_check.py) |
| 게임용 소품 | LOD를 만들고, 베이크 범위를 지정해 노멀·AO·러프니스 등을 생성한다. DirectX 노멀과 ORM 채널 패킹을 지원한다. | v1.4.3은 지정한 숨김 LOD의 내보내기 누락과 주변 물체가 AO에 끼치는 문제를 수정했다. UE에서 실제로 만들어진 LOD 수와 텍스처 채널을 확인하는 단계가 남는다. [베이킹 코드](https://github.com/EL4CTEO/blender-skills/blob/v1.4.3/skills/blender-texture-baking/scripts/bake_maps.py) · [변경 기록](https://github.com/EL4CTEO/blender-skills/blob/v1.4.3/CHANGELOG.md) |
| 캐릭터 애니메이션 | 이름이나 JSON으로 매핑한 본의 기준 자세 대비 회전 변화를 옮기고, 골반 높이 비율로 이동량을 보정한다. 루프 경계의 자세 차이와 속도 급변을 검사한다. | 입력으로 애니메이션이 있는 리그가 필요하다. 기본 자세 차이, 지지발 미끄러짐, Manny/Quinn 전용 본과 기존 애니메이션 직접 재생은 별도 평가 항목이다. [리타기팅](https://github.com/EL4CTEO/blender-skills/blob/v1.4.3/skills/blender-animation/scripts/retarget.py) · [애니메이션 테스트](https://github.com/EL4CTEO/blender-skills/blob/v1.4.3/tests/test_animation.py) |
| 얼굴 | ARKit 52개 이름을 가진 셰이프 키를 준비하고, 기존 표정의 좌우 분리·미러링·드라이버 연결을 지원한다. | 새 키는 기본 얼굴 형상에서 시작한다. 눈 감기나 입 벌리기처럼 실제로 움직이는 모양은 별도의 조형이나 소스 데이터가 필요하다. [셰이프 키 코드](https://github.com/EL4CTEO/blender-skills/blob/v1.4.3/skills/blender-facial-shapekeys/scripts/shapekeys.py) |
| 스타일라이즈드 환경 | Blender의 셰이더와 조명으로 툰 룩을 만들고 비·눈·젖은 표면의 표현을 구성한다. | Blender에서 목표 룩을 결정하는 데 활용할 수 있다. 실시간 엔진용 자료는 Niagara 파티클과 머티리얼로 구현하는 방법을 설명한다. 이 경로로 UE 에셋을 자동 생성하는 동작은 확인하지 않았다. [툰 셰이더](https://github.com/EL4CTEO/blender-skills/blob/v1.4.3/skills/blender-stylized-npr/SKILL.md) · [엔진별 날씨 구현](https://github.com/EL4CTEO/blender-skills/blob/v1.4.3/skills/blender-weather-fx/references/realtime-engines.md) |

## 공개 검증과 로컬 재현

작성자가 명시한 최소 버전은 Blender 5.2 LTS다. 해당 커밋의 GitHub Actions에서 Linux Blender 5.2.3과 5.3.0, Windows 설치기, 정적 검증 작업이 모두 성공했다. Linux의 Blender 작업은 GPU 문맥을 요구하는 테스트를 건너뛰도록 구성돼 있다. [해당 CI 실행](https://github.com/EL4CTEO/blender-skills/actions/runs/47897197036) · [CI 설정](https://github.com/EL4CTEO/blender-skills/blob/v1.4.3/.github/workflows/ci.yml)

로컬에서는 임시 폴더에 소스를 받아 `BLENDER_EXE`를 5.1.1로 지정했다. 저장소 루트에서 `python tools/run_tests.py test_qa::` 형태로 아래 여섯 그룹을 실행했다. QA는 먼저 `BAS_SKIP_GPU=1`로 검사한 뒤 생략된 검토 이미지 테스트 두 개를 `BAS_SKIP_GPU=0`으로 다시 실행했다. 고유 테스트 31개 중 30개가 통과했다. [테스트 러너](https://github.com/EL4CTEO/blender-skills/blob/v1.4.3/tests/run_all.py)

| 테스트 그룹 | 통과 | 실패 | 검증 내용 |
|---|---:|---:|---|
| `test_qa` | 14 | 0 | 메시·UV·재질 검사, 검토 이미지 생성 |
| `test_optimization` | 4 | 0 | LOD 단순화, 메시 예산, LOD·충돌 메시 집계 |
| `test_baking` | 3 | 0 | 하이→로우 및 자체 베이크, AO 간섭, ORM |
| `test_animation` | 4 | 0 | 리타기팅, 액션 베이크, 루트 이동, 루프 |
| `test_facial` | 1 | 0 | ARKit 키, 좌우 분리, 미러링, 드라이버 |
| `test_export` | 4 | 1 | 실패는 모든 프리셋을 순서대로 실행하는 파일 왕복 테스트에서 발생 |

실패 원인을 찾기 위해 같은 테스트의 입력과 검증 조건을 유지하고 프리셋만 하나씩 지정했다. 10개 중 9개가 통과했다. `unreal`, `unreal_skeletal` 및 일반 `gltf`가 통과했고, `web`만 glTF exporter에 `export_meshopt_compression_enable`을 전달할 때 `TypeError`가 발생했다. 이 테스트는 2단위 큐브와 간단한 캐릭터를 내보낸 뒤 Blender에서 다시 읽어 크기를 검사한다. 프로젝트 캐릭터, 엔진 임포터, 루트 모션 재생은 이 테스트에 들어 있지 않다. [내보내기 프리셋](https://github.com/EL4CTEO/blender-skills/blob/v1.4.3/skills/blender-export-pipelines/scripts/export_asset.py) · [테스트 원문](https://github.com/EL4CTEO/blender-skills/blob/v1.4.3/tests/test_export.py)

UE 소켓에는 문서 간 차이도 있다. 저장소의 Unreal 참고 문서는 `SOCKET_<Name>`으로 줄여 쓰지만 Epic의 FBX Static Mesh 가이드는 렌더 메시 이름을 포함하는 `SOCKET_[RenderMeshName]_##`를 명시한다. 예를 들어 `SM_Crate`의 첫 소켓은 `SOCKET_SM_Crate_00` 형태다. 프로젝트에서 FBX를 평가할 때에는 이를 지키고 임포트된 소켓을 확인하는 편이 적절하다. [저장소 Unreal 가이드](https://github.com/EL4CTEO/blender-skills/blob/v1.4.3/skills/blender-export-pipelines/references/unreal.md) · [Epic FBX Static Mesh 가이드](https://dev.epicgames.com/documentation/en-us/unreal-engine/fbx-static-mesh-pipeline-in-unreal-engine)

## 공개 데모 해석

저자의 Nova 사례는 5,370 tris 원본을 목표 2,685 tris로 줄이는 작업이다. 스킬 미사용 결과는 2,685 tris, 사용 결과는 2,665 tris였다. 겹친 삼각형 쌍은 각각 22개와 0개, UV 중첩률은 34%와 0.02%였다. 양쪽 모두 격리 폴더 밖에 있는 컬러 텍스처를 불러오지 못했다. 같은 모델로 조건별 한 번씩 실행했고 저장소 자체 QA 도구로 채점했다. 검수 가능한 오류의 감소를 보여주는 사례지만, 반복 실험에 근거한 평균 품질이나 절약 시간은 산출할 수 없다. [작성자의 비교 자료](https://el4cteo.github.io/blender-skills/comparison/)

## 설치 범위와 도입 순서

MIT 라이선스로 배포한다. Windows PowerShell 설치기의 기본 대상은 사용자 홈의 `.claude/skills`와 `.agents/skills`다. `-Agent codex -Project <경로> -Skills blender-core,blender-asset-qa`는 대상 프로젝트의 `.agents/skills` 아래로 범위를 좁힌다. 기본 동작은 복사이며 같은 이름의 기존 스킬 폴더는 교체한다. [설치기 소스](https://github.com/EL4CTEO/blender-skills/blob/v1.4.3/install/install.ps1) · [라이선스](https://github.com/EL4CTEO/blender-skills/blob/v1.4.3/LICENSE)

현재 프로젝트에는 메시 QA와 검토 이미지 생성을 먼저 도입할 가치가 있다. 결과를 눈으로 대조할 수 있고 로컬 5.1.1에서도 해당 테스트가 모두 통과했다. 다음 후보는 소품 하나를 대상으로 한 LOD·베이크·FBX 내보내기다. 그 경우 프로젝트의 일반 UE 에디터에서 원본 대비 크기, 피벗, LOD 수, 소켓과 충돌, 노멀 방향, ORM 채널까지 대조하면 도입 판단의 근거가 생긴다. 이번 조사는 스킬 설치, Blender 업그레이드, 실제 에셋 수정이나 UE 임포트를 포함하지 않았다.
