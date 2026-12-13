# 하늘 24개와 지역별 구름 선택

2026-12-13 · UE 5.8 · /Game/Study/WutheringWavesSky/Blueprints

## 확인 범위

기존 REA 조사에서 식별한 설치본을 Ghidra 12.2의 analyzeHeadless로 직접 열었다. 전체 자동 분석을 생략하고 SkyEntryAudit.java로 등록 테이블의 이름과 엔트리 주소를 읽었다. 이 방식은 기존 MCP 호출 제한과 독립적이며 MCP 설정 자체는 변경하지 않았다. Rea24/ghidra-run.log에서 PE 로드와 스크립트 완료를 확인할 수 있다.

| 등록 이름 | 주소 | 선형 해석 결과 |
|---|---|---|
| SingleCloudParametersInitial | 0x14162c280 | 2개 이후 해석 실패 |
| SingleCloudCoverParametersInitial | 0x14162c020 | 6개 이후 IRETD |
| SingleMountainParametersInitial | 0x14162c4e0 | 5개 이후 해석 실패 |
| SinglePOICloudParametersInitial | 0x14162c5f0 | 4개 이후 해석 실패 |
| SingleCloudParametersInitial | 0x141634ec0 | 첫 명령부터 해석 실패 |

등록 엔트리에서 실제 초기화 함수까지의 호출을 복원하지 못했다. 원본의 최종 픽셀과 마스크 처리는 미확인이다. 아래 수치는 직렬화된 GI 설정을 기준으로 하며 실제 게임에서 해당 장면에 진입한 횟수와 무관하다.

## 호출 방법

기존 WeatherController 인스턴스에서 아래 함수를 호출한다. 함수 입력의 SourceId는 표의 원본 번호다.

- ApplyWorldCloudNotification(SourceId, WeatherId)는 수신한 날씨의 명시적인 구름 타입을 적용한다. 지정이 없으면 입력을 유지한다. 원본 WeatherController의 OnWeatherNotify는 외부에서 받은 ID를 사용한다. 서버 선택, 네트워크 연결, 1초 또는 10초 전환 보간은 구현 범위에 포함되지 않았다. 75행 중 경로가 1인 8002는 지원하지 않는다.
- RequestRegionalCloudSwitch(SourceId, AreaId, SwitchId, Hour)는 관측소 수동 선택 시점의 지역과 정수 시간 유효성을 판정하고 해당 구름 타입을 적용한다. 예를 들어 (64, 36113, 2, 9)는 원본 94를 선택하고 (64, 36120, 2, 9)는 거부한다. 게임의 퀘스트 해금, 대기시간, 시간 가속, 서버 승인은 모사하지 않았다.
- ApplyOriginalSceneCloud(SceneName)는 아래 장면 이름으로 메시 구름을 선택하고 CoverageOverride를 반환한다. -1은 확인된 수치가 없다는 뜻이다.
- 별도 BP_WW_GalleryCloud가 있는 레벨에서는 ApplySceneCloudLayers(SceneName)를 호출한다. WeatherController가 하나 있어야 한다. 명시값이 있는 네 장면에서 프로젝트의 M_WW_VolumetricCloud로 동적 인스턴스를 만들고 Coverage를 지정한다. 나머지 장면은 현재 볼륨 상태를 유지한다. 독립 장면을 비교할 때는 먼저 기준 볼륨으로 초기화한다. 원본 볼륨 셰이더와의 일치는 미확인이다. 검증 액터는 제거했으며 갤러리 레벨에 자동 바인딩하지 않았다.

## 지역 데이터

AreaConfig.GetLevelOneAreaId는 Level 2까지 Father를 따라간다. WeatherModel의 관측소 및 금지 구역 판정과 ValidTime의 양 끝 포함 규칙을 적용했다. 525개 지역에서 9개 관측소와 252개 허용 지역·전환 조합을 도출했다. AreaAtmosphere는 자신과 직계 부모의 AtmosphereId를 참조하지만 이번 area 테이블은 전부 0이다. WeatherGroupId만으로 서버 추첨을 재현할 근거가 없다. weatherlib의 PhotoWeather는 사진 모드용이다.

| 전환 | 날씨 ID | 허용 시각 | 금지된 상위 구역 |
|---|---|---|---|
| 1 | 1 | 0시 ~ 23시 | 없음 |
| 2 | 30002 | 9시 ~ 16시 | 36106, 36111 |
| 3 | 30003 | 8시 ~ 17시 | 36106, 36111, 36110 |
| 4 | 30005 | 9시 ~ 16시 | 36106, 36111 |
| 5 | 30007 | 20시 ~ 4시 | 36106, 36111 |
| 6 | 30008 | 20시 ~ 4시 | 36106, 36111 |
| 7 | 30009 | 12시 ~ 16시 | 36106, 36111 |

## 원본 24개 인덱스

맵과 주요 설정 및 시퀀스를 포함한 패키지 헤더 309,407건에서 KuroDynamicCloudType과 대상 열거형 이름을 검색했다. 일부 리소스 접두사는 검색에서 제외했다. 73건에서 GISetting.MiscSetting의 실제 속성과 override 플래그가 확인됐다. 검색 결과가 0인 경우에도 동적 선택 가능성이 남아 있다.

| 프로젝트 번호 | 원본 번호 | 원본 타입 | 직접 지정 장면 수 |
|---|---|---|---|
| 8 | 64 | Cloud_DiSiTaiDiShouShiDi | 0 |
| 17 | 53 | Cloud_QiQiu | 15 |
| 46 | 105 | Cloud_RiLingGuanJieMiHou | 0 |
| 47 | 104 | Cloud_RiLingGuanJieMiQian | 1 |
| 67 | 82 | Cloud_AnQuanDianYeWan | 0 |
| 77 | 70 | Cloud_HeiChaoXunYouTianGuo | 0 |
| 82 | 75 | Cloud_LieYiangTianQi | 0 |
| 101 | 28 | Cloud_FuBen02 | 0 |
| 108 | 47 | Cloud_JinKuShangJieMiHou | 0 |
| 112 | 83 | Cloud_NotRenderBPCloud | 57 |
| 113 | 44 | Cloud_YunHaiQu | 0 |
| 116 | 111 | Cloud_MengZhouChuJian | 0 |
| 122 | 112 | Cloud_ZhaiDiJieMiQian | 0 |
| 136 | 134 | Cloud_BaoYuJiBaiTian | 0 |
| 137 | 135 | Cloud_BaoYuJiYeWan | 0 |
| 138 | 132 | Cloud_FengShuiJiBaiTian | 0 |
| 139 | 133 | Cloud_FengShuiJiYeWan | 0 |
| 140 | 136 | Cloud_JuBuBaoLiu | 0 |
| 141 | 130 | Cloud_KuShuiJiBaiTian | 0 |
| 142 | 131 | Cloud_KuShuiJiYeWan | 0 |
| 143 | 139 | Cloud_LieFengTianKong | 0 |
| 144 | 137 | Cloud_LongJuanFeng | 0 |
| 145 | 140 | Cloud_ShuiMuTianKong | 0 |
| 146 | 138 | Cloud_XinLianBangYinTian | 0 |

## 확인한 장면

에디터 시뮬레이션에서 73건의 프리셋 선택과 반환값을 확인했다. 별도 볼륨 액터에서 0.75와 0.60이 실제 동적 머티리얼에 들어가는지 확인했다. 112번은 BP 메시 구름을 그리지 않는 경로이며 다른 구름 레이어가 존재할 수 있다.

| SceneName | 프로젝트 번호 | 명시된 Coverage |
|---|---|---|
| M0271_Cam001 | 17 | 미확인 |
| M0271_Cam002 | 17 | 미확인 |
| M0271_Cam003 | 17 | 미확인 |
| M0271_Cam004 | 17 | 미확인 |
| M0271_Cam005 | 17 | 미확인 |
| M0271_Cam006 | 17 | 미확인 |
| M0271_Cam007 | 17 | 미확인 |
| M0271_Cam008 | 17 | 미확인 |
| M0271_Cam010 | 17 | 미확인 |
| M0271_Cam011 | 17 | 미확인 |
| M0365_Cam012 | 47 | 미확인 |
| M0360_Cam002 | 112 | 미확인 |
| M0360_Cam004 | 112 | 미확인 |
| M0360_Cam005 | 112 | 미확인 |
| M0360_Cam006 | 112 | 미확인 |
| M0360_Cam008 | 112 | 미확인 |
| M0360_Cam009 | 112 | 미확인 |
| M2_12_10_1Z_Seq | 112 | 미확인 |
| M2_12_14_1Z_seq | 112 | 미확인 |
| M2_12_17_1Z_seq_01 | 112 | 미확인 |
| M2_12_17_1Z_seq_02 | 112 | 미확인 |
| M2_12_17_1Z_seq_03 | 112 | 미확인 |
| M2_12_17_1Z_seq_04 | 112 | 미확인 |
| DA_IM_XueYuanAnMian02_JiaoShi | 112 | 미확인 |
| DA_IM_XueYuanAnMian02_ShuangCeng | 112 | 미확인 |
| DA_IM_XueYuanAnMian02_Zi | 112 | 미확인 |
| DA_IM_SuSheAnMian03_ZouLang1 | 112 | 미확인 |
| DA_IM_XueYuanAnMian_04_A | 112 | 미확인 |
| DA_IM_XZKJ_01 | 112 | 미확인 |
| DA_IM_Lucy_ShiNei_02 | 112 | 0.75 |
| DA_IM_Lucy_ShiNei_02_mb | 112 | 0.75 |
| DA_IM_Lucy_XinZhiJiYu_04_A_5 | 112 | 미확인 |
| DA_IM_Lucy_YingHuaGuangChang_01_A | 112 | 미확인 |
| DA_IM_Lucy_DuanHou_01 | 112 | 0.75 |
| DA_IM_Lucy_ZhuiChe_01_A | 112 | 0.6 |
| DA_IM_JibingGongChang_3 | 112 | 미확인 |
| DA_Override_LHL_HaiDi | 112 | 미확인 |
| DA_TOD_12_zhongwu_LNXT_QiQiu | 17 | 미확인 |
| DA_TOD_18_huanghun_LNXT_DSTD | 17 | 미확인 |
| DA_Override_XYTG_YiJi_D_CXB | 112 | 미확인 |
| DA_IM_Yinyou_Blue | 112 | 미확인 |
| DA_IM_Yinyou_Purple | 112 | 미확인 |
| DA_IM_Yinyou_Red | 112 | 미확인 |
| DA_IM_DaoGuan_Mobile | 112 | 미확인 |
| DA_IM_JiGuanZhaiDi_CXJY04 | 112 | 미확인 |
| DA_IM_JiGuanZhaiDi_Down_Center | 112 | 미확인 |
| DA_IM_JiGuanZhaiDi_Down_Center_Left | 112 | 미확인 |
| DA_IM_JiGuanZhaiDi_Down_ReBorn | 112 | 미확인 |
| DA_IM_JiGuanZhaiDi_Top_Down | 112 | 미확인 |
| DA_IM_MAt_Challenge_01 | 112 | 미확인 |
| DA_IM_MAt_Challenge_01_UI | 112 | 미확인 |
| DA_IM_UIMap_MB_Moto_02 | 112 | 미확인 |
| DA_IM_UIMap_Moto_01 | 112 | 미확인 |
| DA_IM_UIMap_Moto_02 | 112 | 미확인 |
| DA_Override_RLG_XZCB | 112 | 미확인 |
| DA_PPV_QiQiu_BVB1_Light | 17 | 미확인 |
| DA_PPV_QiQiu_BVB2_LIGHT | 17 | 미확인 |
| DA_PPV_QiQiu_BVB3_Light | 17 | 미확인 |
| DA_Override_XYTG_DongKu_D | 112 | 미확인 |
| DA_Override_XYTG_DongKu_D2 | 112 | 미확인 |
| DA_Override_XYTG_DongKu_D3 | 112 | 미확인 |
| DA_Override_XYTG_DongKu_D4 | 112 | 미확인 |
| DA_Override_XYTG_DongKu_T | 112 | 미확인 |
| DA_Override_XYTG_DongKu_T2 | 112 | 미확인 |
| DA_Override_XYTG_DongKu_T3 | 112 | 미확인 |
| DA_Override_XYTG_DongKu_T4 | 112 | 미확인 |
| DA_Override_XYTG_MingHe | 112 | 미확인 |
| DA_Override_XYTG_YiJi_Room2_CXB | 112 | 미확인 |
| DA_Override_XYTG_YiJi_Room_CXB | 112 | 미확인 |
| DA_Override_XYTG_YiJi_T2_CXB | 112 | 미확인 |
| DA_Override_XYTG_YiJi_T3 | 112 | 미확인 |
| DA_Override_XYTG_YiJi_T_CXB | 112 | 미확인 |
| DA_Override_XYTG_YiJi_TongDao_CXB_ | 112 | 미확인 |

근거 파일은 cubeless/records/operations/wuthering-sky-20261211/Rea24 아래의 region.json, region-rules.json, scene-hits-all.json, detail73.json과 ghidra-run.log에 있다.
