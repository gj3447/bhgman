"""Read the public philosophical synthesis with its versioned passages and comparisons."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.parse import quote

from .check_atlas import ROOT, git_blob
from .trinity_domain import river


def source_record(root, revision, row, originals):
    path = row["path"]
    revision = row.get("evidenceRevision", revision)
    raw = git_blob(root, revision, path)
    if hashlib.sha256(raw).hexdigest() != row["digest"]:
        raise ValueError(f"근거 판본의 SHA-256 불일치: {path}")
    lines = raw.decode("utf-8").splitlines()
    line = next((i for i, value in enumerate(lines, 1) if row["anchor"] in value), None)
    if line is None:
        raise ValueError(f"근거 판본에서 인용 위치를 찾을 수 없습니다: {path}")
    original = originals.get(row["source"])
    if row["sourceKind"] in {"bhgman:philosophy:UserWords", "bhgman:philosophy:RecordedUserWords"}:
        if original is not None:
            attributed_to_user = original["content_authority"] == "USER_PRIMARY"
        else:
            attributed_to_user = path.startswith("provenance/") and path.endswith("-user.txt")
        if not attributed_to_user:
            raise ValueError(f"사용자 발화와 다른 자료의 출처 구분이 맞지 않습니다: {path}")
    record = {"uid": row["source"], "kind": row["sourceKind"], "title": row["sourceTitle"],
              "path": path, "revision": revision, "anchor": row["anchor"], "sha256": row["digest"],
              "url": f"https://github.com/gj3447/bhgman/blob/{revision}/{quote(path)}#L{line}"}
    if "upstream" in row:
        record["original_url"] = row["upstream"]
    if original is not None:
        if original["local_path"] != path or original["sha256"] != row["digest"]:
            raise ValueError(f"연구 아틀라스의 근거와 불일치: {path}")
        record["artifact_authority"] = original["artifact_authority"]
        record["content_authority"] = original["content_authority"]
        if original.get("original_repository"):
            record["original_url"] = (f"{original['original_repository']}/blob/"
                                      f"{original['original_revision']}/{quote(original['original_path'])}")
    return record


def read_map(topic=None, root=ROOT):
    graph = root / "graph"
    with tempfile.TemporaryDirectory() as directory:
        snapshot = Path(directory) / "philosophy.ttl"
        snapshot.write_bytes((graph / snapshot.name).read_bytes())
        river("shacl", "--input", snapshot, "--shapes", graph / "philosophy.shacl.ttl")
        result = river("rdf-query", "--input", snapshot, "--query", graph / "philosophy.rq", "--engine", "oxigraph")
    rows = [{k: term["value"] for k, term in row.items() if term} for row in result["rows"]]
    if not rows:
        raise ValueError("철학 그래프에 조회할 주제가 없습니다.")
    revision = rows[0]["snapshot"]
    atlas = json.loads(git_blob(root, revision, "graph/research-atlas.json"))
    originals = {record["uid"]: record for record in atlas["source_artifacts"]}
    nodes = {node["uid"]: node for node in atlas["nodes"]}
    questions = {q["uid"]: q for q in atlas["open_questions"]}
    facets = {}
    for row in rows:
        if "reading" in row:
            facets[row["topic"]] = {"uid": row["topic"], "title": row["title"], "question": row["question"],
                                    "reading": row["reading"], "limit": row["limit"], "evidence": [],
                                    "atlas_nodes": [], "open_questions": [], "draws_on": [],
                                    "technical_records": [], "comparisons": []}
    if topic:
        uid = topic if topic in facets else "bhgman:philosophy:" + topic
        if uid not in facets:
            keys = ", ".join(key.rsplit(":", 1)[-1] for key in facets)
            raise ValueError(f"알 수 없는 주제 {topic}. 조회 가능 주제: {keys}")
        facets = {uid: facets[uid]}
    sources = {}
    for row in rows:
        if row["topic"] not in facets:
            continue
        facet = facets[row["topic"]]
        if "source" in row:
            uid = row["source"]
            if uid not in sources:
                sources[uid] = source_record(root, revision, row, originals)
            facet["evidence"].append(uid)
        elif "focus" in row:
            node = nodes[row["focus"]]
            keys = ("uid", "label", "authority", "reading_status", "qualified_participants")
            facet["atlas_nodes"].append({k: node[k] for k in keys if k in node})
        elif "open" in row:
            facet["open_questions"].append(questions[row["open"]])
        elif "related" in row:
            facet["draws_on"].append(row["related"])
        elif "model" in row:
            facet["technical_records"].append(row["model"])
        elif "claim" in row:
            facet.setdefault("claims", []).append({
                "uid": row["claim"], "subject": row["subject"], "predicate": row["predicate"], "object": row["object"],
                "description": row["description"], "authority": row["claimAuthority"], "source": row["claimSource"],
            })
        elif "example" in row:
            facet.setdefault("examples", []).append({
                "uid": row["example"], "scope": "ILLUSTRATIVE_ONLY", "link_concept": row["linkConcept"],
                "meaning": row["meaning"], "decision": row["exampleDecision"], "reason": row["reason"],
                "requirement": {"uid": row["requirement"], "program": row["program"], "judge": row["judge"],
                                "product": row["product"], "revision": row["requiredRevision"],
                                "tool": row["requiredTool"], "allowed_failures": int(row["allowedFailures"])},
                "observation": {"uid": row["observation"], "executor": row["executor"], "observer": row["observer"],
                                "field": row["field"], "run": row["run"], "product": row["observedProduct"],
                                "revision": row["observedRevision"], "tool": row["tool"], "failed": int(row["failed"])},
            })
        elif "work" in row:
            keys = ("comparison", "relation", "basis", "boundary", "work", "workTitle", "workKind",
                    "by", "url", "locator", "year", "revision", "version", "license")
            facet["comparisons"].append({k: row[k] for k in keys if k in row})
    return {"authority": rows[0]["authority"], "source_revision": revision,
            "topics": list(facets.values()), "sources": sources}


def main(argv):
    parser = argparse.ArgumentParser(description="비행기맨 철학의 원문·독해·비교 자료를 조회한다.")
    parser.add_argument("--topic", metavar="KEY", help="예: voice, cover, gyro")
    args = parser.parse_args(argv)
    try:
        print(json.dumps(read_map(args.topic), indent=2, ensure_ascii=False))
    except (KeyError, ValueError, OSError, subprocess.SubprocessError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0
