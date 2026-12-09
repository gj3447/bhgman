"""Check the 919 development plan graph."""
import hashlib
from pathlib import Path

from .check_atlas import ROOT
from .trinity_domain import river

GRAPH = "graph/app-919.ttl"
SHAPES = "graph/app-919.shacl.ttl"
QUERY = "graph/app-919.rq"
KEYS = {
    "next": "bhgman:policy-order",
    "prev": "bhgman:policy-order",
    "similar": "bhgman:policy-exploit",
    "different": "bhgman:policy-contrast",
}


def value(term):
    return None if term is None or term.get("type") == "unbound" else term["value"]


def check(root=ROOT):
    root = Path(root)
    graph = (root / GRAPH).read_bytes()
    source = root / "provenance/20261209-app-919-user.txt"
    text = source.read_text(encoding="utf-8")
    if "앱 이름은 919" not in text or "919 베이스 소리" not in text:
        raise ValueError("사용자 발화에 앱 이름이나 구호가 없습니다.")
    river("shacl", "--input", root / GRAPH, "--shapes", root / SHAPES)
    result = river("rdf-query", "--input", root / GRAPH, "--query", root / QUERY, "--engine", "oxigraph")
    rows = [{key: value(term) for key, term in row.items()} for row in result["rows"]]
    names = [row["value"] for row in rows if row["kind"] == "name"]
    phrases = [row["value"] for row in rows if row["kind"] == "phrase"]
    keys = {row["value"]: row["policy"] for row in rows if row["kind"] == "key"}
    banned = {row["value"] for row in rows if row["kind"] == "not-kind"}
    nxt = [row["value"] for row in rows if row["kind"] == "next-step"]
    if names != ["919"] or phrases != ["919 베이스 소리"] or keys != KEYS:
        raise ValueError("919의 이름, 구호, 네 방향 정책이 발화와 다릅니다.")
    if banned != {"dislike", "epsilon-random"} or len(nxt) != 1:
        raise ValueError("아래 키의 금지 정책이나 다음 단계가 비어 있습니다.")
    stages = {row["subject"]: row["value"] for row in rows if row["kind"] == "stage"}
    expected = {
        "bhgman:stage-name": "done",
        "bhgman:stage-policy": "done",
        "bhgman:stage-axis": "next",
        "bhgman:stage-contrast": "waiting",
        "bhgman:stage-screen": "waiting",
    }
    excluded = [row["subject"] for row in rows if row["kind"] == "excluded"]
    if stages != expected or excluded != ["bhgman:excluded-account-lock"]:
        raise ValueError("개발 단계의 상태나 제외 항목이 계획과 다릅니다.")
    return {"graph_sha256": hashlib.sha256(graph).hexdigest(), "name": "919", "keys": keys,
            "next": nxt[0], "stages": stages}
