"""The constitution declaration must reject drift, promotion and claims without evidence."""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import constitution  # noqa: E402


class ConstitutionDeclaration(unittest.TestCase):
    def setUp(self):
        self.good = json.loads(constitution.DECLARATION.read_text(encoding="utf-8"))

    def rejected(self, change):
        bad = copy.deepcopy(self.good)
        change(bad)
        with self.assertRaises((ValueError, KeyError)):
            constitution.validate(ROOT, bad)

    def test_current_declaration_covers_every_article(self):
        articles, _ = constitution.validate(ROOT, self.good)
        self.assertEqual([a["number"] for a in articles], list(range(1, 11)))

    def test_changed_text_needs_a_reviewed_pin(self):
        self.rejected(lambda d: d["constitution"].update(sha256="0" * 64))
        self.rejected(lambda d: d["constitution"].update(version="9.9"))

    def test_missing_or_relabelled_article(self):
        self.rejected(lambda d: d["articles"].pop())
        self.rejected(lambda d: d["articles"][2].update(label="실행기"))
        self.rejected(lambda d: d["articles"][0].update(anchor="article-2"))

    def test_ai_design_cannot_become_user_authority_or_measurement(self):
        self.rejected(lambda d: d["articles"][1]["problem"].update(authority="USER_PRIMARY"))
        self.rejected(lambda d: d["articles"][1]["problem"].update(observed_incidence=0.4))
        self.rejected(lambda d: d["constitution"].update(draft_authority="USER_PRIMARY"))
        self.rejected(lambda d: d["constitution"].update(adoption="RATIFIED"))

    def test_user_source_must_exist_and_contain_the_quote(self):
        self.rejected(lambda d: d["sources"][3].update(quote="영토"))
        self.rejected(lambda d: d["sources"][3].update(sha256="0" * 64))
        self.rejected(lambda d: d["articles"][0]["sources"].append("bhgman:constitution:source:missing"))
        self.rejected(lambda d: d["constitution"].update(request_source="bhgman:constitution:source:poem"))

    def test_implementation_claim_needs_files_and_names_what_is_missing(self):
        self.rejected(lambda d: d["articles"][2]["implementation"].update(paths=["scripts/no_such_runner.py"]))
        self.rejected(lambda d: d["articles"][2]["implementation"].update(paths=[]))
        self.rejected(lambda d: d["articles"][2]["implementation"].update(remaining=""))
        self.rejected(lambda d: d["articles"][2]["implementation"].update(status="DEPLOYED"))
        self.rejected(lambda d: d["articles"][2]["implementation"].update(paths=["../THE_GREAT_FLOW/README.md"]))

    def test_completion_needs_evidence(self):
        self.rejected(lambda d: d["articles"][4]["criterion"].update(evaluation="MET"))
        self.rejected(lambda d: d["articles"][4]["criterion"].update(evidence="README.md"))
        self.rejected(lambda d: d["articles"][4]["criterion"].update(counterexample=""))

    def test_queries_return_the_article_and_open_work(self):
        self.assertEqual(constitution.main(["show", "1"]), 0)
        self.assertEqual(constitution.main(["next"]), 0)
        self.assertEqual(constitution.main(["show", "11"]), 1)


if __name__ == "__main__":
    unittest.main()
