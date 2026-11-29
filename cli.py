#!/usr/bin/env python3
"""Read apostle identity, validate local declarations and query research catalogs."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
REQUIRED = ("README.md", "AGENTS.md", "docs/WHAT_IS.md", "docs/HOW_TO.md", "APOSTLE_MODULE.json")


def errors(data):
    problems = []
    if not isinstance(data, dict) or data.get("schema") != "apostle-module/1":
        return ["Unsupported manifest schema"]
    identity = data.get("identity", {})
    position = identity.get("position")
    if type(position) is not int or not 1 <= position <= 12:
        problems.append("Position must be an integer from 1 to 12")
    elif identity.get("slot_uid") != f"metahumotonic:apostle-slot:{position:02d}":
        problems.append("Slot UID must match position")
    if not isinstance(identity.get("korean_name"), str) or not identity["korean_name"].strip():
        problems.append("Korean name is required")
    pending = identity.get("selection_state") == "CONFLICT_PENDING"
    if pending:
        if identity.get("stable_entity_uid") is not None or identity.get("english_name") is not None:
            problems.append("Pending slot cannot select a persona or English name")
        if not data.get("candidates") or data.get("repository_role", {}).get("state") != "SLOT_WORKSPACE":
            problems.append("Pending slot needs candidates and a neutral workspace role")
    elif any(not isinstance(identity.get(key), str) or not identity[key].strip()
             for key in ("stable_entity_uid", "english_name")):
        problems.append("Selected identity needs an entity UID and English name")
    pins = data.get("source_pins")
    if not isinstance(pins, list) or not pins:
        problems.append("Source pins are required")
    else:
        for pin in pins:
            if not isinstance(pin, dict):
                problems.append("Invalid source pin")
                continue
            snapshot, original = pin.get("dashboard_snapshot", {}), pin.get("original_source", {})
            if not isinstance(snapshot, dict) or not isinstance(original, dict):
                problems.append("Source and snapshot locators are required")
                continue
            digest, revision = snapshot.get("sha256"), original.get("revision")
            if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
                problems.append("Snapshot SHA-256 is invalid")
            if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}", revision):
                problems.append("Original source Git revision is invalid")
            if any(not isinstance(original.get(key), str) or not original[key] for key in ("owner", "repository", "path")):
                problems.append("Original source locator is incomplete")
    role = data.get("runtime_role", {})
    if role.get("state") == "UNASSIGNED":
        if role.get("authority") != "UNASSIGNED" or role.get("label") is not None:
            problems.append("Unassigned role cannot claim an assignment")
    elif role.get("state") == "USER_ASSIGNED":
        if pending or role.get("authority") != "USER_PRIMARY" or not isinstance(role.get("label"), str) or not role["label"].strip():
            problems.append("Assigned role needs a selected identity and user authority")
    else:
        problems.append("Unknown runtime role state")
    return problems


def harness_tools(argv):
    from scripts.check_atlas import ATLAS, HARNESS_CQ, git_blob, harness_home, verify_research_home

    parser = argparse.ArgumentParser(prog="cli.py harness-tools", description="Query the registered harness research catalog")
    parser.add_argument("--flow-repo", type=Path, default=ROOT.parent / "THE_GREAT_FLOW")
    parser.add_argument("--harness-repo", type=Path, help="override the research checkout location")
    args = parser.parse_args(argv)
    atlas = json.loads(ATLAS.read_bytes())
    nodes = {node["uid"]: node for node in atlas["nodes"]}
    question = next((q for q in atlas["competency_queries"] if q["uid"] == HARNESS_CQ), None)
    module = harness_home(nodes, atlas["edges"], question)
    repo, revision = verify_research_home(module, args.flow_repo, args.harness_repo)
    # Query the registered Git bytes even when the checkout has other edits.
    with tempfile.TemporaryDirectory() as directory:
        graph = Path(directory) / "evidence.ttl"
        query = Path(directory) / "tools.rq"
        graph.write_bytes(git_blob(repo, revision, module["tool_catalog"]["graph"]))
        query.write_bytes(git_blob(repo, revision, module["tool_catalog"]["query"]))
        result = subprocess.run(
            ["river-graph", "rdf-query", "--input", str(graph), "--query", str(query), "--engine", "oxigraph"],
            capture_output=True, text=True, timeout=45,
        )
    if result.returncode:
        raise ValueError("river-graph query failed: " + (result.stderr or result.stdout).strip())
    tools = {}
    for row in json.loads(result.stdout)["rows"]:
        uid = row["tool"]["value"]
        executed = row["executed"]["value"]
        if executed not in ("true", "false"):
            raise ValueError("invalid execution flag in the harness catalog")
        tool = tools.setdefault(uid, {"uid": uid, "name": row["name"]["value"], "code": row["code"]["value"],
                                      "used_in_study": executed == "true", "findings": []})
        tool["findings"].append({"finding": row["finding"]["value"], "document": row["document"]["value"]})
    if not tools:
        raise ValueError("empty harness catalog at the registered revision")
    return {"topic_uid": module["topic_uid"], "module_uid": module["module_uid"],
            "module_path": str(repo.resolve()), "revision": revision, "tools": list(tools.values())}


def main():
    if sys.argv[1:2] == ["harness-tools"]:
        try:
            print(json.dumps(harness_tools(sys.argv[2:]), ensure_ascii=False, indent=2))
            return 0
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
            print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
            return 1
    command = sys.argv[1] if len(sys.argv) == 2 else ""
    if command not in {"identity", "show", "check"}:
        raise SystemExit("usage: cli.py identity|show|check|harness-tools")
    try:
        raw = (ROOT / "APOSTLE_MODULE.json").read_bytes()
        data = json.loads(raw)
        if command == "check":
            problems = errors(data) + ["Missing file: " + path for path in REQUIRED if not (ROOT / path).is_file()]
            value = {"ok": not problems, "errors": problems, "schema": data.get("schema"),
                     "identity": data.get("identity"), "manifest_sha256": hashlib.sha256(raw).hexdigest(),
                     "pin_verification": "PIN_METADATA_ONLY"}
        else:
            value = data["identity"] if command == "identity" else data
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 1
    print(json.dumps(value, ensure_ascii=False, sort_keys=True))
    return 0 if command != "check" or value["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
