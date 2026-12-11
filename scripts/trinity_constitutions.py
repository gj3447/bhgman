#!/usr/bin/env python3
"""세 위격 헌법(성부·성자·성령)과 헌법 사이의 순서 — graph/trinity-constitutions.json 을 검사하고 보기와 내보내기를 만든다.

선언이 정본이다. docs/TRINITY_CONSTITUTIONS.md 와 graph/trinity-constitutions/<위격>.json 은 render 가 만들고 check 가 대조한다.
내보내기는 각 위격의 저장소(airobotics-ailab/CHU_FATHER · CHU_SON · CHU_SPIRIT)가 고정 판으로 가져가 자기 헌법 조항으로 쓴다.

  python3 scripts/trinity_constitutions.py check | render | export <father|son|spirit>
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
DECLARATION = ROOT / "graph" / "trinity-constitutions.json"
VIEW = ROOT / "docs" / "TRINITY_CONSTITUTIONS.md"
EXPORTS = ROOT / "graph" / "trinity-constitutions"
PERSONS = ("father", "son", "spirit")
ARTICLE_KEYS = {"id", "title", "text", "layer", "words"}
LAYER_KO = {"floor": "바닥", "default": "기본값"}
CANON = "gj3447/bhgman graph/trinity-constitutions.json"


def fail(message):
    raise ValueError(message)


def local_file(root, value):
    rel = PurePosixPath(value) if isinstance(value, str) else fail("path is not a string")
    if rel.is_absolute() or ".." in rel.parts or str(rel) in {"", "."}:
        fail("unsafe path: " + str(value))
    path = root.joinpath(*rel.parts)
    if path.is_symlink():
        fail("symlinked source refused: " + value)
    if not path.is_file():
        fail("missing file: " + value)
    return path


def load(path=DECLARATION):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def validate(root, data):
    """원문 지문과 인용, 조항의 모양, 위격 셋, 바닥의 근거, 순서를 본다. 틀리면 ValueError — 칸이 빠진 모양도 ValueError 로 알린다."""
    try:
        return _validate(root, data)
    except (KeyError, TypeError, AttributeError, StopIteration) as exc:
        raise ValueError(f"declaration structure invalid: {type(exc).__name__} {exc}") from exc


def _validate(root, data):
    if data.get("schema") != "bhgman-trinity-constitutions/1" or data.get("authority") != "SECONDARY_AI":
        fail("schema or authorship boundary invalid")
    words = {}
    for word in data["words"]:
        if set(word) != {"id", "said_on", "path", "sha256", "authority", "text"} or word["id"] in words:
            fail("invalid or duplicate word: " + str(word.get("id")))
        if word["authority"] != "USER_PRIMARY" or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", word["said_on"]):
            fail("word authority or date invalid: " + word["id"])
        body = local_file(root, word["path"]).read_bytes()
        if hashlib.sha256(body).hexdigest() != word["sha256"]:
            fail("source digest mismatch: " + word["path"])
        if word["text"] not in body.decode("utf-8"):
            fail("word is not in its source file: " + word["id"])
        words[word["id"]] = word

    def cited(owner, ids, need):
        if not isinstance(ids, list) or (need and not ids):
            fail(f"{owner}: needs the user's words")
        for wid in ids:
            if wid not in words:
                fail(f"{owner}: cites a missing word {wid}")

    cited("request", data["request"], True)
    order = data["precedence"]["order"]
    if [row["rank"] for row in order] != list(range(1, len(order) + 1)) or len(order) < 2:
        fail("precedence ranks must run 1..n")
    if not order[-1]["label"].startswith("위격 헌법"):
        fail("the person constitutions come last in the precedence")
    cited("precedence", data["precedence"]["words"], True)
    trinity = data["trinity"]
    if trinity["layer"] != "floor" or not trinity["text"].strip():
        fail("the trinity article is a floor with text")
    cited("trinity", trinity["words"], True)
    acknowledged = {(row["person"], row["id"]) for row in data["unsourced_floors"]}
    if len(acknowledged) != len(data["unsourced_floors"]) or any(not row["note"].strip() for row in data["unsourced_floors"]):
        fail("unsourced floors must be listed once with a note")
    for row in data["unsourced_floors"]:
        # The owner may keep an unsourced floor without sourcing its content; that decision cites the owner's words.
        if "kept_by" in row:
            cited(f"unsourced floor {row['person']} {row['id']} kept", row["kept_by"], True)
    if [p["key"] for p in data["persons"]] != list(PERSONS):
        fail("persons must be father, son, spirit once each, in order")
    for person in data["persons"]:
        if not person["one_line"].strip() or not person["owns"] or not person["excludes"]:
            fail(f"{person['key']}: one_line, owns and excludes are required")
        cited(f"{person['key']} words", person["words"], True)
        seen = set()
        for article in person["articles"]:
            where = f"{person['key']} {article.get('id')}"
            if set(article) != ARTICLE_KEYS:
                fail(f"{where}: article keys differ")
            if article["id"] == trinity["id"]:
                fail(f"{where}: reuses the trinity article id — the export adds it")
            if article["id"] in seen:
                fail(f"{where}: duplicate article id")
            seen.add(article["id"])
            if article["layer"] not in LAYER_KO or not article["text"].strip():
                fail(f"{where}: layer or text invalid")
            if not re.fullmatch(r"[fd]-[a-z0-9-]+", article["id"]) or article["id"][0] != article["layer"][0]:
                fail(f"{where}: f- is a floor, d- is a default")
            unsourced = (person["key"], article["id"]) in acknowledged
            cited(where, article["words"], article["layer"] == "floor" and not unsourced)
            if unsourced and (article["layer"] != "floor" or article["words"]):
                fail(f"{where}: listed as an unsourced floor but it is not one")
            if unsourced:
                acknowledged.discard((person["key"], article["id"]))
        if not any(a["layer"] == "floor" for a in person["articles"]):
            fail(f"{person['key']}: no floor article")
    if acknowledged:
        fail("unsourced floor list names articles that do not exist: " + str(sorted(acknowledged)))
    return words


def plain(text):
    return text.replace("**", "")


def pointer(data, person):
    """각 위격 헌법이 싣는 삼위일체 조항 — 정본을 가리키고 그 위격만 정한다고 적는다."""
    trinity, precedence = data["trinity"], data["precedence"]
    words = list(dict.fromkeys(trinity["words"] + precedence["words"] + data["request"]))
    return {"id": trinity["id"], "title": "비행기맨은 삼위일체이고, 헌법 사이의 순서를 따른다", "layer": "floor", "words": words,
            "text": f"{trinity['text']} {precedence['text']} 이 헌법은 그 가운데 {person['name']}만 정한다. "
                    f"세 위격 헌법과 이 순서의 정본은 {CANON} 이다."}


def export(data, key):
    words = {w["id"]: w for w in data["words"]}
    person = next(p for p in data["persons"] if p["key"] == key)
    articles = [pointer(data, person)] + person["articles"]
    used = {wid for a in articles for wid in a["words"]} | set(person["words"])
    return {"schema": "bhgman-trinity-constitution-export/1", "key": key, "person": person["name"], "canonical": CANON,
            "one_line": person["one_line"], "articles": articles,
            "owner_words": [{"id": w["id"], "said_on": w["said_on"], "text": w["text"]}
                            for w in sorted(words.values(), key=lambda w: (w["said_on"], w["id"])) if w["id"] in used],
            "boundary": {"owns": person["owns"], "excludes": person["excludes"]},
            "peers": [{"person": p["name"], "repository": p["home"].split("/")[-1], "relation": plain(p["one_line"]).split(".")[0] + "."}
                      for p in data["persons"] if p["key"] != key]}


def markdown(data):
    words = {w["id"]: w for w in data["words"]}
    out = ["# 세 위격 헌법 — 성부 · 성자 · 성령", "",
           "<!-- generated from graph/trinity-constitutions.json by scripts/trinity_constitutions.py render; edit the declaration -->", "",
           "비행기맨의 세 위격이 무엇이고 무엇이 아닌지를 정한다. 조항의 글은 소유자의 말을 받아 AI 가 썼고(`SECONDARY_AI`), "
           "근거한 소유자의 말은 낱말 그대로 [아래](#소유자의-말)와 `provenance/` 에 있다. 각 위격의 저장소는 이 선언의 내보내기를 "
           "고정 판으로 가져가 자기 헌법으로 쓴다.", "",
           "## 헌법 사이의 순서", "", data["precedence"]["text"], ""]
    out += [f"{row['rank']}. {row['label']} — {row['where']}" for row in data["precedence"]["order"]]
    out += ["", f"(소유자의 말 {', '.join(data['precedence']['words'])})", "",
            "## 비행기맨은 삼위일체다", "", f"`{data['trinity']['id']}` · 바닥 — {data['trinity']['text']} "
            f"(소유자의 말 {', '.join(data['trinity']['words'])}; 정의의 원래 자리 [제1조]({data['trinity']['points_to']}))", ""]
    for person in data["persons"]:
        out += [f"## {person['name']}의 헌법", "", person["one_line"], "", f"위격의 저장소: `{person['home']}`", ""]
        for article in person["articles"]:
            said = f" (소유자의 말 {', '.join(article['words'])})" if article["words"] else ""
            out += [f"### `{article['id']}` {article['title']} · {LAYER_KO[article['layer']]}", "", article["text"] + said, ""]
        out += ["맡는 것:", ""] + [f"- {x}" for x in person["owns"]] + ["", "맡지 않는 것:", ""] + [f"- {x}" for x in person["excludes"]] + [""]
    if data["unsourced_floors"]:
        out += ["## 소유자의 말이 기록되지 않은 바닥", ""]
        out += [f"- {next(p['name'] for p in data['persons'] if p['key'] == row['person'])} `{row['id']}` — {row['note']}"
                + (f" (유지한 소유자의 말 {', '.join(row['kept_by'])})" if row.get("kept_by") else "")
                for row in data["unsourced_floors"]] + [""]
    out += ["## 소유자의 말", ""]
    out += [f"- `{w['id']}` {w['said_on']} — «{w['text']}» ([원문]({w['path'].replace('provenance/', '../provenance/')}))"
            for w in sorted(words.values(), key=lambda w: (w["said_on"], w["id"]))]
    return "\n".join(out) + "\n"


def texts(data):
    out = {VIEW: markdown(data)}
    for key in PERSONS:
        out[EXPORTS / f"{key}.json"] = json.dumps(export(data, key), ensure_ascii=False, indent=1) + "\n"
    return out


def main(argv):
    command = argv[0] if argv else "check"
    data = load()
    try:
        validate(ROOT, data)
    except (ValueError, KeyError, TypeError) as exc:
        print(f"invalid: {exc}", file=sys.stderr)
        return 1
    if command == "export" and len(argv) == 2 and argv[1] in PERSONS:
        print(json.dumps(export(data, argv[1]), ensure_ascii=False, indent=1))
        return 0
    generated = texts(data)
    if command == "render":
        EXPORTS.mkdir(exist_ok=True)
        for path, text in generated.items():
            path.write_text(text, encoding="utf-8")
        return 0
    if command != "check":
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    stale = [str(p.relative_to(ROOT)) for p, t in generated.items() if not p.is_file() or p.read_text(encoding="utf-8") != t]
    if stale:
        print("stale generated files: " + ", ".join(stale) + " — run render", file=sys.stderr)
        return 1
    print(f"ok: 위격 {len(data['persons'])} · 조항 {sum(len(p['articles']) for p in data['persons']) + 1} · 소유자의 말 {len(data['words'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
