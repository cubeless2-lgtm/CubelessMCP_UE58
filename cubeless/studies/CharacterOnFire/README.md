# 움직이는 캐릭터 표면에서 화염 생성하기

[원본 튜토리얼](https://youtu.be/HFmmFngx14U)은 애니메이션 캐릭터에 Niagara Fluids를 적용한다. 이 프로젝트에서는 `/Game/Study/CharacterOnFire/L_CharacterOnFire`를 열고 Simulate를 실행하면 Quinn의 제자리 달리기와 화염을 함께 볼 수 있다.

## 구성

1. Niagara Fluids의 `Grid3D_Gas_Fire`를 `NS_CharacterOnFire`로 복제한다.
2. `ParticleSourceEmitter`의 Particle Spawn 스택에서 Static Mesh Location을 제거하고 Skeletal Mesh Location을 추가한다. Mesh Sampling Type을 Surface (Triangles)로 설정한다. 기본 Bones 모드에서는 손발 주변에 화염이 집중됐다.
3. Niagara 액터를 Quinn의 스켈레탈 메시 컴포넌트에 붙인다. Skeletal Mesh 데이터 인터페이스는 기본 소스 모드에서 부착된 메시를 사용한다. Quinn은 `MF_Unarmed_Jog_Fwd`를 반복 재생한다.
4. 소스 이미터의 Spawn Rate는 1900이다. Particle Update의 Set Fluid Source Attributes에서 Radius는 5, Density는 0.45, Temperature는 0.25로 설정했다. 가스 이미터가 소스 입자의 값을 3D 그리드에 반영한다.
5. 레벨의 Niagara 컴포넌트에서 ResolutionMaxAxis는 128, WorldSpaceSize는 (240, 240, 520), DrawBounds는 꺼짐으로 설정했다.

## 확인 결과

에디터 시뮬레이션에서 달리는 캐릭터의 몸과 팔다리에 불꽃이 생기고 머리 위로 올라가는 모습을 렌더 캡처로 확인했다. 온도와 소스 반경을 크게 올리면 밝은 불기둥이 실루엣을 덮는다. 패키징과 GPU 시간 측정은 수행하지 않았다.
