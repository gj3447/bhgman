"""세 위격 헌법의 선언은 원문 없는 바닥, 지문이 틀린 원문, 위격·순서의 빠짐, 낡은 생성물을 거절한다.

반례마다 그 규칙 하나만 어기게 고르고, 거절의 이유 문구까지 확인한다 — 다른 검사가 대신 걸려서 규칙이 지워진 것을
가리지 않게 하려는 것이다(2026-12-11 돌연변이 검증에서 KeyError 나 곁가지 거절이 규칙 삭제를 가렸다).
"""
import copy
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import trinity_constitutions as tc  # noqa: E402


def person(data, key):
    return next(p for p in data["persons"] if p["key"] == key)


def article(data, key, aid):
    return next(a for a in person(data, key)["articles"] if a["id"] == aid)


class TrinityConstitutions(unittest.TestCase):
    def setUp(self):
        self.good = tc.load()

    def rejected(self, change, reason, root=ROOT):
        bad = copy.deepcopy(self.good)
        change(bad)
        with self.assertRaises(ValueError) as caught:
            tc.validate(root, bad)
        self.assertIn(reason, str(caught.exception))

    def test_the_declaration_is_valid_and_generated_files_match(self):
        tc.validate(ROOT, self.good)
        for path, text in tc.texts(self.good).items():
            self.assertEqual(path.read_text(encoding="utf-8"), text, path.name)

    def test_each_export_points_to_this_canon_and_keeps_one_trinity_article(self):
        for key in tc.PERSONS:
            out = tc.export(self.good, key)
            ids = [a["id"] for a in out["articles"]]
            self.assertEqual(ids.count("f-trinity-is-airplane-man"), 1)
            self.assertNotIn("f-precedence", ids)
            self.assertNotIn("d-three-together", ids)
            self.assertIn(tc.CANON, out["articles"][0]["text"])
            self.assertEqual({w["id"] for w in out["owner_words"]},
                             {w for a in out["articles"] for w in a["words"]} | set(person(self.good, key)["words"]))
            self.assertEqual(len(out["peers"]), 2)

    def test_owner_words_must_come_verbatim_from_a_pinned_safe_source(self):
        first = self.good["words"][0]
        real = ROOT / first["path"]
        cases = {
            "word is not in its source file": lambda d: d["words"][0].update(text="성부에는 도메인 지식이 조금 있어도 된다"),
            "source digest mismatch": lambda d: d["words"][0].update(sha256="0" * 64),
            "unsafe path": lambda d: d["words"][0].update(path=str(real)),
            "unsafe path: provenance/../": lambda d: d["words"][0].update(path="provenance/../" + first["path"]),
            "word authority or date invalid": lambda d: d["words"][0].update(authority="SECONDARY_AI"),
            "invalid or duplicate word": lambda d: d["words"].append(copy.deepcopy(d["words"][0])),
            "schema or authorship boundary invalid": lambda d: d.update(authority="USER_PRIMARY"),
        }
        for reason, change in cases.items():
            with self.subTest(reason):
                self.rejected(change, reason)
        self.rejected(lambda d: d.update(schema="bhgman-trinity-constitutions/0"), "schema or authorship boundary invalid")

    def test_a_symlinked_source_is_refused_even_when_its_bytes_match(self):
        first = self.good["words"][0]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(ROOT / "provenance", root / "provenance")
            (root / "provenance" / "link.txt").symlink_to(root / first["path"])
            self.rejected(lambda d: d["words"][0].update(path="provenance/link.txt"), "symlinked source refused", root)

    def test_precedence_and_trinity_rules_each_stand_alone(self):
        def last_not_persons(d):
            order = d["precedence"]["order"]
            order[1]["label"], order[2]["label"] = order[2]["label"], order[1]["label"]

        self.rejected(last_not_persons, "the person constitutions come last")
        self.rejected(lambda d: d["precedence"]["order"][1].update(rank=3), "precedence ranks must run 1..n")
        self.rejected(lambda d: d["precedence"].update(words=[]), "precedence: needs the user's words")
        self.rejected(lambda d: d["trinity"].update(layer="default"), "the trinity article is a floor with text")
        self.rejected(lambda d: d["trinity"].update(words=[]), "trinity: needs the user's words")
        self.rejected(lambda d: d.update(request=[]), "request: needs the user's words")

    def test_person_rules_each_stand_alone(self):
        def only_defaults(d):
            p = person(d, "father")
            p["articles"] = [a for a in p["articles"] if a["layer"] == "default"]

        cases = {
            "persons must be father, son, spirit once each, in order": lambda d: d["persons"].reverse(),
            "father: one_line, owns and excludes are required": lambda d: person(d, "father").update(owns=[]),
            "son: one_line, owns and excludes are required": lambda d: person(d, "son").update(excludes=[]),
            "son words: cites a missing word w-none": lambda d: person(d, "son")["words"].append("w-none"),
            "father: no floor article": only_defaults,
            "reuses the trinity article id": lambda d: person(d, "spirit")["articles"].append(
                {"id": "f-trinity-is-airplane-man", "title": "t", "text": "t", "layer": "floor", "words": ["w-identity"]}),
            "duplicate article id": lambda d: person(d, "father")["articles"].append(copy.deepcopy(person(d, "father")["articles"][1])),
            "f- is a floor, d- is a default": lambda d: article(d, "spirit", "d-swap-tool").update(layer="floor"),
            "father f-no-domain: needs the user's words": lambda d: article(d, "father", "f-no-domain").update(words=[]),
            "son f-program: cites a missing word w-none": lambda d: article(d, "son", "f-program").update(words=["w-none"]),
            "article keys differ": lambda d: article(d, "son", "f-program").update(note="x"),
        }
        for reason, change in cases.items():
            with self.subTest(reason):
                self.rejected(change, reason)

    def test_the_unsourced_floor_list_is_exact(self):
        self.rejected(lambda d: d["unsourced_floors"].pop(), "needs the user's words")
        self.rejected(lambda d: d["unsourced_floors"].append({"person": "son", "id": "f-program", "note": "근거 있는 바닥"}),
                      "listed as an unsourced floor but it is not one")
        self.rejected(lambda d: d["unsourced_floors"].append({"person": "son", "id": "d-swap-father", "note": "기본값"}),
                      "listed as an unsourced floor but it is not one")
        self.rejected(lambda d: d["unsourced_floors"].append({"person": "son", "id": "f-none", "note": "없는 조항"}),
                      "names articles that do not exist")
        self.rejected(lambda d: d["unsourced_floors"].append(copy.deepcopy(d["unsourced_floors"][0])),
                      "unsourced floors must be listed once with a note")

    def test_keeping_an_unsourced_floor_cites_existing_owner_words(self):
        self.rejected(lambda d: d["unsourced_floors"][0].update(kept_by=["w-none"]), "cites a missing word w-none")
        self.rejected(lambda d: d["unsourced_floors"][0].update(kept_by=[]), "needs the user's words")

    def test_a_missing_field_is_a_reasoned_refusal_not_a_crash(self):
        self.rejected(lambda d: person(d, "father").pop("words"), "declaration structure invalid")
        self.rejected(lambda d: d.pop("trinity"), "declaration structure invalid")


class CommandLine(unittest.TestCase):
    """`check` 를 실제 명령으로 돌려 낡은 생성물을 거절하는지 본다 — 임시 사본에서."""

    def copy(self, tmp):
        for part in ("scripts", "graph", "docs", "provenance"):
            shutil.copytree(ROOT / part, Path(tmp) / part)
        return Path(tmp) / "scripts" / "trinity_constitutions.py"

    def test_check_passes_fresh_files_and_fails_stale_ones(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = self.copy(tmp)
            fresh = subprocess.run([sys.executable, str(script), "check"], capture_output=True, text=True)
            self.assertEqual(fresh.returncode, 0, fresh.stderr)
            view = Path(tmp) / "docs" / "TRINITY_CONSTITUTIONS.md"
            view.write_text(view.read_text(encoding="utf-8") + "\n손으로 고친 줄\n", encoding="utf-8")
            stale = subprocess.run([sys.executable, str(script), "check"], capture_output=True, text=True)
            self.assertEqual(stale.returncode, 1)
            self.assertIn("stale generated files: docs/TRINITY_CONSTITUTIONS.md", stale.stderr)

    def test_check_refuses_an_invalid_declaration(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = self.copy(tmp)
            decl = Path(tmp) / "graph" / "trinity-constitutions.json"
            decl.write_text(decl.read_text(encoding="utf-8").replace('"authority": "SECONDARY_AI"', '"authority": "USER_PRIMARY"', 1),
                            encoding="utf-8")
            run = subprocess.run([sys.executable, str(script), "check"], capture_output=True, text=True)
            self.assertEqual(run.returncode, 1)
            self.assertIn("schema or authorship boundary invalid", run.stderr)


if __name__ == "__main__":
    unittest.main()
