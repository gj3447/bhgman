"""Build and read the three pinned owner declarations in a private, offline collection."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import tempfile

from .check_atlas import ATLAS, ROOT, TRINITY_TOPIC, declaration_pins, git_blob
from .trinity_domain import domain_program, verify_tool_source


SOURCE_PATH = "graph/constitution.json"
PROGRAMS = {"recover-file": "bhgman:program:recover-file", "check-report": "bhgman:program:check-report"}


def collection_dir(pins):
    data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    version = hashlib.sha256(json.dumps(pins, sort_keys=True).encode()).hexdigest()
    directory = (data / "bhgman/trinity" / version).resolve()
    if directory.is_relative_to(ROOT):
        raise ValueError("비공개 원문은 본체 저장소 밖에 보관합니다. XDG_DATA_HOME을 확인하세요.")
    return directory


def fetch(config, person, revision):
    repository = config["repositories"][person]
    if not isinstance(repository, str) or not repository:
        raise ValueError(f"{person} 원본 저장소 경로가 필요합니다.")
    host = config.get("ssh_host")
    if host is None:
        return git_blob(Path(repository).expanduser(), revision, SOURCE_PATH)
    if not isinstance(host, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", host):
        raise ValueError("ssh_host에는 등록된 SSH 별칭을 지정하세요.")
    command = ["git", "--no-replace-objects", "--no-lazy-fetch", "-C", repository,
               "cat-file", "blob", f"{revision}:{SOURCE_PATH}"]
    result = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", "--",
                             host, shlex.join(command)], capture_output=True, timeout=30)
    if result.returncode:
        raise ValueError(f"{person} 원본 Git 판본 조회 실패 ({result.returncode}): "
                         + result.stderr.decode(errors="replace").strip()[-400:])
    return result.stdout


def verified_document(path, person, pin):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != pin["sha256"]:
        raise ValueError(f"{person} 원문의 SHA-256이 고정 판본과 다릅니다.")
    document = json.loads(raw)
    if document["person"] != person:
        raise ValueError(f"{person} 원문에 다른 위격이 들어 있습니다.")
    return document


def render_guide(documents, pins):
    lines = ["# 비행기맨의 삼위일체", "",
             "세 위격의 소유 선언에서 가져온 조항과 발화다. 각 절의 JSON에 전체 원문이 있다.", ""]
    for person, doc in documents.items():
        lines.extend([f"## {doc['title']}", "", doc["one_line"], "",
                      f"기준일 {doc['as_of']} · Git `{pins[person]['revision']}` · [원본 JSON]({person}.json)", ""])
        for title, items in [("맡는 일", doc["boundary"]["owns"]), ("다른 위격·소유자가 맡는 일", doc["boundary"]["excludes"])]:
            lines.extend([f"### {title}", ""])
            lines.extend(f"- {item}" for item in items)
            lines.append("")
        lines.extend(["### 다른 위격과의 관계", ""])
        lines.extend(f"- **{peer['person']}** · {peer['relation']}" for peer in doc["peers"])
        lines.append("")
        for article in doc["articles"]:
            lines.extend([f"### {article['title']}", "", article["text"], "",
                          f"조항 `{article['id']}` · 층 `{article['layer']}`"])
            if article["words"]:
                lines.append("연결된 발화 " + ", ".join(f"`{uid}`" for uid in article["words"]))
            lines.append("")
        for title, rows in [("소유자가 남긴 발화", doc["owner_words"]), ("연구 근거", doc["grounds"]), ("열린 질문", doc["open"])]:
            lines.extend([f"### {title}", ""])
            lines.extend(f"- `{row['id']}` {row['text']}" for row in rows)
            lines.append("")
    return "\n".join(lines)


def build(pins, config_path, directory):
    directory.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (directory.parent / ".build.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        with tempfile.TemporaryDirectory(dir=directory.parent) as temporary:
            staged = Path(temporary)
            documents, fetched = {}, []
            config = None
            for person, pin in pins.items():
                name = person + ".json"
                cached = directory / name
                raw = cached.read_bytes() if cached.is_file() else None
                if raw is None or hashlib.sha256(raw).hexdigest() != pin["sha256"]:
                    if config is None:
                        config = json.loads(config_path.read_bytes())
                    raw = fetch(config, person, pin["revision"])
                    fetched.append(person)
                (staged / name).write_bytes(raw)
                documents[person] = verified_document(staged / name, person, pin)
            (staged / "README.md").write_text(render_guide(documents, pins), encoding="utf-8")
            # A first publication is atomic. Repairs only replace members of this exact pin set.
            if directory.exists():
                for source in staged.iterdir():
                    target = directory / source.name
                    if not target.is_file() or target.read_bytes() != source.read_bytes():
                        os.replace(source, target)
            else:
                staged.rename(directory)
    return {"state": "VERIFIED", "fetched": fetched, "guide": str(directory / "README.md"),
            "articles": {person: len(doc["articles"]) for person, doc in documents.items()}}


def read_source(directory, person, pin):
    path = directory / (person + ".json")
    if not path.exists():
        raise ValueError("로컬 원문이 없습니다. 'python3 cli.py trinity build'로 구축하세요.")
    return verified_document(path, person, pin)


def find_article(doc, article_id):
    for article in doc["articles"]:
        if article["id"] == article_id:
            return article
    raise ValueError(f"{doc['person']} 원문에서 조항을 찾을 수 없습니다: {article_id}")


def unmet_conditions(criteria, observation):
    if not criteria:
        raise ValueError("판정 기준이 비어 있습니다.")
    # A missing measurement, or false in place of an observed zero, cannot satisfy the program.
    return [key for key, expected in criteria.items()
            if key not in observation or type(observation[key]) is not type(expected) or observation[key] != expected]


def run_program(program_uid, pins, directory, input_file=None):
    from . import harness_catalog as harness, spirit
    from .gyro import local_cost, observed_direction

    contract, case = domain_program(program_uid)
    sources = {}
    for person, pin in pins.items():
        doc = read_source(directory, person, pin)
        article = find_article(doc, case["role_articles"][person])
        sources[person] = {"article": article["id"], "title": article["title"], **pin}
    module, repo, _ = harness.resolve_home(harness.parser("harness-tools").parse_args([]))
    verify_tool_source(contract["evidence"], module, repo)
    with local_cost() as discovery:
        routes, _ = harness.development_tasks(module, repo)
        route = routes[case["harness_task"]]
    if route["operation"] != contract["tool"]:
        raise ValueError("등록된 연산이 그래프에서 성령에 연결된 도구와 다릅니다.")
    revision = contract["implementation"]["revision"]
    data = b"" if route["kind"] == "none" and input_file is None else harness.read_input(input_file, route["kind"])
    with local_cost() as preparation:
        executable = spirit.binary(revision)
    with local_cost() as execution:
        observed = spirit.observe(executable, revision, case["harness_task"], data)
    knowledge = contract["knowledge"]
    with local_cost() as judgment:
        outside_scope = unmet_conditions(knowledge["applies_when"], observed)
        unmet = outside_scope or unmet_conditions(knowledge["required"], observed)
    # This verdict uses local comparisons. Zero tokens applies only to that judge.
    judge_tokens = 0
    gyro_reading = {
        "scope": "LOCAL_RULE_JUDGMENT_AND_TOOL_PATH", "program": program_uid,
        "direction": observed_direction(model_tokens=judge_tokens, tool_cpu_ms=discovery["cpu_ms"] + preparation["cpu_ms"] + execution["cpu_ms"],
                                        search_wall_ms=discovery["wall_ms"]),
        "basis": "LOCAL_TOOL_WORK_WITHOUT_MODEL_JUDGMENT",
        "son": {"implementation": "LOCAL_RULES", "model_tokens": judge_tokens, "judgment": judgment},
        "spirit": {"catalog_search": discovery, "tool_preparation": preparation, "tool_execution": execution, "gpu_ms": None},
        "system_direction": "UNMEASURED",
    }
    return {"state": "HOLD" if unmet else "ACCEPT", "goal": case["goal"],
            "program_sha256": knowledge["sha256"], "declarations": sources,
            "tool": route["operation"], "tool_revision": revision, "criteria": case["accept_if"],
            "observed": observed, "unmet": unmet, "scope_mismatches": outside_scope,
            "criteria_evaluated": not outside_scope, "domain_contract": contract, "gyro_reading": gyro_reading}


def main(argv):
    atlas = json.loads(ATLAS.read_bytes())
    nodes = {node["uid"]: node for node in atlas["nodes"]}
    pins = declaration_pins(nodes[TRINITY_TOPIC], nodes)
    parser = argparse.ArgumentParser(prog="cli.py trinity", description="삼위일체 원문 구축과 조회")
    actions = parser.add_subparsers(dest="action", required=True)
    gyro_parser = actions.add_parser("gyro", aliases=["자이로센서", "자이로 기계", "자이로기계", "자이로 센서"],
                                     help="자이로센서의 도구 설명·문맥 크기·비용 방향을 조회한다")
    gyro_parser.set_defaults(action="gyro")
    gyro_parser.add_argument("--program", choices=PROGRAMS, help="해당 성자 프로그램에 결속한 도구만 표시")
    gyro_parser.add_argument("--find", help="이름 또는 용도에서 일치하는 후보를 조회")
    gyro_parser.add_argument("--detail", action="store_true", help="입출력과 기술적 실패 조건까지 표시")
    gyro_parser.add_argument("--owner", action="store_true", help="인역강 비공개 연구의 MOS 기능 상태도 함께 조회")
    gyro_parser.add_argument("--budget-bytes", type=int, help="지정한 UTF-8 바이트 예산과 비교")
    native_parser = actions.add_parser("native", help="BHG native의 기술·작업 흐름·MOS 적용 근거를 조회한다")
    native_parser.add_argument("--owner", action="store_true", help="접근 가능한 인역강 연구 원본에서 사례별 계획과 근거 위치를 읽는다")
    native_parser.add_argument("--development", action="store_true", help="고정 시각의 MOS 개발 현황을 조회한다. --owner와 함께 쓰면 보류·비교 관측과 후속 검사를 포함한다")
    research = actions.add_parser("readiness", help="운영 인수 조건과 선행 연구를 조회한다")
    view = research.add_mutually_exclusive_group()
    view.add_argument("--next", action="store_true", help="선행 조건이 충족된 미완료 시험")
    view.add_argument("--sources", action="store_true", help="논문·공개 구현·명세와 적용 한계")
    actions.add_parser("altitude-work", help="고도 작업 기록의 제약을 검증하고 근거 행을 조회한다")
    domain = actions.add_parser("domain", help="도메인 지식의 소유·적용 조건·판정 기준·근거 판본을 검증하고 조회한다")
    domain.add_argument("case", choices=PROGRAMS, nargs="?", default="recover-file")
    build_parser = actions.add_parser("build", help="고정 원문 세 판을 가져와 비공개 로컬 자료집을 구축한다")
    config_home = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    build_parser.add_argument("--config", type=Path, default=config_home / "bhgman/trinity.json",
                              help="위격별 Git 체크아웃과 선택적 SSH 별칭이 담긴 개인 설정")
    read = actions.add_parser("source", help="원문 전체 또는 한 조항과 근거 발화를 조회한다")
    read.add_argument("person", choices=pins)
    read.add_argument("article", nargs="?", help="원문의 조항 ID")
    run = actions.add_parser("run", help="세 원문을 읽고 로컬 사례의 관측을 선언된 조건과 대조한다")
    run.add_argument("case", choices=PROGRAMS)
    run.add_argument("--input-file", type=Path, help="입력이 필요한 도구에 전달할 UTF-8 파일 (기본값은 표준 입력)")
    if len(argv) >= 2 and argv[0] == "자이로" and argv[1] in {"기계", "센서"}:
        argv = [" ".join(argv[:2]), *argv[2:]]
    args = parser.parse_args(argv)
    if args.action == "gyro":
        from .gyro import gyro
        return gyro(PROGRAMS.get(args.program), detail=args.detail, budget=args.budget_bytes,
                    search=args.find, owner_nodes=nodes if args.owner else None)
    if args.action == "native":
        from .bhg_native import native
        return native(nodes, owner=args.owner, development=args.development)
    if args.action == "readiness":
        from .agent_os_research import readiness
        return readiness(next_only=args.next, sources_only=args.sources)
    if args.action == "altitude-work":
        from .trinity_domain import project_graph
        graph = ROOT / "graph"
        return project_graph(graph / "altitude-work.ttl", graph / "altitude-work.rq", graph / "altitude-work.shacl.ttl")
    if args.action == "domain":
        contract, _ = domain_program(PROGRAMS[args.case])
        return contract
    directory = collection_dir(pins)
    if args.action == "build":
        return build(pins, args.config, directory)
    if args.action == "run":
        return run_program(PROGRAMS[args.case], pins, directory, args.input_file)
    doc = read_source(directory, args.person, pins[args.person])
    if args.article is None:
        return doc
    article = find_article(doc, args.article)
    words = {word["id"]: word for word in doc["owner_words"]}
    return {"person": args.person, **pins[args.person], "article": article,
            "owner_words": [words[uid] for uid in article["words"]]}
