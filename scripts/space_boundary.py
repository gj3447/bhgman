"""Check the Space Girl boundary graph and the named Son/Spirit development."""
import hashlib
from pathlib import Path

from .check_atlas import ROOT
from .trinity_domain import river

GRAPH = "graph/space-boundary.ttl"
SHAPES = "graph/space-boundary.shacl.ttl"
QUERY = "graph/space-boundary.rq"
SON = "bhgman:son"
SPIRIT = "bhgman:spirit"
PERSONA = "bhgman:airplane-man"


def value(term):
    return None if term is None or term.get("type") == "unbound" else term["value"]


def check(root=ROOT):
    root = Path(root)
    graph = (root / GRAPH).read_bytes()
    river("shacl", "--input", root / GRAPH, "--shapes", root / SHAPES)
    result = river("rdf-query", "--input", root / GRAPH, "--query", root / QUERY, "--engine", "oxigraph")
    rows = [{key: value(term) for key, term in row.items()} for row in result["rows"]]
    developed = sorted(row["verbatim"] for row in rows if row["kind"] == "develops")
    if developed != sorted((SON, SPIRIT)) or any(row["object"] != PERSONA for row in rows if row["kind"] == "develops"):
        raise ValueError("개발 대상은 비행기맨 기반의 성자와 성령이어야 합니다.")
    regions = {row["subject"]: row for row in rows if row["kind"] == "region"}
    mediated = {row["object"] for row in rows if row["kind"] == "mediates"}
    if set(regions) != mediated or mediated != {"bhgman:network", "bhgman:sexvoid"}:
        raise ValueError("Space Girl이 잇는 영역이 network와 sexvoid가 아닙니다.")
    research = [row for row in rows if row["kind"] == "research"]
    observation = [row for row in rows if row["kind"] == "observation"]
    if len(research) != 1 or research[0]["object"] != PERSONA:
        raise ValueError("CD/19 연구가 비행기맨과 다른 자리로 남아 있지 않습니다.")
    if [row["verbatim"] for row in observation] != ["UNSPECIFIED"]:
        raise ValueError("BRIDGES 관측은 UNSPECIFIED로 남아 있어야 합니다.")
    for row in [regions["bhgman:network"], regions["bhgman:sexvoid"],
                next(row for row in rows if row["kind"] == "mediates"), *research]:
        path = Path(row["path"])
        if not path.is_file():
            raise ValueError("NOT_HYDRATED: " + row["path"])
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != row["digest"]:
            raise ValueError("원문 해시가 다릅니다: " + row["path"])
        text = raw.decode("utf-8")
        quote = row["verbatim"] if row["kind"] != "research" else row["quote"]
        if quote not in text:
            raise ValueError("원문에 없는 인용입니다: " + quote)
    return {"graph_sha256": hashlib.sha256(graph).hexdigest(), "develops": developed,
            "mediates": sorted(mediated), "research_distinct_from": PERSONA}
