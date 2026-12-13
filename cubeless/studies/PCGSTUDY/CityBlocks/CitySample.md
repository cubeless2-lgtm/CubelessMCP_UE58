# 시카고 발표와 City Sample의 블록 처리

시카고 언리얼 페스트에서 Lucid Games는 Geometry Scripting과 PCG를 결합한 건물 제작 도구와 블록 처리기를 소개했다. 같은 행사에서 Epic이 시연한 **City Sample PCG**는 별도의 사례다. Epic 문서는 도시 경계와 간선도로에서 지구·블록을 만들고, 마지막에 필지·건물·광장 용도를 정한다고 설명한다. 아래 핀과 수치는 로컬 UE 5.8.4에 설치된 Epic의 `PCGPrimitives` 예제에서 읽었다. [Lucid Games 공식 세션](https://www.youtube.com/watch?v=7uuFPOKIw8I) · [Epic City Sample PCG 문서](https://dev.epicgames.com/documentation/unreal-engine/city-sample-pcg-for-unreal-engine?lang=en-US)

## 한 블록이 건물이 되기까지

플러그인 콘텐츠의 `/PCGPrimitives/Examples/City/City_Generator_steps`에 PCG 볼륨 7개가 있다. 저장된 레벨에서 각 컴포넌트가 참조하는 그래프를 읽고, 그래프 안에서는 실제로 연결된 양쪽 핀과 액터 참조를 추적했다. 각 그래프의 기본 입출력 노드를 포함하면 97개 노드, 85개 연결이다. 아래 화살표는 데이터를 받는 방향을 나타낸다.

```mermaid
flowchart LR
    B["1 · 도시 윤곽과 간선 2개"] -->|"City, Arteries 태그"| D["2 · 지구"]
    B -->|"윤곽 액터 직접 참조"| L["3 · 필지와 건물 자리"]
    D -->|"지구 PCG 볼륨 직접 참조"| L
    L --> G["4 · 지면"]
    L --> H["5 · 건물"]
    D --> X["6 · 남은 필지"]
    L --> X
    B -->|"City 태그"| C["7 · 도시 외곽"]
```

첫 번째 볼륨이 관리하는 생성 액터는 `City_Shape`, `Artery_1`, `Artery_2`다. 두 번째 그래프는 태그로 이 액터들을 찾는다. 세 번째 그래프의 `Get Districts`는 레벨에 저장된 지구 볼륨을 직접 가리킨다. 지면과 건물은 둘 다 필지 볼륨을 직접 참조한다. 이 구조에서 광장 선택 비율을 바꾸는 작업은 3번부터 따라가면 된다. 실제 스케줄러가 다시 실행한 노드 수는 이 정적 연결만으로 알 수 없다. [레벨 참조·노드·핀 기록](../../../records/verification/pcg-study-20261130/chicago-city-saved-stages.json)

## 필지 크기 2,000의 단위는 무엇인가

`City_Generator_Steps_3_Lots`의 `buildableLots` 기본값 0.9는 광장 선택 서브그래프의 `Ratio` 핀에 실제로 연결돼 있다. 선택되지 않은 쪽은 `reservedLots` 태그로 전달한다. 선택된 쪽은 면적 하한과 상한을 통과한 뒤 재귀 분할 2회를 거치며, 분할된 발자국의 면적을 한 번 더 검사한다. 이 비율은 필지별 선택에 사용하므로 실제 지도에서 건물이 차지하는 면적 90%를 뜻하지 않는다.

| 필터 | 설정한 값 | 비교하는 대상 |
|---|---:|---|
| 필지 하한 | 2,000m² | `@Data.$Area > 20,000,000cm²` |
| 필지 상한 | 8,000m² | `@Data.$Area < 80,000,000cm²` |
| 분할 후 건물 자리 하한 | 500m² | `@Data.$Area > 5,000,000cm²` |

단위는 노드 이름만으로 정하지 않았다. `Filter_Areas_BySize_CoreProcess`에서 입력 `Size`가 곱셈 노드의 `InA`에 연결되고, 기본 두 번째 피연산자가 **10,000**이다. 곱셈 결과가 면적 비교의 `Filter` 핀에 들어간다. 기본 비교는 `Greater`이며 상한 인스턴스는 `Lesser`로 덮어썼다. 3번 그래프는 전체 필지, 예약 필지, 건축 가능한 발자국, 건축 불가능한 발자국을 하나의 출력 핀에 내보내고 태그로 구분한다. [기본값·오버라이드 판독 코드](city_sample.py)

## 교량이 지구를 둘로 나누는 경우

[CityBlocks 실습](README.md)은 이 면적 조건을 96m × 64m 대지에 적용한다. 지상 도로와 고가도로를 모두 지면에 투영하면 작은 면적 차이가 필지 개수와 건물 후보 수를 함께 바꿀 수 있다. 실습의 지상·교량 분류와 전면 길이 3m 기준은 이 스터디가 정한 조건이다.

정적 판독기의 좌우 핀 방향은 이 프로젝트에서 실제 에디터가 반환한 두 PCG 그래프의 노드 15개와 연결 11개로 교차 확인했다. Epic의 저장된 원본 에셋은 읽기만 했다. [패키지 판독기](saved_graph.py)

5.9 Preview 2의 공식 배포 해시와도 대조했다. 이 레벨과 일곱 그래프를 포함한 PCGPrimitives 패키지 483개는 설치된 5.8.4 파일과 전부 같았다. [버전별 패키지 검증](../Preview2/StockPackages.md)
