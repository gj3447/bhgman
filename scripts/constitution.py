#!/usr/bin/env python3
"""Query and check the per-article declaration of the BHGMAN technical constitution."""
from __future__ import annotations
import argparse, hashlib, json, re, sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
DECLARATION = ROOT / "graph" / "constitution.json"
SHA256 = re.compile(r"[0-9a-f]{64}\Z")
IMPLEMENTATION_STATES = {"LOCAL_BINDING", "PARTIAL", "NOT_IMPLEMENTED"}
EVALUATIONS = {"NOT_EVALUATED", "MET", "NOT_MET"}


def fail(message): raise ValueError(message)


def local_file(root, value):
    rel = PurePosixPath(value) if isinstance(value, str) else fail("path is not a string")
    if rel.is_absolute() or ".." in rel.parts or str(rel) in {"", "."}: fail("unsafe path: " + str(value))
    path = root.joinpath(*rel.parts)
    if not path.is_file() or path.is_symlink(): fail("missing file: " + value)
    return path


def validate(root, data):
    if data.get("schema") != "bhgman-constitution/1" or data.get("authority") != "SECONDARY_AI":
        fail("schema or authorship boundary invalid")
    pin = data["constitution"]
    body = local_file(root, pin["path"]).read_text(encoding="utf-8")
    if hashlib.sha256(body.encode("utf-8")).hexdigest() != pin["sha256"]:
        fail("constitution text differs from its pin; review the amendment before repinning")
    if f"**v{pin['version']} · " not in body: fail("pinned version is not the published version")
    if pin.get("draft_authority") != "SECONDARY_AI" or pin.get("adoption") not in {"USER_REQUESTED_DRAFT", "USER_ADOPTED"}:
        fail("constitution authorship or adoption state invalid")

    sources = {}
    for source in data["sources"]:
        if set(source) != {"uid", "path", "sha256", "authority", "quote"} or source["uid"] in sources: fail("invalid source")
        text = local_file(root, source["path"]).read_bytes()
        if not SHA256.fullmatch(source["sha256"]) or hashlib.sha256(text).hexdigest() != source["sha256"]:
            fail("source digest mismatch: " + source["path"])
        if source["authority"] not in {"USER_PRIMARY", "SOURCE_DOCUMENT"} or source["quote"] not in text.decode("utf-8"):
            fail("source quote or authority invalid: " + source["uid"])
        sources[source["uid"]] = source
    if pin.get("request_source") not in sources or sources[pin["request_source"]]["authority"] != "USER_PRIMARY":
        fail("constitution lacks the user's request")

    headings = dict(re.findall(r'<a id="(article-\d+)"></a>\n## (제\d+조 [^\n]+)', body))
    articles, seen = data["articles"], set()
    if [a["number"] for a in articles] != list(range(1, len(headings) + 1)) or len(articles) != len(headings):
        fail("declaration must cover every article once, in order")
    for article in articles:
        number, uid = article["number"], article["uid"]
        heading = headings.get(article["anchor"], "")
        if uid != f"bhgman:constitution:article:{number}" or article["anchor"] != f"article-{number}":
            fail(f"article {number} identity invalid")
        if not heading.startswith(f"제{number}조 {article['label']} — "): fail(f"article {number} label differs from the text")
        if any(pin_uid not in sources for pin_uid in article["sources"]): fail(f"article {number} cites a missing source")
        problem, work, criterion = article["problem"], article["implementation"], article["criterion"]
        for kind, record in (("problem", problem), ("work", work), ("criterion", criterion)):
            if record["uid"] != f"bhgman:constitution:{kind}:{article['key']}" or record["uid"] in seen or not record["label"]:
                fail(f"article {number} {kind} identity invalid")
            seen.add(record["uid"])
        if (problem["authority"], problem["status"], problem["observed_incidence"]) != ("SECONDARY_AI", "DESIGN_HYPOTHESIS", None):
            fail(f"article {number} problem must stay an unmeasured AI hypothesis")
        if work["authority"] != "SECONDARY_AI" or work["status"] not in IMPLEMENTATION_STATES:
            fail(f"article {number} implementation state invalid")
        if not isinstance(work["paths"], list) or (work["status"] != "NOT_IMPLEMENTED" and not work["paths"]):
            fail(f"article {number} claims an implementation without files")
        for path in work["paths"]: local_file(root, path)
        if work["status"] != "LOCAL_BINDING" and not work["remaining"]: fail(f"article {number} hides what is missing")
        if not criterion["counterexample"] or criterion["evaluation"] not in EVALUATIONS:
            fail(f"article {number} criterion lacks a counterexample or state")
        if (criterion["evaluation"] == "NOT_EVALUATED") != (criterion["evidence"] is None):
            fail(f"article {number} evaluation and evidence disagree")
        if criterion["evidence"] is not None: local_file(root, criterion["evidence"])
    return articles, sources


def summary(article):
    return {"article": article["number"], "label": article["label"],
            "implementation": article["implementation"]["status"], "evaluation": article["criterion"]["evaluation"]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="every article with its implementation and evaluation state")
    commands.add_parser("next", help="articles with missing implementation or an unevaluated criterion")
    commands.add_parser("check", help="verify the text pin, anchors, sources and declaration structure")
    commands.add_parser("show", help="one article in full").add_argument("number", type=int)
    args = parser.parse_args(argv)
    try:
        data = json.loads(DECLARATION.read_text(encoding="utf-8"))
        articles, sources = validate(ROOT, data)
        if args.command == "check":
            result = {"ok": True, "version": data["constitution"]["version"], "articles": len(articles),
                      "scope": "text pin, anchors, sources and structure; not agent compliance"}
        elif args.command == "list":
            result = [summary(article) for article in articles]
        elif args.command == "next":
            result = [{**summary(a), "remaining": a["implementation"]["remaining"], "criterion": a["criterion"]["label"]}
                      for a in articles
                      if a["implementation"]["status"] != "LOCAL_BINDING" or a["criterion"]["evaluation"] == "NOT_EVALUATED"]
        else:
            article = next((a for a in articles if a["number"] == args.number), None) or fail("no such article")
            result = {**article, "sources": [sources[uid] for uid in article["sources"]],
                      "text": f"{data['constitution']['path']}#{article['anchor']}"}
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
