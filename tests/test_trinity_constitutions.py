"""세 위격 헌법의 선언은 원문 없는 바닥, 지문이 틀린 원문, 위격·순서의 빠짐, 낡은 생성물을 거절한다."""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import trinity_constitutions as tc  # noqa: E402


def article(data, key, aid):
    return next(a for a in next(p for p in data["persons"] if p["key"] == key)["articles"] if a["id"] == aid)


class TrinityConstitutions(unittest.TestCase):
    def setUp(self):
        self.good = tc.load()

    def rejected(self, change):
        bad = copy.deepcopy(self.good)
        change(bad)
        with self.assertRaises((ValueError, KeyError, StopIteration)):
            tc.validate(ROOT, bad)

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
            person = next(p for p in self.good["persons"] if p["key"] == key)
            self.assertEqual({w["id"] for w in out["owner_words"]},
                             {w for a in out["articles"] for w in a["words"]} | set(person["words"]))
            self.assertEqual(len(out["peers"]), 2)

    def test_counterexamples_are_refused(self):
        cases = {
            "a floor with no user words": lambda d: article(d, "father", "f-no-domain").update(words=[]),
            "a word citing nothing that exists": lambda d: article(d, "son", "f-program").update(words=["w-none"]),
            "a word changed from its source": lambda d: d["words"][0].update(text="성부에는 도메인 지식이 조금 있어도 된다"),
            "a source file digest that does not match": lambda d: d["words"][0].update(sha256="0" * 64),
            "a person missing": lambda d: d["persons"].pop(),
            "persons out of order": lambda d: d["persons"].reverse(),
            "the person constitutions above the MOS constitution": lambda d: d["precedence"]["order"].reverse(),
            "a precedence without the user's words": lambda d: d["precedence"].update(words=[]),
            "a duplicated article id": lambda d: d["persons"][0]["articles"].append(copy.deepcopy(d["persons"][0]["articles"][0])),
            "the trinity article copied into a person again": lambda d: d["persons"][2]["articles"].append(
                {"id": "f-trinity-is-airplane-man", "title": "t", "text": "t", "layer": "floor", "words": ["w-identity"]}),
            "a default named like a floor": lambda d: article(d, "spirit", "d-swap-tool").update(layer="floor"),
            "an unsourced floor that is not acknowledged": lambda d: d["unsourced_floors"].pop(),
            "an acknowledged floor that does not exist": lambda d: d["unsourced_floors"].append(
                {"person": "son", "id": "f-none", "note": "없는 조항"}),
            "no request from the user": lambda d: d.update(request=[]),
            "a person keeping a word that does not exist": lambda d: d["persons"][1]["words"].append("w-none"),
        }
        for name, change in cases.items():
            with self.subTest(name):
                self.rejected(change)


if __name__ == "__main__":
    unittest.main()
