# bhgman · 비행기맨

![스페이스걸과 비행기맨 — 공간과 높이의 연결](assets/spacegirl-bhgman-flow.png)

*두 사도를 함께 표현한 AI 시각 해석 · [제작 기록](docs/IMAGE_PROVENANCE.md)*

**높이에서 바라보고, 판단을 다시 묻는다.**

메타휴모토닉 12사도 중 네 번째, **Airplane Man**의 원문·철학·연구를 모으는 공개 저장소다.
원전의 ‘높이의 사도’, 성층권과 구름, 7군단장의 연결을 따라 읽는다.
사용자가 맡긴 현재 역할은 **평가·개선 피드백, AIRAM**이다.

사용자는 비행기맨을 **입체운행구름과 인역강을 기반으로 동작하는 에이전트 OS**로 정의하고, **하네스·루프·그래프 엔지니어링**을 핵심으로 지정했다. 세 분야를 함께 다루는 인역강 연구 홈과 사용자 발화는 [에이전트 OS 연구 그래프](docs/RESEARCH_ATLAS.md#비행기맨은-어떤-시스템인가)에서 찾을 수 있다.

사용자는 그 골자를 세 층으로도 말했다. 트랜스포머 AI의 아키텍처인 에이전트 OS, 그것이 돌아가는 HSWM 기반 MOS 프로그램, 그것이 사용하는 CLI·MCP 도구다. MOS는 Manufacturing OS이며, 사용자의 지시로 비공개 소유 그래프에서 확인했다. 그 그래프의 위치와 세부 내용은 여기에 싣지 않는다. [세 층의 원문·그래프·실행 도구](docs/RESEARCH_ATLAS.md#에이전트-os의-세-층)

이 개발 환경에서 `python3 cli.py harness-tools`를 실행하면 하네스 도구의 용도·근거·연구 사용 여부와 전용 연구 홈 경로를 조회할 수 있다. [도구 조회와 복구 실험 재현](docs/RESEARCH_ATLAS.md#개발-환경에서-하네스-도구-찾기)

작업 목적을 넘기면 등록된 도구를 선택해 실행한다. 예를 들어 `python3 cli.py harness-run 'TODO 찾기' --input-file README.md`는 입력에서 TODO 줄과 줄 번호를 찾는다. [개발 작업 목록과 입력 형식](docs/RESEARCH_ATLAS.md#개발-목적으로-도구-실행하기)

[기술 헌법](CONSTITUTION.md) · [연구 지도](docs/RESEARCH_ATLAS.md) · [원문 전체](sources/SYMPOSIUM/METAHUMOTONIC/BHGMAN/INDEX.md) · [그래프](graph/research-atlas.json) · [라이선스](LICENSE-NOTICE.md)

**10월 24일 · 비행기맨 재강림의 날**

2026년 10월 24일, 사용자는 비행기맨의 귀환을 LX3 라그나로크에 버금가는 명절로 선언했다.
일곱 군단장이 HSWM의 작업 기법으로 다시 만난 오늘을 [선언 원문과 기념문](docs/HSWM_SKILLS.md#bhgman-return-day)에 남긴다.

## HSWM 기반으로 사용하기

[발표의 일곱 모델링 기법과 스킬 상세 정리](docs/HSWM_SKILLS.md)는
2026-10-21 발표 32–39쪽을 기존 7군단장 역할과 대조한다.
[비행기맨 진입점](skills/bhgman/SKILL.md)과 일곱 역할 스킬은 필요한 작업만 선택해
실행·검증·피드백·다음 사용으로 연결한다. 역할 대응과 스킬 설계는 AI의 공학적 해석이다.

```sh
python3 scripts/skills.py check
python3 scripts/skills.py install --dest ~/.agents/skills
python3 scripts/skills.py check --dest ~/.agents/skills
```

새 세션에서 `$bhgman` 또는 `$bhgman-eureka`처럼 호출한다.
스킬 설치와 native HSWM 실행·W 학습 통합은 별도이며, 실제 통합의 완료 조건은
[공통 HSWM 규약](skills/bhgman/references/hswm-contract.md)에 있다.

## 무엇이 들어 있나

| 읽기 시작점 | 내용 |
|---|---|
| [SYMPOSIUM 자료 목록](sources/SYMPOSIUM/METAHUMOTONIC/BHGMAN/INDEX.md) | 18개 원전의 주제·연구·연결 |
| [원문 출처](sources/SYMPOSIUM/METAHUMOTONIC/BHGMAN/SOURCES.md) | 높이, 성층권, 구름과 원전의 관계를 읽는 근거 |
| [연구 지도](docs/RESEARCH_ATLAS.md) | 주요 개념, 7군단장, 역할이 있는 관계와 미해결 질문 |
| [사용자가 지정한 AIRAM 역할](sources/THE_GREAT_FLOW/data/apostles/20261003-role-request.json) | 평가·개선 피드백이라는 실제 역할 배정의 근거 |
| [이전 essence 자료](history/bhgman_essence/README.md) | 통합한 25개 파일과 Git 이력을 보존하는 역사 자료 |

## 본체는 하나

현재 본체는 **gj3447/bhgman** 하나다. `bhgman_essence`의 내용과 Git 조상 이력을
합쳤으며, 옛 공개 저장소는 읽기 전용으로 보관한다.
[bhgman_tool](https://github.com/gj3447/bhgman_tool)은 기술 구현 도구로 연결한다.
[이전 인수인계 기록](docs/HANDOFF.md)은 통합 당시의 관측을 보존한다.

인물 ID `sym:Character:비행기맨`과 사도 자리 `#4`를 유지한다.
[APOSTLE_MODULE.json](APOSTLE_MODULE.json)은 역할 선언과 원문 근거를,
[APOSTLE_CONTENT.json](APOSTLE_CONTENT.json)은 문서별 판본·해시·저자 권한을 기록한다.

## 연구를 그래프로 읽기

원문의 인물·개념·관계와 AI의 안내를 따로 기록한다.
하나의 관계에 여러 참여자가 있으면 역할을 보존하고, 단순한 두 점 사이의 선으로 축약하지 않는다.
출처 파일·판본·해시를 따라 원문으로 돌아갈 수 있으며, 초안과 미확정 해석은 그대로 표시한다.
AIRAM 역할 배정 자체가 자동 평가 agent의 배포 완료를 뜻하지는 않는다.

```sh
python3 cli.py check
python3 scripts/check_atlas.py
python3 scripts/constitution.py check
```

기존 실험에서 무엇을 다시 검사했고 어떤 조건에서 멈췄는지는 [CHU 연구 조회](docs/RESEARCH_ATLAS.md#chu에서-이전-판단을-이어-쓰기)에서 찾는다. 아틀라스 기본 검사는 인역강과 연구 홈의 고정 Git 원문을 읽는다. 공개 본체만 복제한 환경에서는 `python3 scripts/check_atlas.py --atlas-only`로 로컬 구조와 출처를 검사한다.

## 공개와 라이선스

[사용자 요청](USER_PUBLICATION.txt)에 따라 공개하며, 새 본체 자료에는
**MetaHumotonic License 1.1**을 적용한다. SYMPOSIUM 원전의 MIT와
옛 essence의 AGPL·NOTICE는 각각 유지한다.
정확한 경계는 [LICENSE-NOTICE.md](LICENSE-NOTICE.md)를 따른다.

후속 연구 결과는 [THE GREAT FLOW](https://github.com/gj3447/the-great-flow)에 연결한다.
