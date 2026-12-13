# 서로 다른 폭의 파사드를 하나의 문법으로 배치하기

콘텐츠 브라우저에서 `/Game/Study/PCGSTUDY/GrammarExchange/L_GrammarExchange`를 연다. 앞줄부터 폭이 12.8m, 13.9m, 17.2m, 21.75m, 28.5m인 다섯 파사드다. 회색은 끝 기둥, 녹색은 폭이 늘어날 수 있는 패널, 파란색은 고정 폭 출입구다. [에디터 캡처](../../../../Saved/Screenshots/PCGSTUDY/GrammarExchange.png)

서울 발표 14쪽의 확률 선택을 다섯 길이에 적용했다. 별도 생산자에서 계산한 결과를 소비자 그래프에서 다시 쓰는 구성은 같은 발표 24~25쪽을 참고했다. 발표자의 에셋을 사용하지 않고 단위 큐브와 세 가지 모듈로 구성했다. [문법](https://epiclounge.co.kr/v3/unrealfest2026/replay_pdf/d1-t1-s2.pdf#page=14) · [그래프 간 데이터 전달](https://epiclounge.co.kr/v3/unrealfest2026/replay_pdf/d1-t1-s2.pdf#page=24)

## 두 그래프 사이의 약속

1. `PCG_ModuleLayout`에서 포인트의 X 바운드로 각 파사드의 가용 길이를 지정한다. `Subdivide Segment`에 `[Pier,{Bay:3,Gate:1}+,Pier]`를 입력한다. `Pier`는 160cm, `Gate`는 220cm로 고정한다. `Bay`는 기준 300cm에 남은 길이를 배분할 수 있다. 가중치는 남은 폭, 고정 모듈 및 시드와 함께 작동한다.
2. 생산자 그래프의 기본 Output 핀으로 분할한 점을 내보낸다. 액터 태그는 `PCGSTUDY_GrammarProducer`다. `PCG_DisplayModules`의 `Get Actor Data`가 이 태그를 찾아 `Get Data From PCG Component`로 마지막 생성 결과를 읽는다.
3. 소비자가 `Symbol`을 읽어 세 갈래로 분기한다. 단위 큐브의 로컬 X 길이는 100cm다. 각 점의 X 스케일에 모듈 기준 길이/100을 곱해야 분할 때 계산한 가변 폭이 유지된다. 인스턴스의 월드 중심과 스케일로 양 끝을 역산해 접합부를 검사했다.

## 5.8.4 에디터에서 재생성한 결과

| 조작 | 관찰 결과 |
|---|---|
| 기본값으로 다섯 파사드 생성 | 짧은 순서로 5, 6, 7, 8, 10개 모듈이 생성됐다. 각 줄의 처음과 끝은 입력 경계에 맞았다. |
| 세 번째 파사드만 17.2m에서 21.05m로 확장 | 해당 줄만 7개에서 8개가 됐다. 나머지 네 줄은 심볼 순서와 배치 측정값이 동일했다. |
| 같은 줄을 4m로 축소 | 필수 모듈을 넣을 수 없어 생산자가 오류를 보고했다. 소비자에서도 해당 줄이 사라졌으며 다른 줄은 유지됐다. |
| `Use Seed Attribute`를 끄고 각 점의 첫 시드를 241에서 877로 변경 | 다섯 줄 모두 동일했다. 기본 경로는 분할기에 추가 시드 0을 전달한다. |
| `Use Seed Attribute`를 켜고 `$Seed`를 지정 | 첫 시드 241에서 5, 5, 7, 8, 11개, 877에서 5, 5, 6, 8, 11개였다. 양쪽 모두 인접 모듈 사이의 최대 오차는 0.001cm 미만이었다. |

실험이 끝난 뒤 원래 폭과 시드 설정을 복원하고 다섯 줄의 모듈 개수, 순서, 접합부가 최초 결과와 일치하는지 확인한 뒤 저장했다. [조작별 실측 JSON](../../../records/verification/pcg-study-20261130/grammar-cycles.json) · [재생성 스크립트](../BoundaryAndBiome/grammar_cycles.py)
