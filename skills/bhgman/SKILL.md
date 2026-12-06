---
name: bhgman
description: >-
  Apply 비행기맨's seven commander methods to HSWM modeling work: choose the
  needed knowledge, binding, optimization, abstraction, validation, planning,
  or realization operation and connect its outcome to the next use.
  Use for explicit 비행기맨 requests including 삼위일체 and 7군단장, resuming bhgman agent OS work
  through CHU and USL, or a persistent HSWM tool-and-rule workflow.
  Ordinary edits do not need this coordinator.
metadata:
  version: "2.1.1"
  authority: SECONDARY_AI_IMPLEMENTATION
---

# 비행기맨 — HSWM 작업 방법

HSWM의 지속 그래프와 현재 과제에서 필요한 국소 연산을 선택한다.
일곱 군단장은 작업의 역할이다. 일곱 프로세스나 고정 실행 순서를 만들지 않는다.
현재 사용자의 목표·범위·이미 받은 승인을 유지한다.

비행기맨의 삼위일체를 다룰 때는 본체 루트에서 `python3 cli.py trinity`를 조회한다.
성부는 실행 구조, 성자는 HSWM 판단 프로그램, 성령은 실행·관측 도구를 맡는다.
위격별 원문 표현과 연구 홈, 같은 작업에서 세 위가 만나는 예시는 [연구 아틀라스](../../docs/RESEARCH_ATLAS.md#trinity)에 있다.

먼저 [공통 HSWM 규약](references/hswm-contract.md)을 읽는다. 선택한 역할의
본문만 추가로 읽으며, 다른 역할의 진입점은 필요한 경우에만 연다.

## 어떤 역할이 필요한가

| 관측한 필요 | 선택할 스킬 | 기대하는 결과 |
|---|---|---|
| 결정에 필요한 외부 지식이 부족함 | [프로메테우스](../bhgman-prometheus/SKILL.md) | 출처·적용 조건·상충 근거가 있는 지식 |
| 대상·자료·도구의 의미와 실제 위치/사용법이 끊김 | [롱기누스](../bhgman-longinus/SKILL.md) | 식별자·판본·역할이 보존된 실제 연결 |
| 무관한 규칙, 중복, 낡은 연결이 작업을 방해함 | [오캄](../bhgman-occam/SKILL.md) | 필요한 조건·예외를 보존한 국소 재구성 |
| 사례 사이의 공통 구조를 재사용할 수 있을 듯함 | [유레카](../bhgman-eureka/SKILL.md) | 차이·반례를 포함한 추상화 후보 |
| 주장이나 변경을 깨뜨릴 반례를 검사해야 함 | [나생문](../bhgman-naesengmoon/SKILL.md) | 재현 가능한 반례/통과 근거와 수정 판단 |
| 과제·문맥·실행 단위·완료 조건의 배치가 불명확함 | [재배맨](../bhgman-jaebaeman/SKILL.md) | 실행 가능한 작업·의존성·입출력 계획 |
| 설계·사용 조건을 실제 코드/도구 동작으로 만들어야 함 | [하데스](../bhgman-hades/SKILL.md) | 검증된 실행 결과와 후속 피드백 |

이 표는 숫자 임계값을 발명하는 분류기가 아니다. 현재 오류, 누락, 비용, 요청에서
선택 이유를 찾는다. 이미 충족한 필요는 다시 수행하지 않는다. 한 작업에 여러 역할이
필요할 수 있고, 한 에이전트가 그 역할을 순차 수행할 수 있다. 서브에이전트 사용은
현재 환경의 별도 위임 규칙을 따른다. 다른 Claude/Codex 세션과 일을 나눌 때만
[멀티에이전트 협업](references/multi-agent.md)을 읽는다.

## 작업을 이어가는 법

비행기맨 에이전트 OS 작업을 재개할 때는 인역강 CHU에서 해당 질문의 **조건·관측·근거·후속 판단**을 읽는다.
다른 도구로 문맥을 전달할 때는 USL로 필요한 관계만 선택하고, 연구 모듈 UID·Git 판본·원문 해시가
CHU와 일치하는지 확인한다. HSWM에서는 현재 조건에 적용되는 규칙과 예외를 골라 다음 행동을 정한다.
예컨대 입체운행구름에 맡긴 작업의 응답이 끊겼다면 같은 요청을 재실행하기 전에 기존 실행 ID와
결과를 조회한다. 조회 결과가 미상이라면 그 상태를 보존한다.
실제 조회 명령과 원소유자별 작업 위치는 [연구 아틀라스의 재개 예제](../../docs/RESEARCH_ATLAS.md#chu-usl-hswm-resume)를 따른다.

1. 바꿀 대상·판본·owner, 허용 효과, 완료 조건과 예산을 잡는다.
2. 현재 선택에 필요한 원문·규칙·사용법만 읽되 역할·조건·예외·출처를 남긴다.
3. 선택한 연산을 수행하고 예상 결과와 실제 출력·오류·비용을 구분한다.
4. 결과에 근거해 다음 선택을 유지하거나 수정한다. 실패·무개선·보류도 결과다.
5. 학습이 연결된 경로에서는 결과 반영과 다음 사용을 기존 runtime에 맡긴다.
   연결을 새로 만들거나 변경·고장·학습 검증을 다룰 때 그 판본의 재사용을 확인한다.

작은 문서·코드 작업은 해당 수정과 검증으로 마친다. 이미 연결된 native 학습을
사용할 때 별도의 수동 W 갱신이나 매번 재검증을 요구하지 않는다. 새 학습 통합의
완료를 검증할 때는 공통 규약의 실행–피드백–갱신–다음 사용 근거를 확인한다.
조회나 Markdown 수정을 native 학습으로 표시하지 않는다.

발표의 ②는 롱기누스+하데스, ⑤는 유레카+오캄, ⑦은 재배맨과 필요에 따른
유레카·하데스·나생문의 조합이다. 대표 역할 표를 배타적인 일대일 배정으로 쓰지 않는다.

## 결과 보고

기존 작업 기록에 선택 이유, 변경/실행 결과, 검증 근거, 반영한 판본, 다음 사용 여부와
남은 공백을 짧게 연결한다. 이미 완료한 요청에 끝없는 메타 검증을 추가하지 않는다.
군단장 이름·호출 수·그래프 검사 PASS는 효능의 증거가 아니다.

발표 원문·역사 역할·이 구현의 차이는 [상세 정리](../../docs/HSWM_SKILLS.md)를
참조한다. 그 문서를 매번 전부 읽을 필요는 없다.
