"""Resolve a program's constitutional roles and its scoped, versioned domain knowledge."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
from pathlib import Path
import subprocess
import tempfile

from . import spirit
from .check_atlas import ROOT, git_blob, local_file
from .constitution import validate as validate_constitution


def river(*args):
    proc = subprocess.run(["river-graph", *args], capture_output=True, text=True, timeout=45)
    if proc.returncode:
        raise ValueError((proc.stderr or proc.stdout or "river-graph failed").strip())
    return json.loads(proc.stdout)


def project_graph(data, query, shapes=None):
    result = spirit.graph_projection(data, query, shapes)
    if result is not None:
        return result
    args = ("rdf-query", "--input", data, "--query", query, "--engine", "oxigraph")
    if shapes is None:
        return river(*args)
    with ThreadPoolExecutor(max_workers=1) as executor:
        projection = executor.submit(river, *args)
        river("shacl", "--input", data, "--shapes", shapes)
        return projection.result()


def validate_graph(data, shapes):
    result = spirit.graph_projection(data, None, shapes)
    return river("shacl", "--input", data, "--shapes", shapes) if result is None else result


def domain_program(program_uid, root=ROOT):
    declaration = json.loads((root / "graph/constitution.json").read_bytes())
    articles, sources = validate_constitution(root, declaration)
    law = next(article for article in articles if article["number"] == 1)
    paths = law["domain_contract"]
    # Both tools must see the same bytes even if a worktree changes during the query.
    graph = local_file(root, paths["data"]).read_bytes()
    with tempfile.TemporaryDirectory() as directory:
        snapshot = Path(directory) / "program.ttl"
        snapshot.write_bytes(graph)
        shapes = local_file(root, paths["shapes"])
        query = local_file(root, paths["query"])
        result = project_graph(snapshot, query, shapes)
    rows = [row for row in result["rows"] if row["program"]["value"] == program_uid]
    if len(rows) != 1:
        raise ValueError(f"프로그램 {program_uid}에 적용할 지식과 근거 판본 한 건이 필요합니다.")
    row = {key: term["value"] for key, term in rows[0].items()}
    if row["article"] != law["uid"] or row["userSource"] not in law["sources"]:
        raise ValueError("도메인 지식의 근거가 해당 헌법 조문에 연결되지 않았습니다.")
    source = sources[row["userSource"]]
    if source["authority"] != "USER_PRIMARY":
        raise ValueError("도메인 지식의 경계를 지정한 사용자 원문이 필요합니다.")
    if Path(row["record"]).parts[:1] != ("programs",):
        raise ValueError("판정 선언은 programs/ 안에 있어야 합니다.")
    raw = local_file(root, row["record"]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != row["digest"]:
        raise ValueError("도메인 지식에 연결된 판정 선언의 SHA-256이 다릅니다.")
    case = json.loads(raw)
    if set(case) != {"goal", "harness_task", "role_articles", "scope_fields", "accept_if"}:
        raise ValueError("판정 선언에 정의되지 않은 필드가 있거나 필수 필드가 빠졌습니다.")
    if (not isinstance(case["role_articles"], dict) or set(case["role_articles"]) != {"성부", "성자", "성령"}
            or not all(isinstance(value, str) and value.strip()
                       for value in (case["goal"], case["harness_task"], *case["role_articles"].values()))):
        raise ValueError("프로그램의 목표·도구·위격별 근거 조항이 필요합니다.")
    criteria, fields = case["accept_if"], case["scope_fields"]
    if (not isinstance(criteria, dict) or not isinstance(fields, list) or not fields
            or not all(isinstance(v, (str, int, float)) and (not isinstance(v, float) or math.isfinite(v))
                       for v in criteria.values())
            or not all(isinstance(f, str) and f in criteria for f in fields)
            or len(fields) != len(set(fields)) or not criteria.keys() - set(fields)):
        raise ValueError("판정 선언에는 관측과 대조할 적용 조건과 별도의 합격 조건이 필요합니다.")
    return {
        "program": program_uid, "goal": case["goal"], "graph_sha256": hashlib.sha256(graph).hexdigest(),
        "constitution": {"uid": law["uid"], "version": declaration["constitution"]["version"],
                         "user_source": source},
        "roles": {"executor": row["executor"], "judge": row["judge"], "observer": row["observer"]},
        "tool": row["tool"],
        "implementation": {"language": "Rust", "repository": "gj3447/bhgman", "path": "spirit",
                           "revision": row["nativeRevision"]},
        "knowledge": {"uid": row["knowledge"], "owner": row["owner"], "domain": row["domain"],
                      "label": row["label"], "scope": row["scope"], "statement": row["statement"],
                      "applies_when": {field: criteria[field] for field in fields},
                      "required": {key: value for key, value in criteria.items() if key not in fields},
                      "record": row["record"], "sha256": row["digest"]},
        "evidence": {"uid": row["evidence"], "module": row["module"], "revision": row["revision"],
                     "path": row["path"], "sha256": row["sourceDigest"]},
    }, case


def verify_tool_source(evidence, module, repo):
    if (module["module_uid"], module["development_revision"]) != (evidence["module"], evidence["revision"]):
        raise ValueError("현재 도구의 모듈 또는 판본이 성자가 지정한 적용 범위를 벗어났습니다.")
    raw = git_blob(repo, evidence["revision"], evidence["path"])
    if hashlib.sha256(raw).hexdigest() != evidence["sha256"]:
        raise ValueError("도구의 Git 원문이 성자가 지정한 근거 해시와 다릅니다.")
