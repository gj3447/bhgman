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

    def test_knowledge_boundary_needs_the_user_source_and_executable_graph_contract(self):
        self.rejected(lambda d: d["articles"][0]["sources"].remove("bhgman:constitution:source:trinity-domain"))
        self.rejected(lambda d: d["articles"][0]["domain_contract"].pop("shapes"))
        self.rejected(lambda d: d["articles"][0]["domain_contract"].update(query="graph/missing.rq"))

    def test_altitude_amendment_preserves_the_domain_contract_and_its_own_sources(self):
        def drop_older_boundary(d):
            uid = "bhgman:constitution:source:trinity-domain"
            d["sources"] = [s for s in d["sources"] if s["uid"] != uid]
            for article in d["articles"]:
                article["sources"] = [s for s in article["sources"] if s != uid]
            del d["articles"][0]["domain_contract"]

        self.rejected(drop_older_boundary)
        for name in ("altitude", "gyro", "gyro-balance", "altitude-creed", "altitude-foundations"):
            uid = f"bhgman:constitution:source:{name}"
            with self.subTest(source=uid):
                self.rejected(lambda d: d["articles"][0]["sources"].remove(uid))

    def test_implementation_claim_needs_files_and_names_what_is_missing(self):
        self.rejected(lambda d: d["articles"][2]["implementation"].update(paths=["scripts/no_such_runner.py"]))
        self.rejected(lambda d: d["articles"][2]["implementation"].update(paths=[]))
        self.rejected(lambda d: d["articles"][2]["implementation"].update(remaining=""))
        self.rejected(lambda d: d["articles"][2]["implementation"].update(status="DEPLOYED"))
        self.rejected(lambda d: d["articles"][2]["implementation"].update(paths=["../THE_GREAT_FLOW/README.md"]))

    def test_completion_needs_a_deciding_check_that_runs_its_evidence(self):
        self.rejected(lambda d: d["articles"][0]["criterion"].update(evaluation="MET"))
        self.rejected(lambda d: d["articles"][0]["criterion"].update(evidence="README.md"))
        self.rejected(lambda d: d["articles"][0]["criterion"].update(counterexample=""))
        self.rejected(lambda d: d["articles"][4]["criterion"].pop("check"))
        self.rejected(lambda d: d["articles"][4]["criterion"].update(evaluation="NOT_EVALUATED"))
        self.rejected(lambda d: d["articles"][4]["criterion"]["check"].update(scope=""))
        self.rejected(lambda d: d["articles"][4]["criterion"]["check"].update(command=["python3", "-c", "pass"]))
        self.rejected(lambda d: d["articles"][4]["criterion"]["check"].update(command=["true"]))

    def test_evaluator_reports_a_declared_result_the_check_contradicts(self):
        import subprocess
        articles, _ = constitution.validate(ROOT, self.good)
        declared = [a["number"] for a in articles if a["criterion"]["evaluation"] == "MET"]
        self.assertTrue(declared)

        def exits(code):
            return lambda command, **_kwargs: subprocess.CompletedProcess(command, code, "", "")
        failing = {r["article"]: r for r in constitution.evaluate(ROOT, articles, run=exits(1))}
        self.assertTrue(all(failing[n]["observed"] == "NOT_MET" and not failing[n]["agrees"] for n in declared))
        # A dependency that cannot be read is neither a pass nor a violation.
        absent = {r["article"]: r for r in constitution.evaluate(ROOT, articles, run=exits(constitution.UNAVAILABLE))}
        self.assertTrue(all(absent[n]["observed"] == "UNAVAILABLE" and absent[n]["agrees"] for n in declared))
        unchecked = [r for r in failing.values() if r["observed"] == "NO_CHECK"]
        self.assertTrue(unchecked and all(r["declared"] == "NOT_EVALUATED" for r in unchecked))

    def test_queries_return_the_article_and_open_work(self):
        self.assertEqual(constitution.main(["show", "1"]), 0)
        self.assertEqual(constitution.main(["next"]), 0)
        self.assertEqual(constitution.main(["show", "11"]), 1)


if __name__ == "__main__":
    unittest.main()
