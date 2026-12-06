import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts import bhg_native as native


class NativeOwnerStudy(unittest.TestCase):
    def test_only_pinned_bytes_of_the_registered_module_supply_owner_data(self):
        raw = b"# Example\n\n```turtle\n<a> <b> <c> .\n```\n"
        profile = {"module": "example-module", "revision": "1" * 40, "digest": hashlib.sha256(raw).hexdigest(),
                   "study": "research:work:test-study:HOW_TO"}
        nodes = {"bhgman:research:agent-os": {"module_uid": "example-module"}}
        with (patch.object(native, "verify_research_home", return_value=(Path("private"), "2" * 40)),
              patch.object(native, "git_blob", return_value=raw) as read):
            self.assertEqual(native.owner_graph(profile, nodes), b"<a> <b> <c> .\n")
            read.assert_called_once_with(Path("private"), "1" * 40, ".research/records/test-study/HOW_TO.source")
            with self.assertRaisesRegex(ValueError, "해시"):
                native.owner_graph({**profile, "digest": "0" * 64}, nodes)
            with self.assertRaisesRegex(ValueError, "모듈 UID"):
                native.owner_graph({**profile, "module": "different"}, nodes)


@unittest.skipUnless(shutil.which("river-graph"), "requires the installed RDF and SHACL tools")
class NativeGraph(unittest.TestCase):
    root = Path(__file__).resolve().parents[1]
    graph = root / "graph"

    def test_public_cli_separates_proposed_definition_plan_trial_and_field_acceptance(self):
        raw = subprocess.check_output([sys.executable, self.root / "cli.py", "trinity", "native"])
        result = json.loads(raw)
        self.assertEqual(result["authority"], "SECONDARY_AI_WORKING_DEFINITION")
        self.assertEqual(result["application"], "bhgman:program:mos")
        self.assertEqual(result["field_acceptance"], "bhgman:native:Unverified")
        self.assertNotIn("planned_jobs", result)
        self.assertTrue(all("primary_sources" not in row for row in result["evidence"]))
        techniques = {t["uid"]: t for t in result["techniques"]}
        self.assertEqual(techniques["bhgman:native:judgment"]["lead"], "bhgman:trinity:son")
        self.assertEqual(techniques["bhgman:native:resume"]["depends_on"], ["bhgman:native:judgment"])
        self.assertEqual(techniques["bhgman:native:policy-reuse"]["kind"], "bhgman:native:extension")
        evidence = {e["uid"]: e for e in result["evidence"]}
        self.assertEqual(evidence["bhgman:native:plan-read"]["result"], "bhgman:native:Planned")
        self.assertEqual(evidence["bhgman:native:trial"]["basis"], "bhgman:native:OwnerRunRecord")

    def test_shapes_reject_role_swaps_unbound_judgment_and_evidence_promotion(self):
        good = (self.graph / "bhg-native.ttl").read_text()
        changes = [
            ("n:fieldAcceptance n:Unverified", "n:fieldAcceptance n:Accepted"),
            ('n:authority "SECONDARY_AI_WORKING_DEFINITION"', 'n:authority "USER_PRIMARY"'),
            ("n:dependsOn n:requirement, n:observation", "n:dependsOn n:requirement"),
            ("n:order 4 ;", "n:order 2 ;"),
            ("n:basis n:QueryReplay ; n:result n:Planned", "n:basis n:OwnerRunRecord ; n:result n:ModelHeld"),
            ("n:basis n:OwnerRunRecord ; n:result n:ModelHeld", "n:basis n:QueryReplay ; n:result n:ModelHeld"),
            ("n:extension n:method-selection, n:policy-reuse", "n:extension n:method-selection, n:resume"),
            ("n:lead person:son", "n:lead person:spirit"),
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.ttl"
            for old, new in changes:
                with self.subTest(change=new):
                    self.assertIn(old, good)
                    path.write_text(good.replace(old, new, 1))
                    with self.assertRaisesRegex(ValueError, "Conforms: False"):
                        native.rows(self.graph, path)

    def test_private_job_prerequisite_cannot_cross_a_case(self):
        public = (self.graph / "bhg-native.ttl").read_text()
        fixture = '''
          n:plan-read n:plannedJob n:one, n:two ; n:selectedWork "example" ; n:divisionDigest "%s" .
          n:one a n:PlannedJob ; n:case "A" ; n:jobKey "first" ; n:method "generate" .
          n:two a n:PlannedJob ; n:case "A" ; n:jobKey "second" ; n:method "read" ; n:requiresJob n:one .
        ''' % ("0" * 64)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "snapshot.ttl"
            path.write_text(public + fixture)
            rows = native.rows(self.graph, path)
            self.assertTrue(any(r.get("jobKey") == "second" and r.get("requires") == "first" for r in rows))
            path.write_text(public + fixture.replace('n:case "A"', 'n:case "B"', 1))
            with self.assertRaisesRegex(ValueError, "Conforms: False"):
                native.rows(self.graph, path)
