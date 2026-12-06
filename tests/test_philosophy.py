import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from scripts.philosophy import ROOT, read_map, river, source_record


@unittest.skipUnless(shutil.which("river-graph"), "requires river-graph")
class PhilosophyGraph(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.check_output([sys.executable, "cli.py", "philosophy"], cwd=ROOT)
        cls.report = json.loads(out)
        cls.facets = {f["uid"].rsplit(":", 1)[1]: f for f in cls.report["topics"]}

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
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "mutated.ttl"
            for i, data in enumerate(changes):
                with self.subTest(i=i):
                    path.write_text(data)
                    with self.assertRaisesRegex(ValueError, "Conforms: False"):
                        river("shacl", "--input", path, "--shapes", graph / "philosophy.shacl.ttl")

    def test_provenance_checks_bytes_passage_and_user_attribution(self):
        poem = self.report["sources"]["source:history:faith-poem"]
        row = {"source": poem["uid"], "digest": poem["sha256"], "sourceKind": poem["kind"],
               "sourceTitle": poem["title"], "path": poem["path"], "anchor": poem["anchor"]}
        for change, error in [({"digest": "0" * 64}, "SHA-256"), ({"anchor": "missing passage"}, "인용 위치"),
                              ({"sourceKind": "bhgman:philosophy:UserWords"}, "출처 구분")]:
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, error):
                source_record(ROOT, self.report["source_revision"], {**row, **change}, {})
