import json
from pathlib import Path
import subprocess
import sys
import unittest


class TrinityQueryTests(unittest.TestCase):
    def test_public_query_connects_each_person_to_its_own_role_and_home(self):
        root = Path(__file__).resolve().parents[1]
        output = subprocess.check_output([sys.executable, root / "cli.py", "trinity"], text=True)
        result = json.loads(output)
        self.assertEqual(result["persona"], "sym:Character:비행기맨")
        self.assertEqual(result["summary_authority"], "SECONDARY_AI")
        expected = {
            "성부": ("agent 아키텍쳐", "에이전트 OS", "bhgman-agent-architecture"),
            "성자": ("hswm 프로그래밍", "판정 기준", "bhgman-hswm-programming"),
            "성령": ("mcp cli 도구들", "모니터", "bhgman-cli-mcp-tools"),
        }
        self.assertCountEqual([p["label"] for p in result["persons"]], expected.keys())
        for person in result["persons"]:
            with self.subTest(person=person["label"]):
                wording, role, home = expected[person["label"]]
                self.assertEqual(person["stated_as"], wording)
                self.assertIn(role, person["research_summary"])
                self.assertEqual(person["research_topic"], "research:topic:" + home)
                self.assertEqual(person["application_named_by_user"], "Manufacturing OS")
