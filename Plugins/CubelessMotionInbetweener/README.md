# Cubeless Motion Inbetweener

UE 5.8용 Windows 에디터 플러그인입니다. Animation Sequence에서 두 프레임을 선택하면 로컬 ML Motion Inbetweener가 사이의 전신 동작을 생성합니다. 결과는 같은 스켈레톤을 쓰는 새 Animation Sequence로 저장됩니다.

## 설치

1. 이 폴더를 프로젝트의 `Plugins/CubelessMotionInbetweener`에 둡니다.
2. PowerShell에서 플러그인 폴더의 `.\SetupWorker.ps1`을 실행합니다. 공식 v1.0.0 Blender용 ZIP을 내려받아 SHA-256을 확인한 뒤 사용자 로컬 앱 데이터에 풀어 둡니다. Blender 설치는 필요하지 않습니다. ZIP이 있다면 `.\SetupWorker.ps1 -Archive 'D:\Downloads\ml-inbetweener-blender-win64-v1.0.0.zip'`을 사용할 수 있습니다.
3. 에디터의 Plugins에서 **Cubeless Motion Inbetweener**를 활성화하고 프로젝트를 다시 엽니다. 이 프로젝트는 이미 Editor 타깃에 활성화되어 있습니다. 다른 위치에 설치한 워커는 생성 창의 **Worker Directory**에서 `inference`, `runtime`, `model`이 들어 있는 `ml_inbetweener` 폴더를 지정합니다.

모델과 실행 환경의 기본 위치는 `%LOCALAPPDATA%\Cubeless\MotionInbetweener\1.0.0\ml_inbetweener`입니다. Windows 사용자 계정마다 한 번 설치하며, 설치 후 약 **199MB**를 사용합니다. 자동 다운로드 중에는 ZIP을 보관할 약 **87MB**가 추가로 필요합니다.

설치 스크립트는 새 설치와 기존 설치 모두에서 워커를 실행하고 CPU로 모델을 연 뒤 설치 경로를 출력합니다. 기존 설치 검사에서 오류가 나면 진행 중인 모션 생성을 마치고 `1.0.0` 폴더를 다른 이름으로 옮긴 뒤 스크립트를 다시 실행하세요.

## 생성

1. Manny 또는 Quinn의 일반 Animation Sequence를 엽니다. Animation Editor의 **Asset → Mark Inbetween Start**와 **Mark Inbetween End**로 타임라인의 현재 프레임을 지정합니다. 생성 창에서 숫자를 직접 입력해도 됩니다.
2. **Asset → Generate Inbetween Motion…**을 선택합니다. 레벨 에디터의 **Tools → Generate Inbetween Motion…**에서도 클립을 선택할 수 있습니다.
3. **Start Frame**과 **End Frame**은 0부터 세고 양끝을 포함합니다. **Anchor Frames**에 `18, 27`처럼 입력하면 해당 원본 자세도 유지합니다. **Boundary Blend Frames**는 경계와 앵커 주변에서 생성 자세로 넘어가는 길이입니다. 0이면 완충 구간이 없습니다.
4. **Seed**를 바꾸면 다른 동작을 얻습니다. **Motion Feel**에는 `Auto`, `Neutral`, `Crouched` 등 설치한 모델의 프리셋 이름을 입력합니다. **Device**는 `auto`, `cpu`, `dml`을 지원합니다. **Foot Lock**은 모델의 접촉 보정을 켭니다.
5. **Path Waypoints Cm**은 선택 구간 양끝 사이에 추가할 경유점 목록입니다. **Effector**에는 `head`, `left_hand`, `right_hand`, `left_foot`, `right_foot` 중 하나를 입력합니다. **Target Position Cm**은 이 부위를 유도할 고정 위치이고 **Target Weight**는 가중치입니다. 좌표는 메시 컴포넌트 공간의 센티미터이며 경로는 수평면에 투영됩니다. 손과 발의 정확한 물체 접촉은 미리보기에서 확인하세요.
6. 확인을 누르면 추론을 백그라운드에서 실행하고 에디터에서 베이크합니다. 결과 이름에는 `_Inbetween`이 붙으며, 같은 이름이 있으면 새 이름을 부여합니다. 완료되면 결과를 Animation Editor에서 열고 Content Browser에서도 선택합니다. **Output Folder**를 비워 두면 원본 옆에 저장합니다. 세부 오류와 처리 시간은 Output Log의 `Motion Inbetweener` 항목에서 확인합니다.
7. 결과의 **Asset → Compare Source / Inbetween**을 누르면 같은 재생 시각에 원본을 열고 일시 정지합니다. 원본에서 다시 누르면 생성본으로 돌아옵니다.

## 적용 범위

- UE5 매니퀸의 본 이름과 계층을 사용하는 일반 FK 애니메이션을 지원합니다. 모델의 23관절을 기준 자세로 보정하고, 생성 회전을 실제 부모 본에 상대적인 회전으로 변환합니다. 손가락, 트위스트 등 추가 본은 복제본의 원본 로컬 트랙을 사용합니다.
- 루트 트랙은 원본 이동을 유지하고 생성된 골반 위치를 해당 프레임의 부모 공간으로 환산합니다. 기존 손·발 IK 보조 본에는 원본의 FK 본 대비 오프셋을 적용합니다. 제자리 동작은 원본의 루트 트랙이 제자리에 있다는 뜻이며 보폭이나 접촉까지 고정하는 조건은 아닙니다.
- 모델은 30fps로 동작합니다. 지원 구간 길이는 모델 시간으로 12~1200샘플이며, 결과를 원본 샘플률로 되돌립니다. Additive 애니메이션은 기준 포즈를 적용해 일반 시퀀스로 변환한 후 사용하세요.
- 추론 및 모델 파일은 에디터에만 필요합니다. 결과 에셋은 원본 스켈레톤과 원본이 사용한 노티파이 등 게임 에셋을 참조합니다.

### 1.1 베이크 동작

- 높이가 다른 동작은 원본 앵커의 골반 높이를 기준으로 복원합니다. 손·발 가이드에도 같은 수직 기준을 적용합니다. 경계에서는 각 본의 원래 월드 회전에서 생성 회전으로 블렌드합니다.
- 작업 중에는 메모리 복제본을 사용합니다. 선택 구간을 다시 읽어 예상 포즈와 비교한 뒤에 결과 에셋을 만들고 저장합니다.
- UE 5.8의 일반 FK 트랙에서는 선택 구간의 채널 키를 수정하고 한 트랙은 애니메이션 컨트롤러로 기록해 압축 데이터를 갱신합니다. 베이크는 에디터 틱에 나눠 실행합니다. 단일 네이티브 복제·트랙 쓰기·저장 호출에는 8ms 분할 예산이 적용되지 않습니다.
- 희소 키 또는 다른 데이터 모델에서 직접 부분 쓰기를 사용할 수 없으면 원본 프레임을 나눠 읽습니다. 이 경로와 컨트롤러로 다시 쓰는 트랙은 샘플 프레임의 포즈를 보존하며, 원래 키 배치와 탄젠트는 달라질 수 있습니다.

## 외부 모델

이 플러그인은 공식 워커와 표준 입출력 JSON으로 통신합니다. 설치 ZIP에는 UE 어댑터와 설치 스크립트가 들어 있습니다. 공식 워커는 GPL-3.0, 기본 모델은 CC BY-NC 4.0입니다. 저자는 상업용으로 권리를 확보한 모캡 데이터에서 별도 모델을 학습하는 방식을 안내합니다. [공식 릴리스](https://github.com/lopezmauro/ml-Inbetweener/releases/tag/v1.0.0) · [라이선스 안내](https://github.com/lopezmauro/ml-Inbetweener#license)
