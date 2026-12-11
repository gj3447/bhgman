import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from scripts.philosophy import ROOT, read_map, source_record
from scripts.trinity_domain import river


@unittest.skipUnless(shutil.which("river-graph"), "requires river-graph")
class PhilosophyGraph(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.check_output([sys.executable, "cli.py", "philosophy"], cwd=ROOT)
        cls.report = json.loads(out)
        cls.facets = {f["uid"].rsplit(":", 1)[1]: f for f in cls.report["topics"]}

    def test_technical_links_have_a_stable_tiebreak(self):
        for topic in self.facets.values():
            self.assertEqual(topic["technical_records"], sorted(topic["technical_records"]))

    def test_provenance_preserves_qualified_roles_and_competing_readings(self):
        self.assertEqual(self.report["authority"], "SECONDARY_AI")
        axis, = self.facets["height"]["atlas_nodes"]
        self.assertEqual([p["role"] for p in axis["qualified_participants"]], ["apex", "substrate", "end"])
        voice = self.facets["voice"]
        self.assertEqual({n["reading_status"] for n in voice["atlas_nodes"] if "reading_status" in n},
                         {"SOURCE_OPEN_AXIS", "HISTORICAL_TRACE", "AI_READING_NOT_CANON", "AI_HYPOTHESIS_NOT_CANON"})
        self.assertEqual(voice["open_questions"][0]["state"], "NOT_ASSERTED")
        poem = self.report["sources"]["source:history:faith-poem"]
        self.assertEqual(poem["content_authority"], "UNSPECIFIED")
        self.assertEqual(poem["kind"], "bhgman:philosophy:AuthorPoem")
        self.assertIn("#L", poem["url"])

    def test_spectrum_links_the_creed_and_scoped_foundations(self):
        topic = self.facets["altitude-spectrum"]
        creed = self.report["sources"]["bhgman:source:altitude-creed"]
        self.assertIn(creed["uid"], topic["evidence"])
        self.assertEqual(creed["kind"], "bhgman:philosophy:UserWords")
        self.assertEqual({link.rsplit("/", 1)[1] for link in topic["technical_records"]},
                         {"CONSTITUTION.md", "PHILOSOPHY.md"})

    def test_comparisons_have_scoped_claims_and_immutable_code_references(self):
        works = [c for f in self.facets.values() for c in f["comparisons"]]
        self.assertEqual({c["year"] for c in works if "year" in c}, {"1962", "1988", "1991", "1998", "2007", "2019"})
        software = [c for c in works if c["workKind"] == "bhgman:philosophy:OpenSource"]
        self.assertEqual({c["workTitle"] for c in software}, {"Augeas", "Lean 4", "Open Policy Agent", "in-toto"})
        for c in software:
            self.assertIn("/blob/" + c["revision"] + "/", c["url"])
        for c in works:
            self.assertNotIn(c["work"], self.report["sources"])
            self.assertTrue(c["basis"] and c["boundary"])

    def test_topic_filter_keeps_only_its_evidence(self):
        out = subprocess.check_output([sys.executable, "cli.py", "philosophy", "--topic", "gyro"], cwd=ROOT)
        scoped = json.loads(out)
        self.assertEqual(scoped["topics"], [self.facets["gyro"]])
        self.assertEqual(set(scoped["sources"]), set(self.facets["gyro"]["evidence"]))
        self.assertIn("bhgman:gyro", self.facets["gyro"]["technical_records"])
        with self.assertRaisesRegex(ValueError, "알 수 없는 주제"):
            read_map("unknown")

    def test_shapes_reject_paper_as_source_ratification_and_moving_code_reference(self):
        graph = ROOT / "graph"
        original = (graph / "philosophy.ttl").read_text()
        changes = [
            original + "\nph:voice prov:wasDerivedFrom ph:work-haraway .",
            original + '\nph:voice ph:authority "USER_PRIMARY" .',
            original.replace("/blob/b993ce902243a6d7b607c3895b4f67789d69e245/", "/blob/master/"),
            original.replace("ph:relation ph:Counterpoint", "ph:relation ph:ProvesIdentity"),
            original.replace("rdf:subject <sym:Concept:usl> ; rdf:predicate ph:extends ; rdf:object <sym:Concept:hswm>",
                             "rdf:subject <sym:Concept:hswm> ; rdf:predicate ph:extends ; rdf:object <sym:Concept:usl>"),
            original.replace('ph:authority "SECONDARY_AI" ; dc:source <bhgman:source:constitution-v17>',
                             'ph:authority "USER_PRIMARY" ; dc:source <bhgman:source:constitution-v17>'),
            original.replace("tc:observedBy <bhgman:trinity:spirit>", "tc:observedBy <bhgman:trinity:son>"),
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "mutated.ttl"
            for i, data in enumerate(changes):
                with self.subTest(i=i):
                    path.write_text(data)
                    with self.assertRaisesRegex(ValueError, "Conforms: False"):
                        river("shacl", "--input", path, "--shapes", graph / "philosophy.shacl.ttl")

    def test_bridge_exposes_source_backed_claims_and_scoped_examples(self):
        result = read_map("omc-hswm-usl")
        topic, = result["topics"]
        claims = {c["uid"].rsplit(":", 1)[1]: c for c in topic["claims"]}
        self.assertEqual(claims["usl-hswm"]["subject"], "sym:Concept:usl")
        self.assertEqual(claims["usl-hswm"]["object"], "sym:Concept:hswm")
        self.assertEqual(claims["usl-longinus"]["object"], "sym:AbstractNode:롱기누스")
        self.assertEqual(claims["usl-hswm"]["source"], "source:user:usl-definition")
        self.assertEqual(claims["usl-longinus"]["source"], "source:user:usl-definition")
        for c in claims.values():
            source = result["sources"][c["source"]]
            self.assertEqual(source["kind"].endswith("UserWords"), c["authority"] == "USER_PRIMARY")
        self.assertIn("/USL/blob/", result["sources"]["source:user:usl-definition"]["original_url"])
        self.assertNotEqual(result["sources"]["source:user:usl-definition"]["revision"], result["source_revision"])
        outcomes = {(x["observation"]["revision"], x["decision"], x["reason"]) for x in topic["examples"]}
        self.assertEqual(outcomes, {("R3", "PASS", "CRITERION_MET"), ("R2", "HOLD", "SCOPE_MISMATCH")})
        self.assertTrue(all(x["scope"] == "ILLUSTRATIVE_ONLY" for x in topic["examples"]))

    def test_decision_is_computed_from_the_linked_observation(self):
        graph = ROOT / "graph"
        data = (graph / "philosophy.ttl").read_text()
        observation = 'ph:product ph:product-A ; ph:productRevision "R3" ; ph:toolVersion ph:inspector-v1 ; ph:failed 0'
        self.assertEqual(data.count(observation), 1)
        changes = [("product-A", "product-B", "SCOPE_MISMATCH"), ("inspector-v1", "inspector-v2", "SCOPE_MISMATCH"),
                   ("failed 0", "failed 1", "CRITERION_FAILED")]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "example.ttl"
            for before, after, reason in changes:
                with self.subTest(after=after):
                    path.write_text(data.replace(observation, observation.replace(before, after)))
                    rows = river("rdf-query", "--input", path, "--query", graph / "philosophy.rq", "--engine", "oxigraph")["rows"]
                    bound, = [r for r in rows if (r.get("example") or {}).get("value") == "bhgman:philosophy:matching-revision"]
                    self.assertEqual((bound["exampleDecision"]["value"], bound["reason"]["value"]), ("HOLD", reason))

    def test_provenance_checks_bytes_passage_and_user_attribution(self):
        poem = self.report["sources"]["source:history:faith-poem"]
        row = {"source": poem["uid"], "digest": poem["sha256"], "sourceKind": poem["kind"],
               "sourceTitle": poem["title"], "path": poem["path"], "anchor": poem["anchor"]}
        for change, error in [({"digest": "0" * 64}, "SHA-256"), ({"anchor": "missing passage"}, "인용 위치"),
                              ({"sourceKind": "bhgman:philosophy:UserWords"}, "출처 구분")]:
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, error):
                source_record(ROOT, self.report["source_revision"], {**row, **change}, {})
