import shutil
import tempfile
import unittest
from pathlib import Path

from scripts.app_919 import check
from scripts.trinity_domain import river

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which("river-graph"), "requires the installed RDF and SHACL tools")
class App919Tests(unittest.TestCase):
    def test_name_and_split_policies(self):
        result = check(ROOT)
        self.assertEqual(result["name"], "919")
        self.assertEqual(result["keys"]["similar"], "bhgman:policy-exploit")
        self.assertEqual(result["keys"]["different"], "bhgman:policy-contrast")
        self.assertIn("장르 축", result["next"])
        self.assertEqual(result["stages"]["bhgman:stage-axis"], "next")
        self.assertEqual(result["stages"]["bhgman:stage-account-lock"], "developing")
        self.assertEqual(result["stages"]["bhgman:stage-screen"], "waiting")

    def test_shapes_reject_mixed_down_key_and_rename(self):
        graph = (ROOT / "graph/app-919.ttl").read_text(encoding="utf-8")
        shapes = ROOT / "graph/app-919.shacl.ttl"
        rejected = [
            graph.replace('app:name "919"', 'app:name "920"'),
            graph.replace("app:usesPolicy bhg:policy-contrast", "app:usesPolicy bhg:policy-exploit"),
            graph.replace('bhg:stage-contrast a app:Stage ;\n    app:order 4 ; app:state "waiting"',
                          'bhg:stage-contrast a app:Stage ;\n    app:order 4 ; app:state "done"'),
        ]
        for text in rejected:
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "bad.ttl"
                path.write_text(text, encoding="utf-8")
                with self.assertRaises(ValueError):
                    river("shacl", "--input", path, "--shapes", shapes)
