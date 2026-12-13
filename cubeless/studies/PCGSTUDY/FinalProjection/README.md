# 다른 표면으로 옮겨도 아티스트가 지정한 방향 유지하기

`/Game/Study/PCGSTUDY/FinalProjection/L_FinalProjection`을 열면 길쭉한 파란 막대 99개가 보인다. 각 막대가 표면의 어느 쪽을 향하는지 구분하기 위해 비대칭 스케일을 사용했다. [에디터 캡처](../../../../Saved/Screenshots/PCGSTUDY/FinalProjection.png)

넥슨게임즈 김경환의 Project DX 발표는 점을 옮긴 뒤 지형에 다시 투영할 때 원래 표면 회전, 편집한 최종 회전, 새 표면 회전을 구분한다. 여기서는 높이와 법선을 정확히 계산할 수 있는 곡면을 만들고, 같은 원리를 PCG GPU Point Processor에서 검사했다. 지형 높이는 cm 단위로 `95 sin(x/250) + 55 cos(y/175)`이다. 입력 점을 X로 175cm, Y로 −110cm 이동한다. [발표 94쪽](https://files.epiclounge.co.kr/replay/2025/unrealfest/1395-1.pdf#page=94)

## 그래프와 좌표계

`PCG_FinalProjection`은 입력 점을 GPU로 보내고 `CS_FinalProjection`에서 위치와 회전을 갱신한다. `Download From GPU`로 내려받은 결과를 단위 큐브 인스턴스로 표시한다. `CS_SurfaceFrameFunctions`에 있는 함수가 곡면의 편미분에서 법선을 구하고 위쪽 축을 그 법선에 맞춘다. 원래 표면과 옮겨 간 표면 모두 같은 방식을 사용한다.

해밀턴 곱에서 오른쪽 회전이 먼저 적용되는 규약을 쓴다.

1. 편집 결과에서 원래 표면 회전을 제거한다. `Q_local = inverse(Q_initial_surface) × Q_authored_world`.
2. 새 표면 회전에 해당 로컬 회전을 합성한다. `Q_final_world = Q_new_surface × Q_local`.
3. 법선만으로 접선 방향이 유일하게 정해지지는 않는다. 이 실험의 높이 함수는 위를 향하는 연속 법선을 제공한다. 도로 스플라인의 전방축이나 메시의 UV 접선을 기준으로 삼는 작업은 양쪽 표면 모두에서 그에 맞는 프레임을 구성해야 한다.

## 방향까지 검사한 결과

UE 5.8.4의 실제 인스턴스 99개를 목표 XY에 대응시켜 위치와 쿼터니언을 모두 읽었다. 독립 기준은 CPU에서 축·각과 SciPy Rotation을 사용해 계산했다. 최대 높이 오차는 **0.000034cm**, 최대 회전 오차는 **0.000012° 미만**이었다. 회전 오차는 두 쿼터니언의 상대 회전각으로 구해 부호만 다른 같은 회전을 중복 오차로 세지 않았다. [실측 JSON](../../../records/verification/pcg-study-20261130/projection-verify.json) · [검산 코드](verify.py)

두 가지 잘못된 계산도 같은 입력으로 시험했다. 새 표면의 기본 회전만 쓰면 원래 편집을 잃어 각도 오차 중앙값이 94.23°였다. 편집한 월드 회전을 그대로 복사하면 새 지형의 경사를 따라가지 않아 중앙값 11.97°, 최댓값 18.36°였다. 두 수치는 CPU에서 계산한 대조군 값이다. [독립 기준과 대조군](calibrate.py) · [실제 GPU 커널](CorrectSurfaceFrame.hlsl)
