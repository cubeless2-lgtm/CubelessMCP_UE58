# ML Motion Inbetweener로 짧은 전환 만들기

2026-12-10에 Mauro Lopez의 v1.0.0 Windows 배포본을 조사했다. 두 포즈의 관절 각도가 같아도 루트의 도착 위치를 바꾸면 중간에 무릎을 굽히는 전신 동작을 생성했다. 아래 그림은 이 PC에서 생성한 결과를 정방향 운동학(FK)으로 그린 것이다. 파란색은 캐릭터의 왼쪽, 주황색은 오른쪽이다. 반복을 구분하기 위해 마지막 프레임을 잠시 멈췄다.

![31프레임 동안 1m 이동하는 기본 스켈레톤](canonical-transition.gif)

## 직접 확인한 동작

| 항목 | 설정 또는 관찰값 |
| --- | --- |
| 실행 경로 | 공식 Blender용 ZIP의 내장 Python과 ONNX Runtime CPU 공급자. Blender 애드온 설치 없이 실행했다. |
| 입력 | 기본 23관절의 로컬 회전을 모두 항등 회전으로 두고 루트를 미터 단위로 (0, 1, 0)에서 (0, 1, 1)로 옮겼다. 중간 포즈와 경로 가이드는 비워 두었다. |
| 추론 설정 | 31프레임, 30 fps, seed 42, 20 steps, 기본 스타일 Auto, Foot-Lock IK 활성화 |
| 결과 | BVH 생성 및 모션 배열 반환을 확인했다. 첫 프레임과 마지막 프레임의 루트 좌표와 23관절 회전은 반환 정밀도에서 입력과 일치했다. |
| 중간 동작 | 16번째 프레임에서 골반 높이는 0.891m, 전진 거리는 0.614m였다. 오른쪽과 왼쪽 무릎의 기준 자세 대비 로컬 회전각은 각각 44.2°와 29.0°였다. |
| 처리 시간 | 프로그램이 보고한 CPU 처리 시간은 두 번의 실행에서 약 0.74초와 0.54초였다. ZIP 다운로드, 프로세스 실행 전후 및 DCC 베이크 시간은 포함하지 않는다. |

양끝에서 팔을 편 합성 입력을 사용했으므로 이 클립은 중간 자세 생성과 경계 일치를 확인하는 샘플이다. 자연스러운 보행, 발 미끄러짐, 손 접촉 정확도, 여러 시드 간 일관성은 별도 평가가 필요하다.

## 작업자가 조절하는 요소

- **타이밍과 포즈.** 시작·끝 포즈에 중간 키를 추가할 수 있다. 중간 키마다 골반 위치, 몸통, 머리, 좌우 팔과 다리의 가중치를 따로 정한다. 예를 들어 회전 중 오른팔 자세만 중요하면 해당 키에서 오른팔을 1로 잠그고 다른 부위는 모델에 맡길 수 있다. [포즈와 타임라인](https://github.com/lopezmauro/ml-Inbetweener/wiki/Poses-and-Timeline-Workflow)
- **이동과 접촉.** 바닥 곡선으로 이동 경로를 주고 머리·손·발에 목표점을 지정한다. 발 고정 IK는 예측한 접촉을 바탕으로 발 미끄러짐을 줄이는 후처리다. 목표가 있는 특정 손이나 발은 해당 구간에서 실제 위치를 따로 확인해야 한다. [가이드와 스타일](https://github.com/lopezmauro/ml-Inbetweener/wiki/Guides-and-Motion-Feel)
- **스타일과 수정.** 보폭, 무릎을 굽히는 정도, 팔 움직임 등 12개 스타일 축을 조절할 수 있다. 기존 생성 클립에서 일부만 다시 만들 때는 Range로 구간을 정한다. 도구는 주변 프레임을 경계 조건으로 사용한다. [공식 위키](https://github.com/lopezmauro/ml-Inbetweener/wiki)
- **모델의 범위.** 저자는 100STYLE과 LAFAN1 이동 데이터를 학습에 사용했다. 걷기·방향 전환·출발·정지가 첫 평가 대상으로 적합하다. 손가락은 기본 23관절 출력에 포함되지 않는다. [모델과 학습 데이터](https://github.com/lopezmauro/ml-Inbetweener)

## 재현 방법

1. [v1.0.0 릴리스](https://github.com/lopezmauro/ml-Inbetweener/releases/tag/v1.0.0)에서 Blender용 Windows ZIP을 받아 임시 디렉터리에 푼다. 확인한 SHA-256은 `bcfc6fec7977a72df9ce18bb6095977eaae2705967ed316486218ae9e9a60de5`이다.
2. 압축을 푼 `ml_inbetweener` 폴더에서 다음 내용을 UTF-8로 `request.json`에 저장한다. 빈 `local_rots`는 각 관절의 기본 항등 회전으로 처리된다.

```json
{
  "model_dir": "model",
  "device": "cpu",
  "start_pose": { "root_pos_m": [0, 1, 0], "local_rots": {} },
  "end_pose": { "root_pos_m": [0, 1, 1], "local_rots": {} },
  "frames": 31,
  "seed": 42,
  "steps": 20,
  "foot_ik": true,
  "return_motion_data": true,
  "response_json": "response.json",
  "out_bvh": "transition.bvh"
}
```

3. PowerShell에서 `.\runtime\python.exe .\inference\pipeline.py --request request.json`을 실행한다. 응답의 `motion.root_pos_m`은 미터 단위 루트 위치, `motion.local_quats_wxyz`는 관절별 로컬 회전이다. 관절 순서는 `motion.joint_names`에 있다. [추론 소스](https://github.com/lopezmauro/ml-Inbetweener/blob/v1.0.0/inference/pipeline.py)

## 이 프로젝트에서의 적용 판단

UE 설치본은 5.8.4(CL 58902052)이며, Interchange FBX Translator와 AnimSequence Factory 소스, 프로젝트의 `/Game/Characters/UE5_Mannequins/Meshes/SKM_Manny` 및 `SKM_Quinn` 메시를 확인했다. 시험할 경로는 Blender에서 대상 리그에 베이크한 애니메이션을 FBX로 내보내 UE의 Animation Sequence로 가져오는 것이다. 다른 계층으로 내보내면 해당 소스 스켈레톤을 통해 매니퀸으로 리타기팅해야 한다. 모델의 Hips 이동이 UE의 root 트랙에 어떻게 반영되는지가 중요하다. [대상 리그 매핑](https://github.com/lopezmauro/ml-Inbetweener/wiki/Custom-Rig-Mapping)

첫 비교 실험으로는 실제 걷기 클립에서 한 발이 바닥을 딛고 다음 발이 닿는 구간을 고르는 것이 좋다. 원본의 양끝 키만 준 결과와 발이 바닥을 딛는 순간에 중간 키를 하나 더 준 결과를 같은 시드로 생성한다. 원본과 나란히 재생해 지지발의 수평 이동 거리, 골반 높이, 구간 전후의 속도 변화를 비교한다. 이때 생성한 키는 관측이 끊긴 구간의 대체 동작이므로 원본과 동일한 타이밍이 필요한 접촉에는 별도 가이드가 필요할 수 있다.

이 PC에서 확인한 Blender 실행 파일은 5.1이며, v1.0.0 릴리스가 명시하는 Blender 범위는 3.6~5.0이다. 이번 실행은 독립 CPU 추론까지다. Blender 5.1 UI, DirectML, 실제 캐릭터 베이크, Manny/Quinn 재생과 루트 모션은 미검증이다. [지원 버전 및 패키지 구성](https://github.com/lopezmauro/ml-Inbetweener/releases/tag/v1.0.0)

코드는 GPL-3.0이고 배포된 학습 가중치는 CC BY-NC 4.0이다. 저자가 안내하는 상업용 경로는 이용 권리를 확보한 모캡 데이터로 별도 체크포인트를 학습하고 ONNX로 내보내는 것이다. [저자의 라이선스 안내](https://github.com/lopezmauro/ml-Inbetweener#license)

## UE 5.8.4 독립 에디터 플러그인 가능성 검토

연구용 Windows 에디터 도구는 제작 가능성이 높다. 권장 구성은 Animation Sequence 에디터가 현재 클립의 구간과 포즈를 읽고, 별도로 설치한 공식 워커에 생성 요청을 보내고, 표준 Animation Sequence 복제본으로 결과를 돌려주는 것이다. 사용자는 언리얼 안에서 구간 선택부터 결과 확인까지 할 수 있다. 게임 실행 중에는 이미 베이크한 시퀀스를 사용한다.

| 확인한 부분 | 근거와 적용 범위 |
| --- | --- |
| 에디터 버튼과 프레임 선택 | 설치 엔진의 `IAnimationEditorModule::GetAllAnimationEditorToolbarExtenders`가 열려 있는 Animation Editor 인스턴스를 제공한다. 프로젝트의 `UKimodoSession::CurrentFrame`과 `SeekFrame`에도 재생 위치와 샘플 프레임을 연결하는 예가 있다. |
| 공식 워커와 통신 | 배포본의 `inference/worker.py`를 별도 프로세스로 실행해 표준 입출력 JSON으로 `ready → ping → infer → shutdown`을 확인했다. 위의 31프레임 요청에서 CPU로 23관절 배열을 수신했고 종료 코드는 0이었다. 워커의 생성 처리 시간은 408ms였다. UE 호스트에서 측정한 왕복 시간은 아니다. |
| 대상 리그 변환 | 워커 소스에 `calibrate_rig`, `target_pose_to_canonical`, `retarget_motion_to_target`가 있다. UE 쪽에서는 모델 좌표계에 맞춘 기준 자세와 포즈를 보내고, 반환 회전을 실제 부모 본 기준의 로컬 트랙으로 바꾸는 처리가 필요하다. Manny/Quinn의 축, 자세, 비율 복원 정확도는 실측 대상이다. [워커 소스](https://github.com/lopezmauro/ml-Inbetweener/blob/v1.0.0/inference/worker.py) |
| 구간 베이크 | 설치 엔진의 `UAnimSequencerController::UpdateBoneTrackKeys`는 기존 본 트랙과 유효한 키 범위를 요구한다. 위치·회전·스케일 배열 길이를 범위의 키 개수와 맞춰야 한다. 내부 키 갱신 실패를 로그에 남기고도 참을 반환하는 경로가 있어 복제본에서 실제 값을 다시 읽어 대조해야 한다. |

**첫 시제품의 판정 기준.** 일반 FK Animation Sequence와 Manny/Quinn 매핑부터 시작한다. 한 걸음 구간에 대해 원본과 결과를 겹쳐 본 뒤, 양끝 및 구간 밖 본 트랙, 애니메이션 커브와 노티파이가 유지되는지 확인한다. 발이 바닥을 딛는 구간에 수평 미끄러짐이 얼마나 생기는지와 경계에서 골반 속도가 튀는지를 측정한다. 제자리 클립과 루트 모션 클립은 따로 확인한다. 손가락·트위스트의 원본 로컬 키를 재사용해도 부모가 바뀌면 최종 자세가 달라지며, 별도 IK 발 본을 쓰는 클립은 새 발 위치와의 일치도 확인해야 한다. 저장 후 재로드 및 플러그인 없이 표준 시퀀스 재생까지가 결과물 검증 범위다.

**배포 판단.** 연구용 시제품은 별도 설치된 워커의 경로를 지정하는 구성으로 평가할 수 있다. 상업 제품은 모델 사용권과 코드 배포 조건을 각각 해결해야 한다. 제작자는 상업용 데이터로 새 모델을 학습하는 경로를 제시한다. UE EULA 6(c)는 GPL을 비호환 라이선스의 예로 명시하므로 GPL 코드를 UE 모듈에 직접 복사하거나 링크하는 방식은 피한다. 외부 프로세스 통신 검증은 특정 배포 구성에 대한 라이선스 적합성 판정과 별개다. [모델 라이선스](https://github.com/lopezmauro/ml-Inbetweener#license) · [UE EULA](https://www.unrealengine.com/eula/unreal)

## 언리얼 에디터 구현과 검증 결과

UE 5.8.4의 독립 Python 에디터 플러그인으로 구현했다. Animation Editor의 Asset 메뉴에서 재생 헤드로 구간을 표시하고 생성한다. Windows 공식 워커는 별도로 설치하고, 결과는 프로젝트의 표준 Animation Sequence 복제본으로 저장한다. [플러그인 사용법](../../../Plugins/CubelessMotionInbetweener/README.md)

| 실제 입력 | 실제 결과 |
| --- | --- |
| 루트 모션 걷기, 30fps, 원본 프레임 12~42 | CPU 워커 생성과 저장에 성공했다. 124키·161트랙에서 보호 대상으로 분류한 19,152개 본·프레임 표본을 비교했다. 위치 차이는 0cm, 최대 로컬 회전 차이는 0.00032° 이하였다. 원본 커브 5개와 노티파이 9개의 키/시각이 일치했다. |
| 제자리 걷기, 30fps, 원본 프레임 0~40, 중간 앵커 20 | DirectML 생성과 저장에 성공했다. 추가로 Neutral 스타일과 경유점·왼손 가이드를 함께 지정한 결과에서 보호 표본 18,900개의 위치 차이가 0cm였다. 원본 커브 25개와 노티파이 9개가 일치했다. 가이드의 수치적 도달 정확도는 측정하지 않았다. |
| 에디터 조작 | 실제 Asset 메뉴에서 Mark Inbetween Start를 눌러 현재 27프레임을 읽었다. 원본과 생성본 사이를 전환한 뒤 두 미리보기 모두 0.90초에 일시 정지되는 것을 확인했다. SKM_Quinn으로 최종 루트 모션 결과를 열어 재생했다. |
| 발 접촉 | 루트 모션 예제에서 원본 발목의 수평 이동이 프레임당 1cm 미만인 시점만 골랐다. 생성본의 해당 시점 평균 이동은 왼쪽 1.31cm, 오른쪽 1.32cm였다. 생성본은 보행 위상이 달라질 수 있어 이 값은 원본 접촉 구간과의 비교다. |

생성한 에셋의 직접 참조에서 워커 및 Cubeless 모듈 의존성은 발견되지 않았다. CPU와 DirectML 출력의 파일 저장, 대표 출력의 패키지 재로드, 실제 미리보기 재생을 확인했다. 이 기록을 작성한 시점에는 사용자 에디터를 재시작한 자동 로드와 패키징된 게임 실행은 미검증이다.

[UE에서 읽은 원본·결과 동시 재생 GIF](ue-range-comparison.gif) · [실제 Quinn 미리보기](ue-quinn-preview.png)


설치 ZIP을 새 임시 경로에 풀고 동봉 설치 스크립트를 실행한 뒤 공식 워커가 ready, ping, shutdown에 정상 응답하는 것을 확인했다. 로컬 사용자의 기존 설치를 사용하지 않은 검사다. 실제 Animation Editor의 에셋 메뉴를 눌러 생성 옵션 창이 열리는 것도 확인했다. 별도 테스트에서 같은 메뉴를 누르고 옵션 확인 단계에 테스트 값을 전달하자 12~42프레임을 DirectML로 생성해 124키 시퀀스로 저장했다. 이때 추론은 755ms였다. 자동 검사에서는 실제 모달의 확인 버튼을 누르지 않았다.

### 재시작 및 Win64 게임 재생 검증

UE 5.8.4 에디터를 정상 종료한 뒤 같은 프로젝트를 다시 열었다. 시작 로그에서 플러그인 마운트와 `init_unreal.py` 실행을 확인했다. 새 세션(PID 14576)에서 메뉴 5개가 자동 등록됐고, 걷기 원본의 12~42프레임을 CPU로 생성해 새 Animation Sequence로 저장했다. 이 실행의 모델 추론 시간은 496ms였다.

새로 생성한 시퀀스를 Quinn의 단일 애니메이션으로 지정한 테스트 맵을 Win64 Development 게임으로 빌드·쿠킹·스테이징했다. 프로젝트 설정에서 참조하는 `GameFeatureData`를 읽기 위해 쿠킹 명령에만 `-EnablePlugins=GameFeatures`를 추가했다. 대상 패키지 611개의 쿠킹 결과는 오류 0개·경고 0개였다. 게임 실행 시 인비트위너와 MCP 개발 플러그인을 비활성화했다. 게임 로그에서 실제 맵의 SkeletalMeshComponent가 생성본을 루프 재생하도록 설정됐음을 확인했다. 고정 카메라로 30fps에서 92장을 캡처했고, 12·25·42번째 이미지에서 손과 다리의 보행 자세가 바뀌는 것을 확인했다. 게임 종료 코드는 0이었다.

이 검증은 해당 맵과 생성 에셋을 대상으로 한다. 게임 시작 시 프로젝트의 기존 `GameFeatureData` 설정에서 비치명적 ensure가 기록됐다. 제한된 쿠킹 범위 때문에 일부 엔진 렌더링용 소프트 참조에 경고가 있었다. 게임 빌드 영수증의 플러그인명 목록에는 에디터 전용 CubelessGraphCapture가 남았지만, 확인한 개발 플러그인의 런타임 파일 의존성과 게임 마운트 기록은 모두 0건이었다.

[Win64 게임에서 캡처한 Quinn 재생](win64-quinn-playback.gif) · [검증 기록 및 로그 위치](../../records/verification/inbetweener-20261210-win64.json)

### 1.1 리뷰 수정과 회귀 검증

- 같은 걷기 원본을 메시 기준으로 100cm 올려 12~42프레임을 생성했다. 중간 앵커 27과 동일 시드를 사용했고 지상 결과와 비교한 31개 골반 높이 차이는 모두 100cm였다. 부모 및 자식에 90° 회전 목표와 50% 가중치를 준 에디터 검사에서는 각각 45° 회전했다.
- 읽기 검증과 최종 저장을 각각 실패시켰다. 두 출력 폴더의 에셋은 모두 0개였다. 이 실험은 실제 소스 컨트롤 서버의 쓰기 실패를 재현한 것은 아니다.
- 751키 Quinn 클립의 31프레임 구간은 DirectML로 생성했다. 18,001키·10분짜리 별도 검증 클립에서는 9000~9030프레임을 CPU로 생성했다. 각각 포즈를 67번 평가했고 작업 중 Slate 틱을 26회와 25회 관측했다. 10분 클립의 시작, 끝 및 생성 경계 밖에서 위치 차이는 0cm였다. 시간 예산은 개별 엔진 호출의 최대 지연을 보장하지 않는다.
- 걷기 클립의 보호 대상 본·프레임 표본 19,180개에서 최대 위치 차이는 0cm, 최대 회전 차이는 0.00032°였다. UE 5.8.4 Win64 Development로 새 결과를 다시 쿠킹하고 개발 플러그인을 끈 게임에서 92장의 프레임을 캡처했다. 대상은 검증 맵 하나였다.

[1.1 게임 재생 GIF](win64-quinn-v11.gif) · [검증 수치와 실제 로그 위치](../../records/verification/inbetweener-20261210-v11-review.json)
