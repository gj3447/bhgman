---
name: bhgman-hades
description: >-
  Realize an HSWM tool or harness design as working code and verified execution,
  connecting usage conditions and outcomes to the owner feedback path.
  Use for 하데스/하네스 requests or implementing an HSWM-bound capability.
metadata:
  version: "2.0.1"
---

# 하데스 — 설계를 실제 동작으로 실현

[공통 HSWM 규약](../bhgman/references/hswm-contract.md)을 읽는다. 발표 ②와 ⑦의
구현을 맡는다. 기존 이름 `하네스=하데스`를 이 실행 역할의 명칭으로 사용한다.

현재 목표와 승인된 설계·검증 근거를 읽고 가장 작은 유용한 실행 경로를 구현한다.
기존 CLI/API·라이브러리를 재사용하며 이름만 HSWM인 별도 실행기나 MCP를 새로 만들지 않는다.

Agent Native 도구라면 사용법, 언제 쓰는지와 예외, 실제 조작 인터페이스,
입출력·실패·권한·판본을 연결한다. 롱기누스의 바인딩과 실제 명령/행동을 함께 확인한다.
설정 JSON과 문서가 있다고 도구가 실제 동작한다고 보고하지 않는다.
실제 CLI 계약을 확인할 수 없으면 그 호출에 의존하는 구현을 완료로 표시하지 않는다.
확인된 독립 부분은 진행하고, 가짜 출력이나 동작하지 않는 어댑터로 공백을 채우지 않는다.

일반 로컬 코드·문서 수정은 사용자가 요청한 범위에서 구현·검증까지 수행한다.
항상 새 승인이나 형식적인 ACCEPTED 레코드를 요구하지 않는다. 공유 정본이나 native
runtime의 변경은 해당 owner가 요구하는 실제 admission·writer·revision 조건을 적용한다.

실제 입력으로 실행하고 출력·오류·외부 효과를 해당 경계에서 되읽는다. 되돌릴 경로와
작업 규모에 맞는 적용 범위를 정한다. 새 의미 실행·학습 연결을 구현하는 경우 그 실행의
피드백, 허용된 상태 갱신, 다음 사용까지 이어간다. 이미 학습이 연결된 경로를 사용할 때는
runtime의 자동 처리를 재사용한다. 테스트 계수를 정본 W와 혼동하지 않는다.

native 경로가 준비되지 않았으면 가능한 로컬 구현·검증을 마치고 정확한 미충족 조건을
남긴다. 연결되지 않은 학습을 성공으로 표시하거나, 기존 read-only KG를 writer로 바꾸지 않는다.

결과는 바뀐 기능, 실제 실행·검사 근거, 다음 사용 상태, 남은 공백이다.
학습은 그래프 프로그램·관계의 변경일 수 있다. 매 학습마다 인터프리터 소스를 고치는
방식으로 바꾸지 않는다.
