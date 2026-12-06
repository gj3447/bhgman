import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from scripts import gyro


class ContextProjection(unittest.TestCase):
    def setUp(self):
        self.card = {"tool": "tool-a", "programs": {"program-a"}, "purpose": "형식 검사", "effect": "읽기",
                     "input": "JSON", "output": "검사값", "failure": "형식 오류"}

    def test_unrelated_catalog_growth_does_not_expand_the_requested_context(self):
        base = gyro.project([self.card], "program-a", detail=True)
        many = [self.card, *[{**self.card, "tool": f"other-{i}", "programs": {"program-b"}} for i in range(200)]]
        scoped = gyro.project(many, "program-a", detail=True)
        self.assertEqual(scoped["tool_context"], base["tool_context"])
        self.assertEqual(scoped["sensor"]["utf8_bytes"], base["sensor"]["utf8_bytes"])
        self.assertGreater(scoped["sensor"]["all_contract_bytes"], base["sensor"]["all_contract_bytes"])
        unscoped = gyro.project(many)
        self.assertIsNone(unscoped["tool_context"])
        self.assertEqual(unscoped["sensor"]["utf8_bytes"], 0)

    def test_budget_uses_actual_utf8_bytes_and_never_truncates_effects(self):
        ready = gyro.project([self.card], "program-a", detail=True)
        size = len(json.dumps(ready["tool_context"], ensure_ascii=False, separators=(",", ":")).encode())
        blocked = gyro.project([self.card], "program-a", detail=True, budget=size - 1)
        self.assertIsNone(blocked["tool_context"])
        self.assertEqual(blocked["sensor"]["candidate_bytes"], size)
        self.assertEqual(blocked["sensor"]["signal"], "REFINE_SCOPE_OR_BUDGET")
        self.assertEqual(gyro.project([self.card], "program-a", True, size)["tool_context"], ready["tool_context"])
        with self.assertRaises(ValueError):
            gyro.project([self.card], budget=-1)

    def test_identical_short_tips_request_distinction_without_selecting_a_winner(self):
        cards = [self.card, {**self.card, "tool": "tool-b", "input": "XML"}]
        short = gyro.project(cards, search="검사")
        self.assertEqual(short["sensor"]["identical_descriptions"], [["tool-a", "tool-b"]])
        self.assertEqual(short["sensor"]["exposed_count"], 2)
        expanded = gyro.project(cards, search="검사", detail=True)["sensor"]
        self.assertEqual(expanded["identical_descriptions"], [])
        self.assertEqual(expanded["signal"], "CHOOSE_CANDIDATE")
        self.assertEqual(gyro.project(cards, search="unmatched")["sensor"]["signal"], "NO_MATCH")
        with self.assertRaises(ValueError):
            gyro.project(cards, search="  ")


@unittest.skipUnless(shutil.which("river-graph"), "requires the installed RDF and SHACL tools")
class GyroGraph(unittest.TestCase):
    root = Path(__file__).resolve().parents[1]

    def test_cli_resolves_the_son_rule_outside_the_spirit_description(self):
        raw = subprocess.check_output([sys.executable, self.root / "cli.py", "trinity", "gyro",
                                       "--program", "check-report", "--detail"])
        view = json.loads(raw)
        self.assertEqual((view["name"], view["junction"]), ("비행기맨의 자이로기계", "tool tip description"))
        self.assertEqual((view["naming_authority"], view["design_authority"]), ("USER_PRIMARY", "SECONDARY_AI"))
        self.assertEqual(view["judgment_ref"], "bhgman:knowledge:unit-test-report")
        self.assertEqual(view["roles"]["tool_contract"], "bhgman:trinity:spirit")
        self.assertEqual(view["sensor"]["exposed_count"], 1)
        description = view["tool_context"][0]["description"]
        self.assertIn("0 이상의 정수", description)
        self.assertNotIn("unit", description)
        self.assertNotIn("인수", description)
        self.assertNotIn("mos_inventory", view)
        self.assertEqual(len(view["balance"]), 3)
        self.assertEqual([g["order"] for g in view["mos_acceptance_proposal"]], [1, 2, 3, 4])

    def test_shapes_reject_unauthorized_tooltip_fields_role_swaps_and_stale_revisions(self):
        graph = self.root / "graph"
        base = (graph / "trinity-domain.ttl").read_text()
        original = (graph / "gyro.ttl").read_text()
        changes = [
            ("g:purpose ", 'g:acceptIf "항상 인수" ; g:purpose '),
            ("g:purpose ", 'g:grantsPermission "실행" ; g:purpose '),
            ("g:defersDomainJudgmentTo p:son", "g:defersDomainJudgmentTo p:spirit"),
            ("g:atJunction g:description", "g:atJunction g:another-interface"),
            ("g:effect ", "g:missingEffect "),
            ('g:revision "2a535780434cb60a4c0af8f5f2c89063fdeed843"', 'g:revision "' + "0" * 40 + '"'),
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "trial.ttl"
            for old, new in changes:
                with self.subTest(change=new):
                    self.assertIn(old, original)
                    path.write_text(base + "\n" + original.replace(old, new, 1))
                    with self.assertRaisesRegex(ValueError, "Conforms: False"):
                        gyro.river("shacl", "--input", path, "--shapes", graph / "gyro.shacl.ttl")
