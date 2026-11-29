#!/usr/bin/env python3
"""Validate the repository-local BHGMAN source-navigation atlas."""
from __future__ import annotations
import argparse, copy, hashlib, json, re, sys
import subprocess
from datetime import date
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
ATLAS = ROOT / "graph" / "research-atlas.json"
SHA256 = re.compile(r"[0-9a-f]{64}\Z")
REVISION = re.compile(r"[0-9a-f]{40}\Z")
SCOPE = "Repository-local reading map; not a shared-KG write or runtime declaration."
HARNESS_CQ = "bhgman:cq:harness-tools"

def fail(msg): raise ValueError(msg)
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def git_blob(repo, revision, path):
    repo = Path(repo).resolve()
    command = ["git", "--no-replace-objects", "--no-lazy-fetch", "-c",
               f"safe.directory={repo}", "-C", str(repo), "cat-file", "blob", f"{revision}:{path}"]
    try:
        result = subprocess.run(command, capture_output=True, check=True, timeout=10)
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError(f"cannot read committed {path} at {revision} in {repo}") from exc
    return result.stdout


def verify_research_home(module, flow_repo, module_repo):
    """Resolve the active owner binding and verify the historical manifest bytes."""
    if module["owner_repository"] != "gj3447/the-great-flow" or module["manifest_path"] != "RESEARCH_MODULE.json":
        fail("unexpected research registry owner or manifest path")
    registry = json.loads(git_blob(flow_repo, "HEAD", "graph/research-modules.json"))
    bindings = [b for b in registry["bindings"]
                if b["topic_uid"] == module["topic_uid"] and b["kind"] == module["kind"]]
    active = [b for b in bindings if b["status"] == "ACTIVE"]
    if len(active) != 1 or active[0]["module_uid"] != module["module_uid"]:
        fail("research module UID does not match the active owner binding")
    if not any(b["module_uid"] == module["module_uid"] and b["head"] == module["manifest_revision"]
               and b["manifest_sha256"] == module["manifest_sha256"] for b in bindings):
        fail("research module revision or digest does not match a registered observation")
    if "development_revision" in module and not any(
        b["module_uid"] == module["module_uid"] and b["head"] == module["development_revision"] for b in bindings
    ):
        fail("development release is not a registered revision of the selected module")
    repo = module_repo or active[0]["path"]
    for revision, expected_hash in {(module["manifest_revision"], module["manifest_sha256"]),
                                    (active[0]["head"], active[0]["manifest_sha256"])}:
        raw = git_blob(repo, revision, module["manifest_path"])
        if hashlib.sha256(raw).hexdigest() != expected_hash:
            fail("committed research manifest digest mismatch")
        manifest = json.loads(raw)
        if (manifest["schema"], manifest["uid"], manifest["kind"]) != (
                "research-module/1", module["module_uid"], module["kind"]):
            fail("committed research manifest identity mismatch")
    return Path(repo), active[0]["head"]


def harness_home(nodes, edges, query):
    pin = "source:user:harness-research-home"
    if not query or query.get("source_pins") != [pin]:
        fail("missing harness tool catalog question or source")
    home = nodes.get(query.get("answer_uid"), {})
    links = [e for e in edges if e["type"] == "STUDIED_IN" and e["target"] == home.get("uid")]
    if (home.get("type"), home.get("topic_uid"), home.get("kind")) != (
            "ResearchModule", "research:topic:harness-engineering", "HOW_TO"):
        fail("harness catalog question must resolve to the dedicated HOW_TO home")
    if not REVISION.fullmatch(home.get("manifest_revision", "")) or not SHA256.fullmatch(home.get("manifest_sha256", "")):
        fail("harness module manifest lacks a revision or digest")
    if len(links) != 1 or links[0]["source"] != "bhgman:discipline:harness-engineering":
        fail("harness discipline does not lead to its dedicated home")
    if any(record.get("sources") != [pin] or record.get("authority") != "SECONDARY_AI"
           for record in (home, links[0])):
        fail("harness research home attribution mismatch")
    expected = {"graph": "graph/evidence.ttl", "query": "graph/tools.rq"}
    if "development_revision" in home:
        if not REVISION.fullmatch(home["development_revision"]):
            fail("invalid development release revision")
        expected["development_query"] = "graph/dev-tasks.rq"
    if home.get("tool_catalog") != expected:
        fail("invalid harness tool catalog paths")
    return home

def local_file(root, value):
    if not isinstance(value, str): fail("source artifact path is not a string")
    rel = PurePosixPath(value)
    if rel.is_absolute() or ".." in rel.parts or str(rel) in {"", "."}: fail("unsafe source artifact path: " + value)
    path = root.joinpath(*rel.parts)
    for parent in (path, *path.parents):
        if parent == root.parent: break
        if parent.is_symlink(): fail("symlinked source artifact component: " + value)
    try: path.resolve(strict=True).relative_to(root.resolve(strict=True))
    except (OSError, ValueError) as exc: raise ValueError("source artifact escapes repository: " + value) from exc
    if not path.is_file() or path.is_symlink(): fail("missing source artifact: " + value)
    return path

def check_agent_os_definition(atlas, nodes, query, paths):
    pin = "source:user:agent-os-definition"
    artifact = next((item for item in atlas["source_artifacts"] if item["uid"] == pin), {})
    if artifact.get("source_kind") != "USER_MESSAGE" or not query or query["source_pins"] != [pin]:
        fail("agent OS query must cite the user's definition")

    definition = nodes[query["answer_uid"]]
    if definition["type"] != "SystemDefinition" or definition.get("system_type") != "agent os":
        fail("agent OS query returned the wrong definition")
    incoming = [edge for edge in atlas["edges"] if edge["type"] == "HAS_SYSTEM_DEFINITION"
                and edge["target"] == definition["uid"]]
    if [edge["source"] for edge in incoming] != ["bhgman:persona:airplane-man"]:
        fail("agent OS definition must belong to the existing persona")
    outgoing = [edge for edge in atlas["edges"] if edge["type"] == "HAS_OPERATING_BASIS"
                and edge["source"] == definition["uid"]]
    bases = [nodes[edge["target"]] for edge in outgoing]
    if sorted((basis["uid"], basis["label"]) for basis in bases) != [
        ("bhgman:basis:orbital-motion-cloud", "입체운행구름"),
        ("bhgman:basis:the-great-flow", "인역강"),
    ]:
        fail("agent OS query must return both named operating bases once")
    for record in [definition, *incoming, *outgoing, *bases]:
        if record["sources"] != [pin] or record["authority"] != "SECONDARY_AI":
            fail("agent OS graph must trace its interpretation to the user's statement")
    statement = paths[pin].read_text(encoding="utf-8")
    terms = ["비행기맨", definition["system_type"]] + [basis["label"] for basis in bases]
    if any(term not in statement for term in terms):
        fail("agent OS terms missing from the source statement")

def check_core_engineering(atlas, nodes, query, paths):
    pin = "source:user:core-engineering"
    if not query or query["source_pins"] != [pin]:
        fail("missing core engineering research query or source")
    source = next(item for item in atlas["source_artifacts"] if item["uid"] == pin)
    if source.get("source_kind") != "USER_MESSAGE":
        fail("core engineering requires the user message")
    module = nodes[query["answer_uid"]]
    if (module["type"], module.get("kind"), module.get("topic_uid")) != (
        "ResearchModule", "HOW_TO", "research:topic:bhgman-agent-os"
    ) or not module.get("module_uid", "").startswith("research:module:"):
        fail("wrong core engineering research home")
    if not REVISION.fullmatch(module["manifest_revision"]) or not SHA256.fullmatch(module["manifest_sha256"]):
        fail("research module manifest lacks a revision or digest")

    core = [edge for edge in atlas["edges"] if edge["type"] == "HAS_CORE_DISCIPLINE"
            and edge["source"] == "bhgman:definition:agent-os"]
    disciplines = [nodes[edge["target"]] for edge in core]
    names = {"harness": "하네스", "loop": "루프", "graph": "그래프"}
    expected = {"bhgman:discipline:" + slug + "-engineering": name + " 엔지니어링" for slug, name in names.items()}
    if len(core) != len(expected) or {node["uid"]: node["label"] for node in disciplines} != expected:
        fail("core engineering must contain harness, loop and graph exactly once")
    statement = paths[pin].read_text(encoding="utf-8")
    if any(word not in statement for word in [*names.values(), "인역강", "비행기맨의 핵심"]):
        fail("core engineering terms missing from the user message")
    links = [edge for edge in atlas["edges"] if edge["type"] == "STUDIED_IN" and edge["target"] == module["uid"]]
    if sorted(edge["source"] for edge in links) != sorted(expected):
        fail("research home must be reachable from all three core disciplines")
    for record in [*core, *disciplines, *links, module]:
        if record["authority"] != "SECONDARY_AI" or record["sources"] != [pin]:
            fail("core engineering attribution or source mismatch")

def validate(root, atlas, *, flow_repo=None, module_repo=None, harness_repo=None, atlas_only=False):
    schema = atlas.get("schema")
    if schema not in {"bhgman-research-atlas/1", "bhgman-research-atlas/2", "bhgman-research-atlas/3", "bhgman-research-atlas/4"} or atlas.get("scope") != SCOPE:
        fail("schema or source-navigation scope invalid")
    contracts = {x.get("type"): x for x in atlas.get("predicate_contracts", [])}
    if len(contracts) != len(atlas.get("predicate_contracts", [])): fail("duplicate predicate contract")
    for x in contracts.values():
        if set(x) != {"type","domain","range","direction","cardinality","meaning"} or x["direction"] != "source_to_target" or not x["meaning"]: fail("invalid predicate contract")
    ids, paths = set(), {}
    common = {"uid", "local_path", "sha256", "bytes", "artifact_authority", "content_authority"}
    git_fields = {"original_repository", "original_revision", "original_path"}
    for x in atlas.get("source_artifacts", []):
        message = schema != "bhgman-research-atlas/1" and x.get("source_kind") == "USER_MESSAGE"
        req = common | ({"source_kind", "recorded_on"} if message else git_fields)
        if set(x) != req or not isinstance(x["uid"], str) or x["uid"] in ids: fail("invalid or duplicate source artifact")
        ids.add(x["uid"]); path = local_file(root, x["local_path"]); paths[x["uid"]] = path
        if not SHA256.fullmatch(x["sha256"]) or digest(path) != x["sha256"]: fail("source digest mismatch: " + x["local_path"])
        if x["bytes"] is not None and (not isinstance(x["bytes"], int) or x["bytes"] != path.stat().st_size): fail("source byte mismatch: " + x["local_path"])
        if message:
            date.fromisoformat(x["recorded_on"])
            authority = (x["artifact_authority"], x["content_authority"])
            if authority != ("SOURCE_DOCUMENT", "USER_PRIMARY") or x["bytes"] is None:
                fail("user message requires original bytes and user authority")
        elif not REVISION.fullmatch(x["original_revision"]): fail("invalid source revision")
        if x["artifact_authority"] not in {"SOURCE_DOCUMENT","SECONDARY_AI"} or x["content_authority"] not in {"USER_PRIMARY","UNSPECIFIED","SECONDARY_AI"}: fail("invalid source authority")
    manifest = json.loads((root / "APOSTLE_CONTENT.json").read_text(encoding="utf-8"))
    manifest_docs = {x["repository_path"]: x for x in manifest.get("documents", [])}
    for x in atlas["source_artifacts"]:
        doc = manifest_docs.get(x["local_path"])
        if not doc: continue  # Atlas-only guides and historical navigation pins are separately versioned.
        expected = {"original_repository": doc.get("source_repository"), "original_revision": doc.get("source_revision"), "original_path": doc.get("source_path"), "sha256": doc.get("sha256"), "bytes": doc.get("bytes"), "artifact_authority": doc.get("authority")}
        if any(x[key] != value for key, value in expected.items()): fail("source artifact disagrees with APOSTLE_CONTENT: " + x["local_path"])
        declared_content_authority = doc.get("content_authority", "UNSPECIFIED")
        if x["content_authority"] != declared_content_authority: fail("source content authority disagrees with APOSTLE_CONTENT: " + x["local_path"])
    nodes = {x.get("uid"): x for x in atlas.get("nodes", [])}
    if not nodes or len(nodes) != len(atlas.get("nodes", [])): fail("invalid node UIDs")
    for uid, x in nodes.items():
        if not isinstance(uid, str) or not uid.startswith("bhgman:") or not x.get("type") or not x.get("label"): fail("invalid local node")
        if any(pin not in ids for pin in x.get("sources", [])): fail("node references missing source")
        if x.get("type") == "ExternalKGRecord":
            required = {"external_uid", "authority", "state", "observation_scope", "observed_at", "query", "returned_authority"}
            if not required.issubset(x) or x["observation_scope"] != "READ_ONLY_LOOKUP_NOT_SNAPSHOT" or x["state"] != "READ_ONLY_REFERENCE": fail("external KG reference lacks read-only observation metadata")
            if x["authority"] != x["returned_authority"] or not x["external_uid"] or not x["query"]: fail("external KG reference authority/query mismatch")
    persona = nodes.get("bhgman:persona:airplane-man")
    if not persona or persona.get("stable_entity_uid") != "sym:Character:비행기맨": fail("persona stable entity UID missing")
    vertical = nodes.get("bhgman:topic:vertical-axis-4-8-10")
    wanted = [("#4 비행기맨","apex"),("#8 OM","substrate"),("#10 깊바존","end")]
    if not vertical or [(x.get("source_designator"),x.get("role")) for x in vertical.get("qualified_participants", [])] != wanted: fail("vertical-axis participants incomplete")
    edgeids = set()
    for x in atlas.get("edges", []):
        if not x.get("uid","").startswith("bhgman:") or x["uid"] in edgeids: fail("invalid edge UID")
        edgeids.add(x["uid"]); contract = contracts.get(x.get("type")); source, target = nodes.get(x.get("source")), nodes.get(x.get("target"))
        if not contract or not source or not target: fail("edge endpoint or predicate missing")
        if source["type"] != contract["domain"] or target["type"] != contract["range"]: fail("edge violates predicate domain/range")
        if not isinstance(x.get("sources"), list) or not x["sources"] or any(pin not in ids for pin in x["sources"]): fail("edge lacks valid source pins")
        if x.get("authority") not in {"SOURCE_DOCUMENT","SECONDARY_AI"}: fail("edge authority invalid")
        if x["type"] == "REFERENCES" and x["authority"] != "SECONDARY_AI": fail("reading-map references must be SECONDARY_AI")
    claimids = set()
    for x in atlas.get("claims", []):
        if set(x) != {"uid","authority","status","text","source_quote","source_pins"} or not x["uid"].startswith("bhgman:") or x["uid"] in claimids: fail("invalid claim")
        claimids.add(x["uid"])
        if x["authority"] != "SECONDARY_AI" or not x["status"] or not x["text"] or not x["source_quote"]: fail("claim lacks secondary boundary")
        if not x["source_pins"] or any(pin not in ids for pin in x["source_pins"]): fail("claim source pins invalid")
        if not any(x["source_quote"] in paths[pin].read_text(encoding="utf-8") for pin in x["source_pins"]): fail("claim quote absent from pinned source")
    for x in atlas.get("open_questions", []):
        if not x.get("uid","").startswith("bhgman:open:") or x.get("state") not in {"NOT_ASSERTED","SOURCE_NOT_PRESENT_IN_THIS_REPOSITORY"}: fail("invalid open question")
        if not x.get("sources") or any(pin not in ids for pin in x["sources"]): fail("open question source pins invalid")
    cqs = {x.get("uid"):x for x in atlas.get("competency_queries", [])}
    if len(cqs) < 3 or len(cqs) != len(atlas.get("competency_queries", [])): fail("need three unique competency queries")
    for x in cqs.values():
        answer, pins = nodes.get(x.get("answer_uid")), x.get("source_pins")
        if not x.get("uid","").startswith("bhgman:cq:") or not answer or not isinstance(pins,list) or not pins: fail("invalid competency query")
        if any(pin not in ids for pin in pins) or not set(pins).intersection(answer.get("sources", [])): fail("CQ answer lacks matching source evidence")
    if schema != "bhgman-research-atlas/1":
        check_agent_os_definition(atlas, nodes, cqs.get("bhgman:cq:agent-os-definition"), paths)
    if schema in {"bhgman-research-atlas/3", "bhgman-research-atlas/4"}:
        check_core_engineering(atlas, nodes, cqs.get("bhgman:cq:core-engineering-research"), paths)
        if not atlas_only:
            query = cqs["bhgman:cq:core-engineering-research"]
            verify_research_home(nodes[query["answer_uid"]], flow_repo or root.parent / "THE_GREAT_FLOW", module_repo)
    elif any(node["type"] == "ResearchModule" for node in nodes.values()):
        fail("research home requires atlas schema 3")
    if schema == "bhgman-research-atlas/4":
        home = harness_home(nodes, atlas["edges"], cqs.get(HARNESS_CQ))
        if not atlas_only:
            repo, head = verify_research_home(home, flow_repo or root.parent / "THE_GREAT_FLOW", harness_repo)
            for key, path in home["tool_catalog"].items():
                version = home["development_revision"] if key == "development_query" else head
                if not git_blob(repo, version, path):
                    fail("empty harness catalog resource: " + path)

def self_test(**options):
    good = json.loads(ATLAS.read_text(encoding="utf-8")); validate(ROOT, good, **options)
    forged = copy.deepcopy(good); forged["claims"][0]["source_quote"] = "__forged_quote__"
    endpoint = copy.deepcopy(good); endpoint["edges"][0]["target"] = "bhgman:persona:airplane-man"
    escaped = copy.deepcopy(good); escaped["source_artifacts"][0]["local_path"] = "../../etc/passwd"
    missing_basis = copy.deepcopy(good)
    missing_basis["edges"] = [edge for edge in missing_basis["edges"]
                              if edge["uid"] != "bhgman:edge:agent-os-basis-the-great-flow"]
    wrong_source = copy.deepcopy(good)
    definition_edge = next(edge for edge in wrong_source["edges"] if edge["type"] == "HAS_SYSTEM_DEFINITION")
    definition_edge["sources"] = ["source:user:unification"]
    promoted = copy.deepcopy(good)
    definition = next(node for node in promoted["nodes"] if node["uid"] == "bhgman:definition:agent-os")
    definition["authority"] = "USER_PRIMARY"
    broken_home = copy.deepcopy(good)
    broken_home["edges"] = [edge for edge in broken_home["edges"] if edge["uid"] != "bhgman:edge:loop-agent-os-research"]
    mistaken_source = copy.deepcopy(good)
    next(edge for edge in mistaken_source["edges"] if edge["type"] == "HAS_CORE_DISCIPLINE")["sources"] = ["source:user:agent-os-definition"]
    wrong_harness = copy.deepcopy(good)
    next(q for q in wrong_harness["competency_queries"] if q["uid"] == HARNESS_CQ)["answer_uid"] = "bhgman:research:agent-os"
    missing_link = copy.deepcopy(good)
    missing_link["edges"] = [e for e in missing_link["edges"] if e["uid"] != "bhgman:edge:harness-dedicated-research"]
    for bad in (forged, endpoint, escaped, missing_basis, wrong_source, promoted, broken_home, mistaken_source, wrong_harness, missing_link):
        try: validate(ROOT, bad, **options)
        except ValueError: continue
        fail("counterexample unexpectedly passed")
    if not options.get("atlas_only"):
        for field, incorrect in (
            ("module_uid", "research:module:00000000-0000-0000-0000-000000000000"),
            ("manifest_revision", "0" * 40), ("manifest_sha256", "0" * 64),
            ("manifest_path", "missing.json"),
        ):
            bad = copy.deepcopy(good)
            next(n for n in bad["nodes"] if n["type"] == "ResearchModule")[field] = incorrect
            try: validate(ROOT, bad, **options)
            except ValueError: continue
            fail(f"unverified research home field accepted: {field}")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--flow-repo", type=Path, help="THE_GREAT_FLOW checkout (default: sibling)")
    parser.add_argument("--module-repo", type=Path, help="agent OS research checkout (default: active registry path)")
    parser.add_argument("--harness-repo", type=Path, help="harness research checkout (default: active registry path)")
    parser.add_argument("--atlas-only", action="store_true", help="only check local atlas structure and sources")
    args = parser.parse_args()
    if args.atlas_only and (args.flow_repo or args.module_repo or args.harness_repo):
        parser.error("--atlas-only conflicts with external verification options")
    options = dict(flow_repo=args.flow_repo, module_repo=args.module_repo, harness_repo=args.harness_repo, atlas_only=args.atlas_only)
    atlas = json.loads(ATLAS.read_text(encoding="utf-8"))
    if args.self_test:
        self_test(**options)
    else:
        validate(ROOT, atlas, **options)
    home_state = "VERIFIED_GIT_BYTES" if not args.atlas_only and atlas["schema"] in {"bhgman-research-atlas/3", "bhgman-research-atlas/4"} else "NOT_CHECKED"
    print(f"research-atlas check: PASS (research_home={home_state})")
if __name__ == "__main__":
    try: main()
    except (OSError,ValueError,KeyError,TypeError,json.JSONDecodeError) as exc:
        print("research-atlas check: FAIL: "+str(exc),file=sys.stderr); sys.exit(1)
