---
name: bhgman-occam
description: >-
  Optimize HSWM rule activation, redundant bindings, and obsolete structure
  while preserving meaning, exceptions, lineage, and task performance.
  Use for 오캄 requests or demonstrated HSWM context/structure overhead;
  this is not a disk-cleanup skill.
metadata:
  version: "2.0.0"
---

# 오캄 — 의미를 보존하는 최적화

[공통 HSWM 규약](../bhgman/references/hswm-contract.md)을 읽는다. 발표 ④가 대표
범위다. ⑤에서 발견한 구조를 기존 규칙과 정합하게 정리하는 역할도 맡는다.

1. 무엇이 과도한지 실제 과제에서 확인한다: 무관한 규칙 주입, 중복 조회, 낡은 참조,
   조건 충돌, 과도한 분할, 반복 실패 등. 노드 수만으로 낭비를 판단하지 않는다.
2. 해당 과제의 입력·기대 결과·필수 조건·예외·출처·권한을 보존할 기준으로 잡는다.
3. 조건부 활성화, 선택적 연결, 문맥 단위 분할/병합, 명시적 supersession 중 문제에
   맞는 변경을 고른다. 조회가 쉬워진 것과 원래 의미가 바뀐 것을 구분한다.
4. 사용자가 허용한 로컬 수정은 시행하고 영향받는 과제를 검사한다. 정본 상태·W는
   owner의 승인된 갱신 경로로만 변경한다. 삭제·무차별 병합을 최적화로 대신하지 않는다.
5. 전후 결과·실패·비용과 다음 사용을 비교한다. 효과가 없거나 퇴행하면 보류/복원을
   택하며, 새 규칙을 붙이는 것만을 모든 실패의 해법으로 삼지 않는다.

같은 이름/내용 해시가 의미적 동일성을 보증하지 않는다. 다른 출처·시점·권위·역할을
합쳐 없애지 않는다. 낡았다는 이유만으로 거짓으로 판정하지 않는다.
새 공통 개념의 제안은 유레카, 사실/행동의 반례 검사는 나생문과 조합한다.

결과는 변경 근거, 보존한 조건, 실제 전후 검사·비용, 채택/보류 이유다. 짧아진 입력을
자동 성능 향상으로 보고하지 않는다. 실측 학습 비교는 별도 W 평가 범위에서 수행한다.
