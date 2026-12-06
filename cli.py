#!/usr/bin/env python3
"""Read apostle identity, validate local declarations and query research catalogs."""
import hashlib
import json
from pathlib import Path
import re
import sys
import subprocess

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
    from scripts.harness_catalog import catalog
    return catalog(argv)


def trinity(atlas):
    nodes = {node["uid"]: node for node in atlas["nodes"]}
    answers = {q["uid"]: q["answer_uid"] for q in atlas["competency_queries"]}
    topic = nodes[answers["bhgman:cq:trinity-at-work"]]
    homes = {e["source"]: nodes[e["target"]] for e in atlas["edges"] if e["type"] == "RESEARCHED_IN"}
    applications = {e["source"]: nodes[e["target"]] for e in atlas["edges"] if e["type"] == "APPLIED_IN"}
    pins = topic.get("owner_declarations", {})
    persons = []
    for participant in topic["qualified_participants"]:
        uid = participant["person_uid"]
        person = nodes[uid]
        persons.append({
            "uid": uid, "label": person["label"], "stated_as": person["stated_as"],
            "research_summary": participant["role"], "research_topic": homes[uid]["topic_uid"],
            "application_named_by_user": applications[uid]["name_expansion"],
            "owner_declaration": pins.get(uid),
        })
    for person in persons:
        linked = [nodes[e["target"]] for e in atlas["edges"] if e["type"] == "HAS_TOOL_SURFACE" and e["source"] == person["uid"]]
        if linked:
            person["tool_surfaces"] = [{key: surface[key] for key in ("uid", "external_uid", "label", "operations", "implementation")}
                                       for surface in linked]
    source_paths = {s["uid"]: s["local_path"] for s in atlas["source_artifacts"]}
    result = {
        "persona": nodes[topic["subject_uid"]]["stable_entity_uid"], "definition": topic["text"],
        "persons": persons, "summary_authority": topic["authority"],
        "user_sources": [source_paths[uid] for uid in topic["sources"]], "research": topic["research"],
    }
    if "bhgman:cq:domain-knowledge-owner" in answers:
        result["domain_knowledge_owner"] = answers["bhgman:cq:domain-knowledge-owner"]
    return result


def main():
    if sys.argv[1:2] == ["philosophy"]:
        from scripts.philosophy import main as philosophy
        return philosophy(sys.argv[2:])
    if sys.argv[1:2] == ["trinity"] and len(sys.argv) > 2:
        from scripts.trinity_sources import main as trinity_sources
        try:
            value = trinity_sources(sys.argv[2:])
            print(json.dumps(value, ensure_ascii=False, indent=2))
            return 1 if sys.argv[2] == "run" and value["state"] == "HOLD" else 0
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
            print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
            return 1
    if sys.argv[1:2] and sys.argv[1] in {"territory", "loop-run", "commit-check"}:
        from scripts.agent_os import main as agent_os
        return agent_os(sys.argv[1:])
    if sys.argv[1:2] in (["harness-tools"], ["harness-run"]):
        from scripts.harness_catalog import run_task
        try:
            command = harness_tools if sys.argv[1] == "harness-tools" else run_task
            print(json.dumps(command(sys.argv[2:]), ensure_ascii=False, indent=2))
            return 0
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
            print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
            return 1
    command = sys.argv[1] if len(sys.argv) == 2 else ""
    if command not in {"identity", "show", "check", "trinity"}:
        raise SystemExit("usage: cli.py identity|show|check|trinity|philosophy|harness-tools|harness-run|territory|loop-run|commit-check")
    try:
        raw = (ROOT / "APOSTLE_MODULE.json").read_bytes()
        data = json.loads(raw)
        if command == "check":
            problems = errors(data) + ["Missing file: " + path for path in REQUIRED if not (ROOT / path).is_file()]
            value = {"ok": not problems, "errors": problems, "schema": data.get("schema"),
                     "identity": data.get("identity"), "manifest_sha256": hashlib.sha256(raw).hexdigest(),
                     "pin_verification": "PIN_METADATA_ONLY"}
        elif command == "trinity":
            atlas = json.loads((ROOT / data["research_atlas"]["path"]).read_text(encoding="utf-8"))
            value = trinity(atlas)
        else:
            value = data["identity"] if command == "identity" else data
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 1
    print(json.dumps(value, ensure_ascii=False, sort_keys=command != "trinity", indent=2 if command == "trinity" else None))
    return 0 if command != "check" or value["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
