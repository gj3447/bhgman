import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts.trinity_domain import validate_graph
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
        self.assertNotIn("development", result)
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

    def test_public_development_returns_only_the_followup_reference(self):
        atlas = json.loads((self.graph / "research-atlas.json").read_bytes())
        nodes = {node["uid"]: node for node in atlas["nodes"]}
        with patch.object(native, "owner_graph", side_effect=AssertionError("unexpected private read")):
            result = native.native(nodes, development=True)
        dev = result["development"]
        self.assertEqual(set(dev), {"uid", "observed_at", "scope", "study", "field_acceptance"})
        self.assertEqual(dev["study"]["uid"], "research:work:bhgman-mos-development-20261206:HOW_TO")
        self.assertNotEqual(dev["study"]["revision"], result["study"]["revision"])

    def test_development_preserves_conditions_and_rejects_evidence_promotion(self):
        # Anonymous two-case board and independent facts; no private data or checkouts needed.
        digest, rev = "0" * 64, "1" * 40
        public = (self.graph / "bhg-native.ttl").read_text()
        original = f'n:plan-read n:selectedWork "demo" ; n:divisionDigest "{digest}" ; n:plannedJob d:a, d:b .\n'
        records = f'''
          d:at-1818 d:board d:board1 ; d:record d:left, d:right, d:trial, d:load, d:restart .
          d:board1 a d:Board ; d:workKey "demo" ; d:previousDivision n:plan-read ; d:basis n:QueryReplay ;
            d:cardStatus "ready" ; d:proposedAction "RUN" ; d:divisionState n:Planned ; d:lastDecision "held" ;
            d:parentDigest "{digest}" ; d:programDigest "{digest}" ; d:divisionDigest "{digest}" ; d:source d:origin .
          d:origin a d:GitArtifact ; d:revision "{rev}" ; d:sha256 "{digest}" ;
            prov:atLocation <https://example.invalid/repo/blob/{rev}/file> .
          d:trial a d:CandidateTrial ; d:basis n:OwnerRunRecord ; d:state d:CandidateCoverageOnly .
          d:load a d:LoadKnowledge ; d:basis d:OwnerKnowledge ; d:state d:IntegrationOpen ;
            d:documented "reference" ; d:estimated "model" .
          d:restart a d:ResumeTrial ; d:basis n:OwnerRunRecord ; d:state d:ReceiverScoped .
        '''
        for node in ("left", "right", "trial", "load", "restart"):
            records += f'd:{node} dc:title "{node}" ; d:finding "seen" ; d:scope "fixture" ; d:next "recheck" ; d:source d:origin .\n'
        for case, job, node in (("A", "a", "left"), ("B", "b", "right")):
            original += f'd:{job} a n:PlannedJob ; n:case "{case}" ; n:jobKey "{job}" ; n:method "inspect" ; n:requiresJob d:{job}0 .\n'
            original += f'n:plan-read n:plannedJob d:{job}0 . d:{job}0 a n:PlannedJob ; n:case "{case}" ; n:jobKey "{job}0" ; n:method "prepare" .\n'
            records += f'd:{node} a d:CaseReview ; d:case "{case}" ; d:job d:{job} ; d:basis n:OwnerRunRecord ; d:state n:ModelHeld ; d:nextSource d:origin .\n'
        for node, keys in (("trial", ["missing_candidates", "attempts", "human_questions"]),
                           ("restart", ["deliveries", "effects"])):
            records += f'd:{node} d:baseline "first" ; d:variant "second" .\n'
            for key in keys:
                records += f'd:{node} d:measure [ d:key "{key}" ; d:unit "count" ; d:before 3 ; d:after 2 ] .\n'
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "snapshot.ttl"
            path.write_text(public + original)
            with patch.object(native, "owner_graph", return_value=records.encode()):
                result = native.development_snapshot(self.graph, path, {}, True)
            findings = {row["title"]: row for row in result["findings"]}
            self.assertEqual(findings["restart"]["measures"]["effects"], {"before": 3, "after": 2, "unit": "count"})
            self.assertEqual(findings["left"]["jobKey"], "a")
            self.assertEqual(findings["left"]["next_basis"], "board_record")
            self.assertEqual(findings["restart"]["next_basis"], "study_followup")
            self.assertEqual(result["board"]["divisionState"], "bhgman:native:Planned")
            for old, new in [('d:workKey "demo"', 'd:workKey "foreign"'), ("d:job d:a ;", "d:job d:b ;"),
                             ("d:state d:CandidateCoverageOnly", "d:state d:QuestionsResolved"),
                             ("d:state d:IntegrationOpen", "d:state d:EquipmentAccepted"),
                             ('d:key "effects"', 'd:key "deliveries"'), ('d:after 2', 'd:after -1')]:
                with self.subTest(change=new):
                    self.assertIn(old, records)
                    path.write_text(public + original + records.replace(old, new, 1))
                    with self.assertRaisesRegex(ValueError, "Conforms: False"):
                        validate_graph(path, self.graph / "mos-development.shacl.ttl")
