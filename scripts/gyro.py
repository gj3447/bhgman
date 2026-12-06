"""Build a discovery or call-contract view and measure exactly the exposed tool payload."""
import hashlib
import json
from collections import Counter
from pathlib import Path
import tempfile

from .check_atlas import ROOT, local_file
from .bhg_native import owner_graph, select_rows
from .trinity_domain import river


def tool_payload(cards, detail):
    tools = []
    for card in cards:
        fields = ("purpose", "effect", "input", "output", "failure") if detail else ("purpose", "effect")
        tools.append({"operation": card["tool"], "description": " ".join(card[key] for key in fields)})
    return tools


def utf8_size(payload):
    return len(json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))


def project(cards, program=None, detail=False, budget=None, search=None):
    if budget is not None and budget < 0:
        raise ValueError("문맥 바이트 예산은 0 이상이어야 합니다.")
    term = search.strip().casefold() if search is not None else None
    if term == "":
        raise ValueError("검색할 도구 이름이나 용도를 입력하세요.")
    eligible = [card for card in cards if (program or term)
                and (program is None or program in card["programs"])
                and (term is None or term in (card["tool"] + " " + card["purpose"]).casefold())]
    candidates = tool_payload(eligible, detail)
    size = utf8_size(candidates) if candidates else 0
    over = budget is not None and size > budget
    descriptions = {}
    for item in candidates:
        descriptions.setdefault(item["description"], []).append(item["operation"])
    identical = [ids for ids in descriptions.values() if len(ids) > 1]
    # A missing scope or an inadequate budget never forces a tool choice or a truncated contract.
    visible = candidates if candidates and not over else None
    if not program and term is None:
        signal = "SELECT_SCOPE"
    elif not candidates:
        signal = "NO_MATCH"
    elif over:
        signal = "REFINE_SCOPE_OR_BUDGET"
    elif identical:
        signal = "REVIEW_AMBIGUITY"
    elif len(candidates) > 1:
        signal = "CHOOSE_CANDIDATE"
    else:
        signal = "CONTRACT_VISIBLE" if detail else "DETAIL_AVAILABLE"
    return {
        "program": program, "search": search, "view": "contract" if detail else "discovery", "tool_context": visible,
        "sensor": {
            "signal": signal, "catalog_count": len(cards), "candidate_count": len(candidates),
            "exposed_count": len(visible) if visible else 0, "candidate_bytes": size, "utf8_bytes": size if visible else 0,
            "all_discovery_bytes": utf8_size(tool_payload(cards, False)),
            "all_contract_bytes": utf8_size(tool_payload(cards, True)),
            "budget_bytes": budget, "over_budget": None if budget is None else over,
            "identical_descriptions": identical,
        },
    }


def gyro(program=None, *, detail=False, budget=None, search=None, owner_nodes=None):
    graph = ROOT / "graph"
    with tempfile.TemporaryDirectory() as directory:
        snapshot = Path(directory) / "data.ttl"
        shapes = Path(directory) / "shapes.ttl"
        for path, suffix in ((snapshot, ".ttl"), (shapes, ".shacl.ttl")):
            path.write_bytes(b"\n".join((graph / (stem + suffix)).read_bytes() for stem in ("trinity-domain", "gyro")))
        river("shacl", "--input", snapshot, "--shapes", shapes)
        query = graph / "gyro.rq"
        rows = select_rows(snapshot, query)
        profile = rows[0]
        pin = {"study": profile["study"], "module": profile["module"], "revision": profile["studyRevision"],
               "digest": profile["studyDigest"]}
        if any("capability" in row for row in rows):
            raise ValueError("공개 그래프에 소유 기능 목록이 포함됐습니다.")
        if owner_nodes is not None:
            snapshot.write_bytes(snapshot.read_bytes() + b"\n" + owner_graph(pin, owner_nodes))
            river("shacl", "--input", snapshot, "--shapes", shapes)
            rows = select_rows(snapshot, query)
    cards, gates, knowledge, risks = {}, {}, {}, {}
    inventory = []
    for row in rows:
        if "capability" in row:
            inventory.append(row)
            continue
        if "gate" in row:
            gates[row["gate"]] = {"uid": row["gate"], "order": int(row["order"]), "check": row["check"]}
            continue
        if "risk" in row:
            risks[row["risk"]] = {"uid": row["risk"], "indicator": row["indicator"], "adjust": row["adjust"]}
            continue
        if row["tool"] not in cards:
            cards[row["tool"]] = {key: row[key] for key in ("tool", "purpose", "effect", "input", "output", "failure")}
            cards[row["tool"]]["programs"] = set()
        if "program" in row:
            cards[row["tool"]]["programs"].add(row["program"])
            knowledge[row["program"]] = row["knowledge"]
    if hashlib.sha256(local_file(ROOT, profile["path"]).read_bytes()).hexdigest() != profile["digest"]:
        raise ValueError("자이로기계 명명 원문의 SHA-256이 다릅니다.")
    answer = {
        "name": profile["name"], "junction": profile["junction"], "source": profile["path"],
        "naming_authority": profile["namingAuthority"], "design_authority": profile["designAuthority"], "design": profile["design"],
        "roles": {"tool_contract": profile["contractOwner"], "domain_judgment": profile["judge"], "permissions": profile["enforcer"]},
        "judgment_ref": knowledge.get(program),
        "balance": list(risks.values()), "mos_acceptance_proposal": list(gates.values()), "study": pin,
        **project(list(cards.values()), program, detail, budget, search),
    }
    if owner_nodes is not None:
        if not inventory:
            raise ValueError("고정한 연구 원문에 MOS 기능 상태가 없습니다.")
        origin = inventory[0]
        answer["mos_inventory"] = {
            "source": origin["sourceUrl"], "revision": origin["inventoryRevision"], "sha256": origin["inventoryDigest"],
            "counts": dict(Counter(row["availability"] for row in inventory)),
            "capabilities": [{"uid": row["capability"], "title": row["capName"], "availability": row["availability"]}
                             for row in inventory],
        }
    return answer
