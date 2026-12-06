import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts import trinity_sources as sources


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


class TrinitySourceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.config = root / "config.json"
        self.repo = root / "source checkout"
        self.repo.mkdir()
        self.git("init", "-q")
        source = self.repo / sources.SOURCE_PATH
        source.parent.mkdir()
        pins = {}
        nodes = []
        for person, uid in [("성부", "father"), ("성자", "son"), ("성령", "spirit")]:
            doc = {"person": person, "title": person, "one_line": "개념", "as_of": "2026-12-06",
                   "articles": [{"id": "a", "title": "조항", "text": "풀이", "layer": "floor", "words": ["w"]}],
                   "owner_words": [{"id": "w", "text": person + " 근거"}], "open": [],
                   "peers": [], "grounds": [], "boundary": {"owns": [], "excludes": []}}
            source.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
            self.git("add", sources.SOURCE_PATH)
            self.git("commit", "--quiet", "-m", uid)
            pins[uid] = {"revision": self.git("rev-parse", "HEAD"), "sha256": hashlib.sha256(source.read_bytes()).hexdigest()}
            nodes.append({"uid": uid, "label": person})
        self.config.write_text(json.dumps({"repositories": {node["label"]: str(self.repo) for node in nodes}}))
        topic = {"uid": sources.TRINITY_TOPIC, "owner_declarations": pins,
                 "qualified_participants": [{"person_uid": uid} for uid in pins]}
        self.atlas = root / "atlas.json"
        self.atlas.write_text(json.dumps({"nodes": [*nodes, topic]}))
        atlas_patch = patch.object(sources, "ATLAS", self.atlas)
        data_patch = patch.dict(os.environ, XDG_DATA_HOME=str(root / "private"))
        for active_patch in (atlas_patch, data_patch):
            active_patch.start()
            self.addCleanup(active_patch.stop)
        source.write_text("uncommitted working copy")

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), "-c", "user.name=Test",
                                        "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false",
                                        *args], text=True).strip()

    def build(self):
        return sources.main(["build", "--config", str(self.config)])

    def test_build_from_commits_offline_read_and_single_member_repair(self):
        result = self.build()
        self.assertEqual(result["articles"], {"성부": 1, "성자": 1, "성령": 1})
        guide = Path(result["guide"])
        self.assertIn("성령 근거", guide.read_text())
        with patch.object(sources, "fetch", side_effect=AssertionError("unexpected network or Git access")):
            row = sources.main(["source", "성자", "a"])
            self.assertEqual(row["owner_words"], [{"id": "w", "text": "성자 근거"}])
            self.assertEqual(self.build()["fetched"], [])
        (guide.parent / "성령.json").write_text("{}")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            sources.main(["source", "성령"])
        self.assertEqual(self.build()["fetched"], ["성령"])
        self.assertEqual(sources.main(["source", "성령"])["person"], "성령")

    def test_bad_pin_does_not_publish_partial_set_or_replace_previous_one(self):
        guide = Path(self.build()["guide"])
        before = guide.read_bytes()
        atlas = json.loads(self.atlas.read_bytes())
        atlas["nodes"][-1]["owner_declarations"]["spirit"]["sha256"] = "0" * 64
        self.atlas.write_text(json.dumps(atlas))
        with self.assertRaisesRegex(ValueError, "성령.*SHA-256"):
            self.build()
        self.assertEqual(list(guide.parent.parent.glob("*/README.md")), [guide])
        self.assertEqual(guide.read_bytes(), before)


class RecoveryVerdictTests(unittest.TestCase):
    def test_missing_wrong_or_unmeasured_effect_holds_even_after_recovery(self):
        criteria = {"resumed": 0, "outcome": "recovered", "content": "expected"}
        self.assertEqual(sources.recovery_verdict(criteria, dict(criteria)), [])
        for result in [{**criteria, "resumed": 1}, {**criteria, "resumed": False},
                       {"outcome": "recovered", "content": "expected"}]:
            self.assertEqual(sources.recovery_verdict(criteria, result), ["resumed"])
        self.assertEqual(sources.recovery_verdict(criteria, {**criteria, "content": "foreign"}), ["content"])
