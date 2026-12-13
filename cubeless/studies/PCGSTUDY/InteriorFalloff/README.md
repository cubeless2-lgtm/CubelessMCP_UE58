# 셀마다 계산하던 스플라인 내부 밀도를 한 번만 계산하기

`/Game/Study/PCGSTUDY/InteriorFalloff/L_InteriorFalloff`에 같은 96점 닫힌 스플라인을 두 개 놓았다. 녹색 `PCG_FalloffFine`은 8m 셀마다 내부 밀도를 계산한다. 파란색 `PCG_FalloffShared`는 Unbounded 단계에서 한 번 계산하고 8m 그리드로 내려가 각 셀이 소유한 점만 배치한다. 두 그래프 모두 경계로부터의 폴오프 곡선, 밀도 임계값 0.5, 최종 배치 셀은 같다. 넥슨게임즈의 Project DX 발표에서 지적한 셀별 반복 계산을 독립적인 평면 부지로 재현했다. [발표 39~52쪽](https://files.epiclounge.co.kr/replay/2025/unrealfest/1395-1.pdf#page=39) · [레벨 캡처](../../../../Saved/Screenshots/PCGSTUDY/InteriorFalloff.png)

## 에디터에서 실제로 줄어든 일

최종 부지에 50cm 격자로 샘플을 만들었다. 생성하기 전에 `pcg.FlushCache`로 PCG 캐시를 비운 조건에서 각 그래프를 4회씩 측정했다. 같은 순서로 정렬한 두 패널의 상대 좌표 해시가 매번 일치했고, **각각 26개 셀에 중복 없이 3,743개 점**이 남았다.

| UE 5.8.4 Development Editor, 4회 중앙값 | 8m에서 계산 | Unbounded에서 계산 후 8m로 전달 |
|---|---:|---:|
| Voronoi 계산 CPU 스코프 호출 수 | 64 | 1 |
| Voronoi 스코프의 누적 포괄 시간 | 690.30ms | 10.33ms |
| 상위 SplineSampler 실행 스코프 누적 | 2,522.44ms | 36.87ms |
| MCP 실행 요청부터 반환까지 벽시계 시간 | 773.66ms | 113.52ms |

Unreal Insights에서 `FPCGSplineSamplerElement::Execute::GetVoronoiEdges`를 추출했다. 워커에서 겹쳐 실행한 시간을 합한 수치라 창의 프레임 시간과 다르다. 상위 샘플러 스코프 안에 Voronoi 스코프가 포함되므로 두 수치를 더할 수 없다. 캐시를 비우지 않은 최종 부지의 추가 4회씩에서도 좌표는 모두 일치했다. 이 조건에서는 두 그래프 모두 해당 스코프 호출 수 중앙값이 0이었다. [측정 요약](../../../records/verification/pcg-study-20261130/falloff-comparison.json) · [실제 trace와 CSV](../../../../Saved/PCGSTUDY/Traces/) · [측정 도구](measure.py)

## 먼저 확인해야 하는 격자 원점

첫 설계인 64cm 간격에서는 두 그래프의 좌표가 일치하지 않았다. 8m 그리드 셀의 중심은 400cm의 홀수 배수다. 400과 800은 64로 나누어떨어지지 않는다. 5.8.4의 `Create Spline`은 대상 액터 위치를 원점으로 한 스플라인을 만들고, 샘플러는 그 로컬 공간에서 시작 좌표를 간격의 배수로 올림한다. 셀별 계산 실측에서는 최종 19cm 평행 이동을 포함한 XY 나머지가 (35,35), (35,3), (3,3)cm로 달라졌다. 공유 계산의 나머지는 (19,19)cm였다. 그래프를 다른 그리드로 옮기면 밀도나 개수만 같아 보여도 월드 배치점이 달라질 수 있다. [5.8.4 스플라인 생성](https://github.com/EpicGames/UnrealEngine/blob/82f8143183f2244176f775ad5a13e8a0224c8f81/Engine/Plugins/PCG/Source/PCG/Private/Elements/PCGCreateSpline.cpp) · [5.8.4 내부 샘플러](https://github.com/EpicGames/UnrealEngine/blob/82f8143183f2244176f775ad5a13e8a0224c8f81/Engine/Plugins/PCG/Source/PCG/Private/Elements/PCGSplineSampler.cpp)

50cm로 맞춘 뒤에는 캐시를 비운 5회씩 모두 3,741개 좌표가 일치했다. 그러나 경계 꼭짓점 두 개가 수평 탐색선 Y=0에 놓인 최초 부지에서 캐시를 비우지 않자, 녹색 그래프에서만 3회 연속 정확히 74개가 빠졌다. 빠진 점은 전부 최종 Y=19cm인 한 줄에 있었다. 경계 전체를 Y 방향으로 7.25cm 옮긴 뒤에는 위 표의 두 경로·두 캐시 조건에서 모두 같은 좌표열을 얻었다. 홀수 교차점인 행을 건너뛰는 분기는 엔진 소스에 있지만 해당 실행의 개별 교차점 수까지 계측하지 않았으므로 내부 원인으로 단정하지 않았다. [입력 이동](shift_outline.py) · [문제가 난 셀별 출력](../../../records/verification/pcg-study-20261130/falloff-coordinates-warm_00_Fine.json) · [교정 뒤 셀별 출력](../../../records/verification/pcg-study-20261130/falloff-coordinates-shiftedwarm_00_Fine.json)

