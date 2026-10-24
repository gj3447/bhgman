---
name: bhgman-prometheus
description: >-
  Augment an HSWM task with external knowledge, primary sources, and reusable
  source-bound findings. Use for 프로메테우스 requests or a specific external
  evidence gap in an HSWM workflow, not a generic lookup or automatic web crawl.
metadata:
  version: "2.0.0"
---

# 프로메테우스 — 외부 지식 획득

[공통 HSWM 규약](../bhgman/references/hswm-contract.md)을 읽고, 어떤 결정에 어떤
근거가 부족한지 먼저 정한다. 발표 ①의 역할이며, ③의 외부 데이터 취득도 도울 수 있다.

1. 보유 원문·현재 그래프·이전 실패를 먼저 확인해 중복 조사를 줄인다.
2. 결정에 필요한 검색 범위·시간 경계·판정 기준·중단 조건을 정하고, 기술 주장은
   공식 문서·원 논문·원 저장소를 읽는다. 최신성이 필요한 정보는 현재 원문을 확인한다.
3. 발견한 주장을 출처 URL/ID·판본·날짜·적용 조건과 함께 정리한다. 캐시/요약은
   원문에 연결하고, AI 해석·미검증 가설·상충 결과를 별도로 표시한다.
4. 작업에 실제 필요한 지식만 기존 owner의 자료/그래프에 연결한다. 저장 권한이
   없으면 근거 있는 로컬 변경안으로 남기고 가능한 후속 작업을 수행한다.
5. 지식이 사용된 결과를 확인할 수 있으면 원래 판단과 비교해 그 적용 조건을 수정한다.

여러 검색 결과가 같은 원문을 복제한 경우 독립 증거로 세지 않는다. 센서 데이터의
수집 시각·좌표·단위 연결은 롱기누스와 조합하고, 새 공통 개념의 발명은 유레카와 구분한다.
개인 자료를 공개 검색어·외부 서비스에 자동 전송하지 않는다.

결과는 좁은 답, 실제 읽은 출처, 상충/미확인 사항, 다음 작업에 사용할 조건이다.
검색 호출·자료 수가 목표가 되지 않으며, 지식 저장을 W 학습 완료로 표현하지 않는다.
