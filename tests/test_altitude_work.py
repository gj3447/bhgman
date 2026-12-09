"""회차 기록의 근거, 방향 및 실제로 확인한 상태를 검사한다."""
import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from subprocess import run
from urllib.parse import urlsplit

from scripts.check_atlas import ROOT, git_blob
from scripts.trinity_domain import river


GRAPH = ROOT / "graph" / "altitude-work.ttl"
SHAPES = GRAPH.with_suffix(".shacl.ttl")
QUERY = GRAPH.with_suffix(".rq")
NS = "urn:bhgman:altitude:work:"


@unittest.skipUnless(shutil.which("river-graph"), "requires river-graph")
class AltitudeWork(unittest.TestCase):
    def test_query_answers_and_local_source_pins(self):
        self.assertTrue(river("shacl", "--input", GRAPH, "--shapes", SHAPES)["conformant"])
        result = river("rdf-query", "--engine", "oxigraph", "--input", GRAPH, "--query", QUERY)
        rows = [{k: term["value"] for k, term in row.items() if term and "value" in term}
                for row in result["rows"]]
        entries = {row["entry"]: row for row in rows}
        receipt = entries[NS + "mos-handoff"]
        self.assertEqual((receipt["status"], receipt["readStatus"], receipt["adoptionStatus"]),
                         ("DELIVERY_CONFIRMED", "UNVERIFIED", "UNVERIFIED"))
        hub = [row for row in entries.values() if "publication" in row]
        self.assertEqual(len(hub), 5)
        self.assertEqual({(r["publication"], r["workflowState"], r["dashboardRefresh"]) for r in hub},
                         {("PUBLISHED", "COMPLETE", "REFRESHED")})
        self.assertEqual({(r["closeoutState"], r["closeoutRefresh"]) for r in hub},
                         {("ARTIFACTS_COMMITTED", "DEFERRED_AT_CLOSEOUT")})
        self.assertTrue(all(r["refreshEvidence"].endswith("/graph/research-workflow.json") for r in hub))
        modules = {"WHAT_IS": "research:module:87e69dde-cd0c-4c3f-ba83-456c1286cbdb",
                   "HOW_TO": "research:module:7108d90c-ee59-4eb0-a6c8-e7433381c342"}
        for row in hub:
            _, _, work_id, kind = row["entry"].split(":")
            self.assertEqual(row["module"], modules[kind])
            self.assertTrue(row["registeredDocument"].endswith(
                f"/blob/{row['registeredRevision']}/.research/records/{work_id}/{kind}.source"))
            self.assertRegex(row["registeredHash"], r"^[0-9a-f]{64}$")
        predictions = {r["entry"]: r["predictionSource"] for r in hub if "predictionSource" in r}
        self.assertEqual(set(predictions), {
            "research:work:bhgman-altitude-spectrum-theory-20261209:WHAT_IS",
            "research:work:bhgman-altitude-spectrum-blind-readback-20261209:WHAT_IS",
        })
        png = entries[NS + "portrait-png"]
        self.assertEqual((png["width"], png["height"], png["bytes"], png["retrieval"]),
                         ("1024", "1536", "2650313", "RENDERED_IMAGE_BYTES"))
        self.assertEqual(png["evidence"], "urn:sha256:" + png["fileHash"])
        self.assertEqual(entries[NS + "native-download"]["status"], "IMAGE_TRANSFER_TIMEOUT")
        self.assertEqual({r["input"] for r in rows if r["entry"] == NS + "image-generation"},
                         {NS + "appearance", NS + "relay-repair"})
        theory = "research:work:bhgman-altitude-research-operation-20261209:WHAT_IS"
        operating = "research:work:bhgman-agent-os-altitude-handoff-20261209:HOW_TO"
        self.assertEqual(entries[operating]["input"], theory)
        self.assertEqual(entries[theory]["costEffect"], "UNMEASURED")
        self.assertNotEqual(entries[theory]["sourceHash"], entries[theory]["registeredHash"])
        for row in entries.values():
            if not row["evidence"].startswith("https://github.com/gj3447/bhgman/blob/"):
                continue
            revision, path = urlsplit(row["evidence"]).path.split("/blob/")[1].split("/", 1)
            self.assertEqual(revision, row["revision"])
            self.assertEqual(hashlib.sha256(git_blob(ROOT, revision, path)).hexdigest(), row["sourceHash"])

    def test_shapes_reject_unsupported_promotions(self):
        source = GRAPH.read_text(encoding="utf-8")
        for old, new in [
            ("dct:isPartOf <research:module:7108d90c-ee59-4eb0-a6c8-e7433381c342>",
             "dct:isPartOf <research:module:87e69dde-cd0c-4c3f-ba83-456c1286cbdb>"),
            ("/.research/records/bhgman-altitude-spectrum-theory-20261209/WHAT_IS.source",
             "/.research/records/bhgman-altitude-spectrum-blind-readback-20261209/WHAT_IS.source"),
            ('w:readStatus "UNVERIFIED"', 'w:readStatus "READ"'),
            ('w:adoptionStatus "UNVERIFIED"', 'w:adoptionStatus "ADOPTED"'),
            ('w:modelCostEffect "UNMEASURED"', 'w:modelCostEffect "MEASURED"'),
            ('w:retrieval "RENDERED_IMAGE_BYTES"', 'w:retrieval "NATIVE_DOWNLOAD"'),
            ('w:dashboardRefresh "DEFERRED_AT_CLOSEOUT"', 'w:dashboardRefresh "REFRESHED"'),
            ('w:dashboardRefresh "REFRESHED" ;\n    prov:hadPrimarySource',
             'w:dashboardRefresh "REFRESHED" ;\n    dct:references'),
            ('w:canonical false', 'w:canonical true'),
            ('w:status "USER_REQUESTED_DRAFT"', 'w:status "USER_ADOPTED"'),
        ]:
            with self.subTest(new=new), tempfile.TemporaryDirectory() as directory:
                self.assertIn(old, source)
                variant = Path(directory) / GRAPH.name
                variant.write_text(source.replace(old, new), encoding="utf-8")
                checked = run(["river-graph", "shacl", "--input", str(variant), "--shapes", str(SHAPES)],
                              capture_output=True, text=True, timeout=45)
                self.assertEqual(checked.returncode, 1, checked.stderr)
                self.assertFalse(json.loads(checked.stdout)["conformant"])
