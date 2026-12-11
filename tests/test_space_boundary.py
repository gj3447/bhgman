import shutil
import tempfile
import unittest
from pathlib import Path

from scripts.space_boundary import check
from scripts.trinity_domain import river

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which("river-graph"), "requires the installed RDF and SHACL tools")
class SpaceBoundaryTests(unittest.TestCase):
    def test_sources_and_roles_resolve(self):
        try:
            result = check(ROOT)
        except ValueError as exc:
            if str(exc).startswith("NOT_HYDRATED: "):
                self.skipTest("원문이 이 기계에 없다(" + str(exc) + ") — 해시·인용 대조는 원문이 있는 기계에서만 된다")
            raise
        self.assertEqual(result["develops"], ["bhgman:son", "bhgman:spirit"])
        self.assertEqual(result["mediates"], ["bhgman:network", "bhgman:sexvoid"])
        self.assertEqual(result["research_distinct_from"], "bhgman:airplane-man")

    def test_shapes_reject_identity_collapse_and_father_as_target(self):
        graph = (ROOT / "graph/space-boundary.ttl").read_text(encoding="utf-8")
        shapes = ROOT / "graph/space-boundary.shacl.ttl"
        rejected = [
            graph.replace("sb:develops bhg:son", "sb:develops bhg:father"),
            graph + "\nbhg:cd19 sb:sameAs bhg:airplane-man .\n",
        ]
        for text in rejected:
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "bad.ttl"
                path.write_text(text, encoding="utf-8")
                with self.assertRaises(ValueError):
                    river("shacl", "--input", path, "--shapes", shapes)
