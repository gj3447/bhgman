---
name: bhgman-naesengmoon
description: >-
  Test HSWM modeling changes, claims, or evaluators with concrete adversarial
  cases and traceable outcomes. Use for 나생문 requests or material HSWM
  validation gaps, including evaluating the evaluator; not every small edit
  needs a formal review workflow.
metadata:
  version: "2.0.0"
---

# 나생문 — 반례로 검증하고 수정하기

[공통 HSWM 규약](../bhgman/references/hswm-contract.md)을 읽는다. 발표 ⑥과 ⑦의
평가 체계 검증을 담당한다. 역사적 `taliban`/`tlb` 명칭의 작업 역할을 잇는다.

대상의 가장 충실한 해석, 정확한 판본, 판단할 질문, 성공/실패 조건을 먼저 고정한다.
서로 다른 실패 가능성에 맞춰 검사를 선택한다. 예를 들면 역할 뒤집힘, 조건/예외 누락,
오래된 판본 재사용, 센서 단위 불일치, 과적합된 추상화, 중복 피드백이다.
필요 없는 고정 인원·검사 수·만장일치 조건은 만들지 않는다.

실제 원문·컴파일러·행동 검사·환경 readback 등 해당 주장을 직접 판별하는 근거를 쓴다.
테스트와 구현이 같은 오해를 공유할 수 있으므로 외부 요구와의 대응도 확인한다.
평가기를 평가할 때는 이미 정답/오답을 아는 사례와 별도 사례에서 판별 능력을 확인하고,
평가기가 검사하지 못한 성질을 명시한다.

반례마다 입력/조건, 관측 결과, 위반한 계약, 재현 여부와 적용 범위를 남긴다.
여러 검토자의 동의 대신 증거로 판단한다. 자기 검토·독립 검토를 구분한다.
위임 여부는 현재 환경의 권한을 따르며 이 스킬이 자동 에이전트 실행을 허가하지 않는다.

실행 결과는 통과·실패·조건부·미확인으로 구분한다. 허용된 수정이 필요하면 실제 수정과
영향받는 재검사까지 이어간다. 수정 후 실패 이력을 지우거나 기준을 낮춰 통과시키지 않는다.
통과 결과가 정전 승인, 배포 권한, 전체 HSWM 효능으로 확대되지 않게 한다.

예산과 판정에 필요한 검사를 끝내면 종료한다. 검증을 검증하는 재귀를 자동으로 늘리지 않는다.
