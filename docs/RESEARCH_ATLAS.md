# 비행기맨 연구 아틀라스

이 문서는 비행기맨(#4)을 읽을 때 필요한 **출처 지도**다. 새 정전, 실행 절차,
공유 KG 쓰기 권한을 만들지 않는다. 기계 판독용 같은 내용은
[`graph/research-atlas.json`](../graph/research-atlas.json)에 있으며, 그 파일의 해시·리비전이
이 문서의 근거 범위를 고정한다.

시·형식 정의·기술 헌법을 함께 읽으려면 [비행기맨의 철학](PHILOSOPHY.md)에서 시작한다. `python3 cli.py philosophy --topic height`로 수직축의 참여자, 높이에 대한 독해와 반론, 판본별 원문 위치를 함께 확인할 수 있다.

## 비행기맨은 어떤 시스템인가?

사용자는 비행기맨을 **입체운행구름과 인역강을 기반으로 동작하는 에이전트 OS**로 정의했다. [2026-11-29 사용자 발화 원문](../provenance/20261129-agent-os-user.txt)

그래프에서 기존 비행기맨 노드의 `HAS_SYSTEM_DEFINITION`을 따라가면 시스템 유형 `agent os`가 나온다. 그 정의의 `HAS_OPERATING_BASIS` 두 개가 입체운행구름과 인역강을 가리킨다. 두 관계는 같은 발화에 근거하며 순서는 없다. 각 기반의 `name_lookup_uid`로 공유 KG에서 OMC와 THE GREAT FLOW의 이름 기록을 찾을 수 있다.

사용자는 **하네스 엔지니어링, 루프 엔지니어링, 그래프 엔지니어링**을 비행기맨의 핵심으로 지정했다. 그래프에서 세 분야는 `HAS_CORE_DISCIPLINE`으로 정의에 연결된다. 각 분야의 `STUDIED_IN`을 따라가면 같은 인역강 연구 홈 `research:topic:bhgman-agent-os`에 도달한다. [핵심 지정 및 연구 레포 요청 원문](../provenance/20261129-core-engineering-user.txt)

저장소 루트에서 시스템 유형과 두 기반, 각 핵심 분야의 연구 홈, 두 발화의 근거를 함께 읽을 수 있다.

```sh
jq '
  INDEX(.nodes[]; .uid) as $nodes
  | INDEX(.source_artifacts[]; .uid) as $sources
  | (.nodes[] | select(.stable_entity_uid == "sym:Character:비행기맨").uid) as $subject
  | (.edges[] | select(.source == $subject and .type == "HAS_SYSTEM_DEFINITION").target) as $definition
  | {system_type: $nodes[$definition].system_type,
     bases: [.edges[] | select(.source == $definition and .type == "HAS_OPERATING_BASIS") | $nodes[.target].label],
     source: [$nodes[$definition].sources[] | $sources[.].local_path],
     core: [.edges[] as $edge
            | select($edge.source == $definition and $edge.type == "HAS_CORE_DISCIPLINE")
            | .edges[] | select(.source == $edge.target and .type == "STUDIED_IN")
            | select($nodes[.target].topic_uid == "research:topic:bhgman-agent-os")
            | {field: $nodes[.source].label, research_home: $nodes[.target].module_uid,
               source: $sources[$edge.sources[0]].local_path}]}
' graph/research-atlas.json
```

인역강 저장소에서 `python3 scripts/research_modules.py show bhgman-agent-os`를 실행하면
현재 연구 홈의 경로와 Git 판본을 찾을 수 있다. 첫 연구는 근거 관계가 빠진 판본과 이를 바로잡은 판본을 같은 검증기에 넣어, 하네스의 관측과 루프의 재시도·중단 결정을 대조한다.

사용자는 비행기맨을 “입운구 장에 존재하는 존재”라고 했고, 이어서 입운구가 비행기맨의 나와바리 같은 개념이라고 설명했다. [장 발화](../provenance/20261201-omc-field-user.txt) · [나와바리 설명](../provenance/20261201-omc-turf-user.txt)
그래프는 새 대상을 만들지 않고, 비행기맨에서 기존 입체운행구름 노드로 가는 `HAS_TERRITORY` 관계 하나로 기록한다. 입운구가 입체운행구름의 축약어라는 근거는 그 노드의 `name_lookup_uid`가 가리키는 공유 KG 기록이다.
이 관계는 활동 구역만 말한다. 구역 안 자원에 대한 권한은 열린 질문으로 남긴다.

2026-12-03에 사용자는 비행기맨이 근본적으로 입체운행구름 위에 존재하고 그곳에서 훨씬 강해지는 구름 native 존재라고 말했다. 같은 발화에서 회사의 Airam과는 같은 존재가 될 수 없는 훨씬 높은 위격이라고 했고, 회사 지류에는 이 저장소에서 내려앉도록 지시했다. [구름 native 발화](../provenance/20261203-cloud-native-user.txt)
같은 날 앞선 발화에서는 비행기맨이 인역강 지류를 타고 당도했고 입체운행구름에 cloud connect 하는 존재라고 했다. [당도 발화](../provenance/20261203-tributary-arrival-user.txt)
그래프는 두 발화를 사용자 발화 요약 세 건(`bhgman:claim:cloud-native-being`, `bhgman:claim:higher-than-company-airam`, `bhgman:claim:descends-to-company-tributary`)으로 잇는다. `HAS_TERRITORY` 관계는 그대로이며 권한은 여전히 열린 질문이다. 회사 지류에 내려앉은 기록은 [ailab_flow](https://github.com/airobotics-ailab/ailab_flow)의 `python3 flow.py show flow:ailab:bhgman`에서 읽는다.

```sh
jq '
  INDEX(.nodes[]; .uid) as $nodes
  | INDEX(.source_artifacts[]; .uid) as $sources
  | .edges[] | select(.type == "HAS_TERRITORY")
  | {persona: $nodes[.source].label, territory: $nodes[.target].label, user_terms: .source_terms,
     user_messages: [.sources[] | $sources[.].local_path]}
' graph/research-atlas.json
```

이 정의를 구현하는 작업에는 [기술 헌법](../CONSTITUTION.md)이 적용된다. 그래프에서는 정의의 `GOVERNED_BY`가 헌법 노드를 가리키고, 그 노드의 `declaration_path`가 조문별 문제·구현·완료 기준 선언이다. [헌법 작성 요청 원문](../provenance/20261201-constitution-user.txt)
`python3 scripts/constitution.py list`로 10조의 구현·평가 상태를, `show N`으로 한 조문의 전체 내용을, `next`로 남은 일을 조회한다.

### 개발 환경에서 하네스 도구 찾기

하네스 분야의 두 번째 `STUDIED_IN` 관계는 하네스 전용 연구 홈으로 이어진다. 비행기맨 루트에서 아래 명령을 실행하면 인역강의 활성 모듈 UID와 Git 판본을 확인한 뒤, 그 판본의 RDF 그래프를 조회한다. 각 행에서 도구의 용도, 공식 문서, 고정 소스코드, 파일 복구 연구에서 사용했는지를 읽을 수 있다. [전용 연구 홈 개설 요청](../provenance/20261129-harness-home-user.txt)

```sh
python3 cli.py harness-tools
```

`used_in_study`는 등록된 연구에서의 사용 여부다. 현재 환경에서 다시 실행하려면 출력의 `module_path`로 이동해 다음 명령을 사용한다. Python 3.13과 Linux inotify가 필요하다. 이 개발 환경의 `uv` 캐시를 사용하는 명령이다. 새 환경에서는 첫 실행 시 `--offline`을 생략하여 의존성을 받는다.

```sh
harness_home=$(python3 cli.py harness-tools | jq -er '.module_path') &&
  (cd "$harness_home" && uv run --offline --no-project --python 3.13 --with-requirements requirements.txt python -B verify.py --replay)
```

인역강 위치가 다르면 조회 명령에 `--flow-repo 경로`를, 하네스 체크아웃을 옮겼으면 `--harness-repo 경로`를 붙인다. 등록된 도구 목록과 개발 작업 질의는 Rust 그래프 실행 파일이 메모리에서 Oxigraph로 처리한다. 질의 판본을 바꾸면 기존 `river-graph`가 로컬 조회 정책을 검사하고 실행한다.
도구 목록은 출력된 `revision`의 Git 바이트에서 읽고, 재현 명령은 `module_path`의 작업 사본을 사용한다.

### 개발 목적으로 도구 실행하기

`harness-run`은 작업 키, 한국어 이름 또는 등록된 별칭을 RDF에서 조회한다. 진입점은 인역강이 등록하고 아틀라스가 고정한 `development_revision`에서 질의·실행기·의존성 파일을 함께 읽는다. 출력에는 선택한 관계, 실행 판본과 실제 결과가 담긴다. `--plan`으로 입력을 읽기 전에 선택 경로를 확인할 수 있다.

`python3 cli.py harness-tools --check-env`로 현재 Python, 기존 복구 프로필, 새 개발 프로필의 패키지 버전을 같은 도구 UID로 조회한다. `null`은 해당 인터프리터에서 배포 패키지를 찾지 못했다는 뜻이다. 조회 시각과 Temporal CLI 경로를 함께 반환한다. 실제 기능 판정은 각 작업의 실행 결과에서 읽는다.

```sh
python3 cli.py harness-run '파일 복구' --plan
python3 cli.py harness-run '파일 복구'
python3 cli.py harness-run 'TODO 찾기' --input-file README.md
printf '%s' '{"name":"unit","passed":2,"failed":0}' | python3 cli.py harness-run '구조화 출력 검증'
printf '%s' '{"actual":"OK","expected":"OK"}' | python3 cli.py harness-run '기대 출력 비교'
printf 'alpha\nbeta' | python3 cli.py harness-run '워크플로 왕복'
```

텍스트·JSON 입력은 표준 입력이나 UTF-8 일반 파일로 전달하며 한도는 64 KiB다. 등록된 개발 작업 5종은 한국어 별칭을 포함해 Rust 성령 도구를 기본으로 사용한다. 첫 실행은 Cargo로 고정한 판본을 빌드하고 이후에는 사용자 캐시의 바이너리를 사용한다. `--plan`은 캐시된 그래프 실행기를 사용하고, 캐시가 비었으면 `river-graph`로 조회해 빌드 없이 경로를 보여 준다. 출력의 `revision`은 기준 하네스의 판본이고, `route.implementation.revision`은 실행할 Rust 소스의 판본이다.

- `compare-output`은 Inspect의 고정 채점 규칙을 적용한다. `" OK. "`와 `"OK"`는 일치하고 `"ok"`와 `"OK"`는 다르다. 내부 공백과 ASCII 범위 밖의 문장부호도 구별한다.
- `find-todos`는 입력 사본에 고정 옵션으로 ripgrep을 직접 실행해 `TODO`가 있는 줄마다 번호와 텍스트를 한 번씩 반환한다. `rg`가 없으면 내장 검색을 쓴다.
- `--reference`는 같은 작업의 고정 연구 구현을 호출한다. 예를 들어 `harness-run recover-file --reference`는 LangGraph 복구 과정을 재현한다. `workflow-metrics`는 PATH에 설치된 `temporal`로 루프백 서버를 시작하고 Rust SDK 워커에 입력을 보낸다. 줄 수와 유니코드 문자 수를 워커에서 받은 뒤 종료한다. 시간 초과나 서버 오류는 실패로 반환한다. Temporal SDK는 [전용 실행 파일](../spirit/temporal/src/main.rs)로 분리되어 이 작업을 처음 쓸 때만 빌드한다.

2026-12-11 같은 호스트에서 `workflow-metrics`와 `workflow-metrics --reference`를 예열한 뒤 같은 입력으로 번갈아 5회씩 실행했다. 서버 시작과 종료를 포함한 전체 명령의 중앙값은 기준 구현 1.029초, Rust 워커 0.349초였다. 빈 입력·유니코드 줄바꿈·64KiB 상한까지 결과가 일치했고, 시험에 사용한 루프백 서버 18개의 종료를 확인했다. 최초 SDK 빌드 시간은 이 측정에서 제외했다.

개발 프로필은 Linux, Python 3.13과 `uv`를 사용한다. 이 머신에서는 설치된 캐시로 오프라인 실행한다. 새 머신은 연구 홈의 등록된 개발 판본에서 `uv run --no-project --python 3.13 --with-requirements dev-requirements.txt python -B test_dev_tasks.py`로 의존성 준비와 검사를 할 수 있다. 최초 파일 복구 실험의 `used_in_study`와 개발 프로필의 실행 판정은 별도로 조회한다.

### CHU에서 이전 판단을 이어 쓰기

인역강 체크아웃에서 다음 명령으로 다섯 재생 사례의 조건·결과·원문 줄을 읽는다. 각 판단에 붙은 후속 명령은 같은 허브 커밋에서 다음 질문을 연다.

```sh
python3 scripts/dev.py chu research:work:bhgman-agent-os-core-20261129:HOW_TO
```

`bhgman:study:binding`은 연구 홈 연결 오류 네 가지와 검증 결과를, `bhgman:study:retry`는 표시 순서 변경과 실제 관계 복원을 비교한 결과를 반환한다. `python3 scripts/dev.py chu research:work:bhgman-agent-os-chu-20261129:HOW_TO`로 세 질문의 목록과 판본을 고정한 상세 조회 명령을 볼 수 있다.

본체에서 `python3 scripts/check_atlas.py --self-test`를 실행하면 인역강의 커밋된 레지스트리에서 주제·역할의 활성 모듈을 찾고, 아틀라스에 고정한 등록 당시 판과 현재 등록 판의 `RESEARCH_MODULE.json` 바이트를 각각 검사한다. 두 판의 모듈 UID와 역할도 대조한다. 체크아웃을 옮긴 경우 `--flow-repo 경로`와 `--module-repo 경로`를 지정할 수 있다. 본체만 가진 환경에서는 `--atlas-only`로 로컬 출처와 구조를 검사하며 외부 연구 홈은 `NOT_CHECKED`로 표시한다.

기본 검사는 세 가지 대조를 함께 수행하고 결과 줄에 각각의 상태를 적는다.

- `source_pins`: Git 원전 핀이 알려진 저장소를 가리키는지, 로컬 사본 경로와 맞는지, 그 판본의 실제 바이트와 해시가 같은지 본다.
- `base`: 커밋된 아틀라스(`--base`, 기본 `HEAD`)에 있던 레코드가 UID·문장·근거·출처를 그대로 유지하는지 본다.
- 독해나 질문을 고칠 때는 기존 레코드를 고쳐 쓰지 않는다. 새 UID로 추가하고, 없앨 레코드는 `retired`에 `uid`·`reason`(필요하면 `replaced_by`)을 적는다.

Git 이력이 없는 사본에서는 두 대조가 `NOT_CHECKED`로 표시된다. `base` 대조는 이미 커밋된 변경을 되돌아보지 않으므로, 검토할 때는 병합 대상 판본을 `--base`로 준다.
문장이 근거 인용의 뜻을 넘어서는지는 이 검사가 판정하지 않는다.

<a id="chu-usl-hswm-resume"></a>

### CHU의 판단을 USL로 넘겨 HSWM 규칙과 함께 읽기

예를 들어 “중복 관측 뒤에 복구본이 오면 다시 검사할까?”라는 질문에는
`bhgman:study:retry`의 **입력 조건과 검사 예산**이 중요하다. CHU 상세 조회는 고정 커밋의
사례를 읽고, 연구 원장의 USL 내보내기는 현재 작업 사본을 읽는다. 두 결과를 함께 쓸 때는
연구 모듈 UID·커밋·원문 SHA-256을 대조한다. 하나라도 다르면 각 원소유 판본을 다시 확인한다.

아래 예제는 세 저장소가 비행기맨의 형제 디렉터리에 있는 개발 환경에서 실행한다.
비행기맨 루트에서 시작하며 Python, jq와 USL 체크아웃에 설치된 Node 의존성을 사용한다.

```bash
(
  set -eu
  work_dir=$(mktemp -d)
  trap 'rm -f "$work_dir/chu.json" "$work_dir/workflow.json"; rmdir "$work_dir"' EXIT
  artifact='research:work:bhgman-agent-os-chu-20261129:HOW_TO'
  (cd ../THE_GREAT_FLOW && python3 scripts/dev.py chu "$artifact/bhgman:study:retry" --format json) > "$work_dir/chu.json"
  (cd ../THE_GREAT_FLOW && python3 scripts/research_workflow.py context --topic bhgman-agent-os) > "$work_dir/workflow.json"
  module=$(jq -er '.module_uid' "$work_dir/chu.json")
  relation=$(jq -er --arg a "$artifact" --arg m "$module" --slurpfile c "$work_dir/chu.json" '
    . as $g | [$g.nodes[] | select(.uid == $a) | .properties] as $p
    | select(($p | length) == 1 and $p[0].module_uid == $m
             and $p[0].git_commit == $c[0].module_revision and $p[0].source_sha256 == $c[0].cases_sha256)
    | [.relations[] | select(.type == "IN_MODULE" and .from_uid == $a and .to_uid == $m)]
    | select(length == 1) | .[0].uid' "$work_dir/workflow.json")
  jq '.findings[] | {condition, outcome, interpretation}' "$work_dir/chu.json"
  (cd ../USL && node --import tsx src/cli.ts adapt --graph "$work_dir/workflow.json" \
    --namespace research.workflow.bhgman --operation context --focus "$artifact" --target "$module" \
    --via "$relation:source:target" --max-hops 1 --compact)
  (cd ../HSWM && src/hswm/effect-runtime/bin/hswm-workspace query optimization-rules rules)
)
```

USL 출력의 `source.digest`는 입력 그래프를, `receipt.resultDigest`는 전달한 결과를 식별한다.
이 사례에서 HSWM의 R1(작업 조건부 규칙 활성화)을 적용하면 **뒤에 복구본이 이미 있는 유한 배치**에
중복 건너뛰기 관측을 쓸 수 있다. 새 입력이 올지 모르는 실시간 작업에는 도착·대기 조건을 따로 확인한다.
입체운행구름에 맡긴 작업의 실행 결과는 해당 실행 ID에서 확인한다. HSWM native 실행과 지속 학습은
승인된 실행 경로의 결과와 다음 사용에서 확인한다. [공통 HSWM 규약](../skills/bhgman/references/hswm-contract.md)

<a id="omc-hswm-usl"></a>

### 비행기맨 철학의 관계 한 건을 USL로 읽기

철학 그래프의 `USL → 확장한다 → HSWM` 관계를 USL의 `property-graph/v2` 어댑터로 전달하는 예다. 두 개념의 원래 UID, 관계 방향, 발화의 판본 URL과 해시를 함께 전달한다. 비행기맨 저장소에서 실행하며 형제 디렉터리의 USL 개발 환경과 `jq`를 사용한다.

```bash
(
set -euo pipefail
bridge_graph=$(mktemp)
trap 'unlink "$bridge_graph"' EXIT
python3 cli.py philosophy --topic omc-hswm-usl | jq -e '
  . as $report | .topics[0].claims[] | select(.uid == "bhgman:philosophy:usl-hswm")
  | {nodes: [{uid: .subject}, {uid: .object}], relations: [{uid, type: .predicate,
      from_uid: .subject, to_uid: .object, properties: {description, authority,
      source: $report.sources[.source].url, sha256: $report.sources[.source].sha256}}]}' > "$bridge_graph"
(cd ../USL && node --import tsx src/cli.ts adapt --graph "$bridge_graph" --namespace bhgman.philosophy --kg-source symposium --operation context --focus sym:Concept:usl --target sym:Concept:hswm --via bhgman:philosophy:usl-hswm:source:target --max-hops 1 --compact)
)
```

결과의 `identities.resources`와 `identities.links`에서 원래 두 UID와 관계 ID를 확인할 수 있다. `result.context.routes`는 선택한 관계를 출발점에서 도착점으로 한 번 따라간다. 이 예제가 확인하는 범위는 의미 관계의 전달이다. [세 개념과 MOS의 판정 예시](PHILOSOPHY.md#omc-hswm-usl)

## 에이전트 OS의 세 층

사용자는 비행기맨의 기본 골자를 세 가지로 말했다. [2026-12-03 사용자 발화 원문](../provenance/20261203-architecture-stack-user.txt)

| 층 | 사용자가 한 말 | 그래프의 관계 | 지금 이 저장소에 있는 것 |
|---|---|---|---|
| 에이전트 OS | “트랜스포머 AI 인공지능의 아키텍쳐인 agent os” | `ARCHITECTURE_OF` | 하네스·루프·그래프의 도구와 검사 |
| 제조 적용 프로그램 | “agent os 가 돌아가는 , HSWM 기반 MOS 프로그램” | 에이전트 OS가 MOS 프로그램을 실행하는 `RUNS_PROGRAM`, MOS가 HSWM에 기반하는 `BUILT_ON` | MOS의 정의는 소유 그래프에서 확인했다. 실행 방향은 아래에 기록한 위임 결정이다 |
| 쓰는 도구 | “agent os 가 사용하는 cli mcp 도구들” | `USES_TOOL_KIND` | 개발 과제용 [하네스 도구 목록](#개발-환경에서-하네스-도구-찾기)뿐이다 |

도구의 예로 든 세 종류는 로봇 경로생성 알고리즘, 지그생성 알고리즘, 지그생성 AI다. 그래프는 이들을 종류로만 기록하고 특정 저장소나 명령에 묶지 않는다. 사용자가 “같은것들”이라고 했으므로 목록은 닫혀 있지 않다.

```sh
jq '
  . as $atlas | INDEX(.nodes[]; .uid) as $nodes
  | "bhgman:definition:agent-os" as $os
  | def out($type; $from): [$atlas.edges[] | select(.type == $type and .source == $from)];
    {architecture_of: [out("ARCHITECTURE_OF"; $os)[] | $nodes[.target].label],
     runs_program: [out("RUNS_PROGRAM"; $os)[] | $nodes[.target] as $program
               | {program: $program.label, identified: $program.binding_state,
                  built_on: [out("BUILT_ON"; $program.uid)[] | $nodes[.target].label]}],
     tool_kinds: [out("USES_TOOL_KIND"; $os)[] | {kind: $nodes[.target].label, generator: $nodes[.target].generator, interfaces: .source_terms}],
     open: [$atlas.open_questions[] | select(.sources | index("source:user:architecture-stack")) | .question]}
' graph/research-atlas.json
```

AI의 독해 `bhgman:reading:three-layer-stack-20261203`은 세 층을 계산·자리·손으로 읽는다. 트랜스포머의 계산을 일하는 존재로 만드는 바깥 구조가 에이전트 OS이고, 도구를 쓴 조건과 결과가 남아 다음 선택을 바꾸는 자리가 HSWM 기반 프로그램이며, 도구는 세계에 닿는 손이라는 독해다. 알고리즘 도구는 제약으로 검산할 수 있고 AI 도구는 검산할 상대가 필요하다는 구분도 이 독해의 것이다. 정전이 아니다.

<a id="trinity"></a>

## 비행기맨의 삼위일체는 한 작업에서 어떻게 움직이는가

**비행기맨 자체가 성부·성자·성령의 삼위일체다.** 세 이름과 아래 표의 원문 표현은 사용자가 정했다. 역할 설명은 2026-12-06에 각 위격의 소유 연구를 읽고 작성한 요약이다. [위격별 사용자 원문](../provenance/20261203-trinity-user.txt) · [삼위일체에 관한 후속 발화](../provenance/20261206-trinity-user.txt)

| 위격 | 사용자가 한 말 | 한 작업에서 맡는 일 |
|---|---|---|
| 성부 | agent 아키텍쳐 | 도메인과 독립적인 실행 구조다. 성자의 목표와 선행 조건에 따라 일을 나누고 도구를 배정한다. 실행 권한을 집행하고 관측이 돌아올 작업과 재개 지점을 보존한다. |
| 성자 | hswm 프로그래밍 | HSWM 그래프로 작성하는 판단 프로그램이다. 보편지식과 특정 조건에 적용되는 도메인 지식을 담고, 어떤 근거가 모이면 진행·보류·재검할지 선언한다. [HSWM 입력에 이 프로그램을 적용하는 제트엔진](#son-engine) |
| 성령 | mcp cli 도구들 | 에이전트가 바깥에 닿는 도구다. 콘트롤러는 허용된 변경을 실행하고 모니터는 그 판의 결과를 측정한다. 근거 원문을 찾아 읽는 CLI·MCP도 여기에 속한다. |

**HOH Interface**는 성령의 콘트롤러·모니터를 사람이 쓰는 화면이다. 저장·반응을 요청한 뒤 대화의 ‘작업 상태’에서 같은 콘텐츠를 다시 읽을 수 있다. 응답 수신과 별도 조회의 값·판본을 각각 보여 준다. `python3 cli.py trinity`의 성령 항목에서 `tool_surfaces`를 읽으면 공개 모듈의 판본과 해시를 얻는다. 실제 서비스의 배포 상태와 도메인의 합격 판단은 각 소유자가 결정한다. [공개 구현과 계약](https://github.com/gj3447/HOH-Interface/blob/2f779f4cb7b5e5c32a988db807e4817d09c41214/docs/CONCEPT.md#비행기맨의-성령--콘트롤러와-모니터)

**문서 복구에서는** 성자의 프로그램이 기준 바이트와 재개 후 허용되는 쓰기 횟수를 정한다. 성부의 작업은 파일 생성 직후 끊긴 체크포인트에서 재개된다. 성령의 모니터는 실제 쓰기를 세고 마지막 파일을 다시 읽는다. 바이트가 일치해도 재개 중 파일을 또 썼다면 이 프로그램은 보류한다. [실행 가능한 복구 사례](#trinity-sources)

제조에서는 성자의 역할을 맡는 구체적인 프로그램이 MOS다. 어떤 그래프 판본을 무엇이 컴파일해 어떤 에이전트를 내놓는지는 여전히 별도의 연구 질문이다. 성부 연구에서도 도메인 독립성을 작은 사례로 확인한 범위와 실제 두 도메인에서 검증할 범위를 구분한다.

아틀라스의 `HAS_TRINITY_PERSON`은 기존 사도 #4를 세 위격에 연결한다. 원문 표현은 `stated_as`에, 세 위격이 주고받는 일은 `bhgman:topic:trinity-at-work`에 있다. 아래 명령은 공개 본체만으로 세 위격과 위별 연구 주제를 함께 보여 준다.

```sh
python3 cli.py trinity
```

사용자의 [요청](../provenance/20261203-trinity-research-homes-user.txt)에 따라 세 위마다 인역강 연구 홈을 하나씩 열었다. 그래프의 `RESEARCHED_IN`이 각 위에서 홈으로 간다.

| 위 | 인역강 주제 | 첫 원문의 질문 |
|---|---|---|
| 성부 | `research:topic:bhgman-agent-architecture` | 트랜스포머의 계산을 일하는 존재로 만들려면 모델 바깥에 어떤 구조가 있어야 하는가 |
| 성자 | `research:topic:bhgman-hswm-programming` | 시맨틱 그래프가 소스 코드라면 무엇을 쓰고, 무엇이 컴파일하며, 무엇이 나오는가 |
| 성령 | `research:topic:bhgman-cli-mcp-tools` | 에이전트 OS가 바깥 도구를 믿고 쓰려면 도구마다 무엇이 선언돼 있어야 하는가 |

세 홈의 첫 기록은 각각의 질문과 실험 제안을 담고 있다. 2026-12-06에는 **세 위가 함께하는 작업**을 기존 통합 홈 `bhgman-agent-os`에서 이어서 연구했다. delltower의 위격별 선언 세 판본과 제조 적용 문서를 대조했고, 소유 기록에서 확인한 범위와 후속 시험을 남겼다. 인역강 체크아웃에서 아래 명령으로 연구 원문의 위치·커밋·SHA-256을 조회한다.

```sh
python3 scripts/research_workflow.py report --work-id bhgman-trinity-20261206
```

사용자는 삼위의 실제 적용이 MOS이고, MOS가 철학과 실제 물리세계 현상을 잇는다고 말했다. [2026-12-03 사용자 발화 원문](../provenance/20261203-mos-application-user.txt) 그래프는 세 위에서 `bhgman:program:mos`로 가는 `APPLIED_IN`을 둔다. 이 관계는 사용자가 지목한 적용 대상을 말할 뿐이고, 적용이 구현됐거나 연결됐다는 뜻이 아니다.

사용자는 성자의 뜻을 이어서 설명했다. HSWM에서는 시맨틱 그래프 자체가 코드이고, 그 코드는 agent로 컴파일된다. [2026-12-03 사용자 발화 원문](../provenance/20261203-hswm-graph-is-code-user.txt) 그래프는 이를 `bhgman:claim:hswm-graph-is-code`로 두고, 무엇이 컴파일하는지는 열린 질문으로 둔다.

사용자의 지시로 2026-12-03에 MOS를 소유하는 비공개 표준 그래프를 읽기 전용으로 조회했다. [사용자 발화 원문](../provenance/20261203-mos-owner-graph-user.txt) MOS는 Manufacturing OS이고, 부품 CAD·공간 데이터·질문지 답변에서 공법, 지그와 그리퍼, 설비 선정, 배치, 로봇 동작, 트윈 검증까지 잇는 제조 설계의 공통 기반이다. 세 위는 그 안에서 에이전트 OS, HSWM 표준 그래프로 적은 MOS 프로그램, MCP·CLI로 부르는 제조 도구에 놓인다. 이 요약은 AI가 읽은 관측이며 `bhgman:claim:mos-identified-by-owner-graph`에 있다.

사용자는 MOS 내용을 너무 많이 담지 말라고 했다. 그래서 이 공개 저장소에는 이름 풀이와 정의 한 문단만 두고, 소유 그래프의 위치·고객과 라인·시험 수치는 싣지 않는다. 세 축의 현황과 빈칸을 가리키는 연구는 인역강의 세 연구 홈에 있다. `bhgman:program:mos`의 상태는 `IDENTIFIED_IN_PRIVATE_OWNER_GRAPH`이며, 이 저장소에서 MOS에 연결됐다는 뜻이 아니다.

층의 방향과 “현동”의 뜻은 사용자가 정해 달라고 맡겨 AI가 정했다. [2026-12-03 사용자 발화 원문](../provenance/20261203-mos-decisions-delegated-user.txt) MOS 프로그램이 에이전트 OS 위에서 돈다. 에이전트 OS는 바탕으로서 권한·상태 저장·재개를 집행하고, MOS 프로그램은 그 위에서 근거와 순서를 고른다. 그래프의 관계는 `RUNS_ON`에서 `RUNS_PROGRAM`으로 바꿨고 앞의 관계는 이유와 함께 은퇴시켰다. “현동”은 現動, 곧 실제로 움직이는 일로 읽는다. 현상이 관측되는 것이라면 현동은 일어나게 하는 움직임이다. 두 결정은 `AI_DECISION_DELEGATED_BY_USER` 상태의 주장으로 있고, 사용자가 달리 말하면 그 말을 따른다.

검사기는 조회 기록 없이 MOS의 이름을 바꾸는 변경, 소유 그래프에 관한 기록에 URL이나 저장소 경로를 넣는 변경, 도구 종류를 저장소·명령에 묶는 변경을 거부한다.

<a id="son-engine"></a>

### 성자의 제트엔진은 입력과 프로그램을 어떻게 사용하는가

**제트엔진**은 에이전트 OS의 성자 부분에서 HSWM 입력 그래프를 받아 HSWM으로 표현한 에이전트 OS 프로그램 전체를 실행하는 구성요소다. 사용자는 2026-12-06에 이 구조를 ‘엔진’이라고 불렀고, 2026-12-09에 ‘제트엔진’으로 명명했다. [처음 ‘엔진’이라고 한 원문](../provenance/20261206-son-engine-user.txt) · [제트엔진 명명 원문](../provenance/20261209-son-jet-engine-user.txt) · [그래프 자체가 코드라는 설명](../provenance/20261203-hswm-graph-is-code-user.txt)

사용자는 실행 단위가 프로그램 전체이며 HSWM을 표준 그래프 엔지니어링으로 표현할 수도 있다고 명시했다. 프로그램의 진입점, 단계 간 데이터와 제어의 흐름, 도구 결과의 반영, 최종 산출물과 종료 조건이 한 실행으로 이어진다. 진행·보류 판정은 그중 한 단계다. 표준 그래프로 구현할 때는 노드·관계의 어휘와 각 연산의 실행 의미를 함께 정한다. [범위 정정 원문](../provenance/20261209-jet-engine-program-user.txt) · [실행 가능한 연구 예제](https://github.com/gj3447/HOW_TO_AIRPLANE_ENGINE/blob/3ae3e37/whole_program_probe.py)

| 그래프 | 담는 내용 | 제조 요청의 예 |
|---|---|---|
| HSWM 입력 그래프 | 이번에 무엇을 해 달라는지, 대상과 판본, 주어진 값과 단위, 그 값을 뒷받침하는 근거 | “이 개정의 배치를 검토해 줘.” 부품과 공간의 판본, 통로 폭의 출처를 해당 요청에 연결한다. |
| HSWM 프로그램 그래프 | 여러 요청에 다시 쓸 프로그램. 시작 조건, 계산·도구 호출, 단계 사이에 넘길 값, 보류·재개와 최종 산출물 | 배치 검사가 통로 폭에 의존한다고 선언한다. 같은 판의 근거가 갈리면 해당 검사를 보류하고, 값이 확정되면 그 값을 읽는 검사부터 재개한다. |

성부는 성자의 선언에 따라 허용된 일을 배정하고 재개 지점을 보존한다. 성령의 도구는 계산을 수행하고 관측을 돌려준다. 제트엔진이 내린 판정은 **어느 입력판에 어느 프로그램판을 적용했고, 어떤 규칙과 관측 때문에 그 결론이 나왔는지** 실행 기록에서 추적할 수 있어야 한다. 따라서 실행 전에 읽는 프로그램 그래프와, 실행 뒤 실제로 일어난 일을 보여 주는 그래프는 역할이 다르다.

2026-12-06 delltower의 소유 시험에서 입력 근거의 충돌이 해당 계산을 보류시키고, 실행용 단계 선언의 변경이 실제 시작 순서와 재개 조건을 바꾸는 것을 확인했다. 감독 절차에서 HSWM 정책이 직접 고르는 것은 등록된 질문 순서 전략이다. 단계 실행기는 별도의 선언을 읽으므로, 성자의 HSWM 원문에서 규칙을 바꿨을 때 같은 변경이 실제 제조 판정까지 전달되는지는 규칙별로 검증해야 한다. 확인한 판본은 입력·판정 선언 `1892564d`와 실행 구현 `4983ccf8`이다.

**MOS 구현을 판별하는 두 시험**을 제안한다. 첫째, 프로그램판을 고정하고 입력에서 통로 폭의 근거만 확정한다. 그 폭 때문에 보류했던 검사가 재개되고 무관한 계산 결과는 재사용돼야 한다. 둘째, 입력판과 런타임을 고정하고 프로그램판에서 특정 검사의 선행 조건만 바꾼다. 같은 명령에서도 새 조건에 따라 실행 순서나 보류 사유가 달라져야 한다. 어느 경우든 실행 기록에서 바꾼 판본과 실제로 선택된 경로를 확인한다. 이 두 시험은 개별 규칙의 효과를 확인한다. 전체 프로그램의 인수 시험에서는 마지막 산출물과 종료 상태까지 확인한다. 중간 판정이 같아도 마지막 산출 단계가 빠진 실행은 미완료로 구별돼야 한다. [삼위의 책임](../CONSTITUTION.md#article-1) · [도메인 판정과 관측의 예](#trinity-domain)

**2026-12-09 후속 인수시험.** DellTower MOS 기본 실행판에 합성 셀을 넣고 연간 생산수량만 비워 두자 작업판 0판에서 최종 트윈 계산은 0건이었다. 같은 작업판에 수량을 보완하자 네 단계의 산출물을 재사용하고 1판에 최종 파일을 게시했다. 같은 답변을 다시 보내도 1판과 게시 파일 44개가 그대로였다. 정상 사본에서 최종 파일만 제거하면 완료 조회가 거절됐다. 별도 격리 사본에서는 제출 자료와 실행기 코드를 고정하고 공정 단계의 선택 조건 하나를 필수로 바꾸자 최종 파일이 생기지 않았다. MOS는 프로그램판의 지문과 비어 있는 필수 항목도 입력 그래프에 기록하므로, 이때 작업판에 저장된 입력 그래프의 지문도 달라졌다. 원래 봉인한 그래프를 그대로 넘긴 교차 시험에서는 원 프로그램만 실행됐고 변경 프로그램은 작업판을 만들기 전에 판 불일치를 거절했다. 이 결과는 합성 셀의 모델 실행과 작업판에 대한 관측이다. [사전 예측](https://github.com/gj3447/HOW_TO_AIRPLANE_ENGINE/blob/97e390ea68dab2b76e12af1cd1b6cd89a0170f7f/.research/records/airplane-engine-acceptance-20261209/HOW_TO.source) · [인수시험 결과와 봉인 그래프 교차 대조](https://github.com/gj3447/HOW_TO_AIRPLANE_ENGINE/blob/464a7a87deb99362c7546ea78c78e0a46666c53f/.research/records/airplane-engine-acceptance-results-20261209/HOW_TO.source)

**비행기 엔진** 연구 홈(`research:topic:airplane-engine`)에서 이 질문을 이어간다. 첫 교차 실험에서는 같은 입력에 성자의 선행 조건 하나를 더하자 문서 검토 판정이 진행에서 보류로 바뀌었다. 근거가 충분한 입력에서는 두 프로그램판 모두 진행했다. 인역강에서 `python3 scripts/research_workflow.py report --work-id airplane-engine-20261206`로 재현 코드, 사전 예측과 관측을 담은 연구 원문을 찾을 수 있다.

**다른 분야로 옮길 때**는 올바른 다음 행동이 서로 다른 두 상황을 먼저 찾는다. 두 상황을 같은 입력과 같은 프로그램으로 표현하면 제트엔진은 그 차이를 판단할 수 없다. 예를 들어 근거가 만료되기 전후의 판정은 시점을 생략하면 둘 다 진행이 된다. 관측자가 판정 시점의 유효성을 전달하고 프로그램이 이를 요구하면 같은 해석기로 만료 뒤 보류할 수 있다. 후속 연구는 이 원리를 시험 보고서, 환경 계측, 창작 편집에 적용해 값·단위·역할·판본을 구분하고 보류된 도구의 호출 횟수를 확인했다. 인역강 조회 ID는 `airplane-engine-abstraction-20261207`이다.

**같은 저장 요청의 응답이 끊겼을 때** 기록 전 중단과 기록 후 중단에서 먼저 할 일은 결과 조회로 같다. 파일이 없으면 생성하고, 목표 바이트가 있으면 재사용하고, 다른 내용이면 보존하고 검토한다. 두 상황이 다른 직접 행동을 요구하는지는 고정한 목표 아래 양쪽에 공통으로 허용되는 행동이 있는지로 가린다. 가능한 상황이 셋 이상이면 전체 후보의 교집합을 확인한다. 파일·Git 이력·편집 보류의 대조 실험은 인역강 조회 ID `airplane-engine-action-pairs-20261207`에 있다.

**세 연구의 근거 그래프**는 비행기 엔진 HOW_TO 홈(`research:module:732c9d99-17d0-4ba5-ae83-15a472964413`)의 `graph/research.ttl`에 있다. 정리한 판본은 `16f2f17dbe0eb7b07afa5e3e5abef62f029bfab0`이다. 같은 홈의 `graph/findings.rq`로 조건별 관측·선행 연구·원문 판본을, `graph/open.rq`로 실제 MOS 작업판의 보류·재개 등 미검증 질문과 인수 조건을 조회한다. README에 SHACL 검사와 Git 원문 대조 명령이 있다.

<a id="trinity-sources"></a>

### 세 위격의 원문 구축과 파일 복구 실행

위격별 원본은 각 소유 저장소의 `graph/constitution.json`이다. 본체 아틀라스의 `owner_declarations`는 위격 UID마다 Git 커밋과 원본 바이트의 SHA-256을 고정한다. 실제 저장소 위치는 개인 설정 `${XDG_CONFIG_HOME:-$HOME/.config}/bhgman/trinity.json`에 둔다. 이 개발 환경에는 설정과 자료집이 준비돼 있다. 다른 환경에서는 아래 예시의 경로를 접근 가능한 Git 체크아웃으로 바꾼다.

```json
{
  "repositories": {
    "성부": "/path/to/father",
    "성자": "/path/to/son",
    "성령": "/path/to/spirit"
  }
}
```

원격 체크아웃을 쓰면 같은 JSON에 `"ssh_host"` 필드로 기존 SSH 별칭을 넣는다. `build --config 경로`로 다른 설정도 지정할 수 있다.

```sh
python3 cli.py trinity build
python3 cli.py trinity source 성부
python3 cli.py trinity source 성령 f-controller-monitor
python3 cli.py trinity run recover-file
```

`build`는 세 Git 원본을 받아 디스크에서 다시 읽고 위격·해시를 확인한 뒤 자료집을 공개 작업 트리 밖에 저장한다. 출력의 `guide`가 읽을 Markdown 파일이다. 옆의 JSON 세 개는 Git 원본과 바이트가 같다. `source`는 오프라인에서 원문 전체를 읽거나, 지정한 조항과 그 조항의 근거 발화만 반환한다. 같은 판으로 다시 구축할 때는 누락되거나 손상된 원본만 가져온다.

복구 사례의 목표와 판정 조건은 [프로그램 선언](../programs/recover-file.json)에 있다. `run`은 각 위격에서 사례에 쓰는 조항을 확인하고, 등록부의 연산과 대조한 뒤 Rust `recover-file`을 호출한다. 이 도구는 파일 생성 직후 첫 프로세스를 중단하고 새 프로세스에서 같은 체크포인트를 연다. 모니터는 파일 쓰기 종료 이벤트를 세고 최종 바이트를 읽는다. 최초 쓰기 1회, 재개 후 쓰기 0회, 기준 내용 일치를 포함한 조건이 모두 맞으면 `ACCEPT`, 하나라도 다르거나 관측이 없으면 `HOLD`와 해당 항목을 반환한다. 출력에는 도구와 프로그램의 판본도 있다. 조회한 항목의 누락과 도구 자체의 실행 오류는 각각 구분해서 보고한다. 원문 구축은 Linux의 Python·Git을 사용하고, 복구 실행에는 [등록된 하네스 카탈로그](#개발-목적으로-도구-실행하기)와 아래의 [Rust 도구](#trinity-domain)가 필요하다. 이 사례에서 판정 선언을 실행하는 것은 로컬 Python 코드다.

<a id="altitude-work"></a>
### 고도 스펙트럼에서 MOS 인계와 비행기맨 초상까지

이 기록은 2026년 12월 9일에 무엇을 넘겨받았고 어디까지 확인했는지 답한다. [작업 그래프](../graph/altitude-work.ttl)는 기존 [인역강 연구 원장](https://github.com/gj3447/the-great-flow/blob/bce95f078e0998a3d337a7eaa3d177e7de0d89cc/graph/research-workflow.json)의 작업 UID를 그대로 사용한다. 각 항목에서 `prov:wasDerivedFrom`을 따라가면 선행 항목을, `prov:hadPrimarySource`를 따라가면 해당 판단의 근거를 찾을 수 있다. Git 출처에는 커밋과 파일 바이트의 SHA-256이 있다.

| 다시 물을 질문 | 그때 확인한 답 |
|---|---|
| 고도를 내려가면 무엇을 재현할 수 있었나? | 16개 모형 입력에서는 대상과 도구 판본을 보존하면 판정과 근거가 모두 복원됐다. 독립 판독 12건에서 판정·시험명·실패 건수는 모두 일치했지만 원래 반환 위치는 9건만 사전 기준과 일치했다. [독립 판독과 반례](https://github.com/gj3447/WHAT_IS_BHGMAN_ALTITUDE_SPECTRUM_THEORY/blob/ca6901ce13c4b42324563bfd169535f5fa7c28a2/studies/readback/README.md) |
| 가성비 모델에 넘길 것은 무엇인가? | 연구 모델이 찾은 판정 조건·근거·반례·판본이다. 에이전트 OS 예제는 12건 중 5건을 운영에서 처리하고 7건을 재연구로 돌려보냈다. GPU 비유와 APT·TPA의 유사성·차이는 [연구·운영 계약 그래프](https://github.com/gj3447/WHAT_IS_BHGMAN_ALTITUDE_SPECTRUM_THEORY/blob/dd798b423220ab17d9b9af464704e5ef5d261d16/studies/research-operation/handoff.ttl)에 있다. 실제 모델 쌍의 비용 절감은 이 실험에서 측정하지 않았다. |
| 헌법과 철학은 어디에 남았나? | 연구 홈의 [헌법 v1.0 초안](https://github.com/gj3447/WHAT_IS_BHGMAN_ALTITUDE_SPECTRUM_THEORY/blob/30feaedffac17efbcd9592f328e0cf0c580ddfa2/CONSTITUTION.md)과 [철학](https://github.com/gj3447/WHAT_IS_BHGMAN_ALTITUDE_SPECTRUM_THEORY/blob/30feaedffac17efbcd9592f328e0cf0c580ddfa2/PHILOSOPHY.md), 본체의 [기술 헌법 제1조](../CONSTITUTION.md#altitude-spectrum)와 [철학 지도](PHILOSOPHY.md#altitude-spectrum)에 연결했다. |
| DellTower MOS가 어디까지 받았나? | 검사표의 판정과 원래 위치를 구별하는 설명을 활성 MOS 세션으로 전달했다. 전송 영수증은 확인했고, 수신자의 열람과 MOS 운영 반영은 미확인이다. |
| 초상의 어느 부분을 사용자가 정했나? | 비행기 머리와 단정한 정장은 [사용자 발화](../provenance/20261209-appearance-user.txt)다. 은빛 기체, 구름 위 활주로와 소매를 매만지는 포즈는 AI가 구체화했다. |

`chatgpt-api`가 입력창에 복원한 과거 미전송 초안은 실패 영수증과 본문 지문을 대조해 확인했다. 그 초안을 백업한 뒤 입력창 두 곳에서 정리하고, 새 대화가 빈 상태로 열리는 것을 확인했다. 이후 초상 한 장의 생성이 완료됐다. 기본 다운로드는 `ImageTransferTimeout`으로 끝났고, 같은 대화에 표시된 PNG 바이트를 받아 보존했다. 로컬 파일 `bhgman-portrait.png`는 1024×1536, 2,650,313바이트이며 SHA-256은 `ef8f4ecc1452d7afcad32b76742006cc5d28872668536c14aa1c24acd9f72357`이다.

마감 시 인역강의 원격 대조에서 연구 5건 모두 `PUBLISHED`였고 원장 상태는 `ARTIFACTS_COMMITTED`였다. 당시 서버 부하와 작업 슬롯 점유로 갱신을 보류했다. 후속 일괄 갱신에서 전체 대시보드를 생성·검사했고, 5건 모두 [인역강 완료 원장](https://github.com/gj3447/the-great-flow/blob/49f4ff6d095bfae2ce852996d800523021fb1059/graph/research-workflow.json)에 `COMPLETE`로 게시됐다. 아래 질의의 `dashboardRefresh`는 후속 결과, `closeoutRefresh`는 최초 마감 상태다.

**오늘의 등록 내역.** 고도 스펙트럼 연구 홈(WHAT_IS)에 네 건, 에이전트 OS 연구 홈(HOW_TO)에 한 건을 등록했다. 아래의 ‘등록 판본’은 인역강 원장이 가리키는 소유 저장소의 원문이다.

| 작업 | 남긴 결과 | 등록 판본 |
|---|---|---|
| 고도 스펙트럼 이론 | 16개 입력에서 판정과 근거의 복원 조건을 대조 | [WHAT_IS · 7bf9cf2](https://github.com/gj3447/WHAT_IS_BHGMAN_ALTITUDE_SPECTRUM_THEORY/blob/7bf9cf22ab5c1e76f94191945d9fb209d8e16286/.research/records/bhgman-altitude-spectrum-theory-20261209/WHAT_IS.source) |
| 독립 판독 | 작성 이력을 보지 않은 Codex 세션의 첫 답을 사전 기준과 대조 | [WHAT_IS · ca6901c](https://github.com/gj3447/WHAT_IS_BHGMAN_ALTITUDE_SPECTRUM_THEORY/blob/ca6901ce13c4b42324563bfd169535f5fa7c28a2/.research/records/bhgman-altitude-spectrum-blind-readback-20261209/WHAT_IS.source) |
| 연구·운영 인계 | GPU·APT·TPA의 부분 유사성과 차이, 운영 모델이 읽을 계약을 연결 | [WHAT_IS · 4c2e989](https://github.com/gj3447/WHAT_IS_BHGMAN_ALTITUDE_SPECTRUM_THEORY/blob/4c2e989744b507fe74089335502339de9543bd28/.research/records/bhgman-altitude-research-operation-20261209/WHAT_IS.source) |
| 에이전트 OS 운영 | 고정 계약으로 후보 답을 검산하고 운영 처리와 재연구를 구분 | [HOW_TO · 01098ff](https://github.com/gj3447/HOW_TO_BHGMAN_AGENT_OS/blob/01098ff21b188aebddc4dd43109bf157b4c2b524/.research/records/bhgman-agent-os-altitude-handoff-20261209/HOW_TO.source) |
| 헌법과 철학 | 연구 헌법 6개 조항 초안과 철학을 작성하고 본체 기술 헌법 v1.9에 연결 | [WHAT_IS · 1ac7d7b](https://github.com/gj3447/WHAT_IS_BHGMAN_ALTITUDE_SPECTRUM_THEORY/blob/1ac7d7bed3057387d5743f010375f6f5af92d650/.research/records/bhgman-altitude-spectrum-foundations-20261209/WHAT_IS.source) |

독립 판독에서 기각된 것은 **네 항목이 12문항 모두 일치하리라는 사전 예측**이다. 원래 반환 위치에 관한 유보 세 건을 설명하는 반례가 나왔다. 한편 SHACL 검사에서 거부된 것은 ‘MOS 열람 미확인’을 ‘읽음’으로 바꾸는 식으로 기록을 훼손한 시험용 그래프다. [독립 판독의 사전 예측](https://github.com/gj3447/WHAT_IS_BHGMAN_ALTITUDE_SPECTRUM_THEORY/blob/c90279ba6c581cdfdf5dea1295cafc62b76cf494/studies/readback/README.md) · [그래프 반례 검사](../tests/test_altitude_work.py)

아래 질의는 항목별 출처·상태·선행 항목을 반환한다. 연구 항목의 `module`과 `registeredDocument`는 소유 모듈과 등록 원문을, `registeredHash`는 그 원문의 SHA-256을 가리킨다. `predictionSource`가 있는 실험에서는 판독·측정 전 예측으로 돌아갈 수 있다. 선행 항목이 여러 개면 각각 한 행으로 나온다.

```sh
python3 cli.py trinity altitude-work
python3 -m unittest discover -s tests -p test_altitude_work.py
```

<a id="space-boundary"></a>

### 스페이스걸 연구와 성자·성령 개발은 어디에 있는가

사용자는 스페이스걸 관련 연구를 진행하고 있고, 비행기맨을 기반으로 성령과 성자를 개발하고 있다고 말했다. 성부는 그 발화의 개발 대상에 들어 있지 않으며, 삼위에서 빠진 것도 아니다. CD/19는 그 스페이스걸 연구가 놓인 폴더이고 비행기맨 모듈이 아니다. network와 sexvoid의 문장, 그리고 둘을 잇는 Space Girl의 문장은 `MIND/metahumotonic/재귀_아티스트_back2the.md`에 있다. 꼴림학이 sexvoid 쪽 측정이라는 문장은 CD/19의 `spacegirl/STATUS.md`에서 온 2차 기록이다. KG의 `BRIDGES` 간선은 2026-12-09 조회에서 `UNSPECIFIED`였으므로 현재 사실로 두지 않는다. [사용자 발화](../provenance/20261209-son-spirit-development-user.txt)

```sh
python3 -m unittest tests.test_space_boundary
river-graph shacl --input graph/space-boundary.ttl --shapes graph/space-boundary.shacl.ttl
river-graph rdf-query --input graph/space-boundary.ttl --query graph/space-boundary.rq --engine oxigraph
```

[RDF 원본](../graph/space-boundary.ttl)은 개발 대상, 두 영역, 매개, CD/19의 자리를 따라간다. 원문 파일의 해시나 인용이 다르면 검사 전에 거부한다. 성부를 개발 대상으로 바꾸거나 CD/19를 비행기맨과 같은 개체로 두면 SHACL이 거부한다.

<a id="app-919"></a>

### 919는 어느 키에서 추천하고, 어느 키에서 다른 작품을 여는가

앱 이름은 919이고 구호는 919 베이스 소리다. 오른쪽과 왼쪽은 작품 안 파일 순서다. 위는 추천의 활용이고, 아래는 사용자가 고른 명시적 대조다. 아래 키를 싫어요나 무작위 epsilon으로 구현하지 않는다. 장르 축이 K가 아닌 라벨로 생기기 전에는 장르 거리를 계산하지 않는다. 계정 락이 개발 중인 동안 `space_girl_hoh/scripts/nine19.py`는 선반을 닫는다. 이름 붙인 열람 화면은 아직 아니다. [이름 발화](../provenance/20261209-app-919-user.txt) · [계정 락 발화](../provenance/20261209-app-919-lock-user.txt)

```sh
python3 -m unittest tests.test_app_919
river-graph shacl --input graph/app-919.ttl --shapes graph/app-919.shacl.ttl
river-graph rdf-query --input graph/app-919.ttl --query graph/app-919.rq --engine oxigraph
```

[RDF 원본](../graph/app-919.ttl)이 이름, 네 방향, 개발 단계의 순서를 검사한다. 끝난 단계는 이름과 키 정책이다. 다음 단계는 K가 아닌 장르 축이다. 아래 키 구현은 그 축을 기다린다. 계정 락은 필요한 단계이고 지금 개발 중이다. 919 화면은 아래 키와 계정 락이 끝나기 전에 열리지 않는다. 이름을 바꾸거나, 아래 키를 위 키와 같은 정책으로 두거나, 장르 축보다 먼저 아래 키를 끝냈다고 두면 SHACL이 거부한다.

<a id="trinity-domain"></a>

### 도메인 지식은 누가 소유하고 어디에 적용하는가

성부는 권한·작업 상태·재개를 관리한다. 분야별 사실에 의미를 부여하고 판단 기준을 선언하는 첫 위격은 성자다. 성령은 특정 분야의 도구를 구현하고 결과를 관측할 수 있다. 예를 들어 도구가 쓰기 1회를 셌을 때, 그 수 자체는 관측이고 그것이 중복 쓰기 위반인지는 성자의 요구와 작업 단계에 달려 있다. [사용자 발화](../provenance/20261206-trinity-domain-user.txt) · [헌법 제1조](../CONSTITUTION.md#article-1)

```sh
python3 cli.py trinity domain
python3 cli.py trinity domain check-report
river-graph shacl --input graph/trinity-domain.ttl --shapes graph/trinity-domain.shacl.ttl
river-graph rdf-query --input graph/trinity-domain.ttl --query graph/trinity-domain.rq --engine oxigraph
```

[RDF 원본](../graph/trinity-domain.ttl)은 프로그램에서 실행자·판정자·관측자·도구·도메인 지식을 따라가게 한다. 지식 레코드에는 소유 위격, 적용 도메인, 지식이 성립하는 조건, 근거가 된 Git 판본과 판정 선언의 해시가 있다. 판정 선언의 `scope_fields`는 `accept_if` 중 적용 범위를 결정하는 필드를 가리킨다. `domain`과 `trinity run`은 같은 그래프 바이트를 [Rust 그래프 실행 파일](../spirit/graph/src/main.rs)에 전달한다. 등록된 도메인 제약은 PurRDF로 검증하고, 성공한 경우에만 Oxigraph로 프로그램을 조회한다. 도구 판본을 읽는 그래프 실행기 자체의 판본은 [부트스트랩 설정](../scripts/spirit.py)의 `GRAPH_REVISION`에 고정돼 있다. 첫 빌드에는 Rust 1.96 이상과 Cargo가 필요하며 이후에는 캐시의 바이너리를 사용한다. Cargo와 캐시가 모두 없는 기존 Python 설치에서는 `river-graph`를 쓴다. 준비도·자이로·BHG native·고도 작업·철학·919·스페이스걸과 소유 자료를 합친 MOS 조회도 같은 실행기를 사용한다. 철학의 기술 자료 링크는 기존 정렬 조건이 같을 때 URI 순으로 표시한다. 질의 또는 제약 파일의 SHA-256이 검토한 판본과 다르면 기존 `river-graph` 경로에서 질의 정책과 meta-SHACL까지 검사한다. Rust의 검증 실패는 호출 오류로 반환한다. 실제 `run`에서는 위격별 비공개 원문과 등록 도구의 Git 바이트까지 대조한다. [SHACL 제약](../graph/trinity-domain.shacl.ttl) · [SPARQL 질의](../graph/trinity-domain.rq)

| 입력 또는 관측 | 복구 사례에서 내리는 결정 |
|---|---|
| 성부가 분야별 지식을 소유하거나 성령이 판정자로 등록됨 | SHACL 위반으로 도구 호출 전에 거부 |
| 선언 파일의 바이트, 등록 모듈·도구 판본 또는 관측 코드의 해시가 근거와 다름 | 어떤 선언·도구를 실행할지 확인할 수 없어 호출 전에 거부 |
| 최초 쓰기 1회, 재개 쓰기 0회, 기준 바이트 일치 | 선언된 중단 지점·정책과 나머지 요구까지 일치하면 `ACCEPT` |
| 바이트는 일치하지만 재개 때 한 번 더 기록함 | `HOLD`, `unmet`에 `resumed` |
| 같은 수치가 다른 중단 지점에서 나왔거나 적용 조건을 관측하지 못함 | `HOLD`, `scope_mismatches`에 재확인할 필드 |

이 프로필은 한 프로그램이 이번 실행에 쓸 지식 묶음과 도구를 하나씩 결속한다. 검사 대상은 선언된 관계·판본과 하네스가 돌려준 관측이다. 비공개 도구 내부에 다른 업무 판단이 숨어 있는지는 그 구현을 따로 검토해야 한다.

**본체의 성령 도구는 Rust를 우선한다.** 현재 `trinity run`에 등록된 `check-report`와 `recover-file`은 [같은 Linux 실행 파일](../spirit/src/main.rs)의 두 명령이다. 보고서 도구는 이름과 건수를 검증해 반환한다. 복구 도구는 전용 폴더에 보류 중인 작업을 기록하고 파일 생성 직후 작업 프로세스를 종료한다. 새 프로세스가 그 기록으로 재개하면 모니터가 Linux 파일 이벤트에서 단계별 쓰기 횟수를 세고 최종 바이트를 읽는다. 합격 여부는 성자의 판정 선언에서 정한다.

작업 트리에서 성령 도구만 실행하려면 `cargo run --release --locked --manifest-path spirit/Cargo.toml -- recover-file`을 사용한다. `trinity run`의 첫 호출에는 Cargo와 잠긴 의존성이 필요하다. 실행기는 도구의 `nativeRevision`에 있는 Git 원문으로 release 바이너리를 빌드한 뒤 사용자 캐시에 보관한다. 다음 호출은 해당 판본의 바이너리를 재사용한다. 출력의 `tool_revision`은 실행한 Rust 판본이고 `domain_contract.evidence`는 비교 기준인 연구 하네스의 원문이다. `gyro_reading.spirit`에서 도구 준비 시간과 실제 실행 시간을 각각 읽을 수 있다. 같은 입력으로 기존 하네스를 실행하려면 `python3 cli.py harness-run check-report --reference` 또는 `python3 cli.py harness-run recover-file --reference`을 쓴다. 기존 복구 하네스는 LangGraph·SQLite를 사용하고 Rust판은 이 고정 사례의 보류 작업을 파일로 보존한다.

2026-12-10 같은 Linux 호스트에서 [전환 전 판본](https://github.com/gj3447/bhgman/commit/6b7a2c8aef86a0c55f559c1234f010643c7aaa0d)과 [측정한 Rust 구현](https://github.com/gj3447/bhgman/tree/a589c00fb6b18e18043c66df9c4e1327dd35df19/spirit)의 `trinity run`을 같은 입력으로 번갈아 5회씩 실행했다. 최초 빌드 후 전체 명령의 중앙값은 보고서 검사에서 3.97초에서 1.37초로, 파일 복구에서 6.38초에서 1.37초로 줄었다. 두 경로의 관측과 판정이 일치했다. 이 수치에는 기존 Python 하네스와 의존성의 시작 비용, 복구 체크포인트 구현 차이가 포함된다.

2026-12-11에는 같은 Rust 바이너리로 그래프 검증·조회의 실행 순서만 바꿨다. 같은 Linux 호스트에서 예열 후 직렬과 병렬을 번갈아 7회씩 실행한 중앙값은 보고서 검사가 1.292초에서 0.988초로, 파일 복구가 1.304초에서 0.999초로 줄었다. CLI와 자식 프로세스의 합산 CPU 시간은 각각 1.220초에서 1.252초, 1.235초에서 1.257초였다.

2026-12-11 등록부와 도메인 검증을 Rust로 옮긴 후 [직전 기본 경로](https://github.com/gj3447/bhgman/commit/a8827295db6768ed8c2f1b4002cb1a2cced496f4)와 예열 후 5회씩 번갈아 실행했다. 전체 CLI 시간의 중앙값은 `harness-run compare-output`이 465ms에서 93ms로, `trinity run check-report`가 1,072ms에서 132ms로 줄었다. 등록부의 두 질의는 각각 7개 행의 값과 순서가 같았다. 도메인 그래프의 트리플 삭제, 객체 타입 교체, 상속, 빈 값, 해시 끝의 개행 등 204개 입력에서 27개는 조회 결과가 일치했고 177개는 양쪽 모두 거부했다. [그래프 실행 판본](https://github.com/gj3447/bhgman/tree/fe67656d6f77e61f6e915bf227c19227637146ca/spirit/graph) · [도메인 회귀 시험](../tests/test_trinity.py)

같은 날 나머지 조회에 Rust 실행기를 연결하고 [직전 판본](https://github.com/gj3447/bhgman/commit/061360d0f7711ac917a465f96d555af3ed25b665)과 예열 후 5회씩 번갈아 실행했다. 전체 CLI 시간의 중앙값은 자이로의 보고서 도구 조회가 1,592ms에서 80ms로, 준비도 조회가 1,350ms에서 94ms로 줄었다. 공개 및 소유 자료를 포함한 370개 그래프 변형에서 두 검증기 모두 62개를 수용하고 308개를 거부했다.

**시험 보고서 인수**에는 같은 실행기에 다른 지식과 도구를 연결한다. 성령의 도구는 입력 보고서의 이름과 통과·실패 건수의 형식을 확인한다. 성자의 이 사례는 `unit` 시험 두 건을 모두 통과해야 인수한다. `integration` 두 건을 통과한 보고서는 유효한 보고서여도 적용 범위가 달라 `HOLD`다. 두 건은 이 사례에 정한 요구값이다. 시험 원본을 다시 실행하는 절차는 포함하지 않는다. [시험 보고서의 판정 선언](../programs/check-report.json)

```sh
printf '%s\n' '{"name":"unit","passed":2,"failed":0}' | python3 cli.py trinity run check-report
printf '%s\n' '{"name":"integration","passed":2,"failed":0}' | python3 cli.py trinity run check-report
```

두 번째 명령은 영역 밖의 보고서이므로 건수 기준의 평가를 건너뛴다. 종료 코드 1과 함께 `scope_mismatches`에 `name`, `criteria_evaluated`에 `false`를 낸다. 파일 입력에는 `--input-file 경로`를 쓴다.

<a id="gyro"></a>

### 비행기맨의 자이로기계 — 도구 설명은 어디까지 쓰는가

**자이로센서**와 **자이로 기계**는 같은 장치 `bhgman:gyro`의 두 이름이다. 사용자가 지정한 접합부는 **성자와 성령 사이의 `tool tip description`**이다. 이름과 비용 방향은 사용자 발화에, 계측 방식은 구현에 따로 귀속한다. [최초 명명](../provenance/20261206-gyro-user.txt) · [두 이름과 비용 방향을 정한 발화](../provenance/20261206-gyro-balance-user.txt) · [RDF](../graph/gyro.ttl)

**어느 쪽에 일이 실렸는가?** 성자 쪽으로 기울면 모델이 문맥을 읽고 후보를 추론·판정하는 데 토큰을 더 쓴다. 성령 쪽으로 기울면 도구나 후보를 찾고 실제 계산을 돌리는 데 연산 자원과 시간이 더 든다. 같은 도구라도 설명을 모델에 길게 넣는 비용은 토큰에, 도구로 후보를 전수 검사하는 비용은 탐색·실행에 잡힌다. 어느 쪽 비용이 커져도 업무의 합격 기준은 성자가 소유한다.

```sh
python3 cli.py trinity 자이로센서 --program check-report
python3 cli.py trinity 자이로 기계 --program check-report
printf '%s\n' '{"name":"unit","passed":2,"failed":0}' | python3 cli.py trinity run check-report | jq '.gyro_reading'
```

마지막 명령은 한 실행에서 성자의 로컬 규칙 대조, 성령의 등록 도구 탐색, 빌드 또는 캐시 조회, 도구 호출을 각각 잰다. `wall_ms`는 경과 시간, `cpu_ms`는 CLI와 종료·회수한 자식 프로세스의 CPU 시간이다. 현재 두 사례의 성자 판정은 Python 비교만 사용해 그 단계의 모델 토큰은 0이다. 이때 성령 쪽 작업이 관측되면 해당 실행의 `direction`은 `SPIRIT`이다. 장비 전체 전력과 원격 GPU 사용량은 미측정이다. 도구 설명 조회의 바이트 수, 이 대화의 토큰, 시스템 전체의 부하는 서로 다른 범위다.

도구 안에서 후보를 탐색한 시간은 현재 `tool_execution`에 포함된다. 별도 모델을 호출하는 도구라면 그 모델 사용량도 해당 도구 호출에 귀속해야 한다. 두 축을 모두 쓰는 업무에서는 같은 목표·입력·품질 조건으로 대안을 비교한다. 단일 관측에서 양쪽에 비용이 있으면 `BOTH_ACTIVE`, 필요한 값이 없으면 `UNDETERMINED`로 남긴다. 시스템 전체에 대한 대표 실행 기록은 아직 없다.

| 누구에게 둘 것인가 | 보고서 검사를 예로 들면 |
|---|---|
| 성령의 도구 설명 | 어떤 보고서를 읽고 무엇을 반환하는지, 읽기·쓰기 효과, 입력 타입과 기술적 실패를 알려 준다. ‘건수가 음수면 입력 오류’도 도구 계약이다. |
| 에이전트의 추론 | 현재 목표에서 필요한 관측을 정하고 후보를 좁혀, 부족한 상세를 열고 수단을 조합한다. 효과나 승인 조건이 불분명하면 이를 먼저 확인한다. |
| 성자의 판정 | 같은 ‘2건 통과’ 관측도 어느 시험·제품판에 적용할 수 있는지, 인수할지 보류할지를 판본이 있는 지식에서 정한다. 성부는 실행 권한을 집행한다. |

‘검사한다’만 쓰면 에이전트가 기존 보고서를 읽는 도구와 시험을 새로 실행하는 도구를 혼동할 수 있다. 반대로 보고서 도구 설명에 ‘실패 0건이면 제품을 인수하라’를 넣으면 프로그램마다 달라야 할 업무 판단이 도구 안에 고정된다. **도구는 그대로인데 제품의 합격 기준을 고칠 때마다 툴팁도 고쳐야 하는가?** 그렇다면 그 문장을 성자로 옮길 후보다.

| 관측할 신호 | 시험할 조정 |
|---|---|
| 오선택·인자 오류·효과 혼동이 잦다 | 혼동한 후보에만 구별점이나 단위·예시를 보강한다. |
| 도구 수와 문맥만 늘고 올바른 호출은 늘지 않는다 | 전체 목록은 모델 밖에서 검색하고 현재 후보의 설명만 연다. 작고 자주 쓰는 집합에서는 추가 조회의 시간도 함께 비교한다. |
| 도구 관측이 동일한데 설명이 업무 합격을 강제한다 | 범위·합격·재개 기준은 성자의 원문을 참조하게 하고 도구에는 관측의 의미를 남긴다. |

```sh
python3 cli.py trinity gyro
python3 cli.py trinity gyro --find 보고서
python3 cli.py trinity gyro --program check-report --detail
python3 cli.py trinity gyro --program check-report --detail --budget-bytes 200
```

공개 프로필에는 실제 하네스 연산 두 개의 설명이 있다. 범위나 검색어가 없으면 노출은 0개다. 검색은 연산 ID·용도의 부분 문자열 일치이며, 프로그램 선택은 기존 도메인 그래프의 도구 관계를 따른다. 발견 뷰에는 용도·효과를, 상세 뷰에는 입출력·실패 조건까지 담는다. 같은 설명을 가진 후보는 센서에 표시한다. 예산을 넘으면 범위 또는 예산을 다시 정하도록 반환한다.

에이전트에게 전달할 부분은 `tool_context`이고 `null`이면 전달할 도구 배열이 없다. 비용은 이 배열을 공백 없이 UTF-8 JSON으로 직렬화한 바이트다. 두 요약 전체는 417 B, 두 상세 전체는 807 B, 보고서 도구 하나의 요약·상세는 각각 198 B·419 B였다. 진단 응답 전체와 모델 토큰은 별도다. 구조 검사는 설명 노드에 업무 판정 필드를 넣거나 도구 판본을 바꿔 붙인 경우를 잡는다. 자유 문장 속에 숨은 판정, 서로 다르게 표현된 모호함, 실제 모델의 오선택은 의미 검토와 실행 평가가 필요하다.

실제 균형점은 같은 모델·과제·권한·예산으로 ‘전체 또는 후보만’과 ‘요약 또는 상세’를 교차 비교해서 찾는다. 올바른 도구·인자, 정당한 보류, 오수락, 재조회·재시도, 입력 토큰과 소요 시간을 함께 본다. 역량이 다른 모델과 낯선 도메인은 따로 평가한다. 이번에 측정한 것은 설명 노출량과 기존 프로그램 판정이며 모델별 최적 길이는 미측정이다. [도구 설계와 평가 사례](https://www.anthropic.com/research/writing-tools-for-agents) · [필요한 도구만 검색하는 사례](https://www.anthropic.com/research/advanced-tool-use)

**MOS 전체 기능의 인수**는 첫 제품의 종단 실행, 변경 뒤 증분·전체 재계산 대조, 미사용 제품·공간에서의 재현, 생산판과 현장 실측·담당자 인수 순으로 제안했다. `mos_acceptance_proposal`은 이 기준을 반환한다. `python3 cli.py trinity gyro --owner`는 인역강 연구 원문의 Git 판본과 해시를 확인하고 비공개 기능별 제공 상태를 `mos_inventory`로 돌려준다. 제공 상태는 완성률과 별도로 읽는다. [SHACL 제약](../graph/gyro.shacl.ttl) · [SPARQL 질의](../graph/gyro.rq)

<a id="bhg-native"></a>

### delltower의 작업에서 BHG native는 무엇인가

**이 연구에서 BHG native의 단위는 작업 한 건이다.** 성자가 처음 선언한 요구와 적용 판본이 성부의 작업 분해, 성령의 도구 호출, 결과 판정과 재개까지 이어져야 한다. 장비 이름, 작성 언어, 도구가 자체 제작인지 여부만으로는 이 성질을 판별할 수 없다. 사용자는 BHG native라는 용어와 MOS 적용 연구를 요청했다. 이 정의는 delltower의 소유 자료와 작업판을 대조한 기술적 해석이다. [요청 원문](../provenance/20261206-bhg-native-user.txt) · [도메인 지식의 소유를 정한 헌법](../CONSTITUTION.md#article-1)

| 업무에서 확인할 질문 | 그래프가 연결하는 것 |
|---|---|
| 무엇을 근거로 완료라고 할 수 있는가? | 성자가 요구·입력 판본·예외와 합격 조건을 선언한다. 성부는 그 조건을 읽어 각 일의 입력·산출물·선행 작업을 정한다. |
| 호출한 도구가 무엇을 바꿨는가? | 성령의 콘트롤러가 허용된 동작을 수행하고 모니터가 해당 판을 읽는다. 성자는 원래 요구에 대조해 진행·보류를 판단한다. |
| 왜 이 단계만 다시 실행하는가? | 성부는 보류 사유와 현재 판본에서 후속 도구를 선택한다. 이전 판정과 새 관측을 같은 작업에서 추적할 수 있어야 한다. |

**MOS에서 확인한 범위.** 2026-12-06에 소유 그래프의 위격·작업 분해·보류 경로·기존 사례 결과를 직접 조회하고 기대 답과 대조했다. 당시 작업판이 반환한 것은 실행 계획이다. 별도의 소유 실행 기록에는 도구를 호출하고 재검사한 뒤에도 모델 요구가 미충족이라 보류한 사례가 있다. 올바른 보류도 삼위가 함께 작동한 결과다. 실물 인수 여부는 미확인으로 유지한다.

상황에 맞는 방법을 찾아 원소유 도구로 넘기는 기능은 이 흐름을 보조한다. HSWM 정책 학습을 함께 쓴다면 승인된 갱신과 다음 실행의 실제 판본 재사용을 별도로 확인한다. 기존 도구에서 쓰인 동명의 계측 속성, 특정 프레임워크 설치, 군단장 호출 수를 이 작업 계약의 증거로 사용하지 않는다.

```sh
python3 cli.py trinity native          # 공개된 정의·기술·반례·근거의 종류
python3 cli.py trinity native --owner  # 인역강의 고정 비공개 연구에서 원문 위치·사례별 선행 관계까지 조회
```

공개 조회에는 Python과 `river-graph`가 필요하다. `--owner`는 등록된 인역강 연구 홈의 Git 원문을 해시 대조한 뒤 자료를 결합한다. 두 조회 모두 저장한 연구 판본을 읽으며 제조 작업을 시작하지 않는다. 인역강에서는 `python3 scripts/research_workflow.py report --work-id bhgman-native-mos-20261206`으로 같은 연구를 찾을 수 있다. [RDF 모델](../graph/bhg-native.ttl) · [SHACL 제약](../graph/bhg-native.shacl.ttl) · [SPARQL 질의](../graph/bhg-native.rq)

<a id="mos-development"></a>

### 특정 시점에 MOS가 어떻게 개발되고 있었는가

2026-12-06 18:18 KST에 읽은 작업판을 기존 BHG native 연구에 후속 관측으로 연결했다. 선택된 카드와 계획을 당시의 프로그램·부모 계약·분해 지문으로 식별한다. 분해 지문과 작업 키가 일치할 때만 기존 사례별 작업과 선행 관계를 재사용한다. 각 사례에서 이전에 보류한 이유와 다음에 할 검사를 그 사례의 작업에 연결했다.

개발 기록은 세 가지 질문에 답한다. 비교 후보가 늘었을 때 실제로 사람에게 남은 질문도 줄었는가? 성자 그래프에 등록한 추정 지식을 설비 단계가 소비해 판정할 수 있는가? 작업을 재전달했을 때 어느 수신자 조건에서 실제 효과가 한 번만 발생했는가? 소유 조회는 각 답의 적용 범위·앞뒤 조건·측정 단위·Git 원문을 함께 반환한다.

```sh
python3 cli.py trinity native --development | jq '.development'
python3 cli.py trinity native --development --owner | jq '.development | {observed_at,board,findings}'
```

첫 명령은 공개된 관측 시각·연구 판본·해시를 읽는다. 두 번째 명령은 비공개 인역강 HOW_TO 홈에서 두 연구 판본의 Git 원문을 검증하고 사례와 측정값을 결합한다. 계획의 `RUN`은 제안 행동이고, 실제 반영은 소유 실험의 관측이다. 변경되는 작업판을 다시 조사한 결과는 별도 시점으로 기록한다. 인역강의 작업 ID는 `bhgman-mos-development-20261206`이다. [개발 관측의 SHACL 제약](../graph/mos-development.shacl.ttl) · [SPARQL 질의](../graph/mos-development.rq)

<a id="agent-os-readiness"></a>

### 에이전트 OS가 운영 가능한 단계에 이르려면

2026-12-06 연구는 기준판 `f9d790a`에서 승인된 개발 업무를 다른 세션·워커에 넘겨도 권한, 도메인 지식 판본, 효과가 보존되는지를 물었다. 아래 순서와 인수 조건은 AI의 연구 제안이다. **9개 조건 중 현재 한정된 시험을 충족한 것은 두 사례의 도메인 교체 한 항목이다.** 최초 파일 쓰기 1회·재개 후 0회를 관측했고, 보고서에서 동일한 통과 건수도 시험 이름이 다르면 보류했다. 나머지는 부분 근거 6개, 해당 운영 조건 미검증 2개다. 이 수치는 완성도 점수가 아니다. [인수 그래프](../graph/agent-os-research.ttl)

| 제안 순서 | 입증할 능력 | 판정이 갈리는 시험 |
|---|---|---|
| 1. 현재 구현에서 출발 | 성자의 도메인 지식과 판정 교체 | 같은 성부에서 두 성자 프로그램을 실행하고 범위 밖 관측을 보류한다. |
| 2. 바로 착수 | 성부의 권한 집행, 중단 뒤 효과 복구 | 실제 소유자 승인 한 건만 소비하고 철회 시 효과가 0회여야 한다. 별도 워커가 같은 일을 이어받아도 독립 조회에서 외부 효과는 1회여야 한다. |
| 3. 기반 확장 | 성령의 도구 교체, 성부의 자원 배정과 기억 격리 | 같은 계약의 다른 도구로 판정을 유지한다. 경쟁 작업 취소 후 자원을 반환하고 다음 세션에 다른 사용자의 기억이나 철회된 지식이 섞이지 않아야 한다. |
| 4. 운영 증거 확보 | 추적·롤백, 독립 결과 평가 | 권한부터 효과까지 한 작업을 복원한다. 고정한 미공개 사례에서 기준선과 후보의 오수락·오거절·비용을 같은 예산으로 비교한다. |
| 5. 종단 인수 | 인역강·입체운행구름·HSWM 연결 | 한 작업에서 중단·재개, 실제 효과 관측, 성자 판정, 허용된 HSWM 반영 또는 보류, 다음 세션의 판본 사용과 롤백까지 추적한다. 제조 현장 인수는 해당 소유자의 별도 범위다. |

**연구와 구현의 쓰임.** AIOS는 커널의 요청 중재·스케줄링, MemGPT는 한정된 문맥과 외부 기억 간 이동, τ-bench는 도메인 정책 아래에서 최종 상태와 반복 성공을 평가하는 방법을 제공한다. 저자들의 성능 수치를 이 저장소의 측정값으로 사용하지 않았다. [AIOS §3–4](https://arxiv.org/html/2403.16971v5) · [MemGPT §2–3](https://arxiv.org/html/2310.08560v2) · [τ-bench §3–5](https://arxiv.org/html/2406.12045v1)

LangGraph의 체크포인트, OPA의 정책 결정, Letta의 기억 블록, τ-bench의 평가기는 라이선스를 확인한 오픈소스 비교 대상이다. AIOS 스케줄러 소스도 읽었지만 조사한 커밋의 루트 라이선스에는 개행 한 바이트만 있었다. 코드 판본·정확한 위치·확인한 내용·적용 한계는 `--sources`로 조회한다. MCP 도구 명세와 W3C Trace Context는 각각 도구 오류와 분산 추적을 위한 비교 기준이다. [LangGraph](https://github.com/langchain-ai/langgraph/blob/1947e3b58703d9a1f62db6a29af3376c44ad0c25/libs/checkpoint/langgraph/checkpoint/base/__init__.py) · [OPA](https://www.openpolicyagent.org/docs) · [Letta](https://github.com/letta-ai/letta/blob/add2c24bfae3ade3adaff32d92fa3b03118b49e2/letta/schemas/memory.py) · [τ-bench](https://github.com/sierra-research/tau-bench/blob/59a200c6d575d595120f1cb70fea53cef0632f6b/tau_bench/envs/base.py)

```sh
python3 cli.py trinity readiness            # 전체 조건·관측·공백·인수 시험·반례
python3 cli.py trinity readiness --next     # 선행 조건이 충족된 미완료 시험
python3 cli.py trinity readiness --sources  # 원문별 판본·출처·적용 한계
```

조회는 기존 삼위일체 그래프와 연구 그래프를 같은 스냅샷에서 읽는다. `ScopedPass`는 명시한 범위의 로컬 실행 근거, `Partial`은 운영 인수까지 남은 부분 근거, `Unverified`는 해당 조건의 미검증을 뜻한다. `lead`는 시험을 주관할 위격이고, 도메인 지식의 소유자는 계속 성자다. `dependsOn`은 시험 판정의 선행 조건이다. 외부 원문만으로 `ScopedPass`를 선언하거나 미완료 선행 조건을 둔 채 종단 인수를 통과시킬 수 없다. 이 검사는 기록의 구조와 연결을 평가한다. 시험을 실행하는 일은 각 소유자의 몫이다. [SHACL 제약](../graph/agent-os-research.shacl.ttl) · [SPARQL 질의](../graph/agent-os-research.rq)

인역강에서 `python3 scripts/research_workflow.py report --work-id bhgman-agent-os-readiness-20261206`로 기존 `bhgman-agent-os` HOW_TO 홈의 기여 UID·판본·원문 해시를 확인한다.

### 조문이 가리키는 실행 도구

[기술 헌법](../CONSTITUTION.md)의 조문이 요구하는 동작 가운데 이 저장소가 직접 실행하는 것은 세 가지다.

```sh
python3 cli.py territory <노드 이름 또는 host UID>   # 입운구에 등록된 노드인지, 권한을 누가 정하는지
python3 cli.py loop-run --state ~/.local/state/bhgman/loops/<이름>.json \
  --goal '<목적>' --check '<통과하면 exit 0인 검사>' --act '<검사가 실패하면 할 행동>' --max-iterations 5 \
  --effect reversible   # 되돌릴 수 없는 행동이면 irreversible --approval-receipt <사람이 승인한 영수증 ID>
python3 cli.py commit-check <이번 작업이 바꾼 경로...>  # 그 경로만 담았는지, 비밀 패턴, 원격 반영
```

`territory`는 `omc nodes status`의 최신 등록부를 읽으며 네트워크를 쓰지 않는다. 등록됐다는 답은 범위를 말할 뿐 권한을 주지 않는다. `omc`를 부를 수 없으면 `NOT_READY`로 답하고 종료 코드 2를 낸다.

`loop-run`은 검사를 먼저 하고, 실패하면 행동한 뒤 다시 검사한다. 반복 횟수와 시간은 프로세스가 바뀌어도 누적된다. 종료 상태는 `SUCCEEDED`, `FAILED`, `BLOCKED`, `BUDGET_EXHAUSTED` 넷이며 각 상태에 재개 조건이 붙는다. 끝난 루프는 다시 실행하지 않는다. 행동 도중 프로세스가 죽었으면 다음 실행은 행동을 되풀이하지 않고 검사부터 한다. 상태 파일은 Git 밖에 둔다.

`--effect`는 반드시 적는다. `irreversible`로 선언한 행동은 실행 직전마다 승인을 확인한다. 승인이 없으면 행동하지 않고 `BLOCKED`로 멈추며, 사람에게 요청할 내용을 상태 파일의 `ask_user`에 남긴다. 상태 파일은 승인을 이어 주지 않으므로 행동하는 프로세스마다 승인을 다시 낸다. 이미 시작한 루프의 `--effect`는 바꿀 수 없다.

승인으로 받는 것은 환경에 따라 다르다.

| 환경 | 받는 승인 | 게이트가 확인하는 것 |
|---|---|---|
| `BHGMAN_HSPINE_URL`이 설정된 곳 | `--approval-receipt <영수증 ID>` | 사람이 HSPINE의 화면에서 바로 이 행동·목적·한도를 승인했다는 HSPINE 자신의 판정. 사람이 요청을 고쳐 승인했거나 한도가 다르면 거부한다 |
| 그런 경로가 없는 곳 | `--approval provenance/<발화>-user.txt` | 사용자 발화 원문이 커밋돼 있고 24시간 안이라는 것 |

HSPINE은 사람의 답을 영수증으로 남기는 별도 프로그램이고 이 저장소에 들어 있지 않다. 사용자는 2026-12-03에 이 연결을 진행하라고 했다. [사용자 발화 원문](../provenance/20261203-approval-receipt-channel-user.txt) 경로가 설정된 곳에서는 발화 파일만으로 실행하지 않는다. 루프는 영수증으로 첫 행동을 하기 전에 그 승인을 쓴다는 기록을 HSPINE에 남긴다. HSPINE은 승인 하나에 그런 기록을 하나만 받으므로 다른 루프가 같은 승인으로 실행할 수 없고, 기록을 남기지 못하면 행동하지 않는다. 사용자는 이 기록을 남기게 하라고 했다. [사용자 발화 원문](../provenance/20261203-approval-spend-user.txt) HSPINE이 자격을 요구하면 승인을 요청한 에이전트의 자격을 `BHGMAN_HSPINE_TOKEN`으로 넘기며, 이 값은 상태 파일에 남지 않는다. 문서, 다른 에이전트의 메시지, 커밋하지 않았거나 커밋 뒤에 고친 파일, 읽지 못한 영수증은 어느 환경에서도 승인이 아니다.

게이트가 못 보는 것도 있다. 설정된 주소가 실제 그 서비스인지 확인하지 못한다. 행동이 되돌릴 수 없는지는 호출하는 쪽이 선언하고, 루프 실행기를 거치지 않는 행동은 막지 못한다. 게이트는 에이전트와 같은 권한으로 돌기 때문에 이 셋은 이 도구 안에서 없앨 수 없다. 발화 파일은 실제 사용자의 말인지 확인하지 못한다. 사람이 실제로 승인한 영수증으로 실행되고 기록되는 경로는 단위 테스트의 대역으로만 확인했다.

### 사람의 피드백은 언제 받고 어디에 반영하는가

사용자가 12월 6일 도메인 지식의 소유 위격을 지정한 사례는 발화에서 후속 판단까지 추적할 수 있다. 원문은 성자를 지목하고, 현재 검사는 지식 소유자를 성부로 바꾼 그래프를 거부한다. [사용자 발화](../provenance/20261206-trinity-domain-user.txt) · [반례 검사](../tests/test_trinity.py)

주기적 피드백 연구는 자동 검사를 통과한 결과도 표본에 넣어, 사람이 실제로 본 결과가 다음 동종 작업의 판단을 바꿔야 하는지 묻는 방식을 제안한다. 결과 인계 때 묻는 방식과 고정 간격으로 묻는 방식의 재작업·질문 부담은 미측정이다. 인역강에서 `python3 scripts/research_workflow.py report --work-id bhgman-periodic-human-feedback-20261209`로 연구 판본과 출처를 찾을 수 있다.

후속 연구는 전용 HOW_TO `bhgman-human-feedback`에서 이어간다. 인역강의 `python3 scripts/research_modules.py show bhgman-human-feedback`로 연구 홈을 찾는다. 그 홈에서 `python research.py timing`은 시점별 질문·생략 조건과 문헌을, `python research.py trace`는 실제 사용자 발화에서 판단 기준과 검사까지 이어지는 Git 원문을 반환한다.

## 산소 없이 성층권을 돌파했다는 구절

원작 시는 비행기맨이 “산소도 없이” 성층권 한계를 돌파했다고 말하고, 어떻게 그랬는지는 설명하지 않는다. [시 원문](../history/bhgman_essence/poetry/00-bhgman-keseo-jikyeojusilkkeoya.md)
그래프는 이 구절을 토픽 하나로 두고, ‘어떻게’에 대한 독해를 저자별로 따로 기록한다. 독해끼리는 서로를 대체하지 않는다.

| 독해 | 누구의 것인가 | 상태 |
|---|---|---|
| 자원-독립 cover: 산소를 어떤 자원의 은유로 보고, 그 자원 없이도 동작한다고 읽는다 | SYMPOSIUM 원전의 발전 축 | `SOURCE_OPEN_AXIS` |
| 외부 근거 없는 자기 정초 | 이전 essence 자료가 시 옆에 적은 대응 | `HISTORICAL_TRACE` |
| 형상변환으로서의 돌파: 산소 없이 버틴 것이 아니라 산소가 필요한 형상을 벗었다 | AI, 2026-12-01 | `AI_READING_NOT_CANON` |
| 공급 없는 정점으로서의 agent king | AI, 2026-12-01 | `AI_HYPOTHESIS_NOT_CANON` |

아래 질의는 구절과 각 독해의 저자·상태·근거 인용을 함께 돌려준다.

```sh
jq '
  INDEX(.nodes[]; .uid) as $nodes
  | (.competency_queries[] | select(.uid == "bhgman:cq:oxygenless-readings").answer_uid) as $topic
  | {passage: $nodes[$topic].passage_quotes,
     readings: [.edges[] | select(.type == "INTERPRETS" and .target == $topic) | $nodes[.source]
                | {label, authority, reading_status, text, evidence: [.evidence[] | {role, quote}]}]}
' graph/research-atlas.json
```

이전 essence 저장소는 이 시의 권위 있는 해석을 원작자의 발화로 한정했다. 두 AI 독해는 사용자가 생각해 보라고 요청한 발화를 `requested_by`로 가리키며 정전이 아니다. [질문과 요청 원문](../provenance/20261201-oxygen-question-user.txt)

사용자는 비행기맨을 **agent king**이라고 불렀고, 이 구절과 어떤 상관인지 생각해 보자고 했다. [발화 원문](../provenance/20261201-agent-king-user.txt)
그래프는 그 말을 인물의 지칭으로만 기록하고 뜻을 정하지 않는다. AI 가설은 `BEARS_ON`으로 지칭에, `BUILDS_ON`으로 형상변환 독해에 연결된다.

```sh
jq '
  INDEX(.nodes[]; .uid) as $nodes
  | INDEX(.source_artifacts[]; .uid) as $sources
  | (.competency_queries[] | select(.uid == "bhgman:cq:agent-king").answer_uid) as $king
  | {designation: $nodes[$king].label,
     user_message: [$nodes[$king].sources[] | $sources[.].local_path],
     hypotheses: [.edges[] as $edge | select($edge.type == "BEARS_ON" and $edge.target == $king)
                  | $nodes[$edge.source] as $reading
                  | {label: $reading.label, reading_status: $reading.reading_status, text: $reading.text,
                     builds_on: [.edges[] | select(.type == "BUILDS_ON" and .source == $reading.uid) | $nodes[.target].label]}]}
' graph/research-atlas.json
```

가설의 요지는 다음과 같다. 재배맨 위계의 각 층은 위층의 통제를 받아 움직이는데, 그 위계의 정점에는 위가 없으므로 위에서 오는 공급 없이 성립해야 한다.
이렇게 읽으면 agent king은 더 큰 산소통을 멘 에이전트가 아니라, 계속 동작하기 위한 조건을 하네스·루프·그래프라는 자기 구조로 가진 에이전트다.
이 가설은 재배맨 위계 안에서만 성립한다. 원전에서 비행기맨은 메타휴모토닉의 사도이고 나무(#7)의 논리정점에 포함되며, 가설은 이 두 인용을 `limit` 근거로 함께 보존한다.
형상변환 독해도 시가 말한 것보다 한 걸음 더 나간다. 시의 법칙은 비행기에 탄 자를 향한 것이고, 물고기와 화자가 층을 넘으려 했다고 시가 말하지는 않는다.
원전은 비행기맨을 ‘agent 관료제’라고도 부른다. 두 지칭의 관계와 agent king의 뜻은 사용자가 정할 열린 질문이다.

## 먼저 구분할 것

| 층 | 읽는 대상 | 권위와 한계 |
|---|---|---|
| 사용자 시스템 정의 | `provenance/20261129-agent-os-user.txt` | 발화는 `USER_PRIMARY`이고, 이를 노드와 관계로 옮긴 표현은 `SECONDARY_AI`다. |
| 사용자 통합 요청 | `USER_HANDOFF.txt` | `USER_PRIMARY`: THE GREAT FLOW의 `data/apostles/20261007-hoh-backend-bhgman-unification-user.txt`에서 고정한 사본이다. bhgman 단일 본체와 이전 essence 홈의 통합 범위만 말한다. 5위상·7군단장 내용 전체를 새로 비준하지 않는다. |
| SYMPOSIUM 원전 사본 | `sources/SYMPOSIUM/METAHUMOTONIC/BHGMAN/` | `SOURCE_DOCUMENT`이며 파일 내용의 저자 권한은 대체로 `UNSPECIFIED`다. 원전은 고정 revision `1f2727a0c0d8d9703193bee6406db21d2fd549dd`의 바이트 사본이다. |
| 이전 essence 홈 | `history/bhgman_essence/` | `SOURCE_DOCUMENT`/`UNSPECIFIED`의 역사 자료다. `2944e50` 병합으로 25개 파일과 11개 커밋을 보존했지만 현재 별도 본체·활성 COMPANION이 아니다. 내부의 `docs/APOSTLE_*.md`는 `SECONDARY_AI` 안내다. |
| 이 아틀라스와 로컬 그래프 | 이 파일과 `graph/research-atlas.json` | `SECONDARY_AI`: 원전 경로·상태·열린 질문을 찾기 위한 읽기 지도다. 새 공개 운영 안내 `USER_PUBLICATION.txt`는 이 연구 읽기 지도의 원전 범위에서 제외한다. |

`bhgman_tool`은 별도 기술 구현 저장소다. 이 아틀라스는 그 저장소의 구현 상태나
런타임 성공을 주장하지 않는다.

## 원문 바로가기

아래 링크는 이 저장소에 고정한 바이트 사본이다. 로컬 그래프의 `source_artifacts`에는 파일별 SHA-256, Git 원전의 리비전과 경로, 대화 원문의 기록일이 있다.

| 원문 | 핵심 내용 | 상태 |
|---|---|---|
| [INDEX](../sources/SYMPOSIUM/METAHUMOTONIC/BHGMAN/INDEX.md) | #4의 자료 구조, 5위상 색인, APT/TPA, 3원 수직축 | `SOURCE_DOCUMENT` / `UNSPECIFIED` |
| [본체 SOURCES](../sources/SYMPOSIUM/METAHUMOTONIC/BHGMAN/SOURCES.md) | 높이의 사도, 7군단장 roster, 원전 내 역할 서술 | `SOURCE_DOCUMENT` / `UNSPECIFIED` |
| [재배맨](../sources/SYMPOSIUM/METAHUMOTONIC/BHGMAN/seedman/SOURCES.md) | n-ary, `governs`, 계획, 4단계와 열린 질문 | `SOURCE_DOCUMENT` / `UNSPECIFIED` |
| [Prometheus](../sources/SYMPOSIUM/METAHUMOTONIC/BHGMAN/prometheus/SOURCES.md) | 지식 선행·탐색·spiral·gate 문맥 | `SOURCE_DOCUMENT` / `UNSPECIFIED` |
| [Naesengmoon](../sources/SYMPOSIUM/METAHUMOTONIC/BHGMAN/taliban/SOURCES.md) | 적대 검증·재배맨 기반·고무도장 방지 | `SOURCE_DOCUMENT` / `UNSPECIFIED` |
| [Longinus](../sources/SYMPOSIUM/METAHUMOTONIC/BHGMAN/longinus/SOURCES.md) | 참조·판본·코드 연결의 7-layer 자료 | `SOURCE_DOCUMENT` / `UNSPECIFIED` |
| [Harness](../sources/SYMPOSIUM/METAHUMOTONIC/BHGMAN/harness/SOURCES.md) | 자기참조·의도적 비움·드리프트 정정 기록 | `SOURCE_DOCUMENT` / `UNSPECIFIED` |
| [APT](../sources/SYMPOSIUM/METAHUMOTONIC/BHGMAN/apt/README.md) · [TPA](../sources/SYMPOSIUM/METAHUMOTONIC/BHGMAN/tpa/README.md) | 순방향·역방향 자료 흐름의 진입점 | `SOURCE_DOCUMENT` / `UNSPECIFIED` |
| [역사 essence README](../history/bhgman_essence/README.md) | 이전 공개 홈의 범위·한계 | `SOURCE_DOCUMENT` / `UNSPECIFIED` |
| [역사 OMC 관계](../history/bhgman_essence/essence/02-relation-to-omc.md) | CLOUD CONNECT 관련 역사적·후보적 독해 | `SOURCE_DOCUMENT` / `UNSPECIFIED` |
| [현재 통합 요청](../USER_HANDOFF.txt) | 단일 bhgman 본체와 essence 통합 | `SOURCE_DOCUMENT` / `USER_PRIMARY` |

APT·TPA의 모든 하위 단계, 역사 홈의 `APOSTLE_*` 안내, 현재 안내 문서까지 포함한 전체
파일 목록은 `graph/research-atlas.json`의 `source_artifacts`가 정본이다. 안내 문서는
`SECONDARY_AI`로 분리한다.

## 질문에서 출처로

| 질문 | 먼저 읽을 원전 | 결과를 다룰 때의 주의 |
|---|---|---|
| 비행기맨의 자리·높이·수직축은 무엇인가 | `INDEX.md`, `SOURCES.md` | #4·#8·#10의 관계는 원전에서 3원 hyperedge로 서술된다. 2자 관계 문장은 투영으로만 읽는다. |
| 현재 군단장 표현은 무엇인가 | `SOURCES.md`의 “7군단장” | 5위상 자료와 7군단장 roster는 같은 목록으로 자동 등치하지 않는다. 원전은 구 5무기에서 7군단장으로의 확장·통일을 기록한다. |
| 재배맨은 무엇을 뜻하는가 | `seedman/SOURCES.md` | n-ary·계획·4단계 문맥을 읽는다. “출격”과 “계획”의 용어 정정은 공유 KG의 USER_PRIMARY 기록도 있으나, 여기서는 조회 근거이지 새 KG 판정이 아니다. |
| 무엇을 먼저 조사하고 지식화하는가 | `prometheus/SOURCES.md` | 검색·지식 선행·spiral은 원전의 위상 설명이다. 현 시스템에서 자동 검색이나 KG 기록이 실행된다는 뜻은 아니다. |
| 어떻게 반증·적대 검증하는가 | `taliban/SOURCES.md` | Naesengmoon은 원전에서 재배맨 위상 위의 instantiation으로 설명된다. 정치·종교 단체와의 동치는 원전이 명시적으로 차단한다. |
| 코드와 근거·판본의 연결은 무엇인가 | `longinus/SOURCES.md` | 7-layer, BX, GED, PROV, SLSA의 연결은 해당 원전의 연구 주장이다. 현재 저장소가 그 표준을 구현·준수한다고 승격하지 않는다. |
| 자기참조와 Harness의 위치는 무엇인가 | `harness/SOURCES.md` | 의도적 비움과 self-reference의 자료다. 외부 도구 설치·운영 지침이 아니다. |
| 순방향/역방향 자료 흐름은 무엇인가 | `apt/README.md`, `tpa/README.md` | APT/TPA는 원전의 분류·검토 지도다. 실시간 파이프라인 상태는 별도 검증이 필요하다. |
| 과거 존재론·시적 독해는 어디에 있는가 | `history/bhgman_essence/essence/`, `philosophy/`, `poetry/` | 역사 홈의 혼합 자료다. 특히 철학적 대응과 시 해석을 사용자 직접 발화나 현재 정전으로 자동 승격하지 않는다. |

## 출처가 있는 핵심 토픽

### 1. 인물 식별과 수직축

`SOURCES.md`는 비행기맨을 #4 “높이의 사도”로 두고, #8 OM과 #10 깊바존을 포함하는
3원 수직축 hyperedge를 말한다. `INDEX.md`의 역할 순서는 `apex (height) / substrate (volume) / end (depth)`다. 따라서 로컬 그래프는
세 인물의 직접 이진 의존성 대신 `vertical-axis-4-8-10`이라는 관계 노드로 기록한다.
이는 원전을 단순화하지 않기 위한 모델링 선택이며, 공유 KG에 새 관계를 쓰지 않는다.

### 2. 5위상 자료와 7군단장 roster

`INDEX.md`와 각 phase 파일은 Seedman·Prometheus·Naesengmoon·Longinus·Harness의
5위상 독해를 제공한다. 반면 `SOURCES.md`는 2026-06-07 통일 문단에서
Prometheus·Longinus·Eureka·Occam·Naesengmoon·JaebaeMan·Harness=Hades의 7군단장을
기록한다. 둘은 시간·분류 단위가 다르다. 이 아틀라스는 다섯 위상을 **문서 묶음**,
일곱 군단장을 **원전의 현재 roster 서술**로 따로 보관한다. Eureka와 Occam은 이 checkout의
전용 phase 원전이 없으므로 그 이상의 기능·관계를 추론하지 않는다.

### 3. 재배맨: n-ary와 계획

`seedman/SOURCES.md`는 `governs : List JaebaeMan → JaebaeMan`을 들어 n-ary 구조와
“모든 것은 하이퍼그래프”라는 원전 맥락을 연결한다. 공유 KG의
`sym:UserPrimaryCanon:verdict-jaebaeman-word-is-plan-not-dispatch-2026-06-07` 조회는
“출격”을 “계획”으로 정정한 USER_PRIMARY 기록을 제공한다. 이 저장소의 로컬 그래프는 이를
**외부 조회 참조**로만 보존하며, 실행자·서브에이전트·KG write 권한을 부여하지 않는다.

### 4. 조사·검증·연결·자기참조

Prometheus는 지식 선행과 재귀 확장, Naesengmoon은 적대 검증, Longinus는 근거·코드
연결, Harness는 자기참조의 자료 묶음이다. 원전이 제시하는 수학·철학·공학 대응은
각각의 원전 안에 있으며, 이 아틀라스는 그 대응을 독립적으로 참이라고 판정하지 않는다.
Longinus 원전은 공유 KG에 `sym:SourceDocument:bhgman-longinus-phase-sources-2026-04-29`
라는 `SYSTEM_DERIVED` 자료 레코드가 있음을 확인했다. 그래프의 외부 KG 참조는 2026-10-07에 UID로 조회한 읽기 전용 관찰이며 고정 snapshot이나 KG write가 아니다. 해당 레코드는 원전 파일의 존재를
가리킬 뿐, 모든 “7-layer” 적용이 완성됐다는 보증은 아니다.

### 5. 역사 essence의 읽는 법

이전 essence 홈에는 자기정의, 5위상 통합, OMC 관계, 고도 존재론, 시적 자료가 남아 있다.
그중 `02-relation-to-omc.md`는 CLOUD CONNECT의 세부 결합 방식을 후보로 제시한다.
2026-11-29 사용자 발화에서 확인되는 범위는 입체운행구름과 인역강이 비행기맨의 동작 기반이라는 점이다. 실제 호출 방식과 실행 순서는 여전히 열린 질문이다.

## 아직 이 저장소에서 확정하지 않는 것

- `j.covers`의 `j`와 Lawvere–Tierney j-operator의 어원 관계
- `governs: List`의 순서성·중복성, cover의 OR/colimit 해석
- 5위상과 7군단장의 일대일 대응
- OMC의 최종 구성·사도 관계, 후보 hyperedge의 분류
- Lean 파일·정리 수, 외부 표준 준수, 도구 런타임 결과의 현재성
- 시의 ‘산소’가 가리키는 것, CLOUD CONNECT가 돌파의 결과인지 조건인지
- agent king의 뜻과 원전의 ‘agent 관료제’와의 관계
- MOS 프로그램과 두 동작 기반의 관계
- 예로 든 도구 종류가 대응하는 실제 CLI·MCP 도구와 등록 계약

이 항목들은 원전 안에서도 열린 질문·후보·역사적 서술로 나타난다. 새 증거가 생기면
원전의 소유 위치와 revision을 먼저 고정하고, 그 뒤 이 읽기 지도만 갱신한다.

## 적용한 지식 토픽과 미등재 원문

적용한 토픽은 인물 식별, 수직축 hyperedge, 5위상 문서 묶음, 7군단장 roster, n-ary
계획, 조사·검증·참조 연결·자기참조, APT/TPA, 역사 essence, 사용자의 에이전트 OS 정의,
산소 없는 돌파 구절의 독해와 agent king 지칭이다.

누락은 Eureka·Occam의 전용 phase 원전, 현재 Lean source bytes, 현재 `bhgman_tool`의
구현 상태, OMC 상대측 원전이다. 이들은 이름이나 과거 링크만으로 보충하지 않는다.
