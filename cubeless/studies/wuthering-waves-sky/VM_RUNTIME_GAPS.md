# Blueprint VM으로 확인한 연결과 구현 차이

최초 JSON에서 ScriptBytecode가 없던 이유는 CUE4Parse `provider.ReadScriptData`가 비활성 상태였기 때문이다. 이를 cooked에서 함수 본문이 제거됐다는 증거로 사용하면 안 된다. 옵션을 켠 재추출에서 BP_CloudPrefab의19개 함수와 BP_Cloud_Anomalies의5개 함수 본문을 읽었다. 원본게임은 실행하지 않았다.

BP_SkyDome은 옵션을 켠 뒤에도 일반 Actor 부모, delegate4개 및 즉시 반환하는 Ubergraph만 확인됐다. 이 특정 BP의 평가루틴 부재는 실제 관찰이며, 게임전체에서 TOD곡선이 사용되지 않는다는 뜻은 아니다. 외부consumer는 미확인이다. MaterialExpression 미추출과 Blueprint VM 옵션은 별개 문제다.

## 우선순위1: Noise와 Flow를 분리

원본 `Single Cloud Parameters Initial`에서 NoiseMap은 **Noise**, NoiseSpeed/NoiseStrength/NoiseTilling은 동명scalar에 그대로 전달된다. baseline149 author는 이를 FlowMap/FlowSpeed/FlowStrength로 재매핑하며 NoiseTilling을 사용하지 않는다. 이는 원본BP 연결과 다르다. 따라서 Noise전용텍스처·독립UV tiling·속도·강도를 추가하고, Flow계열의 원본 FlowMap이 덮이지 않도록 분리하는 작업이 우선이다. 원본noise sampling식은 이 BP VM만으로 확인되지 않으므로 새셰이더식이 동일하다고 주장하지 않는다.

## 확인된 동일·조건부 동일 항목

- `UV1UV2 = float(!bYesUV1NoUV2)`는 현재 true→0,false→1과 일치한다. 잘못된항목으로 분류하지 않는다.
- CloudAngle은 원본mesh의 world yaw이다. 현재 relative yaw는 부모회전0일 때만 같은결과다.
- 원본 CloudSpeed는 BP에서 변환없이 scalar로 전달된다. 현재×0.0002는 새셰이더 turns/sec용 재현변환이며 원본수식이 아니다.
- Anomalies Color/Luminance는 CloudTex/luminance에 전달된다. CloudMask/ChannelMode2/Brightness로 표현한 현재경로는 별도의 셰이더재매핑이다.

## 실제 전환식

Timer의 `Time +=/-= DeltaTime*ChangeSpeed` 및 경계0/1정지가 확인됐다. 일반 표시전환은 `pow(Time,0.7)`, 숨김전환은 `Time`이다. Sequence경로는 ProgressCurve를 누적경과초에서 평가하며 표시전환에 `pow(ChangeProgress,0.7)`, 숨김전환에 `1-ChangeProgress`를 쓴다. 결과는 DMIArray0~4의 OpacityForSwitch에 전달된다. 기본ChangeSpeed0.2는5초에 해당한다. 이 cloud-prefab 전환과 JS WeatherActor의10/1/0초전환을 같은함수로 혼동하지 않는다.

## 아직 연결되지 않은 값

bSDF→SDF?는확정됐지만 baselinemaster에서 소비하지 않는다. Top6개 SDFTime의0..24curve는 직렬화자료만 확인됐고 native평가축·대상파라미터는 미확인이다. ProgressCurve와SDFTime은다른자료다. TOD52채널 중10색상40채널만 BP_SkyDome의TOD참조이며 나머지3색상12채널은별도램프다.

실행가능한연결설계는 [런타임 커브 계획](../../records/operations/wuthering-sky-20261211/RUNTIME_CURVE_BINDING_PLAN.md)에 있다. 항목별원본함수오프셋·상태·우선순위는 [gap JSON](../../records/operations/wuthering-sky-20261211/source-runtime-implementation-gaps.json)에 보존했다. 이 비교는149개생성baseline이며 이후root의셰이더수정은다시검증해야한다. Editor쓰기·런타임동작검증은수행하지않았다.
