import json
from pathlib import Path
import shutil
import tempfile
import subprocess
import unittest
from unittest.mock import patch

from scripts import harness_catalog as catalog


class HarnessCatalogTests(unittest.TestCase):
    @patch.object(catalog.spirit, "graph_projection", return_value=None)
    @patch.object(catalog, "git_blob", return_value=b"fixture")
    @patch.object(catalog.subprocess, "run")
    def test_unbound_optional_requirement(self, run, _blob, _native):
        rows = [{"key": {"value": "find-todos"}, "command": None}]
        run.return_value = subprocess.CompletedProcess([], 0, json.dumps({"rows": rows}), "")
        self.assertEqual(catalog.query_rows(".", "rev", {"graph": "a", "query": "b"}, "query"),
                         [{"key": "find-todos"}])

    @patch.object(catalog, "query_rows")
    def test_ambiguous_alias_fails_before_execution(self, query):
        row = dict(task="a", operation="one", name="첫 작업", alias="같은 별칭", key="one",
                   kind="text", profile="local", description="", verification="probe", tool="t")
        query.return_value = [row, dict(row, task="b", operation="two", name="둘째 작업", key="two")]
        with self.assertRaisesRegex(ValueError, "Ambiguous task selector"):
            catalog.development_tasks({"development_revision": "rev", "tool_catalog": {}}, ".")

    def test_earlier_catalog_can_still_be_read(self):
        self.assertEqual(catalog.development_tasks({}, "."), ({}, {}))

    @unittest.skipUnless(shutil.which("river-graph"), "reference graph reader required")
    def test_registered_native_queries_return_reference_rows(self):
        try:
            module, repo, active = catalog.resolve_home(catalog.parser("harness-tools").parse_args([]))
        except (FileNotFoundError, ValueError) as exc:
            self.skipTest(f"registered harness checkout unavailable: {exc}")
        paths = module["tool_catalog"]
        with tempfile.TemporaryDirectory() as folder:
            data, query = Path(folder) / "data.ttl", Path(folder) / "select.rq"
            for query_key, revision in (("query", active), ("development_query", module["development_revision"])):
                with self.subTest(query_key=query_key):
                    data.write_bytes(catalog.git_blob(repo, revision, paths["graph"]))
                    query.write_bytes(catalog.git_blob(repo, revision, paths[query_key]))
                    native = catalog.spirit.graph_projection(data, query)
                    if native is None and not shutil.which("cargo"):
                        self.skipTest("native graph reader is not installed")
                    self.assertIsNotNone(native)
                    reference = json.loads(subprocess.check_output(
                        ["river-graph", "rdf-query", "--input", data, "--query", query, "--engine", "oxigraph"]))
                    self.assertEqual(native, reference)

    @unittest.skipUnless(shutil.which("river-graph"), "reference graph reader required")
    def test_revised_catalog_query_uses_the_reference_query_policy(self):
        paths = {"graph": "data.ttl", "query": "query.rq"}
        blobs = {"data.ttl": b'<urn:tool> <urn:name> "new" .',
                 "query.rq": b"SELECT ?name WHERE { <urn:tool> <urn:name> ?name }"}
        with patch.object(catalog, "git_blob", side_effect=lambda repo, rev, path: blobs[path]):
            self.assertEqual(catalog.query_rows(".", "rev", paths, "query"), [{"name": "new"}])
            blobs["query.rq"] = b"SELECT ?x FROM <urn:other> WHERE { ?x ?y ?z }"
            with self.assertRaisesRegex(ValueError, "Remote SERVICE/FROM"):
                catalog.query_rows(".", "rev", paths, "query")

    def test_native_alias_plan_execution_and_historical_profile(self):
        revision = "a" * 40
        module = {"module_uid": "module", "development_revision": "v1", "tool_catalog": {},
                  "spirit_development": {"reference_revision": "v1", "revision": revision,
                                         "tasks": ["compare-output"]}}
        row = dict(task="goal", operation="urn:harness-engineering:op-compare-output", name="기대 출력 비교",
                   alias="별칭", key="compare-output", kind="json", profile="urn:harness-engineering:dev-linux",
                   description="", verification="probe", tool="reference")
        with (patch.object(catalog, "resolve_home", return_value=(module, ".", None)),
              patch.object(catalog, "query_rows", return_value=[row]),
              patch.object(catalog, "read_input", return_value=b"data") as read,
              patch.object(catalog.spirit, "binary", return_value="exe") as build,
              patch.object(catalog.spirit, "observe", return_value={"matches": True}) as observe,
              patch.object(catalog, "execute", return_value={}) as reference):
            plan = catalog.run_task(["별칭", "--plan"])
            self.assertEqual(plan["state"], "PLANNED")
            self.assertEqual(plan["route"]["implementation"]["revision"], revision)
            read.assert_not_called()
            build.assert_not_called()
            result = catalog.run_task(["기대 출력 비교"])
            self.assertEqual(result["result"], {"matches": True})
            observe.assert_called_once_with("exe", revision, "compare-output", b"data")
            reference.assert_not_called()
            self.assertNotIn("implementation", catalog.run_task(["별칭", "--reference"])["route"])
            reference.assert_called_once()
            reference.reset_mock()
            row["operation"] = "wrong operation"
            with self.assertRaisesRegex(ValueError, "registered route"):
                catalog.run_task(["별칭"])
            self.assertEqual(build.call_count, 1)
            row["operation"] = "urn:harness-engineering:op-compare-output"
            del module["spirit_development"]
            self.assertNotIn("implementation", catalog.run_task(["별칭"])["route"])
            reference.assert_called_once()

    def test_workflow_route_requires_temporal_and_uses_its_own_worker(self):
        revision = "b" * 40
        module = {"module_uid": "module", "development_revision": "v1", "tool_catalog": {},
                  "spirit_development": {"reference_revision": "v1", "revision": revision,
                                         "tasks": ["workflow-metrics"]}}
        row = dict(task="goal", operation="urn:harness-engineering:op-workflow-metrics", name="워크플로 왕복",
                   key="workflow-metrics", kind="text", profile="urn:harness-engineering:dev-linux",
                   description="", verification="probe", tool="Temporal", command="temporal")
        with (patch.object(catalog, "resolve_home", return_value=(module, ".", None)),
              patch.object(catalog, "query_rows", return_value=[row]),
              patch.object(catalog, "read_input", return_value=b"abc"),
              patch.object(catalog.shutil, "which", return_value=None) as which,
              patch.object(catalog.spirit, "workflow_binary", return_value="worker") as build,
              patch.object(catalog.spirit, "observe", return_value={"characters":3, "lines":1}) as observe):
            self.assertEqual(catalog.run_task(["워크플로 왕복", "--plan"])["state"], "PLANNED")
            with self.assertRaisesRegex(ValueError, "temporal"):
                catalog.run_task(["workflow-metrics"])
            build.assert_not_called()
            which.return_value = "/tools/temporal"
            self.assertEqual(catalog.run_task(["워크플로 왕복"])["result"], {"characters":3, "lines":1})
            observe.assert_called_once_with("worker", revision, "workflow-metrics", b"abc")
            row["command"] = "other"
            with self.assertRaisesRegex(ValueError, "registered route"):
                catalog.run_task(["워크플로 왕복", "--plan"])

    def test_stale_reference_pin_cannot_select_native_tools(self):
        atlas = json.loads(catalog.ATLAS.read_bytes())
        nodes = {node["uid"]: node for node in atlas["nodes"]}
        question = next(q for q in atlas["competency_queries"] if q["uid"] == catalog.HARNESS_CQ)
        home = nodes[question["answer_uid"]]
        home["spirit_development"]["reference_revision"] = "0" * 40
        with self.assertRaisesRegex(ValueError, "reference revision"):
            catalog.harness_home(nodes, atlas["edges"], question)
