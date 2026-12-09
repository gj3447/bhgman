#!/usr/bin/env python3
"""Query and check the per-article declaration of the BHGMAN technical constitution."""
from __future__ import annotations
import argparse, hashlib, json, re, subprocess, sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
DECLARATION = ROOT / "graph" / "constitution.json"
SHA256 = re.compile(r"[0-9a-f]{64}\Z")
IMPLEMENTATION_STATES = {"LOCAL_BINDING", "PARTIAL", "NOT_IMPLEMENTED"}
EVALUATIONS = {"NOT_EVALUATED", "MET", "NOT_MET"}
UNAVAILABLE = 2  # a criterion check that cannot read its dependency exits 2: neither met nor violated


def fail(message): raise ValueError(message)


def local_file(root, value):
    rel = PurePosixPath(value) if isinstance(value, str) else fail("path is not a string")
    if rel.is_absolute() or ".." in rel.parts or str(rel) in {"", "."}: fail("unsafe path: " + str(value))
    path = root.joinpath(*rel.parts)
    if not path.is_file() or path.is_symlink(): fail("missing file: " + value)
    return path


def validate(root, data):
    if data.get("schema") != "bhgman-constitution/2" or data.get("authority") != "SECONDARY_AI":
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
        check = criterion.get("check")
        if (check is None) != (criterion["evidence"] is None): fail(f"article {number} needs a deciding check exactly when it is evaluated")
        if check is not None:
            command = check.get("command")
            if set(check) != {"command", "scope"} or not check["scope"] or not isinstance(command, list) or command[:1] != ["python3"]:
                fail(f"article {number} criterion check invalid")
            # The evidence is the file that decides, and the check must actually run it.
            evidence = criterion["evidence"]
            local_file(root, evidence)
            module = evidence[:-3].replace("/", ".")
            if not any(arg == evidence or arg == module or arg.startswith(module + ".") for arg in command[1:] if isinstance(arg, str)):
                fail(f"article {number} check does not run its evidence")
    version = tuple(int(part) for part in pin["version"].split("."))
    domain_source = "bhgman:constitution:source:trinity-domain"
    if domain_source in sources or "domain_contract" in articles[0] or version >= (1, 7):
        if domain_source not in articles[0]["sources"] or sources[domain_source]["authority"] != "USER_PRIMARY":
            fail("article 1 lacks the user's domain-knowledge boundary")
        contract = articles[0].get("domain_contract", {})
        if set(contract) != {"data", "shapes", "query"}:
            fail("article 1 must identify the domain graph, shapes and query")
        for path in contract.values():
            local_file(root, path)
    if version >= (1, 8):
        names = ["altitude", "gyro", "gyro-balance"]
        if version >= (1, 9):
            names.extend(["altitude-creed", "altitude-foundations"])
        for name in names:
            uid = f"bhgman:constitution:source:{name}"
            if uid not in articles[0]["sources"] or sources[uid]["authority"] != "USER_PRIMARY":
                fail(f"article 1 lacks the user's source for {name}")
    return articles, sources


def amendments(root):
    """Since the declaration exists, a commit that changes the text must move the pinned version in the same commit."""
    if not (root / ".git").exists(): return None

    def git(*args):
        done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=30)
        return done.stdout if done.returncode == 0 else None

    def pin(revision):
        blob = git("show", f"{revision}:graph/constitution.json")
        return json.loads(blob)["constitution"] if blob else None
    checked, broken = 0, []
    for revision in (git("log", "--format=%H", "--", "CONSTITUTION.md") or "").split():
        before, after = pin(revision + "~1"), pin(revision)
        if after is None: continue  # written before the declaration existed
        checked += 1
        body = git("show", f"{revision}:CONSTITUTION.md") or ""
        noted = before is None or re.search(rf"^v{re.escape(after['version'])}[은는] ", body, re.M)
        if hashlib.sha256(body.encode("utf-8")).hexdigest() != after["sha256"] or (before and before["version"] == after["version"]) or not noted:
            broken.append(revision)
    return {"ok": not broken, "amending_commits_checked": checked, "without_a_moved_pin": broken}


def evaluate(root, articles, run=subprocess.run):
    """Run each declared criterion check and compare what is observed with what the declaration says."""
    rows = []
    for article in articles:
        criterion = article["criterion"]
        check, declared = criterion.get("check"), criterion["evaluation"]
        if check is None:
            rows.append({"article": article["number"], "label": article["label"], "declared": declared, "observed": "NO_CHECK"})
            continue
        try:
            code = run(check["command"], cwd=root, capture_output=True, text=True, timeout=900).returncode
        except (OSError, subprocess.SubprocessError):
            code = UNAVAILABLE
        observed = "MET" if code == 0 else "UNAVAILABLE" if code == UNAVAILABLE else "NOT_MET"
        rows.append({"article": article["number"], "label": article["label"], "declared": declared, "observed": observed,
                     "agrees": observed in (declared, "UNAVAILABLE"), "scope": check["scope"]})
    return rows


def summary(article):
    row = {"article": article["number"], "label": article["label"],
           "implementation": article["implementation"]["status"], "evaluation": article["criterion"]["evaluation"]}
    check = article["criterion"].get("check")
    return {**row, "evaluated_within": check["scope"]} if check else row


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="every article with its implementation and evaluation state")
    commands.add_parser("next", help="articles with missing implementation or an unevaluated criterion")
    commands.add_parser("check", help="verify the text pin, anchors, sources and declaration structure")
    commands.add_parser("evaluate", help="run every declared criterion check; fails when a result contradicts the declaration")
    commands.add_parser("amendments", help="text changes since the declaration moved the pinned version in the same commit")
    commands.add_parser("show", help="one article in full").add_argument("number", type=int)
    args = parser.parse_args(argv)
    try:
        data = json.loads(DECLARATION.read_text(encoding="utf-8"))
        articles, sources = validate(ROOT, data)
        if args.command == "check":
            result = {"ok": True, "version": data["constitution"]["version"], "articles": len(articles),
                      "scope": "text pin, anchors, sources and structure; not agent compliance"}
        elif args.command == "evaluate":
            result = evaluate(ROOT, articles)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0 if all(row.get("agrees", True) for row in result) else 1
        elif args.command == "amendments":
            result = amendments(ROOT)
            if result is None:
                print(json.dumps({"ok": False, "state": "NOT_READY", "error": "not a Git checkout"})); return UNAVAILABLE
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0 if result["ok"] else 1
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
