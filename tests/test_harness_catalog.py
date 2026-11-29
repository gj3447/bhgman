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
