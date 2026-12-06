"""Read the dated Agent OS assessment together with the role and program graph."""
import hashlib
from pathlib import Path
import tempfile

from .check_atlas import REVISION, ROOT, SHA256, git_blob
from .trinity_domain import river


def role_graph(root, revision, digest):
    if not REVISION.fullmatch(revision) or not SHA256.fullmatch(digest):
        raise ValueError("연구 기준판이나 역할 그래프 SHA-256이 올바르지 않습니다.")
    path = "graph/trinity-domain.ttl"
    current = root / path
    if current.is_file():
        data = current.read_bytes()
        if hashlib.sha256(data).hexdigest() == digest:
            return data
    data = git_blob(root, revision, path)
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("역할 그래프가 연구 기준판의 해시와 다릅니다.")
    return data


def readiness(*, next_only=False, sources_only=False):
    graph = ROOT / "graph"
    research = (graph / "agent-os-research.ttl").read_bytes()
    with tempfile.TemporaryDirectory() as directory:
        snapshot = Path(directory) / "research.ttl"
        snapshot.write_bytes(research)
        result = river("rdf-query", "--input", snapshot, "--query", graph / "agent-os-research.rq", "--engine", "oxigraph")
        if not result["rows"]:
            raise ValueError("연구 프로필의 인수 항목과 근거를 조회할 수 없습니다.")
        rows = [{key: term["value"] for key, term in terms.items() if term is not None} for terms in result["rows"]]
        profile = rows[0]
        roles = role_graph(ROOT, profile["baseline"], profile["roleGraphDigest"])
        snapshot.write_bytes(roles + b"\n" + research)
        river("shacl", "--input", snapshot, "--shapes", graph / "agent-os-research.shacl.ttl")
    gates, sources = {}, {}
    for row in rows:
        gate = gates.setdefault(row["gate"], {
            "uid": row["gate"], "priority": int(row["priority"]), "title": row["title"], "state": row["state"],
            "lead": row["lead"], "basis": row["basis"], "local_path": row["localPath"], "observed": row["observed"],
            "gap": row["gap"], "acceptance": row["acceptance"], "counterexample": row["counterexample"],
            "prerequisites": set(), "programs": set(), "sources": set(),
        })
        for field, column in (("prerequisites", "dependency"), ("programs", "program"), ("sources", "source")):
            if column in row:
                gate[field].add(row[column])
        sources[row["source"]] = {
            "uid": row["source"], "kind": row["kind"], "title": row["name"], "edition": row["edition"],
            "url": row["url"], "locator": row["locator"], "finding": row["finding"],
            "limitation": row["limitNote"], "license": row.get("license"),
        }
    passed = {uid for uid, gate in gates.items() if gate["state"] == "bhgman:readiness:ScopedPass"}
    answer = {
        "profile": profile["profile"], "as_of": profile["date"], "scope": profile["scope"],
        "authority": profile["authority"], "baseline_revision": profile["baseline"],
        "profile_verdict": "ALL_SCOPED_GATES_PASSED" if len(passed) == len(gates) else "OPEN",
        "study": {"uid": profile["study"], "module": profile["studyModule"],
                  "revision": profile["studyRevision"], "sha256": profile["studyDigest"]},
    }
    if sources_only:
        return {**answer, "sources": list(sources.values())}
    selected = []
    for gate in gates.values():
        blocking = gate["prerequisites"] - passed
        if next_only and (gate["uid"] in passed or blocking):
            continue
        selected.append({**gate, "prerequisites": sorted(gate["prerequisites"]), "open_prerequisites": sorted(blocking),
                         "programs": sorted(gate["programs"]), "sources": sorted(gate["sources"])})
    used = {uid for gate in selected for uid in gate["sources"]}
    return {**answer, "gates": selected, "sources": [s for uid, s in sources.items() if uid in used]}
