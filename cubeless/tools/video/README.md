# Cubeless 영상 도구

Windows x64에서 사용하는 프로젝트 전용 Codex 스킬 7개와 영상 도구다. Unreal Editor나 게임 실행 시 로드되지 않는다. 별도 MCP 서버를 등록하지 않는다.

## 설치

Node.js 22.19 이상과 npm, Python 3.10 이상, Windows의 curl.exe와 tar.exe가 필요하다. 렌더링은 설치된 Chrome을 먼저 사용한다. 다른 브라우저 실행 파일은 `HYPERFRAMES_BROWSER_PATH`로 지정할 수 있다. 저장소 루트에서 PowerShell로 실행한다.

```powershell
.\cubeless\tools\video\install.ps1
```

이 저장소처럼 상위에 AGENTS.md가 있는 별도 Codex 작업 폴더를 열 때는 위 명령에 `-LinkWorkspace`를 붙인다. 상위 폴더의 `.agents/skills/` 아래에 7개 디렉터리 연결을 만든다. 이미 같은 이름으로 설치된 다른 스킬은 덮어쓰지 않는다. 기본 설치는 저장소 내부만 사용한다.

설치 시 로컬 node_modules를 잠금 파일에 맞춰 다시 만들고, 누락된 FFmpeg와 효과음을 SHA-256으로 확인하여 복원한다. 사용자 PATH와 계정 설정은 그대로 유지된다. 설치 후 새 Codex 대화에서 스킬을 호출한다.

## 사용

- `$hyperframes`로 HTML 영상을 제작하고 `$hyperframes-cli`로 렌더링한다.
- `$hyperframes-registry`, `$media-use`, `$reverse-any-video`, `$style-sampling`은 컴포넌트, 미디어, 영상 분석, 스타일 참조를 지원한다. 일부 기능은 별도 서비스와 인증이 필요하다.
- `$ffmpeg-skill`로 영상 분석, 자르기, 변환, 오디오 편집을 수행한다.

```powershell
$video = (Resolve-Path .\cubeless\tools\video\video.mjs).Path
node $video --version
node $video --ffmpeg-skill _contract doctor
node $video --ffmpeg-skill cut --help
# Saved/Video/Input/demo/index.html이 있는 경우
node $video render Saved/Video/Input/demo --output Saved/Video/Output/demo.mp4
node $video --ffprobe -v error -show_streams Saved/Video/Output/demo.mp4
node $video --ffmpeg-skill cut Saved/Video/Output/demo.mp4 --start 0 --duration 1 --accurate -o Saved/Video/Output/first.mp4
```

`video.mjs`는 실행 프로세스에만 FFmpeg 경로를 추가한다. 원본 문서의 `npx hyperframes`는 `node $video`로, `python3 scripts/cut.py`는 `node $video --ffmpeg-skill cut`으로 실행한다. 프로젝트의 버전 고정과 로컬 실행 규칙을 유지하려면 원본 스킬 자동 업데이트를 실행하지 않는다.

## 출처와 변경 사항

- [HyperFrames v0.10.46](https://github.com/heygen-com/hyperframes/tree/3eaf9df9fe76660a16ca1715b683817d8ee8c83e/skills)의 핵심 스킬 6개와 같은 버전의 npm CLI를 사용한다. Apache-2.0 전문은 LICENSE-HyperFrames에 있다. 스킬 진입 문서와 설치·계정 조회 관련 안내를 프로젝트 실행 방식에 맞게 수정했다. 사용 이벤트 및 계정 사용량 자동 조회를 생략하고 CLI 원격 측정을 끈다.
- [ffmpeg-skill 4.40.24](https://github.com/kajisho5/ffmpeg-skill/tree/cd9c68ee7a0195c87a39a3770a85894a907813b5)의 npm 배포본에서 설치했다. MIT 전문은 `.agents/skills/ffmpeg-skill/LICENSE`에 있다. SKILL.md에 로컬 실행 경로를 추가했다.
- [FFmpeg](https://ffmpeg.org/download.html)는 [Gyan Windows 9.1 Essentials](https://www.gyan.dev/ffmpeg/builds/)를 사용한다. 실행 파일과 동봉 라이선스는 로컬 ffmpeg 폴더에 복원한다.
- 폰트는 각 OFL 파일을 함께 보존한다. 효과음은 media-use의 CREDITS.md를 참고한다. 효과음 원본, 실행 파일, node_modules와 Saved/Video 아래의 작업 파일은 Git에서 제외한다.
