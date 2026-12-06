"""Query the BHG-native working definition and, on request, its pinned owner evidence."""
import hashlib
from pathlib import Path
import re
import tempfile

from .check_atlas import ROOT, git_blob, local_file, verify_research_home
from .trinity_domain import river


def owner_graph(profile, nodes):
    home = nodes["bhgman:research:agent-os"]
    if home["module_uid"] != profile["module"]:
        raise ValueError("BHG native 연구와 인역강 모듈 UID가 다릅니다.")
    repo, _ = verify_research_home(home, ROOT.parent / "THE_GREAT_FLOW", None)
    _, _, work_id, kind = profile["study"].split(":")
    raw = git_blob(repo, profile["revision"], f".research/records/{work_id}/{kind}.source")
    if hashlib.sha256(raw).hexdigest() != profile["digest"]:
        raise ValueError("BHG native 연구 원문의 고정 해시가 다릅니다.")
    blocks = re.findall(r"^```turtle\n(.*?)^```$", raw.decode("utf-8"), re.MULTILINE | re.DOTALL)
    if len(blocks) != 1:
        raise ValueError("고정 연구 원문에서 소유 근거 RDF 한 개를 찾을 수 없습니다.")
    return blocks[0].encode("utf-8")


def select_rows(snapshot, query):
    result = river("rdf-query", "--input", snapshot, "--query", query, "--engine", "oxigraph")
    if not result["rows"]:
        raise ValueError(f"{query.name} 질의에 대응하는 BHG native 근거가 없습니다.")
    return [{key: term["value"] for key, term in row.items() if term is not None} for row in result["rows"]]


def rows(graph, snapshot):
    river("shacl", "--input", snapshot, "--shapes", graph / "bhg-native.shacl.ttl")
    return select_rows(snapshot, graph / "bhg-native.rq")


def development_snapshot(graph, snapshot, nodes, owner):
    query = graph / "mos-development.rq"
    metadata = select_rows(snapshot, query)
    if len(metadata) != 1 or "workKey" in metadata[0] or "record" in metadata[0]:
        raise ValueError("개발 관측의 공개 참조와 소유 연구 내용이 섞였습니다.")
    profile = metadata[0]
    result = {"uid": profile["snapshot"], "observed_at": profile["observedAt"], "scope": profile["description"],
              "field_acceptance": profile["fieldAcceptance"],
              "study": {"uid": profile["study"], "module": profile["module"],
                        "revision": profile["revision"], "sha256": profile["digest"]}}
    if not owner:
        return result

    snapshot.write_bytes(snapshot.read_bytes() + b"\n" + owner_graph(profile, nodes))
    shapes = snapshot.with_name("combined-shapes.ttl")
    shapes.write_bytes((graph / "bhg-native.shacl.ttl").read_bytes() + b"\n" +
                       (graph / "mos-development.shacl.ttl").read_bytes())
    river("shacl", "--input", snapshot, "--shapes", shapes)
    evidence = select_rows(snapshot, query)
    first = evidence[0]
    result["board"] = {key: first[key] for key in ("workKey", "cardStatus", "proposedAction", "divisionState",
                                                    "boardBasis", "lastDecision", "programDigest", "parentDigest", "divisionDigest")}
    result["board"]["source"] = {"url": first["boardUrl"], "revision": first["boardRevision"], "sha256": first["boardHash"]}
    findings = {}
    for row in evidence:
        item = findings.setdefault(row["record"], {
            "uid": row["record"], "kind": row["kind"], "title": row["title"], "basis": row["basis"],
            "state": row["state"], "finding": row["finding"], "scope": row["scope"], "next": row["next"],
            "next_basis": "board_record" if "nextUrl" in row else "study_followup",
            "source": {"url": row["url"], "revision": row["sourceRevision"], "sha256": row["sourceHash"]},
        })
        for key in ("case", "jobKey", "nextUrl", "documented", "estimated", "baseline", "variant"):
            if key in row:
                item[key] = row[key]
        if "key" in row:
            item.setdefault("measures", {})[row["key"]] = {
                "before": int(row["before"]), "after": int(row["after"]), "unit": row["unit"]}
    result["findings"] = list(findings.values())
    return result


def native(nodes, *, owner=False, development=False):
    graph = ROOT / "graph"
    public = (graph / "bhg-native.ttl").read_bytes()
    with tempfile.TemporaryDirectory() as directory:
        snapshot = Path(directory) / "native.ttl"
        snapshot.write_bytes(public)
        records = rows(graph, snapshot)
        profile = records[0]
        if any("origin" in row or "job" in row for row in records):
            raise ValueError("공개 그래프에 비공개 원문 위치 또는 사례 작업이 들어 있습니다.")
        if owner:
            snapshot.write_bytes(public + b"\n" + owner_graph(profile, nodes))
            records = rows(graph, snapshot)
            if any("origin" not in row for row in records) or not any("job" in row for row in records):
                raise ValueError("소유 연구에 필요한 근거 위치 또는 사례별 작업이 없습니다.")
        if development:
            observation = development_snapshot(graph, snapshot, nodes, owner)
    request = local_file(ROOT, profile["request"]).read_bytes()
    if hashlib.sha256(request).hexdigest() != profile["requestDigest"]:
        raise ValueError("BHG native 명명의 근거 요청이 고정 판본과 다릅니다.")
    if nodes[profile["application"]]["type"] != "RuntimeProgram":
        raise ValueError("MOS 적용 대상의 유형이 아틀라스와 다릅니다.")
    techniques, evidence, jobs = {}, {}, {}
    for row in records:
        uid, proof = row["technique"], row["evidence"]
        if nodes[row["lead"]]["type"] != "TrinityPerson":
            raise ValueError("기술 담당자가 등록된 위격과 다릅니다.")
        item = techniques.setdefault(uid, {
            "uid": uid, "title": row["title"], "kind": row["kind"], "lead": row["lead"],
            "input": row["input"], "output": row["output"], "condition": row.get("condition"),
            "counterexample": row["counterexample"],
            "depends_on": set(), "evidence": set(),
        })
        item["evidence"].add(proof)
        if "dependency" in row:
            item["depends_on"].add(row["dependency"])
        observed = evidence.setdefault(proof, {"uid": proof, "basis": row["basis"], "result": row["result"],
                                                "summary": row["summary"]})
        if owner:
            observed.setdefault("primary_sources", set()).add(row["origin"])
        if "job" in row:
            job = jobs.setdefault(row["job"], {"work": row["selectedWork"], "division_digest": row["divisionDigest"],
                                                  "case": row["case"], "job": row["jobKey"], "method": row["method"],
                                                  "state": row["result"], "requires": set()})
            if "requires" in row:
                job["requires"].add(row["requires"])
    for item in techniques.values():
        item["depends_on"] = sorted(item["depends_on"])
        item["evidence"] = sorted(item["evidence"])
    answer = {
        "uid": profile["profile"], "subject": nodes[profile["subject"]]["stable_entity_uid"],
        "name": profile["name"], "as_of": profile["date"], "authority": profile["authority"],
        "definition": profile["definition"], "application": profile["application"], "field_acceptance": profile["field"],
        "request": profile["request"], "study": {"uid": profile["study"], "module": profile["module"],
                                                  "revision": profile["revision"], "sha256": profile["digest"]},
        "techniques": list(techniques.values()), "evidence": list(evidence.values()),
    }
    if owner:
        for observed in evidence.values():
            observed["primary_sources"] = sorted(observed["primary_sources"])
        answer["planned_jobs"] = [{**job, "requires": sorted(job["requires"])} for job in jobs.values()]
    if development:
        answer["development"] = observation
    return answer
