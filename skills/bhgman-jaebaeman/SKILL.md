---
name: bhgman-jaebaeman
description: >-
  Plan HSWM work as bounded local execution units with context, dependencies,
  input/output contracts, and completion criteria. Use for 재배맨 requests or
  designing a reusable HSWM work/harness structure, including one-level
  abstraction; planning does not automatically delegate to subagents.
metadata:
  version: "2.0.0"
---

# 재배맨 — 실행 가능한 작업 구조의 계획

[공통 HSWM 규약](../bhgman/references/hswm-contract.md)을 읽는다.
재배맨의 동사는 **계획**이다. 발표 ⑦을 대표해 읽을 수 있으나 추상화·평가 전체를
혼자 소유하지 않는다. 외부 스케줄러나 고정된 일곱 에이전트 조직을 가정하지 않는다.

목표에서 실제 결과까지 필요한 실행 단위를 정한다. 각 단위에 필요한 국소 문맥,
입출력, 사용 조건·예외, owner, 허용 효과, 완료 조건을 연결한다. 의존성이 있는 작업은
선행 결과를 기다리고, 서로 독립인 작업만 현재 허용된 병렬화 방법으로 배치한다.
LLM이 수행할 의미 판단과 결정적 도구가 수행할 검사를 구분한다.

발표의 한 단계 추상화는 현재 실패/반복을 해결할 때 적용한다.

- 코드를 매번 수작업으로 만드는 문제가 있다면, 같은 결과를 만드는 하네스·작업 규칙을 설계한다.
- 그 하네스가 잘 작동하는지 알 수 없다면, 하위 실제 결과를 검사하는 평가 체계를 설계한다.
- 그 평가가 유효한지 의심된다면, 알려진 반례·별도 사례로 평가기를 검사한다.

매 요청마다 이 깊이를 전부 실행하지 않는다. 상위 체계에는 구체적인 하위 소비자,
실제 성공/실패 근거, 예산과 종료 조건이 있어야 한다. 계획 문서만 늘리는 경우 현재
단계로 돌아가 실행 결과를 먼저 얻는다.

계획을 만들 때 작업 분해·관계의 선택 이유와 실패 시 영향을 보존한다. 구체적인 현재
과제 없이 임의의 LLM 슬롯 수·고정 FSM·점수를 만들지 않는다. 다른 역할을 고르는
필요 조건도 이 구조에서 읽을 수 있게 한다.

계획만 요청받았다면 실행 가능한 계획으로 끝낸다. 구현도 요청받았다면 같은 승인 범위에서
실행·검증까지 이어간다. 분할했다고 실행 권한이나 새 승인 필요가 자동 발생하지 않는다.
결과에는 실제 완료된 단위, 막힌 의존성, 다음 행동을 구분한다.
