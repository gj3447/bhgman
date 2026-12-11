import json
import subprocess
import unittest
from unittest.mock import patch

from scripts import harness_catalog as catalog


class HarnessCatalogTests(unittest.TestCase):
    @patch.object(catalog, "git_blob", return_value=b"fixture")
    @patch.object(catalog.subprocess, "run")
    def test_unbound_optional_requirement(self, run, _blob):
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
            row["operation"] = "wrong operation"
            with self.assertRaisesRegex(ValueError, "registered route"):
                catalog.run_task(["별칭"])
            self.assertEqual(build.call_count, 1)
            row["operation"] = "urn:harness-engineering:op-compare-output"
            del module["spirit_development"]
            self.assertNotIn("implementation", catalog.run_task(["별칭"])["route"])
            reference.assert_called_once()

    def test_stale_reference_pin_cannot_select_native_tools(self):
        atlas = json.loads(catalog.ATLAS.read_bytes())
        nodes = {node["uid"]: node for node in atlas["nodes"]}
        question = next(q for q in atlas["competency_queries"] if q["uid"] == catalog.HARNESS_CQ)
        home = nodes[question["answer_uid"]]
        home["spirit_development"]["reference_revision"] = "0" * 40
        with self.assertRaisesRegex(ValueError, "reference revision"):
            catalog.harness_home(nodes, atlas["edges"], question)
