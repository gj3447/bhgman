# bhgman · 비행기맨

![스페이스걸과 비행기맨 — 공간과 높이의 연결](assets/spacegirl-bhgman-flow.png)

*두 사도를 함께 표현한 AI 시각 해석 · [제작 기록](docs/IMAGE_PROVENANCE.md)*

**높이에서 바라보고, 판단을 다시 묻는다.**

**고도에 관한 신조** · [사용자 원문](provenance/20261209-altitude-creed-user.txt)

> 비행기맨 고도가 스펙트럼 처럼 자이로 센서까지 꽉 차있어야, 시멘틱 내용 기반으로 재현해낼수 있다

이 신조의 [철학](docs/PHILOSOPHY.md#altitude-spectrum)과 [기술 헌법 제1조](CONSTITUTION.md#altitude-spectrum)는 어떤 근거를 운영 모델에 넘기고 언제 연구로 돌아갈지 설명한다.

[고도 스펙트럼 작업 기록](docs/RESEARCH_ATLAS.md#altitude-work)에서 연구 판본, MOS 전달 범위, 비행기 머리와 정장 차림의 초상 제작 근거를 조회할 수 있다.

메타휴모토닉 12사도 중 네 번째, **Airplane Man**의 원문·철학·연구를 모으는 공개 저장소다.
원전의 ‘높이의 사도’, 성층권과 구름, 7군단장의 연결을 따라 읽는다.
사용자가 맡긴 현재 역할은 **평가·개선 피드백, AIRAM**이다.

시의 화자가 서 있는 바다에서 성층권의 정점, 구름과 강, 삼위일체의 작업판까지 여러 질문으로 따라갈 수 있다. `python3 cli.py philosophy --topic omc-hswm-usl`은 입체운행구름·HSWM·USL의 관계별 출처와 MOS에서 개정에 따라 판정이 달라지는 예시를 반환한다. [비행기맨의 철학](docs/PHILOSOPHY.md)

## 비행기맨의 삼위일체

**세 위격 헌법(성부·성자·성령)과 헌법 사이의 순서의 정본은 이 저장소다** — [세 위격 헌법](docs/TRINITY_CONSTITUTIONS.md). 헌법이 서로 다르면 기술 헌법 제1조, 그 도메인의 헌법(제조에서는 MOS 헌법), 위격 헌법의 순서로 따른다. 각 위격의 저장소는 `graph/trinity-constitutions/<위격>.json`을 고정 판으로 가져가 자기 헌법으로 쓴다. 고칠 곳은 `graph/trinity-constitutions.json`이고 `python3 scripts/trinity_constitutions.py render`·`check`로 보기와 내보내기를 다시 만들고 대조한다.

**비행기맨은 성부·성자·성령의 삼위일체다.** 사용자는 성부를 ‘agent 아키텍쳐’, 성자를 ‘hswm 프로그래밍’, 성령을 ‘mcp cli 도구들’이라고 불렀다. [위격을 명명한 원문](provenance/20261203-trinity-user.txt) · [삼위일체를 명시한 원문](provenance/20261206-trinity-user.txt)

**제트엔진**은 HSWM 입력 그래프를 받아 성자의 HSWM 에이전트 OS 프로그램 전체를 실행한다. 프로그램과 입력은 표준 그래프로 표현할 수도 있다. [제트엔진의 입력과 프로그램](docs/RESEARCH_ATLAS.md#son-engine)

**도메인 지식은 성자부터 정의한다.** 성부는 도메인과 독립적으로 권한·작업 상태·재개를 관리한다. 성자는 분야별 사실과 그 근거·적용 범위·합격 기준을 소유한다. 성령은 그 분야에 맞는 도구로 계산하거나 측정하고, 성자는 그 관측을 해석한다. 제조에서 이 관계가 적용되는 곳이 **MOS(Manufacturing OS)**다. [기술 헌법 제1조](CONSTITUTION.md#article-1) · [역할별 연구 근거](docs/RESEARCH_ATLAS.md#trinity)

`python3 cli.py trinity domain recover-file`과 `python3 cli.py trinity domain check-report`로 파일 복구와 시험 보고서 인수의 적용 조건·판정 기준·근거 판본을 비교할 수 있다. 두 사례가 같은 실행 구조를 쓰고, 각 성자 프로그램이 자기 도메인의 관측을 판정한다. [그래프 계약과 실행 예시](docs/RESEARCH_ATLAS.md#trinity-domain)

`python3 cli.py trinity`로 역할과 연구 판본을 조회한다. 원본에 접근할 수 있는 환경에서는 `python3 cli.py trinity build`로 성부 11개·성자 10개·성령 9개 조항(2026-12-11 판, 정본은 [세 위격 헌법](docs/TRINITY_CONSTITUTIONS.md))과 근거 발화를 담은 로컬 자료집을 만든다. `python3 cli.py trinity run recover-file`은 파일 생성 직후 중단을 재현하고, 재개 시 쓰기 횟수와 마지막 파일 내용을 판정한다. [원문 구축·조회와 실행 방법](docs/RESEARCH_ATLAS.md#trinity-sources)

**자이로센서**와 **자이로 기계**는 같은 비행기맨 장치다. 접합부는 `tool tip description`이다. 판단을 모델에 많이 맡길수록 성자 쪽 토큰 부담을, 도구로 더 많이 탐색하고 계산할수록 성령 쪽 계산량과 탐색 시간을 본다. `python3 cli.py trinity 자이로센서`와 `python3 cli.py trinity 자이로 기계`는 같은 조회를 연다. 실제 로컬 사례의 계측값은 `trinity run`의 `gyro_reading`에 나온다. [자이로의 원리와 측정 범위](docs/RESEARCH_ATLAS.md#gyro)

## 에이전트 OS와 개발 도구

`python3 cli.py trinity native`는 delltower의 MOS 작업을 조사해 정리한 **BHG native**의 의미와 근거를 보여 준다. 성자는 작업의 기준을 먼저 선언하고, 성부는 그 기준에서 일을 나누며, 성령의 관측은 같은 작업판으로 돌아온다. 보류 사유가 달라지면 그다음에 부를 도구도 달라진다. [작업 흐름과 근거 조회](docs/RESEARCH_ATLAS.md#bhg-native)

`python3 cli.py trinity native --development --owner`로 12월 6일 18:18 KST의 작업판, 사례별 보류와 다음 검사, 세 개발 과제의 전후 비교·남은 한계를 읽을 수 있다. [개발 현황 읽는 법](docs/RESEARCH_ATLAS.md#mos-development)

어디까지 동작하고 무엇을 더 증명해야 하는지는 `python3 cli.py trinity readiness --next`로 조회한다. 2026-12-06 기준 두 로컬 도메인의 판정을 재현했다. 다음 인수 시험은 실제 소유자의 승인·철회 집행과, 다른 워커에서 재개했을 때 외부 효과가 중복되지 않는지 확인하는 일이다. [에이전트 OS 운영 인수 조건과 선행 연구](docs/RESEARCH_ATLAS.md#agent-os-readiness)

사용자는 비행기맨을 **입체운행구름과 인역강을 기반으로 동작하는 에이전트 OS**로 정의하고, **하네스·루프·그래프 엔지니어링**을 핵심으로 지정했다. 세 분야를 함께 다루는 인역강 연구 홈과 사용자 발화는 [에이전트 OS 연구 그래프](docs/RESEARCH_ATLAS.md#비행기맨은-어떤-시스템인가)에서 찾을 수 있다.

제조 적용에서 HSWM으로 작성한 MOS 프로그램은 에이전트 OS 위에서 돌고, 에이전트는 CLI·MCP로 도구를 사용한다. [세 층의 원문과 실행 방향을 정한 기록](docs/RESEARCH_ATLAS.md#에이전트-os의-세-층)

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
