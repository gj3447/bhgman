import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts.trinity_domain import river
from scripts.agent_os_research import role_graph


@unittest.skipUnless(shutil.which("river-graph"), "requires the installed RDF and SHACL tools")
class AgentOSResearch(unittest.TestCase):
    root = Path(__file__).resolve().parents[1]
    graph = root / "graph"

    def query(self, *args):
        raw = subprocess.check_output([sys.executable, str(self.root / "cli.py"), "trinity", "readiness", *args])
        return json.loads(raw)

    def test_next_is_decided_by_local_results_and_prerequisites(self):
        all_rows = self.query()
        self.assertEqual(all_rows["profile_verdict"], "OPEN")
        gates = {gate["uid"]: gate for gate in all_rows["gates"]}
        domain = gates["bhgman:readiness:domain"]
        self.assertEqual(domain["state"], "bhgman:readiness:ScopedPass")
        self.assertCountEqual(domain["programs"], ["bhgman:program:recover-file", "bhgman:program:check-report"])
        self.assertEqual(domain["lead"], "bhgman:trinity:son")
        self.assertIn("bhgman:readiness:memory", gates["bhgman:readiness:integration"]["open_prerequisites"])
        frontier = self.query("--next")
        self.assertEqual([g["uid"] for g in frontier["gates"]], ["bhgman:readiness:authority-gate", "bhgman:readiness:recovery"])
        self.assertEqual({s["title"] for s in frontier["sources"]}, {"Open Policy Agent", "LangGraph checkpoint saver"})
        for gate in gates.values():
            self.assertTrue((self.root / gate["local_path"]).is_file())
            self.assertEqual(len(gate["sources"]), len(set(gate["sources"])))

    def test_sources_resolve_to_versioned_papers_code_and_specifications(self):
        result = self.query("--sources")
        self.assertNotIn("gates", result)
        sources = {s["uid"]: s for s in result["sources"]}
        self.assertEqual(len(sources), len(result["sources"]))
        self.assertIn("2403.16971v5", sources["bhgman:readiness:aios-paper"]["url"])
        self.assertIn("미확인", sources["bhgman:readiness:aios-code"]["license"])
        self.assertEqual(sources["bhgman:readiness:letta"]["license"], "Apache-2.0")
        self.assertEqual(sources["bhgman:readiness:mcp"]["kind"], "bhgman:readiness:Specification")

    def test_changed_role_graph_reads_the_pinned_git_bytes(self):
        import hashlib
        historical = b"original role graph"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "graph").mkdir()
            (root / "graph/trinity-domain.ttl").write_bytes(b"new role graph")
            with patch("scripts.agent_os_research.git_blob", return_value=historical) as read:
                self.assertEqual(role_graph(root, "1" * 40, hashlib.sha256(historical).hexdigest()), historical)
                read.assert_called_once_with(root, "1" * 40, "graph/trinity-domain.ttl")
                with self.assertRaisesRegex(ValueError, "해시"):
                    role_graph(root, "1" * 40, "2" * 64)

    def test_shapes_reject_vacuous_profile_or_unjustified_completion(self):
        roles = (self.graph / "trinity-domain.ttl").read_text()
        data = (self.graph / "agent-os-research.ttl").read_text()
        mutations = [
            ("empty profile", ""),
            ("external source used as proof", data.replace("r:passEvidence <research:work:bhgman-agent-os-readiness-20261206:HOW_TO>", "r:passEvidence r:tau-paper")),
            ("inspection recorded as a pass", data.replace('r:localPath "graph/trinity-domain.ttl" ; r:basis r:LocalRun',
                                                        'r:localPath "graph/trinity-domain.ttl" ; r:basis r:Inspection')),
            ("circular dependency", data + "\nr:domain r:dependsOn r:integration ."),
            ("missing evidence limit", data.replace("r:limit ", "r:other ", 1)),
            ("foreign program", data.replace("<bhgman:program:recover-file>", "<bhgman:program:absent>")),
            ("unresolved prerequisites", data.replace('dc:title "도구 계약·교체·오류 구분" ; r:lead person:spirit ; r:state r:Partial',
                'dc:title "도구 계약·교체·오류 구분" ; r:lead person:spirit ; r:state r:ScopedPass ; '
                'r:passEvidence <research:work:bhgman-agent-os-readiness-20261206:HOW_TO>')),
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.ttl"
            for label, mutation in mutations:
                with self.subTest(label=label):
                    self.assertNotEqual(data, mutation)
                    path.write_text(roles + "\n" + mutation)
                    with self.assertRaisesRegex(ValueError, "Conforms: False"):
                        river("shacl", "--input", path, "--shapes", self.graph / "agent-os-research.shacl.ttl")
