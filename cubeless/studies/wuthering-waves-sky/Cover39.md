# 39번 LuoYiBaiTian의 Cover 경계 보정

## 43번 LuoYiYeWan 적용 내역

43번은 같은 SM_Com3_Sky_04AH를 사용하지만 T_Com3_Sky_15B_D가 Sky3_Color에 연결된다. [43번 전용 머티리얼](../../../Content/Study/WutheringWavesSky/Materials/M_WW_MultiLayerRGBA_43.uasset)에 아래의 접힘 보정과 단면 렌더링을 적용하고 Sky3_Color에만 mip 8을 사용했다. 39번과 마찬가지로 프로젝트의 시각 보정이다. 부모와 인스턴스의 픽셀 셰이더 명령 수는 각각 283이었다. SelectScenePreset(43)과 SetClockPlayback(True,30) 호출 후 WW_Cover 표시와 WeatherOpacity 1, 시계 및 TOD의 동기화를 확인했다.

## 39번 구현과 검증

2026-12-12, Unreal Editor 5.8.4에서 [16C 머티리얼](../../../Content/Study/WutheringWavesSky/Materials/M_WW_MultiLayerSource_16C.uasset)을 수정했다.

기존 작업 기록의 mesh-corner-audit-24-30.json에서 SM_Com3_Sky_04AH의 대응 메시를 찾고 verify_imported_mesh_corners.read_glb로 세 정점 행을 대조했다. 양의 X축 방향에서 각 행의 앙각은 약 41.5도, 26.7도, 47.2도다. 중앙 행이 투영 윤곽을 이루기 때문에 외곽 두 행만 감쇠한 첫 시도에서는 아래 직선이 남았다.

create_remaining_multilayer.py에서 설정했던 양면 렌더링을 16C에서 해제했다. UV0의 V 값 0.016265869140625, 0.492919921875, 0.9697265625로 구간을 나누고 각 구간 양 끝에서 기존 smoothstep의 입력을 0으로 보정했다. 이 처리는 프로젝트에서 추가한 시각 보정이며 원작의 런타임과 일치하는지 확인하지 않았다. 기존 생성기를 다시 실행하면 수정이 유지되지 않을 수 있다.

접힘 보정 뒤 남은 선은 Sky2Color의 세부 무늬다. 4096 텍스처의 mip 8을 고정 샘플링해 가는 무늬를 줄였다. 원작의 설정으로 확인된 값이 아니며 확대 시 세부 묘사가 줄어든다. CalculateLevelOfDetail을 사용한 시도는 레이 트레이싱 히트 셰이더에서 컴파일이 실패해 저장하지 않았다.

같은 프로젝트의 SIE에서 SelectScenePreset(39), 오전 9시, 카메라 위치 (0,0,1000), pitch 24.4도, yaw -3.6도로 확인했다. WW_Cover의 visibility는 true, WeatherOpacity는 1이며 최종 부모와 인스턴스의 픽셀 셰이더 명령 수는 모두 290이다. 작업 기록의 after39finalB.png와 cover39filtered.png에서 필터 적용 전후를 비교했다. 레벨과 원본 텍스처는 저장 대상에서 제외했다.
