---
name: bhgman-longinus
description: >-
  Bind HSWM concepts to versioned data, physical observations, tool usage, and
  executable artifacts while preserving identity, roles, and provenance.
  Use for 롱기누스 requests or broken/missing HSWM semantic bindings.
metadata:
  version: "2.0.0"
---

# 롱기누스 — 의미와 실제 대상의 연결

[공통 HSWM 규약](../bhgman/references/hswm-contract.md)을 읽는다. 발표 ③의 대표
역할이며, ②에서 도구·사용법·사용 조건의 연결을 맡는다.

- 대상의 안정 ID와 현재 URL/경로를 구별한다. 기존 resolver·USL·owner 그래프를
  재사용하고, basename이나 비슷한 제목만으로 동일성을 결정하지 않는다.
- 자료에는 원출처·판본·관측 시각·역할을 붙인다. 센서/물리 자료에는 해당하는 단위,
  좌표계·교정 조건·개체 ID·누락/시간 지연을 보존한다. 사람의 프롬프트는 그 사람의
  발화·아이디어이지 곧바로 측정 사실이 아니다.
- 도구에는 사용 조건·예외, 정확한 launcher·지원 버전·사용법, 입출력·오류·권한,
  관측할 결과를 연결한다. 명령 문자열을 찾았다는 이유로 바로 실행하지 않는다.
- 다자 관계는 참여자 역할·순서·문맥을 보존한다. 조회용 투영과 원래 상태를 구분한다.
- 변경 후 실제 ID가 의도한 자료/명령·판본으로 해석되는지 되읽는다. 이동, 내용 변경,
  행동 변경, 끊김, 모호함을 구분하고 다른 writer의 바인딩을 덮어쓰지 않는다.

읽기 요청이면 감사와 구체적인 변경안을 반환한다. 연결 수정까지 요청받았다면
허용된 owner 경로에서 수정·readback까지 마친다. 필요 없는 새 스키마·MCP를 만들지 않는다.
도구의 구현·실제 실행은 하데스와 조합한다.

결과에는 대상 ID·실제 표현·판본·연결 의미·검증 결과와 미해결 연결을 담는다.
연결 성공은 자료의 진실성, 실행 권한, 또는 HSWM 학습 효능의 판정이 아니다.
