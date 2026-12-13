# 구름 프리셋 24개의 선택 경로와 렌더링 근거

## 2026-12-13 원본 분기와 독립 볼륨 날씨 적용

REA로 설치본 D:/Game/Wuthering Waves Game/Client/Binaries/Win64/Client-Win64-Shipping.exe의 SHA-256을 확인했다. 값은 `f648064a90fa818912ce037af9d5c3fd6b94973a415a64862ff52b3cd23e3761`이다. REA SQLite로 원본에서 이전에 분리한 db_skybox, db_time_of_day, db_weather의 스키마와 행을 확인했다. db_skybox는 테스트와 정오 두 행만 갖는다. 원본 게임을 실행해 프레임을 캡처한 결과는 없다. Ghidra의 첫 질의는 330초 시작 제한, 두 번째 질의는 450초 클라이언트 제한으로 네이티브 함수 본문을 확보하지 못했다.

로컬 분석용 Rea24/Program.cs는 기존 원본 패키지의 Blueprint 바이트코드를 읽고 호출 관계와 분기 정보만 요약한다. rea24_map.py에서 BP_Clouds의 SwitchEnum 비교, 조건부 점프, CloudData 필드, 프리셋 경로를 추적했다. 값 28에 연결된 Cloud_FuBen02는 프로젝트 101번이다. 같은 방식으로 45→110, 48→106, 101→48도 복원했다. 8~11과 25~27은 이 비교 분기에 없어 거부한다. 이전 이름 대조와 구별하기 위해 생성 입력을 Rea24/dispatch.json으로 변경했다.

BP_GlobalGI의 Update Dynamic Clouds는 일반 경로에서 MiscSetting.KuroDynamicCloudType을 선택 번호로 변환한다. 141은 직접 전환하지 않는다. 시퀀스 경로에는 83이 별도로 등장한다. UpadteVolumertricCloud는 LerpGISetting.SkyVolumetricCloudSetting을 별도 액터에 전달한다. Cloud Initial은 네이티브 초기화 함수를 호출한다. 별도의 Single Cloud Parameters Initial 그래프에는 마스크 유효성 및 GlobalShouldRenderCloud 검사와 표시 분기가 있다. 이 그래프가 네이티브 내부와 동일하다고 가정하지 않는다.

18개 데이터 에셋의 .uexp는 모두 같은 16바이트이며 개별 속성 재정의가 없다. 원본 clouds_Base의 CloudMask 기본값도 Black이다. 17번의 UV 선택과 속도, 67·77·82번의 특수 프리팹 지정, 101번 테스트 프리팹, 112번 빈 프리팹은 아래에서 구분한다. 프리셋 이름만으로 회오리나 강우를 추가하지 않았다.

### 프로젝트에서 실행

기존 시계와 날씨 컨트롤러가 있는 레벨에 BP_WW_GalleryCloud 인스턴스가 하나 있어야 한다. 해당 인스턴스의 `ApplySourceSkyScene(SourceId, Hour, WeatherId)`를 호출한다. 결과 Applied가 false이면 잘못된 입력 또는 필수 액터 누락을 확인한다. WeatherId 0은 기존 초기화 경로이고, 지정한 원본 번호를 날씨 대체 없이 선택한다. 기존 수동 선택 함수는 유지했다. 별도 검증용 액터를 영구 배치하지 않았다.

| 날씨 ID | 구름 선택 결과 (프로젝트 인덱스) |
|---|---|
| 35001 | 입력 유지, 볼륨 구름 커버리지 0.65 |
| 35003, 35005 | 120 |
| 35004 | 118 |
| 35006, 35009, 35011 | 121 |
| 35007 | 117 |
| 35010, 35012 | 103 |

설정 DB의 경로, 각 GISetting.MiscSetting의 명시적 override, 실행 파일의 EKuroDynamicCloudType 숫자, 컨트롤러의 선택 배열을 순서대로 대조했다. 35008은 기존 볼륨 구현에 연결되지 않아 거부한다. 이 10개 날씨는 비교용으로 선택한 입력이며 특정 지역에서 자동 선택된다는 근거는 없다. 볼륨 머티리얼은 프로젝트의 기존 구현이다.

두 Blueprint가 경고와 오류 없이 컴파일됐다. 첫 실행에서는 정수 비교 핀의 상수가 사라져 대체가 작동하지 않았다. 핀 타입이 결정된 뒤 상수를 다시 기록하고 9개 값을 읽어 검증했다. 이후 24×10개 조합의 클래스, 시각, 머티리얼, 날씨 인덱스와 24개 초기화, 잘못된 입력 5개의 상태 보존을 확인했다. Rea24/override-matrix.json이 최종 기록이다. 35001에서 볼륨 구름을 끈 24장의 RGB 해시는 동일했다. 이를 서로 다른 24개 효과가 복원된 것으로 해석하면 안 된다.

## 프로젝트 내 다른 연결 확인

2026-12-13 실행 중인 Editor의 Asset Registry에서 하드·소프트 패키지 및 관리 참조를 조회했다. 등록된 프리셋 Blueprint 24개와 머티리얼 인스턴스 95개가 대상이다. 각 인스턴스를 사용하는 자체 프리셋을 제외하면 남는 참조는 BP_WW_WeatherController에서 24개 Blueprint로 향하는 연결뿐이었다. 컨트롤러의 패키지 의존성 161개 중 149개는 프리셋이고 나머지는 매크로, 제어 Blueprint, 메시였다. 누락된 마스크나 텍스처를 직접 연결하는 별도 패키지는 이 경로에서 발견되지 않았다.

검사 결과는 작업 폴더의 r24_project_refs.json과 r24controller_paths.json에 있다. 문자열로 만든 경로를 통한 동적 로드나 별도 런타임에서의 주입까지 배제하는 결과는 아니다. 이전에 만든 WeatherField는 추정한 연출이므로 복원 근거에서 제외했다.

## 2026-12-13 프로젝트의 날씨 적용 경로

실행 중인 UE 5.8 프로젝트의 SIE에서 `r24WeatherMatrix.py`로 24개를 검사했다. 23개는 아래 선택 번호로 `SelectSourceCloudPreset`을 호출했고, 번호가 없는 101번은 `SelectScenePreset(101)`을 사용했다. 매번 목표 액터의 클래스가 해당 인덱스의 클래스와 일치하는지 확인했다.

각 프리셋에서 선택 직후의 표시 상태, HiddenInGame, CloudMask 또는 CloudTex 경로를 저장했다. WW_SourceWeatherOverrides의 WeatherIndex를 초기화 값 -1과 0~54로 바꾸고 WW_SourceTODCycle.ApplySourceTODCycle 호출 직후 LastAppliedIndex와 각 컴포넌트를 대조했다. 1,344건 전부 요청한 인덱스가 적용됐고 위 필드가 달라진 경우는 0건이었다. 검사가 끝난 뒤 48번과 날씨 -1, 하루 30초 자동 재생으로 복원했다.

현재 프로젝트의 이 함수는 누락된 개별 마스크를 채우지 않는다. 색상·조명 변경, 비동기 이벤트, 별도 볼륨 액터, 원작 실행 중 동작은 이 검사로 판정하지 않는다. 로컬 기록은 `cubeless/records/operations/wuthering-sky-20261211/r24WeatherMatrix.json`이다.

기존 로컬 분석 자료의 BP_Clouds 기본 CloudData는 DA_CloudPreset이다. 이 에셋에 개별 경로 재정의가 없어 PD_CloudPreset 기본값의 경로와 프로젝트의 패키지 기록을 대조했다. E_Cloud_Presents에서 이름이 유일하게 일치하는 항목만 숫자 값에 연결했다. 이 번호는 날씨 ID 또는 프로젝트 프리셋 순번과 다르다. 아래 대응은 정적 경로에 근거한다. 게임이 실제 실행 중 어떤 이벤트로 이 값을 선택하는지는 확인되지 않았다.

BP_WW_WeatherController의 SelectSourceCloudPreset(SourceId)는 기존 선택 함수에 연결된다. 130개는 이름으로, 나머지 4개는 실행 분기로 확인해 134개를 연결했다. 범위 밖의 값이나 매칭되지 않은 번호는 현재 장면을 유지하고 false를 반환한다.

| 프로젝트 순번 | 선택 번호 | 프리팹 | 확인된 설정과 한계 |
|---:|---:|---|---|
| 8 | 64 | BP_CloudPrefab | 데이터 에셋에 직렬화된 속성 재정의가 없다. 기본 구름 외의 효과는 미확정이다. |
| 17 | 53 | BP_CloudPrefab | Top은 UV2 선택과 속도 1만 지정한다. 유효한 마스크 입력은 확인되지 않았다. |
| 46 | 105 | BP_CloudPrefab | 데이터 에셋에 직렬화된 속성 재정의가 없다. 기본 구름 외의 효과는 미확정이다. |
| 47 | 104 | BP_CloudPrefab | 데이터 에셋에 직렬화된 속성 재정의가 없다. 기본 구름 외의 효과는 미확정이다. |
| 67 | 82 | BP_Cloud_Anomalies | Anomalies 컴포넌트는 등록되지만 활성화 색상과 시점이 확인되지 않았다. |
| 77 | 70 | BP_Cloud_Anomalies | Anomalies 컴포넌트는 등록되지만 활성화 색상과 시점이 확인되지 않았다. |
| 82 | 75 | BP_Cloud_Anomalies | Anomalies 컴포넌트는 등록되지만 활성화 색상과 시점이 확인되지 않았다. |
| 101 | 28 | BP_Cloud_XuanWo | 원본 Cloud_FuBen02 분기가 선택한다. 자식의 독립적인 메시·재질 지정은 확인되지 않았다. |
| 108 | 47 | BP_CloudPrefab | 데이터 에셋에 직렬화된 속성 재정의가 없다. 기본 구름 외의 효과는 미확정이다. |
| 112 | 83 | BP_Cloud_None | 네 메시가 모두 null이다. 잔존 BigShape를 제거했다. |
| 113 | 44 | BP_CloudPrefab | 데이터 에셋에 직렬화된 속성 재정의가 없다. 기본 구름 외의 효과는 미확정이다. |
| 116 | 111 | BP_CloudPrefab | 데이터 에셋에 직렬화된 속성 재정의가 없다. 기본 구름 외의 효과는 미확정이다. |
| 122 | 112 | BP_CloudPrefab | 데이터 에셋에 직렬화된 속성 재정의가 없다. 기본 구름 외의 효과는 미확정이다. |
| 136 | 134 | BP_CloudPrefab | 데이터 에셋에 직렬화된 속성 재정의가 없다. 기본 구름 외의 효과는 미확정이다. |
| 137 | 135 | BP_CloudPrefab | 데이터 에셋에 직렬화된 속성 재정의가 없다. 기본 구름 외의 효과는 미확정이다. |
| 138 | 132 | BP_CloudPrefab | 데이터 에셋에 직렬화된 속성 재정의가 없다. 기본 구름 외의 효과는 미확정이다. |
| 139 | 133 | BP_CloudPrefab | 데이터 에셋에 직렬화된 속성 재정의가 없다. 기본 구름 외의 효과는 미확정이다. |
| 140 | 136 | BP_CloudPrefab | 데이터 에셋에 직렬화된 속성 재정의가 없다. 기본 구름 외의 효과는 미확정이다. |
| 141 | 130 | BP_CloudPrefab | 데이터 에셋에 직렬화된 속성 재정의가 없다. 기본 구름 외의 효과는 미확정이다. |
| 142 | 131 | BP_CloudPrefab | 데이터 에셋에 직렬화된 속성 재정의가 없다. 기본 구름 외의 효과는 미확정이다. |
| 143 | 139 | BP_CloudPrefab | 데이터 에셋에 직렬화된 속성 재정의가 없다. 기본 구름 외의 효과는 미확정이다. |
| 144 | 137 | BP_CloudPrefab | 데이터 에셋에 직렬화된 속성 재정의가 없다. 기본 구름 외의 효과는 미확정이다. |
| 145 | 140 | BP_CloudPrefab | 데이터 에셋에 직렬화된 속성 재정의가 없다. 기본 구름 외의 효과는 미확정이다. |
| 146 | 138 | BP_CloudPrefab | 데이터 에셋에 직렬화된 속성 재정의가 없다. 기본 구름 외의 효과는 미확정이다. |

BP_Cloud_None의 네 컴포넌트는 자식 템플릿의 명시적인 null을 우선했다. 다른 항목에서 속성이 생략된 사실만으로 게임에서 효과가 없다고 결론 내릴 수 없다. 개별 날씨, 볼륨, 특수 효과에 대한 근거가 없어 임의로 연결하지 않았다.

근거 파일은 기존 분석 디렉터리의 PD_CloudPrefab, PD_CloudPreset, DA_CloudPreset, E_Cloud_Presents, BP_Clouds, BP_Cloud_None 메타데이터와 프로젝트 기록 source24-route.json, source-cloud-ids.json, blank-prefab-bytecode-review.json이다. 현재 에디터 시뮬레이션에서 137→144, 53→17, 83→112, 82→67 및 미대응 번호 거부를 확인했다. 이 결과는 선택 동작을 검증하며 원본 화면과의 일치를 입증하지 않는다.
