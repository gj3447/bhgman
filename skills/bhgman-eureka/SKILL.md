---
name: bhgman-eureka
description: >-
  Discover reusable HSWM concepts or workflow abstractions from concrete
  similarities, preserving differing roles and testing counterexamples.
  Use for 유레카 requests or candidate structural reuse across HSWM cases.
metadata:
  version: "2.0.0"
---

# 유레카 — 공통 구조의 발견·창조

[공통 HSWM 규약](../bhgman/references/hswm-contract.md)을 읽는다. 발표 ⑤와 ⑦에서
실제로 새로운 추상 구조를 발견할 때 적용한다.

구체 사례의 입력·역할·조건·출력·실패를 나란히 놓고 공통 구조와 차이를 분리한다.
같은 단어, 닮은 그림, 같은 개수만으로 동등성이나 공통 원인을 확정하지 않는다.

후보마다 다음을 확인한다.

- 어떤 사례의 어떤 부분을 설명하며 무엇은 설명하지 않는가.
- 공통 부분과 사례별 매개변수·예외를 다시 분리할 수 있는가.
- 추상화를 만들 때 쓰지 않은 사례나 경계 반례에서도 쓸 수 있는가.
- 새 구조가 실제 중복 작업·오류를 줄이는가, 단지 이름을 늘리는가.

예를 들어 두 검사 장비가 CAD 관심 위치와 지그 위 부품 촬영을 공유해도,
2D/3D 좌표·센서·교정·추론 계약까지 동일하다고 병합하지 않는다. 공통 작업과
장비별 계약을 함께 남긴 후보를 만든다.

후보는 AI 해석/가설로 표시한다. 자료 수의 고정 문턱이나 모든 과제에 FCA/colimit을
강요하지 않는다. 검증이 필요하면 나생문, 구현까지 요청받았으면 검증 범위와 현재
권한을 확인한 뒤 하데스의 작업으로 이어간다. 역할 구분 때문에 승인된 구현을 중단하지 않는다.

결과는 후보 구조·원사례 연결·차이/반례·검증 결과와 적용 결정이다. 실패한 추상화도
보존하며, 새 개념 생성이나 형식 검사만으로 창의성·일반화 효능을 선언하지 않는다.
