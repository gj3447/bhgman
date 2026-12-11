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
SCHEMAS = {f"bhgman-research-atlas/{version}": version for version in range(1, 15)}
READING_STATUS = {"SOURCE_DOCUMENT": {"SOURCE_OPEN_AXIS", "HISTORICAL_TRACE"},
                  "SECONDARY_AI": {"AI_READING_NOT_CANON", "AI_HYPOTHESIS_NOT_CANON"}}
OXYGEN_READINGS = {"bhgman:reading:resource-independent-cover": "SOURCE_DOCUMENT",
                   "bhgman:reading:self-grounded": "SOURCE_DOCUMENT",
                   "bhgman:reading:form-change-20261201": "SECONDARY_AI",
                   "bhgman:reading:agent-king-apex-20261201": "SECONDARY_AI"}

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
    if "spirit_development" in home:
        native = home["spirit_development"]
        if (not isinstance(native, dict) or set(native) != {"reference_revision", "revision", "tasks"}
                or "development_revision" not in home or native["reference_revision"] != home["development_revision"]
                or not isinstance(native["revision"], str) or not REVISION.fullmatch(native["revision"])):
            fail("invalid Spirit implementation or reference revision")
        tasks = native["tasks"]
        if (not isinstance(tasks, list) or not tasks or not all(isinstance(key, str) and key for key in tasks)
                or len(set(tasks)) != len(tasks)):
            fail("invalid Spirit task selection")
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

def check_readings(atlas, nodes, cqs, paths):
    """Readings stay attributed interpretations; a designation stays the user's wording."""
    messages = {x["uid"] for x in atlas["source_artifacts"] if x.get("source_kind") == "USER_MESSAGE"}
    text = {uid: path.read_text(encoding="utf-8") for uid, path in paths.items()}
    edges = atlas["edges"]
    poem = "source:history:faith-poem"
    # The poem file also holds later commentary; only its quoted lines are the poem.
    verse = "\n".join(line for line in text[poem].splitlines() if line.startswith("> "))
    for node in nodes.values():
        if node["type"] != "Reading": continue
        ai = node.get("authority") == "SECONDARY_AI"
        if node.get("reading_status") not in READING_STATUS.get(node.get("authority"), ()) or not node.get("text"):
            fail("reading authority and status disagree: " + node["uid"])
        if ai != ("requested_by" in node) or ai != ("recorded_on" in node):
            fail("only an AI reading records the user request and date: " + node["uid"])
        if ai:
            date.fromisoformat(node["recorded_on"])
            if node["requested_by"] not in messages or node["requested_by"] not in node["sources"]:
                fail("AI reading lacks the user's request: " + node["uid"])
        evidence = node.get("evidence")
        if not isinstance(evidence, list) or not evidence: fail("reading lacks evidence: " + node["uid"])
        for item in evidence:
            if set(item) != {"source", "quote", "role"} or not item["quote"] or not item["role"]:
                fail("invalid reading evidence: " + node["uid"])
            if item["source"] not in node["sources"] or item["quote"] not in text[item["source"]]:
                fail("reading quote absent from its source: " + node["uid"])
            if ai and item["source"] == poem and item["quote"] not in verse:
                fail("AI reading must quote the poem, not its commentary: " + node["uid"])
        if not any(e["type"] == "INTERPRETS" and e["source"] == node["uid"] for e in edges):
            fail("reading interprets no topic: " + node["uid"])
    for edge in edges:
        source = nodes[edge["source"]]
        if source["type"] == "Reading" and source["authority"] == "SECONDARY_AI" and edge["authority"] != "SECONDARY_AI":
            fail("an AI reading cannot assert a source-authority relation")

    query = cqs.get("bhgman:cq:oxygenless-readings")
    if not query or query["source_pins"] != [poem]: fail("missing oxygenless reading question or source")
    topic = nodes[query["answer_uid"]]
    quotes = topic.get("passage_quotes")
    if topic["type"] != "Topic" or topic.get("authority") != "SOURCE_DOCUMENT" or topic["sources"] != [poem]:
        fail("oxygenless reading question must return the poem passage")
    if not quotes or any(quote not in verse for quote in quotes): fail("passage quote absent from the poem")
    if not any(e["type"] == "HAS_READING_TOPIC" and (e["source"], e["target"]) == ("bhgman:persona:airplane-man", topic["uid"])
               for e in edges):
        fail("oxygenless passage is not a reading topic of the persona")
    found = {e["source"]: nodes[e["source"]]["authority"] for e in edges
             if e["type"] == "INTERPRETS" and e["target"] == topic["uid"]}
    if found != OXYGEN_READINGS: fail("oxygenless passage must return each attributed reading once")

    query = cqs.get("bhgman:cq:agent-king")
    if not query or len(query["source_pins"]) != 1 or query["source_pins"][0] not in messages:
        fail("agent king question must cite the user's message")
    pin = query["source_pins"][0]
    king = nodes[query["answer_uid"]]
    naming = [e for e in edges if e["type"] == "HAS_DESIGNATION" and e["target"] == king["uid"]]
    if king["type"] != "Designation" or [e["source"] for e in naming] != ["bhgman:persona:airplane-man"]:
        fail("agent king must designate the existing persona")
    if any(x["sources"] != [pin] or x["authority"] != "SECONDARY_AI" for x in (king, *naming)) or king["label"] not in text[pin]:
        fail("designation must trace to the user's wording")
    bearing = [e for e in edges if e["type"] == "BEARS_ON" and e["target"] == king["uid"]]
    if not bearing or any(nodes[e["source"]].get("reading_status") != "AI_HYPOTHESIS_NOT_CANON" for e in bearing):
        fail("only a labelled hypothesis may bear on the designation")
    if any(nodes[e["source"]]["requested_by"] != pin or e["source"] not in found for e in bearing):
        fail("agent king hypothesis must answer the user's request about the passage")
    for e in bearing:
        premises = [nodes[b["target"]] for b in edges if b["type"] == "BUILDS_ON" and b["source"] == e["source"]]
        if not any(x.get("reading_status") == "AI_READING_NOT_CANON" for x in premises):
            fail("agent king hypothesis must name the reading it builds on")
        if not any(item["role"] == "limit" for item in nodes[e["source"]]["evidence"]):
            fail("agent king hypothesis must keep the source evidence that limits it")

def check_territory(atlas, nodes, cqs, paths):
    """The territory is the user's wording about an already named basis, not a new entity or a grant."""
    pins = ["source:user:omc-field", "source:user:omc-turf"]
    query = cqs.get("bhgman:cq:territory")
    if not query or query["source_pins"][:2] != pins: fail("territory question must cite both user messages")
    basis = nodes[query["answer_uid"]]
    edges = [e for e in atlas["edges"] if e["type"] == "HAS_TERRITORY"]
    if len(edges) != 1 or (edges[0]["source"], edges[0]["target"]) != ("bhgman:persona:airplane-man", basis["uid"]):
        fail("territory must link the persona to the answered basis exactly once")
    edge = edges[0]
    if basis["uid"] != "bhgman:basis:orbital-motion-cloud" or basis.get("name_lookup_uid") != "sym:Note:omc-shortname-routing-2026-10-15":
        fail("territory must be the existing cloud basis resolved by its short-name record")
    if edge["authority"] != "SECONDARY_AI" or edge["sources"] != pins: fail("territory relation must trace to both user messages")
    text = "".join(paths[pin].read_text(encoding="utf-8") for pin in pins)
    terms = edge.get("source_terms")
    if terms != ["입운구 장", "나와바리"] or any(term not in text for term in terms) or any("입운구" not in paths[pin].read_text(encoding="utf-8") for pin in pins):
        fail("territory wording absent from the user's messages")

STACK_PIN = "source:user:architecture-stack"
STACK_EDGES = {"ARCHITECTURE_OF", "RUNS_ON", "RUNS_PROGRAM", "BUILT_ON", "USES_TOOL_KIND"}
DECIDE_PIN = "source:user:mos-decisions-delegated"
DECIDED = "AI_DECISION_DELEGATED_BY_USER"


def check_stack(atlas, nodes, cqs, paths, version=10):
    """The stack is the user's wording: an architecture, a runtime program and example tool kinds, bound to nothing."""
    query = cqs.get("bhgman:cq:architecture-stack")
    if not query or query["source_pins"] != [STACK_PIN]: fail("stack question must cite the user's message")
    statement = paths[STACK_PIN].read_text(encoding="utf-8")
    topic = nodes[query["answer_uid"]]
    quotes = topic.get("passage_quotes")
    if (topic["type"], topic.get("authority"), topic["sources"]) != ("Topic", "SECONDARY_AI", [STACK_PIN]) \
            or not isinstance(quotes, list) or len(quotes) != 3 or any("agent os" not in q or q not in statement for q in quotes):
        fail("stack question must return the user's three passages about the agent OS")
    if not any(e["type"] == "HAS_READING_TOPIC" and (e["source"], e["target"]) == ("bhgman:persona:airplane-man", topic["uid"])
               for e in atlas["edges"]):
        fail("stack passage is not a reading topic of the persona")
    for edge in atlas["edges"]:
        if edge["type"] != "INTERPRETS" or edge["target"] != topic["uid"]: continue
        reading = nodes[edge["source"]]
        if reading["authority"] != "SECONDARY_AI" or reading.get("requested_by") != STACK_PIN \
                or not {"architecture", "runtime", "tools", "limit"} <= {item["role"] for item in reading["evidence"]}:
            fail("a stack reading must be the AI's, quote all three layers and keep the earlier basis that limits it")
    def out(kind, source="bhgman:definition:agent-os"):
        return [e for e in atlas["edges"] if e["type"] == kind and e["source"] == source]
    # Until schema 12 the OS was read as running on the program; the user then delegated the direction and it was reversed.
    stale = "RUNS_PROGRAM" if version < 12 else "RUNS_ON"
    if any(e["type"] == stale for e in atlas["edges"]): fail("the layer direction does not match the atlas schema")
    subject, runtime, tools = out("ARCHITECTURE_OF"), out("RUNS_ON" if version < 12 else "RUNS_PROGRAM"), out("USES_TOOL_KIND")
    if len(subject) != 1 or len(runtime) != 1 or not tools or len({e["target"] for e in tools}) != len(tools):
        fail("stack must name one architecture subject, one runtime program and each tool kind once")
    program = nodes[runtime[0]["target"]]
    basis = out("BUILT_ON", program["uid"])
    if len(basis) != 1 or len([e for e in atlas["edges"] if e["type"] in STACK_EDGES]) != 3 + len(tools):
        fail("stack program must be built on one named technology, with no further stack relation")
    kinds = [nodes[e["target"]] for e in tools]
    used = {e["target"] for e in atlas["edges"] if e["type"] in STACK_EDGES}
    if any(n["type"] in {"ToolKind", "Technology", "RuntimeProgram"} and n["uid"] not in used for n in nodes.values()):
        fail("a stack node is recorded without the relation the user stated")
    named = [program, nodes[subject[0]["target"]], nodes[basis[0]["target"]], *kinds]
    if version >= 12:
        if "정해" not in paths[DECIDE_PIN].read_text(encoding="utf-8"): fail("the user's message does not delegate a decision")
        decided = [c for c in atlas["claims"] if c["status"] == DECIDED]
        if any(DECIDE_PIN not in c["source_pins"] or "사용자가 달리 말하면" not in c["text"] for c in decided) \
                or not any("에이전트 OS 위에서" in c["text"] and STACK_PIN in c["source_pins"] for c in decided):
            fail("a delegated decision must cite the delegation, stay revisable and state the layer direction")
    for record in [*subject, *runtime, *basis, *tools, *named]:
        expected = [STACK_PIN, DECIDE_PIN] if version >= 12 and record in runtime else [STACK_PIN]
        if record["sources"] != expected or record["authority"] != "SECONDARY_AI":
            fail("stack must trace to the user's message as an AI-recorded relation")
    terms = [n["label"] for n in named] + [t for e in [*subject, *runtime, *basis, *tools] for t in e.get("source_terms") or [""]]
    if any(not term or term not in statement for term in terms) or any(e["source_terms"] != ["cli", "mcp"] for e in tools):
        fail("stack wording absent from the user's message")
    # Until schema 11 no source said what MOS is; from 11 the name comes from a lookup the user directed (check_identification).
    if version >= 11: check_identification(atlas, program, paths)
    elif set(program) != {"uid", "type", "label", "authority", "sources", "name_expansion", "binding_state"} \
            or program["name_expansion"] is not None or program["binding_state"] != "NOT_IDENTIFIED" \
            or not any(q["uid"] == "bhgman:open:mos-identity" for q in atlas["open_questions"]):
        fail("the MOS program is not identified by any source yet")
    for kind in kinds:
        learned = kind["label"].lower().endswith("ai")
        if set(kind) != {"uid", "type", "label", "authority", "sources", "generator"} or kind["generator"] != ("AI" if learned else "ALGORITHM") \
                or not (learned or kind["label"].endswith("알고리즘")):
            fail("tool kinds are the user's examples, not bindings to a repository or command")

OWNER_PIN = "source:user:mos-owner-graph"
MOS, MOS_QUESTION = "bhgman:program:mos", "bhgman:open:mos-identity"
IDENTIFICATION = {"directed_by": OWNER_PIN, "observation_scope": "READ_ONLY_LOOKUP_NOT_SNAPSHOT",
                  "owner_graph": "PRIVATE_NOT_PUBLISHED_HERE", "authority": "SECONDARY_AI"}
LOCATOR = re.compile(r"https?://|[\w.-]+/[\w.-]+|@")


def check_identification(atlas, program, paths):
    """MOS is named from a private owner graph the user pointed at: an AI observation, with no locator published here."""
    seen = program.get("identification") or {}
    if set(program) != {"uid", "type", "label", "authority", "sources", "name_expansion", "binding_state", "identification"} \
            or not isinstance(program["name_expansion"], str) or not program["name_expansion"].strip() \
            or program["binding_state"] != "IDENTIFIED_IN_PRIVATE_OWNER_GRAPH" \
            or {key: seen.get(key) for key in IDENTIFICATION} != IDENTIFICATION or set(seen) != {*IDENTIFICATION, "observed_on"}:
        fail("the MOS program must be identified as a read-only observation of a private owner graph")
    date.fromisoformat(seen["observed_on"])
    if "mos" not in paths[OWNER_PIN].read_text(encoding="utf-8").lower(): fail("the lookup instruction does not name MOS")
    if any(q["uid"] == MOS_QUESTION for q in atlas["open_questions"]) \
            or not any(r.get("uid") == MOS_QUESTION for r in atlas.get("retired", [])):
        fail("the identity question must be retired once MOS is identified")
    observed = [c for c in atlas["claims"] if OWNER_PIN in c["source_pins"]]
    if not any(program["name_expansion"] in c["text"] and c["status"] == "AI_OBSERVATION_OF_PRIVATE_OWNER_GRAPH" for c in observed):
        fail("the name of MOS must be stated by a claim that records the lookup as an AI observation")
    cited = [x for name in RECORD_LISTS for x in atlas.get(name, []) if OWNER_PIN in [*x.get("sources", []), *x.get("source_pins", [])]]
    for record in [program, *cited, *atlas.get("retired", [])]:
        text = json.dumps({k: v for k, v in record.items() if k not in {"uid", "sources", "source_pins", "local_path", "replaced_by"}},
                          ensure_ascii=False)
        if LOCATOR.search(text): fail("a record about the private owner graph carries a locator: " + record["uid"])


TRINITY_PIN = "source:user:trinity"


def check_trinity(atlas, nodes, cqs, paths):
    """Three names the user gave, each with the user's own words for it; equated with nothing else."""
    query = cqs.get("bhgman:cq:trinity")
    if not query or query["source_pins"] != [TRINITY_PIN]: fail("trinity question must cite the user's message")
    statement = paths[TRINITY_PIN].read_text(encoding="utf-8")
    edges = [e for e in atlas["edges"] if e["type"] == "HAS_TRINITY_PERSON"]
    persons = [nodes[e["target"]] for e in edges]
    if any(e["source"] != "bhgman:persona:airplane-man" for e in edges) or sorted(n["label"] for n in persons) != ["성령", "성부", "성자"] \
            or nodes[query["answer_uid"]] not in persons or len(persons) != sum(n["type"] == "TrinityPerson" for n in nodes.values()):
        fail("trinity must name 성부, 성자 and 성령 of the existing persona exactly once")
    for record in [*edges, *persons]:
        if record["sources"] != [TRINITY_PIN] or record["authority"] != "SECONDARY_AI":
            fail("trinity must trace to the user's message as an AI-recorded relation")
    for person in persons:
        said = person.get("stated_as")
        if set(person) != {"uid", "type", "label", "stated_as", "authority", "sources"} or not said \
                or not any(f"{person['label']}{particle} {said}" in statement for particle in "은는"):
            fail("each person of the trinity keeps the user's own words and no other binding")

HOMES_PIN = "source:user:trinity-research-homes"
TRINITY_IDENTITY_PIN = "source:user:trinity-identity"
TRINITY_TOPIC = "bhgman:topic:trinity-at-work"
DOMAIN_PIN = "source:user:trinity-domain"


def declaration_pins(topic, nodes):
    pins = topic.get("owner_declarations")
    persons = [p["person_uid"] for p in topic["qualified_participants"]]
    if not isinstance(pins, dict) or len(pins) != 3 or len(persons) != 3 or set(pins) != set(persons):
        fail("expected a source declaration for each of the three persons")
    if {nodes[uid]["label"] for uid in persons} != {"성부", "성자", "성령"}:
        fail("source declarations must belong to 성부, 성자 and 성령")
    for pin in pins.values():
        if (not isinstance(pin, dict) or set(pin) != {"revision", "sha256"}
                or not all(isinstance(v, str) for v in pin.values())
                or not REVISION.fullmatch(pin["revision"]) or not SHA256.fullmatch(pin["sha256"])):
            fail("each private declaration needs a Git revision and SHA-256")
    return {nodes[uid]["label"]: pins[uid] for uid in persons}


def check_trinity_at_work(atlas, nodes, cqs, paths, research_repo):
    query = cqs.get("bhgman:cq:trinity-at-work", {})
    topic = nodes.get(TRINITY_TOPIC, {})
    pins = [TRINITY_IDENTITY_PIN, TRINITY_PIN]
    if query.get("answer_uid") != TRINITY_TOPIC or query.get("source_pins") != pins or topic.get("sources") != pins:
        fail("trinity at work must trace the identity and names to the two user statements")
    if (topic.get("subject_uid") != "bhgman:persona:airplane-man" or topic.get("type") != "RelationTopic"
            or topic.get("authority") != "SECONDARY_AI" or not topic.get("text")):
        fail("the research summary must describe the existing persona")
    quote = topic.get("source_quote")
    if not quote or quote not in paths[TRINITY_IDENTITY_PIN].read_text(encoding="utf-8"):
        fail("trinity identity quote absent from the user's message")
    participants = topic.get("qualified_participants", [])
    persons = [e["target"] for e in atlas["edges"] if e["type"] == "HAS_TRINITY_PERSON" and e["source"] == topic["subject_uid"]]
    if sorted(p.get("person_uid", "") for p in participants) != sorted(persons) or any(not p.get("role") for p in participants):
        fail("each person must have one role in the common task")
    if "owner_declarations" in topic:
        declaration_pins(topic, nodes)
    study = topic.get("research", {})
    if (study.get("work_id") != "bhgman-trinity-20261206" or not REVISION.fullmatch(study.get("module_revision", ""))
            or not SHA256.fullmatch(study.get("source_sha256", ""))):
        fail("trinity summary lacks its versioned HOW_TO source")
    if research_repo is not None:
        path = f".research/records/{study['work_id']}/HOW_TO.source"
        raw = git_blob(research_repo, study["module_revision"], path)
        if hashlib.sha256(raw).hexdigest() != study["source_sha256"]:
            fail("trinity summary cites a different HOW_TO source")


def trinity_homes(atlas, nodes, cqs):
    """Each person of the trinity has one research home of its own, opened at the user's request."""
    query = cqs.get("bhgman:cq:trinity-research-homes")
    if not query or query["source_pins"] != [HOMES_PIN]: fail("trinity research question must cite the user's request")
    edges = [e for e in atlas["edges"] if e["type"] == "RESEARCHED_IN"]
    persons = sorted(n["uid"] for n in nodes.values() if n["type"] == "TrinityPerson")
    homes = [nodes[e["target"]] for e in edges]
    if sorted(e["source"] for e in edges) != persons or len({h["uid"] for h in homes}) != len(persons) \
            or len({h["topic_uid"] for h in homes}) != len(persons) or nodes[query["answer_uid"]] not in homes:
        fail("each person of the trinity must lead to one research home of its own")
    for record in [*edges, *homes]:
        if record["sources"] != [HOMES_PIN] or record["authority"] != "SECONDARY_AI":
            fail("trinity research homes must trace to the user's request")
    for home in homes:
        if home.get("kind") != "HOW_TO" or not home.get("module_uid", "").startswith("research:module:") \
                or not REVISION.fullmatch(home["manifest_revision"]) or not SHA256.fullmatch(home["manifest_sha256"]):
            fail("trinity research home lacks its registered identity")
    return homes

APPLY_PIN = "source:user:mos-application"


def check_application(atlas, nodes, paths):
    """The user named MOS as where the trinity is applied; that is a stated target, not a working connection."""
    statement = paths[APPLY_PIN].read_text(encoding="utf-8")
    edges = [e for e in atlas["edges"] if e["type"] == "APPLIED_IN"]
    persons = sorted(n["uid"] for n in nodes.values() if n["type"] == "TrinityPerson")
    if sorted(e["source"] for e in edges) != persons or {e["target"] for e in edges} != {"bhgman:program:mos"}:
        fail("each person of the trinity must name the MOS program as its application once")
    for edge in edges:
        terms = edge.get("source_terms")
        if edge["sources"] != [APPLY_PIN] or edge["authority"] != "SECONDARY_AI" or not terms or any(t not in statement for t in terms):
            fail("the application must trace to the user's wording as an AI-recorded relation")


RECORD_LISTS = ("source_artifacts", "nodes", "edges", "claims", "open_questions", "competency_queries")
FIXED_FIELDS = ("type", "source", "target", "authority", "label", "text", "question", "reading_status", "source_terms",
                "text_path", "declaration_path", "generator", "name_expansion", "binding_state", "stated_as",
                "evidence", "passage_quotes", "source_quote", "answer_uid", "subject_uid", "qualified_participants", "research")


def check_origins(root, atlas, flow_repo=None):
    """Bind each Git pin to a known repository, its expected local path and, where readable, its bytes."""
    module = json.loads((root / "APOSTLE_MODULE.json").read_text(encoding="utf-8"))
    manifest = json.loads((root / "APOSTLE_CONTENT.json").read_text(encoding="utf-8"))
    scope = module["repository_scope"]
    own, merged, flow = scope["primary_repository"], scope["integrated_repository"], module["owner"]["repository"]
    known = {own, merged, flow, manifest["source_repository"]}
    has_git = (root / ".git").exists()
    for x in atlas["source_artifacts"]:
        repo = x.get("original_repository")
        if repo is None: continue
        if repo not in known: fail("source pin names an unknown repository: " + x["uid"])
        prefix = {own: "", merged: "history/bhgman_essence/"}.get(repo)
        if prefix is not None and x["local_path"] != prefix + x["original_path"]:
            fail("source pin path does not match its local copy: " + x["uid"])
        checkout = root if prefix is not None and has_git else flow_repo if repo == flow else None
        if checkout is None: continue
        if hashlib.sha256(git_blob(checkout, x["original_revision"], x["original_path"])).hexdigest() != x["sha256"]:
            fail("source pin differs from the bytes at its revision: " + x["uid"])
        if repo == merged and subprocess.run(
                ["git", "-C", str(root), "merge-base", "--is-ancestor", x["original_revision"], scope["integration_commit"]],
                capture_output=True, timeout=10).returncode:
            fail("history pin is not part of the integrated repository: " + x["uid"])
    return "VERIFIED_GIT_BYTES" if has_git else "NOT_CHECKED"


def check_against_base(base, atlas):
    """A committed record keeps its UID and wording; a revision is a new record and a removal is declared."""
    current = {x["uid"]: x for name in RECORD_LISTS for x in atlas.get(name, [])}
    retired = {}
    for x in atlas.get("retired", []):
        if set(x) - {"uid", "reason", "replaced_by"} or not x.get("reason") or x.get("uid") in retired or x.get("uid") in current:
            fail("invalid retirement record")
        if "replaced_by" in x and x["replaced_by"] not in current: fail("retired record names a missing replacement")
        retired[x["uid"]] = x
    for name in RECORD_LISTS:
        for old in base.get(name, []):
            new = current.get(old["uid"])
            if new is None:
                if old["uid"] not in retired: fail("committed record removed or renamed without retirement: " + old["uid"])
                continue
            changed = [key for key in FIXED_FIELDS if old.get(key) != new.get(key)]
            # The one declared state transition: an unidentified MOS gains its name together with its identification record.
            if old["uid"] == MOS and old.get("binding_state") == "NOT_IDENTIFIED" and "identification" in new \
                    and set(changed) <= {"name_expansion", "binding_state"}: changed = []
            if changed: fail(f"committed record reworded in place ({', '.join(changed)}): " + old["uid"])
            if "owner_declarations" in old and new.get("owner_declarations") != old["owner_declarations"]:
                fail("committed declaration pins changed in place: " + old["uid"])
            if any(set(old.get(key, [])) - set(new.get(key, [])) for key in ("sources", "source_pins")):
                fail("committed record lost a source: " + old["uid"])


def committed_atlas(root, revision):
    if not (root / ".git").exists(): return None
    return json.loads(git_blob(root, revision, "graph/research-atlas.json"))


def validate(root, atlas, *, flow_repo=None, module_repo=None, harness_repo=None, atlas_only=False):
    version = SCHEMAS.get(atlas.get("schema"))
    if not version or atlas.get("scope") != SCOPE:
        fail("schema or source-navigation scope invalid")
    contracts = {x.get("type"): x for x in atlas.get("predicate_contracts", [])}
    if len(contracts) != len(atlas.get("predicate_contracts", [])): fail("duplicate predicate contract")
    for x in contracts.values():
        if set(x) != {"type","domain","range","direction","cardinality","meaning"} or x["direction"] != "source_to_target" or not x["meaning"]: fail("invalid predicate contract")
    ids, paths = set(), {}
    common = {"uid", "local_path", "sha256", "bytes", "artifact_authority", "content_authority"}
    git_fields = {"original_repository", "original_revision", "original_path"}
    for x in atlas.get("source_artifacts", []):
        message = version > 1 and x.get("source_kind") == "USER_MESSAGE"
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
        if not x.get("uid","").startswith("bhgman:open:") or not x.get("question") or x.get("state") not in {"NOT_ASSERTED","SOURCE_NOT_PRESENT_IN_THIS_REPOSITORY"}: fail("invalid open question")
        if not x.get("sources") or any(pin not in ids for pin in x["sources"]): fail("open question source pins invalid")
    cqs = {x.get("uid"):x for x in atlas.get("competency_queries", [])}
    if len(cqs) < 3 or len(cqs) != len(atlas.get("competency_queries", [])): fail("need three unique competency queries")
    for x in cqs.values():
        answer, pins = nodes.get(x.get("answer_uid")), x.get("source_pins")
        if not x.get("uid","").startswith("bhgman:cq:") or not x.get("question") or not answer or not isinstance(pins,list) or not pins: fail("invalid competency query")
        if any(pin not in ids for pin in pins) or not set(pins).intersection(answer.get("sources", [])): fail("CQ answer lacks matching source evidence")
    if version > 1:
        check_agent_os_definition(atlas, nodes, cqs.get("bhgman:cq:agent-os-definition"), paths)
    research_repo = None
    if version >= 3:
        check_core_engineering(atlas, nodes, cqs.get("bhgman:cq:core-engineering-research"), paths)
        if not atlas_only:
            query = cqs["bhgman:cq:core-engineering-research"]
            research_repo, _ = verify_research_home(nodes[query["answer_uid"]], flow_repo or root.parent / "THE_GREAT_FLOW", module_repo)
    elif any(node["type"] == "ResearchModule" for node in nodes.values()):
        fail("research home requires atlas schema 3")
    if version >= 4:
        home = harness_home(nodes, atlas["edges"], cqs.get(HARNESS_CQ))
        if not atlas_only:
            repo, head = verify_research_home(home, flow_repo or root.parent / "THE_GREAT_FLOW", harness_repo)
            for key, path in home["tool_catalog"].items():
                revision = home["development_revision"] if key == "development_query" else head
                if not git_blob(repo, revision, path):
                    fail("empty harness catalog resource: " + path)
    if version >= 5:
        check_readings(atlas, nodes, cqs, paths)
        check_origins(root, atlas, None if atlas_only else flow_repo or root.parent / "THE_GREAT_FLOW")
    elif any(node["type"] in {"Reading", "Designation"} for node in nodes.values()):
        fail("readings and designations require atlas schema 5")
    if version >= 6:
        check_territory(atlas, nodes, cqs, paths)
    elif any(edge["type"] == "HAS_TERRITORY" for edge in atlas["edges"]):
        fail("territory requires atlas schema 6")
    if version >= 7:
        check_stack(atlas, nodes, cqs, paths, version)
    elif any(edge["type"] in STACK_EDGES for edge in atlas["edges"]):
        fail("the architecture stack requires atlas schema 7")
    if version >= 8:
        check_trinity(atlas, nodes, cqs, paths)
    elif any(edge["type"] == "HAS_TRINITY_PERSON" for edge in atlas["edges"]):
        fail("the trinity requires atlas schema 8")
    if version >= 9:
        for home in trinity_homes(atlas, nodes, cqs):
            if not atlas_only: verify_research_home(home, flow_repo or root.parent / "THE_GREAT_FLOW", None)
    elif any(edge["type"] == "RESEARCHED_IN" for edge in atlas["edges"]):
        fail("trinity research homes require atlas schema 9")
    if version >= 10:
        check_application(atlas, nodes, paths)
    elif any(edge["type"] == "APPLIED_IN" for edge in atlas["edges"]):
        fail("the MOS application requires atlas schema 10")
    if version < 11 and any(x["uid"] == OWNER_PIN for x in atlas["source_artifacts"]):
        fail("the MOS identification requires atlas schema 11")
    if version >= 13:
        check_trinity_at_work(atlas, nodes, cqs, paths, research_repo)
    elif TRINITY_TOPIC in nodes:
        fail("the common trinity task requires atlas schema 13")
    surface_edges = [edge for edge in atlas["edges"] if edge["type"] == "HAS_TOOL_SURFACE" and edge["target"] == "bhgman:tool-surface:hoh-interface"]
    if version >= 14:
        surface = nodes.get("bhgman:tool-surface:hoh-interface", {})
        pin = surface.get("implementation", {})
        if ([e["source"] for e in surface_edges] != ["bhgman:trinity:spirit"]
                or cqs.get("bhgman:cq:spirit-hoh-interface", {}).get("answer_uid") != surface.get("uid")
                or surface.get("external_uid") != "urn:hoh:gui:hoh-ui"
                or set(surface.get("operations", {})) != {"controller", "monitor"}
                or pin.get("repository") != "https://github.com/gj3447/HOH-Interface"
                or pin.get("scope") != "PINNED_INTERFACE_SOURCE" or pin.get("path") != "ui/control-monitor.js"
                or not REVISION.fullmatch(pin.get("revision", "")) or not SHA256.fullmatch(pin.get("sha256", ""))):
            fail("HOH tool surface must bind both operations of the Spirit to a pinned public implementation")
    elif surface_edges:
        fail("HOH tool surface requires atlas schema 14")
    question = cqs.get("bhgman:cq:domain-knowledge-owner")
    if DOMAIN_PIN in paths or question is not None:
        if (not question or question["answer_uid"] != "bhgman:trinity:son"
                or question["source_pins"] != [DOMAIN_PIN, TRINITY_PIN]):
            fail("domain knowledge must resolve to the Son with the user's evidence")
    for node in nodes.values():
        if node["type"] != "Constitution": continue
        declared = json.loads(local_file(root, node.get("declaration_path")).read_text(encoding="utf-8")).get("constitution") or {}
        if (declared.get("uid"), declared.get("path")) != (node["uid"], node.get("text_path")) or node["authority"] != "SECONDARY_AI":
            fail("constitution node disagrees with its declaration")
        if [e["source"] for e in atlas["edges"] if e["type"] == "GOVERNED_BY" and e["target"] == node["uid"]] != ["bhgman:definition:agent-os"]:
            fail("constitution must govern the agent OS definition once")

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
    def changed(uid, **fields):
        bad = copy.deepcopy(good)
        next(x for x in bad["nodes"] + bad["edges"] if x["uid"] == uid).update(fields)
        return bad
    form, king_reading = "bhgman:reading:form-change-20261201", "bhgman:reading:agent-king-apex-20261201"
    canonized = changed(form, authority="USER_PRIMARY")
    unlabelled = changed(form, reading_status="SOURCE_OPEN_AXIS")
    invented = changed(form, evidence=[{"source": "source:history:faith-poem", "quote": "__not_in_poem__", "role": "law"}])
    misattributed = changed(form, evidence=[{"source": "source:user:oxygen-question", "quote": "transform 형상변환 해야 한다는것.", "role": "law"}])
    unrequested = copy.deepcopy(good)
    del next(n for n in unrequested["nodes"] if n["uid"] == form)["requested_by"]
    reversed_reading = changed("bhgman:edge:form-change-interprets-breakthrough",
                               source="bhgman:topic:oxygenless-stratosphere-breakthrough", target=form)
    asserted_edge = changed("bhgman:edge:form-change-interprets-breakthrough", authority="SOURCE_DOCUMENT")
    dropped_source_reading = copy.deepcopy(good)
    dropped_source_reading["edges"] = [e for e in dropped_source_reading["edges"]
                                       if e["uid"] != "bhgman:edge:self-grounded-interprets-breakthrough"]
    reworded = changed("bhgman:designation:agent-king", label="agent emperor")
    settled = changed(king_reading, reading_status="AI_READING_NOT_CANON")
    def before(schema, *pins):
        """The atlas as it stood earlier: every record that cites one of the later messages is absent."""
        old = copy.deepcopy(good); old["schema"] = f"bhgman-research-atlas/{schema}"
        if schema < 14:
            old["nodes"] = [n for n in old["nodes"] if n["uid"] != "bhgman:tool-surface:hoh-interface"]
            old["edges"] = [e for e in old["edges"] if e["type"] != "HAS_TOOL_SURFACE"]
            old["competency_queries"] = [q for q in old["competency_queries"] if q["uid"] != "bhgman:cq:spirit-hoh-interface"]
            old["predicate_contracts"] = [p for p in old["predicate_contracts"] if p["type"] != "HAS_TOOL_SURFACE"]
        if schema < 13: pins = (*pins, TRINITY_IDENTITY_PIN, DOMAIN_PIN)
        if schema < 10: pins = (*pins, APPLY_PIN)
        if schema < 12:
            pins = (*pins, DECIDE_PIN); old["retired"] = [r for r in old["retired"] if r["uid"] == MOS_QUESTION]
            old["edges"].append({"uid": "bhgman:edge:agent-os-runs-on-mos", "type": "RUNS_ON", "source": "bhgman:definition:agent-os",
                                 "target": MOS, "authority": "SECONDARY_AI", "sources": [STACK_PIN], "source_terms": ["돌아가는"]})
        if schema < 11:
            pins = (*pins, OWNER_PIN); old.pop("retired", None)
            program = next(n for n in old["nodes"] if n["uid"] == MOS)
            program.pop("identification"); program.update(name_expansion=None, binding_state="NOT_IDENTIFIED")
            old["open_questions"].append({"uid": MOS_QUESTION, "question": "MOS는 무엇의 약자이고 어느 프로그램을 가리키는가?",
                                          "state": "NOT_ASSERTED", "sources": [STACK_PIN]})
        for name in RECORD_LISTS:
            old[name] = [x for x in old[name] if not set(pins) & {x.get("uid"), *x.get("sources", []), *x.get("source_pins", [])}]
        return old
    def revised_in(atlas, uid, **fields):
        bad = copy.deepcopy(atlas); next(x for x in bad["nodes"] + bad["edges"] if x["uid"] == uid).update(fields); return bad
    validate(ROOT, before(13), **options)
    validate(ROOT, before(12), **options)
    validate(ROOT, before(11), **options)  # an atlas written before the layer direction was decided still reads
    runtime_edge = "bhgman:edge:agent-os-runs-mos-program"
    pre_decision = copy.deepcopy(good); pre_decision["schema"] = "bhgman-research-atlas/11"
    both_ways = copy.deepcopy(good); both_ways["edges"].append(before(11)["edges"][-1])
    self_decided = changed(runtime_edge, sources=[STACK_PIN])
    undecided, final, ratified_decision = copy.deepcopy(good), copy.deepcopy(good), copy.deepcopy(good)
    undecided["claims"] = [c for c in undecided["claims"] if c["uid"] != "bhgman:claim:mos-layer-direction-decided"]
    verdict = next(c for c in final["claims"] if c["uid"] == "bhgman:claim:hyeondong-reading-decided")
    verdict["text"] = verdict["text"].replace("사용자가 달리 말하면 그 말을 따른다.", "이것이 확정된 뜻이다.")
    next(c for c in ratified_decision["claims"] if c["status"] == DECIDED)["source_pins"] = [STACK_PIN]
    unidentified = before(10)
    validate(ROOT, unidentified, **options)  # an atlas written before MOS was identified still reads
    def identified(**fields):
        bad = copy.deepcopy(good); next(n for n in bad["nodes"] if n["uid"] == MOS)["identification"].update(fields); return bad
    pre_identification = copy.deepcopy(good); pre_identification["schema"] = "bhgman-research-atlas/10"
    self_directed, located, published = identified(directed_by=STACK_PIN), identified(locator="owner-graph"), identified(owner_graph="PUBLIC")
    unnamed, connected_mos = changed(MOS, name_expansion=None), changed(MOS, binding_state="CONNECTED")
    still_open = copy.deepcopy(good); still_open["open_questions"].append(unidentified["open_questions"][-1])
    leaked, unobserved = copy.deepcopy(good), copy.deepcopy(good)
    next(c for c in leaked["claims"] if c["uid"] == "bhgman:claim:mos-identified-by-owner-graph")["text"] += " 위치는 owner/private-graph다."
    unobserved["claims"] = [c for c in unobserved["claims"] if c["uid"] != "bhgman:claim:mos-identified-by-owner-graph"]
    check_against_base(unidentified, good)  # the declared transition from unidentified to identified
    try: check_against_base(unidentified, revised_in(unidentified, MOS, name_expansion="Manufacturing OS"))
    except ValueError: pass
    else: fail("MOS was named in place without an identification record")
    def before_stack(schema): return before(schema, STACK_PIN, TRINITY_PIN, HOMES_PIN)
    validate(ROOT, before_stack(6), **options)  # an atlas written before the stack still reads
    validate(ROOT, before(7, TRINITY_PIN, HOMES_PIN), **options)  # and one written before the trinity
    validate(ROOT, before(8, HOMES_PIN), **options)  # and one written before its research homes
    pre_trinity = before(7, HOMES_PIN)
    pre_homes = before(8)
    validate(ROOT, before(9), **options)  # an atlas written before the MOS application still reads
    pre_apply = before(10); pre_apply["schema"] = "bhgman-research-atlas/9"
    unapplied = copy.deepcopy(good)
    unapplied["edges"] = [e for e in unapplied["edges"] if e["uid"] != "bhgman:edge:trinity-spirit-applied-in-mos"]
    connected = changed("bhgman:edge:trinity-son-applied-in-mos", authority="SOURCE_DOCUMENT")
    reworded_apply = changed("bhgman:edge:trinity-son-applied-in-mos", source_terms=["MOS에 배포됨"])
    homeless = copy.deepcopy(good)
    homeless["edges"] = [e for e in homeless["edges"] if e["uid"] != "bhgman:edge:trinity-son-researched-in-home"]
    shared_home = changed("bhgman:edge:trinity-son-researched-in-home", target="bhgman:research:trinity-father")
    unrequested_home = changed("bhgman:research:trinity-spirit", sources=["source:user:core-engineering"])
    what_is_home = changed("bhgman:research:trinity-spirit", kind="WHAT_IS")
    swapped = changed("bhgman:trinity:father", stated_as="hswm 프로그래밍")
    equated = changed("bhgman:trinity:son", same_as="bhgman:program:mos")
    ratified = changed("bhgman:trinity:spirit", authority="USER_PRIMARY")
    two_persons = before(10, "bhgman:trinity:spirit"); two_persons["edges"] = [e for e in two_persons["edges"] if e["target"] != "bhgman:trinity:spirit"]
    pre_stack = before(6, TRINITY_PIN, HOMES_PIN)
    jig_ai = "bhgman:tool-kind:jig-generation-ai"
    named_mos = revised_in(unidentified, MOS, name_expansion="Manufacturing OS")
    bound_mos = revised_in(unidentified, MOS, binding_state="CONNECTED")
    bound_tool = changed(jig_ai, repository="owner/private-tool")
    mislabelled_tool = changed(jig_ai, generator="ALGORITHM")
    invented_tool = changed(jig_ai, label="용접 경로생성 ai")
    asserted_runtime = changed(runtime_edge, authority="SOURCE_DOCUMENT")
    other_interface = changed("bhgman:edge:agent-os-uses-jig-generation-ai", source_terms=["cli", "sdk"])
    unasked = copy.deepcopy(unidentified)
    unasked["open_questions"] = [q for q in unasked["open_questions"] if q["uid"] != MOS_QUESTION]
    extra_stack = copy.deepcopy(good)
    extra_stack["edges"].append({**next(e for e in good["edges"] if e["uid"] == "bhgman:edge:mos-built-on-hswm"),
                                 "uid": "bhgman:edge:mos-built-on-transformer", "target": "bhgman:technology:transformer-ai"})
    promoted_topic = changed("bhgman:topic:agent-os-stack", authority="USER_PRIMARY")
    orphan_kind = copy.deepcopy(good)
    orphan_kind["edges"] = [e for e in orphan_kind["edges"] if e["uid"] != "bhgman:edge:agent-os-uses-jig-generation-ai"]
    unlisted_stack = copy.deepcopy(good)
    unlisted_stack["edges"] = [e for e in unlisted_stack["edges"] if e["uid"] != "bhgman:edge:persona-reading-agent-os-stack"]
    stack_reading = "bhgman:reading:three-layer-stack-20261203"
    unbounded = copy.deepcopy(good)
    layered = next(n for n in unbounded["nodes"] if n["uid"] == stack_reading)
    layered["evidence"] = [item for item in layered["evidence"] if item["role"] != "limit"]
    overread = changed(stack_reading, evidence=[{"source": STACK_PIN, "quote": "MOS는 제조 운영체제다", "role": "runtime"}])
    old_schema = before(10); old_schema["schema"] = "bhgman-research-atlas/4"
    turf = "bhgman:edge:persona-territory-orbital-motion-cloud"
    wrong_turf = changed(turf, target="bhgman:basis:the-great-flow")
    granted = changed(turf, authority="SOURCE_DOCUMENT")
    unsourced_turf = changed(turf, sources=["source:user:omc-field"])
    reworded_turf = changed(turf, source_terms=["입운구 장", "영토"])
    pre_turf = before(10); pre_turf["schema"] = "bhgman-research-atlas/5"
    earlier = before_stack(5)
    earlier["edges"] = [e for e in earlier["edges"] if e["type"] != "HAS_TERRITORY"]
    validate(ROOT, earlier, **options)  # an atlas written before the territory relation still reads
    stray_charter = changed("bhgman:constitution", declaration_path="graph/research-atlas.json")
    adopted_charter = changed("bhgman:constitution", authority="USER_PRIMARY")
    ungoverned = copy.deepcopy(good)
    ungoverned["edges"] = [e for e in ungoverned["edges"] if e["type"] != "GOVERNED_BY"]
    commentary = changed(form, evidence=[{"source": "source:history:faith-poem", "quote": "외부 정전 산소 없이도 self-grounded", "role": "law"}])
    def without(uid):
        bad = copy.deepcopy(good); bad["edges"] = [e for e in bad["edges"] if e["uid"] != uid]; return bad
    orphan_topic = without("bhgman:edge:persona-reading-oxygenless-breakthrough")
    no_premise = without("bhgman:edge:agent-king-apex-builds-on-form-change")
    unlimited = copy.deepcopy(good)
    apex = next(n for n in unlimited["nodes"] if n["uid"] == king_reading)
    apex["evidence"] = [item for item in apex["evidence"] if item["role"] != "limit"]
    for bad in (changed("bhgman:edge:spirit-hoh-interface", source="bhgman:trinity:son"),
                changed("bhgman:tool-surface:hoh-interface", operations={"monitor": "read"}),
                forged, endpoint, escaped, missing_basis, wrong_source, promoted, broken_home, mistaken_source, wrong_harness, missing_link,
                canonized, unlabelled, invented, misattributed, unrequested, reversed_reading, asserted_edge,
                dropped_source_reading, reworded, settled, old_schema, commentary, orphan_topic, no_premise, unlimited,
                wrong_turf, granted, unsourced_turf, reworded_turf, pre_turf,
                stray_charter, adopted_charter, ungoverned,
                pre_stack, named_mos, bound_mos, bound_tool, mislabelled_tool, invented_tool, asserted_runtime,
                other_interface, unasked, extra_stack, overread, promoted_topic, orphan_kind, unlisted_stack, unbounded,
                pre_trinity, swapped, equated, ratified, two_persons,
                changed(TRINITY_TOPIC, qualified_participants=[]), changed(TRINITY_TOPIC, subject_uid=MOS),
                changed(TRINITY_TOPIC, authority="USER_PRIMARY"),
                pre_homes, homeless, shared_home, unrequested_home, what_is_home,
                pre_apply, unapplied, connected, reworded_apply,
                pre_decision, both_ways, self_decided, undecided, final, ratified_decision,
                pre_identification, self_directed, located, published, unnamed, connected_mos, still_open, leaked, unobserved):
        try: validate(ROOT, bad, **options)
        except ValueError: continue
        fail("counterexample unexpectedly passed")
    for field in ("original_repository", "original_path", "original_revision"):
        bad = copy.deepcopy(good)
        pin = next(x for x in bad["source_artifacts"] if x["uid"] == "source:history:faith-poem")
        pin[field] = "0" * 40 if field == "original_revision" else pin[field] + "x"
        try: validate(ROOT, bad, **options)
        except ValueError: continue
        if field != "original_revision" or (ROOT / ".git").exists(): fail("unverified source pin accepted: " + field)
    reading = next(n for n in good["nodes"] if n["uid"] == form)
    question = good["open_questions"][-1]
    revised = copy.deepcopy(good)
    revised["nodes"] = [n for n in revised["nodes"] if n["uid"] != "bhgman:designation:agent-king"] + [
        {**next(n for n in good["nodes"] if n["uid"] == "bhgman:designation:agent-king"), "uid": "bhgman:designation:agent-king-2"}]
    revised["retired"] = [{"uid": "bhgman:designation:agent-king", "reason": "self-test", "replaced_by": "bhgman:designation:agent-king-2"}]
    check_against_base(good, good); check_against_base(good, revised)
    removed = copy.deepcopy(good); removed["open_questions"] = removed["open_questions"][:-1]
    renamed = copy.deepcopy(good); renamed["open_questions"][-1]["uid"] += "-renamed"
    for bad in (changed(form, text=reading["text"] + " 따라서 정전이다."), changed(form, label="정설"),
                changed(form, evidence=reading["evidence"][:1]), changed(form, sources=reading["sources"][:1]), removed, renamed,
                {**good, "open_questions": good["open_questions"][:-1] + [{**question, "question": "다른 질문?"}]},
                {**removed, "retired": [{"uid": question["uid"], "reason": ""}]}):
        try: check_against_base(good, bad)
        except ValueError: continue
        fail("silent change to a committed record accepted")
    if not options.get("atlas_only"):
        for field, incorrect in (
            ("module_uid", "research:module:00000000-0000-0000-0000-000000000000"),
            ("manifest_revision", "0" * 40), ("manifest_sha256", "0" * 64),
            ("manifest_path", "missing.json"),
        ):
            bad = copy.deepcopy(good)
            next(n for n in bad["nodes"] if n["type"] == "ResearchModule")[field] = incorrect
            try: validate(ROOT, bad, **options)
            except ValueError: pass
            else: fail(f"unverified research home field accepted: {field}")
            bad = copy.deepcopy(good)
            next(n for n in bad["nodes"] if n["uid"] == "bhgman:research:trinity-son")[field] = incorrect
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
    parser.add_argument("--base", default="HEAD", help="committed atlas whose records must persist (default: HEAD)")
    args = parser.parse_args()
    if args.atlas_only and (args.flow_repo or args.module_repo or args.harness_repo):
        parser.error("--atlas-only conflicts with external verification options")
    options = dict(flow_repo=args.flow_repo, module_repo=args.module_repo, harness_repo=args.harness_repo, atlas_only=args.atlas_only)
    atlas = json.loads(ATLAS.read_text(encoding="utf-8"))
    if args.self_test:
        self_test(**options)
    else:
        validate(ROOT, atlas, **options)
    home_state = "VERIFIED_GIT_BYTES" if not args.atlas_only and SCHEMAS.get(atlas["schema"], 0) >= 3 else "NOT_CHECKED"
    base = committed_atlas(ROOT, args.base)
    if base is not None: check_against_base(base, atlas)
    origin_state = "VERIFIED_GIT_BYTES" if (ROOT / ".git").exists() else "NOT_CHECKED"
    print(f"research-atlas check: PASS (research_home={home_state}, source_pins={origin_state}, "
          f"base={args.base if base is not None else 'NOT_CHECKED'})")
if __name__ == "__main__":
    try: main()
    except (OSError,ValueError,KeyError,TypeError,json.JSONDecodeError) as exc:
        print("research-atlas check: FAIL: "+str(exc),file=sys.stderr); sys.exit(1)
