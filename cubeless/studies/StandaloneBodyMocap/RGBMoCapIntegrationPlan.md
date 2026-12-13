# RGB MoCap과 Cubeless Body Mocap 연동 계획

2026-12-10 · Windows / UE 5.8 · 조사 및 설계

## 결론

Cubeless에서 영상을 열고 전신 추출 방식을 고른 뒤 Quinn 애니메이션을 저장하는 흐름은 구현 가능성이 높다. 가장 작은 검증 단위는 **RGB MoCap이 내보낸 Quinn FBX 한 개를 우리 프로젝트의 기존 스켈레톤으로 불러와 같은 시각의 원본 영상 및 CHMR 결과와 비교하는 것**이다. 이 경로는 학습 모델 변환이나 새 리타기터 제작 없이 시험할 수 있다. 품질과 비용이 확인되면 같은 작업을 Cubeless 창에서 자동화한다. 이번 조사에서는 코드와 문서를 대조했다. 외부 모델 실행과 FBX 왕복은 후속 검증이다.

조사 대상은 이전에 살펴본 [Chamiseul 포크](https://github.com/mayalhc/Chamiseul_RGBMocap)의 원본인 toyxyz RGB MoCap이다. 아래 기능·명령·라이선스의 기준은 원본 커밋 [90f5a4f](https://github.com/toyxyz/toyxyz_RGBMocap/tree/90f5a4fee34d6a8a6099113f22020f4a92ddeaaf)이다.

## 기존 구현과 연결 지점

| 기능 | Cubeless에서 확인한 동작 | 설계에 미치는 영향 |
|---|---|---|
| 영상·구간 | 같은 창에서 원본 영상, 구간, 분석 FPS, 동기 미리보기를 다룬다. 창 API의 구간 끝은 제외 경계다. | RGB 작업에도 원본 시간과 결과의 첫 프레임 시각을 기록한다. 비교 영상과 결과가 한 프레임씩 밀리는 문제를 먼저 찾는다. |
| 전신·사람 선택 | 기본 경로는 Detectron2 첫 검출, SAM2 추적, CHMR 전신 추정, 지면 변환·접지 최적화, 본 베이크와 IK 리타기팅 순이다. 시작 시 첫 번째 검출의 점수가 0.7 이상일 때 그 사람을 선택한다. | MVP는 한 명이 나온 영상으로 비교한다. 다인 영상에서 한 사람을 지정하는 기능은 RGB의 사람 탐색 및 ID를 연결해 별도로 확장할 수 있다. |
| 손·발 | 일반 실행은 HandFlow와 손가락 관절 보정을 선택할 수 있다. WiLoR·MediaPipe는 진단 경로다. 발 고정과 발바닥 지면 보완도 이미 있다. | 외부 모델 자체의 손과 접지를 먼저 평가한다. 같은 부위의 보정을 두 번 적용하면 어느 단계에서 좋아졌는지 알 수 없다. |
| 리뷰·저장 | 기존 창은 전신·HandFlow와 손가락 보정 조합을 표시·내보낸다. `SelectResult(bool HandFlow, bool FingerCorrection)`는 이 네 조합을 표현한다. | 외부 결과에는 모델·사람·구간을 가진 별도 테이크 선택이 필요하다. 기존 조합의 의미와 저장 대상 소유 확인을 그대로 쓴다. |
| 대상 스켈레톤 | 우리 쪽은 SMPL 소스에서 Manny 계열로 베이크하며 기본 미리보기는 Quinn이다. RGB의 UE5 프로필은 이미 선택한 마네킹으로 리타기팅해 FBX에 기록한다. | 외부 FBX는 기존 `SK_Mannequin`으로 직접 가져온다. 그 뒤 우리 SMPL→Manny 리타기팅을 다시 적용하면 비율·발 간격을 이중 보정할 수 있다. |

현행 구현 근거는 [플러그인 사용 흐름](../../../Plugins/CubelessBodyMocap/README.md), [추적·접지·베이크 소스](../../../Plugins/CubelessBodyMocap/Source/CBMEditor/Private/CubelessMocap.cpp), [계산 옵션](../../../Plugins/CubelessBodyMocap/Source/CBMEditor/Public/CubelessMocapSettings.h), [창 API](../../../Plugins/CubelessBodyMocap/Source/CBMEditor/Public/CubelessMocapWindowLibrary.h)에서 확인했다.

## 외부 후보

| 후보 | 영상에서 얻는 결과 | 이번 계획에서의 용도 |
|---|---|---|
| FlowHMR | 단일 영상에서 SMPL-H 전신과 손가락을 추정한다. 고정 카메라는 카메라 추정 단계를 생략할 수 있고, 이동 카메라는 별도 추정 단계를 사용한다. | 첫 품질 비교 후보. 고정 카메라에서 시작해 이동 카메라 클립으로 확장한다. 원본 프로젝트가 소개한 품질 평가는 주관 평가이므로 우리 영상에서 판단한다. |
| ExMR | 단일 영상에서 SMPL-X 전신과 손가락을 얻는다. 앱의 초기 기본 모델이며 고정 카메라와 이동 카메라 모드가 있다. | 연구용 비교 후보. FlowHMR의 처리 시간이 길거나 손·발 결과가 엇갈리면 같은 조건에서 비교한다. |
| GVHMR | RGB 앱의 CLI 경로에서는 고정 카메라 전신을 처리하며 손가락은 선택적 HandFlow 단계가 맡는다. | 몸만 비교하거나 특이 자세를 확인할 때의 후순위 후보. |
| 인물 선택·접지 편집 | 사람 탐색 후 처리할 ID를 지정할 수 있다. 발·손 접촉 구간을 타임라인이나 CLI로 수정하고 다시 보정할 수 있다. | 모델보다 대상 혼동이나 접지 시점이 문제라면 이 기능부터 연결할 가치가 있다. 접지 구간을 수정한 결과는 별도 테이크로 비교한다. |
| 다중 시점·실시간 | MAMMA는 시간 동기화된 두 대 이상의 고정 카메라를 사용한다. Unreal Live Link는 재생 중인 결과 스트리밍과 베이크를 지원한다. 웹캠 실시간 추론은 별도의 RGB MoCap Live 프로젝트다. | 다중 시점은 촬영 동기화와 카메라 정합이 필요하다. 실시간은 지연·프레임 손실 기준이 필요하다. 둘 다 오프라인 파일 연동 이후의 독립 과제다. |

기능과 설정은 [모델별 입력·출력](https://github.com/toyxyz/toyxyz_RGBMocap/blob/90f5a4fee34d6a8a6099113f22020f4a92ddeaaf/docs/models/README.md), [FlowHMR 카메라·메모리 옵션](https://github.com/toyxyz/toyxyz_RGBMocap/blob/90f5a4fee34d6a8a6099113f22020f4a92ddeaaf/docs/models/FLOWHMR.md), [접촉 편집 CLI](https://github.com/toyxyz/toyxyz_RGBMocap/blob/90f5a4fee34d6a8a6099113f22020f4a92ddeaaf/docs/CLI.md), [Unreal 연결 문서](https://github.com/toyxyz/toyxyz_RGBMocap/blob/90f5a4fee34d6a8a6099113f22020f4a92ddeaaf/docs/UNREAL_LIVE_LINK.md)를 기준으로 삼았다.

## 단계별 구현과 판단 기준

1. **Quinn FBX 왕복을 확인한다.** 실행 환경과 필요한 모델 파일을 공식 CLI의 `check`, `models list`로 점검한다. 기존 단일 인물 영상에서 5~10초 구간 하나를 30fps로 처리한다. `export --fbx-profile ue5_mannequin --ue5-target quinn`을 사용하고 메시 포함을 끈다. UE Interchange에서 **Import Only Animations**, 기존 **SK_Mannequin**을 선택한다. **SKM_Quinn**을 미리보기 메시와 Retarget Source Asset으로 지정한다. 원본의 시작·끝 동작, 프레임 수, 손의 좌우, 골반 높이, 이동축을 확인하고 애셋을 다시 열어 재생한다. 이 단계는 외부 테이크를 가져오는 기술적 타당성을 판정한다. [공식 Quinn FBX 설정](https://github.com/toyxyz/toyxyz_RGBMocap/blob/90f5a4fee34d6a8a6099113f22020f4a92ddeaaf/docs/USER_GUIDE.md#ue5-mannequin-fbx)
2. **현재 방식과 차이를 측정한다.** test2와 test3 전체를 같은 구간·해상도·FPS로 맞춰 현재 실사용 결과(CHMR + HandFlow)와 FlowHMR 결과를 비교한다. 전신 원본도 별도 보관하고 양쪽 손·접지·평활화 옵션을 기록한다. 동일한 루트 이동 모드를 사용한다. RGB의 Root Motion은 수평 이동을 root에, 수직 이동과 방향을 pelvis에 기록하므로 최종 발 위치는 월드 좌표에서도 비교한다. 카메라가 이동하는 별도 영상에서는 정지한 배우의 루트가 카메라를 따라 움직이는지 확인한다.
3. **효과가 확인된 방식만 Cubeless 창에 연결한다.** 전신 추출 방식에 기존 CHMR과 외부 모델을 나란히 두고, 사용자에게 설치된 RGB 실행 환경을 지정받는다. 실행 준비 확인 → 구간·사람 ID로 재구성 → 결과 테이크 확인 → Quinn FBX 내보내기 → UE 애니메이션 가져오기 → 동기 비교의 순서다. 설치·모델 누락, 취소, GPU 메모리 부족을 구분해 표시한다. 입력 파일 지문·구간·FPS·모델 버전·사람 ID·카메라/보정 설정·대상 스켈레톤별로 작업 폴더를 분리하고, 성공한 결과만 선택 목록에 추가한다. 초기 기술 검증은 외부 프로세스와 UE 에디터 Python으로 가능하다. 기존 모캡 창의 C++ 통합은 별도 구현 범위다.
4. **플러그인 자체 추론이 필요할 때만 모델 워커를 내장한다.** 선행 조건은 2단계의 품질 이점과 사용·배포 권한이다. 선택한 모델의 버전 고정 Python 환경을 플러그인 전용으로 준비하고, 모델 출력의 관절 순서·기준 자세·회전 표현·좌표계·단위·루트 이동·프레임 시각을 명세한다. FlowHMR의 SMPL-H와 우리 베이크의 프레임당 165개 SMPL-X 포즈 값 사이에는 명시적인 매핑이 필요하다. 1단계의 외부 FBX를 기준 결과로 삼아 자세와 루트 변환을 검증한다. 게임에는 표준 `UAnimSequence`만 전달하고 추론 환경은 제작 PC에서 사용한다.

### 공식 CLI를 이용한 첫 검증 예시

아래는 RGB MoCap 설치 폴더에서 수행할 명령 예시다. 입력 영상과 작업 폴더는 실제 시험 경로로 치환한다. 첫 예시는 고정 카메라 영상의 0~8초를 가정한다. 분석 FPS·보정 옵션과 출력 루트 모드는 실행 버전의 설정과 함께 기록한다.

```powershell
.\RGBMoCapCLI.cmd check --model flowhmr --json
.\RGBMoCapCLI.cmd models list --workflow flowhmr --json
.\RGBMoCapCLI.cmd reconstruct "D:\clips\test2.mp4" --model flowhmr --project "D:\takes\test2_flow" --camera static --start 0 --end 8
.\RGBMoCapCLI.cmd project inspect "D:\takes\test2_flow" --model flowhmr --json
.\RGBMoCapCLI.cmd export "D:\takes\test2_flow" --model flowhmr --fbx-profile ue5_mannequin --ue5-target quinn --output "D:\takes\test2_flow\test2_quinn.fbx"
```

### 수용 기준

| 질문 | 확인 방법과 판단 |
|---|---|
| 동일한 순간을 비교하는가? | 원본 첫·끝 동작과 중간의 빠른 동작을 대조한다. 제안 기준은 기준 영상 대비 한 분석 프레임 이내다. 원본 구간 오프셋·리샘플링·참조 포즈 프레임을 먼저 점검한다. |
| 손과 다리의 어떤 동작이 개선됐는가? | test2의 3.2·5.5·7.7초 전후에서 손 검출 누락, 겹침 후 좌우, 새끼손가락 자세를 본다. test3의 약 20.03초에서 가려진 무릎 굽힘과 양발 깊이 순서를 확인한다. 전체 영상도 재생해 다른 구간의 퇴화를 기록한다. [기존 손 검토](HandGeometry20261108.md) · [기존 무릎 검토](FootMR20261108.md) |
| 발 고정이 실제 동작을 보존하는가? | 같은 사람이 표시한 지지 구간으로 양발의 월드 발바닥 속도 p95(cm/s)와 바닥 침투(cm)를 비교한다. 발을 떼는 프레임·빠른 회전도 확인한다. 영상에 깊이 정답이 없으므로 이 값은 접지 품질의 대리지표다. |
| 이 PC에서 반복 제작이 가능한가? | 현재 GPU 조회값은 RTX 5060 Laptop, 8,151 MiB다. 동일 영상의 최초 실행과 캐시 재사용을 나눠 처리 시간·최대 VRAM·RAM·실패를 기록한다. 고정 카메라, 이동 카메라, 필요 시 Low Memory를 개별 측정한다. |
| 일반 애셋으로 사용할 수 있는가? | 프로젝트 기존 스켈레톤에서 재생·저장·다시 열기를 확인한다. 최종 배포 검증에서 대상 애니메이션의 플러그인 참조를 검사하고 추론 도구·MCP가 없는 패키지에서 재생한다. |

## 설치·배포 판단

RGB MoCap의 원본 앱 코드는 MIT다. ExMR과 GVHMR 코드는 교육·연구·비영리 용도로 제한된다. FlowHMR 소스는 Apache-2.0이지만 SMPL-H, SAM 3D Body/MHR, 선택한 카메라 모델 등에는 개별 조건이 있다. 모델별로 목적에 맞는 이용 권한과 재배포 가능 파일을 확인해야 한다. 사용자가 별도로 가중치를 설치하는 방식도 모델 자체의 용도 제한을 해소하지 않는다. [구성요소별 고지](https://github.com/toyxyz/toyxyz_RGBMocap/blob/90f5a4fee34d6a8a6099113f22020f4a92ddeaaf/THIRD_PARTY_NOTICES.md) · [ExMR 라이선스](https://github.com/toyxyz/toyxyz_RGBMocap/blob/90f5a4fee34d6a8a6099113f22020f4a92ddeaaf/third_party/ExMR/LICENSE)

조사 시점에는 새 모델을 설치하거나 실행하지 않았다. 우리 PC에서의 추론 시간·메모리, FBX 호환성, 실제 품질 차이, 새 PC 설치와 패키지 실행은 모두 검증 전이다.

## 12월 10일 구현 및 에디터 검증

- **실행 환경**. 설치한 원본은 위에 명시한 `90f5a4f`다. 공식 설치 프로그램이 여섯 런타임 검사를 통과했다. FlowHMR 체크포인트·설정, YOLO, OSNet을 준비했다. YOLO의 기본 다운로드에서 공유 할당량 오류가 발생해 Ultralytics 공식 v8.1.0 릴리스에서 동일한 SHA-256 파일을 받아 모델 관리자로 가져왔다.
- **에디터 연동**. `Tools → Cubeless RGB MoCap`의 영상 추출, Quinn FBX 가져오기, 원본과 최근 결과 비교, 상태, 취소를 구현했다. UE 5.8.4 CL58902052 정규 에디터를 재실행해 시작 스크립트와 메뉴를 확인했다. 영상 추출의 실제 CLI 준비 검사와 외부 프로세스 취소를 에디터에서 실행했다.
- **실제 영상 인물 추적**. 공식 CLI에 `test2.mp4`의 0~8초와 `--find-only`를 입력했다. 한 사람의 ID 1에 240프레임의 관측이 기록됐다. 이 실행 단계는 2D 인물 추적이다.
- **Quinn 왕복**. 별도 시험에서 기존 test2 CHMR 캐시의 244개 포즈를 RGB MoCap 공식 Quinn 리타기터와 Blender FBX 작성기에 전달했다. Unreal Interchange가 기존 스켈레톤을 사용하는 애니메이션 한 개를 생성했다. 저장·에디터 재시작 뒤에도 244개 샘플, 89개 본 트랙, 재생 길이 8.10초와 Quinn Retarget Source Asset을 확인했다. 끝까지 재생했고, 5.50초에서는 원본과 애니메이션 평가 시각이 같았다. [동기 비교 캡처](../../../Saved/RGBMoCapVerification/test2_Quinn_5s50.png)
- **남은 검증**. 고정 카메라·기본 손 설정으로 마지막에 실행한 준비 검사에서 SAM 3D Body의 `model.ckpt`, `model_config.yaml`, `assets/mhr_model.pt`와 Extended SMPL+H의 `neutral/model.npz`가 필요하다고 보고했다. 공급처 접근 권한을 가진 파일을 가져오면 동일한 에디터 메뉴로 새 영상의 전신 복원부터 결과 저장까지 검증할 수 있다. 위 왕복 시험에는 FlowHMR 추론이 포함되지 않았다. FlowHMR과 CHMR의 품질 비교 및 게임 패키지 실행도 남아 있다.
