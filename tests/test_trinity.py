import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from scripts import trinity_sources as sources
from scripts import trinity_domain as domain


class TrinityQueryTests(unittest.TestCase):
    def test_public_query_connects_each_person_to_its_own_role_and_home(self):
        root = Path(__file__).resolve().parents[1]
        output = subprocess.check_output([sys.executable, root / "cli.py", "trinity"], text=True)
        result = json.loads(output)
        self.assertEqual(result["persona"], "sym:Character:비행기맨")
        self.assertEqual(result["summary_authority"], "SECONDARY_AI")
        self.assertEqual(result["domain_knowledge_owner"], "bhgman:trinity:son")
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
                if person["label"] == "성령":
                    surface, = person["tool_surfaces"]
                    self.assertEqual(surface["external_uid"], "urn:hoh:gui:hoh-ui")
                    self.assertEqual(set(surface["operations"]), {"controller", "monitor"})
                    self.assertEqual(surface["implementation"]["read"], "mountHohInterface().monitor.read()")
                else:
                    self.assertNotIn("tool_surfaces", person)


class SpiritBuildTests(unittest.TestCase):
    def test_failed_build_can_retry_and_the_cached_binary_needs_no_builder(self):
        from scripts import spirit

        revision = "a" * 40
        with tempfile.TemporaryDirectory() as cache, patch.dict(os.environ, XDG_CACHE_HOME=cache):
            def install(command, *, env, **kwargs):
                self.assertEqual(env["BHGMAN_SPIRIT_BUILD_REVISION"], revision)
                destination = Path(command[command.index("--root") + 1]) / "bin"
                destination.mkdir()
                (destination / "bhgman-spirit").write_bytes(b"built")
                return subprocess.CompletedProcess(command, 0)

            with (patch.object(spirit, "git_blob", return_value=b"source") as blobs,
                  patch.object(spirit.subprocess, "run", return_value=subprocess.CompletedProcess(
                      [], 1, stderr=b"build interrupted")) as build):
                with self.assertRaisesRegex(ValueError, "build interrupted"):
                    spirit.binary(revision)
                build.side_effect = install
                executable = spirit.binary(revision)
                self.assertEqual(executable.read_bytes(), b"built")
                build.reset_mock()
                blobs.reset_mock()
                self.assertEqual(spirit.binary(revision), executable)
                build.assert_not_called()
                blobs.assert_not_called()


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
        self.assertEqual(sources.unmet_conditions(criteria, dict(criteria)), [])
        for result in [{**criteria, "resumed": 1}, {**criteria, "resumed": False},
                       {"outcome": "recovered", "content": "expected"}]:
            self.assertEqual(sources.unmet_conditions(criteria, result), ["resumed"])
        self.assertEqual(sources.unmet_conditions(criteria, {**criteria, "content": "foreign"}), ["content"])


@unittest.skipUnless(shutil.which("river-graph"), "the standard graph tests require river-graph")
class DomainKnowledgeTests(unittest.TestCase):
    root = Path(__file__).resolve().parents[1]
    graph = root / "graph/trinity-domain.ttl"
    shapes = root / "graph/trinity-domain.shacl.ttl"

    def test_projected_rows_cannot_reach_a_tool_when_validation_fails(self):
        from scripts import spirit

        query_started = threading.Event()
        validator_started = threading.Event()
        snapshots = {}

        def river(command, flag, snapshot, *args):
            snapshots[command] = (snapshot, snapshot.read_bytes())
            if command == "rdf-query":
                query_started.set()
                self.assertTrue(validator_started.wait(5))
                return {"rows": []}
            validator_started.set()
            self.assertTrue(query_started.wait(5))
            raise ValueError("invalid domain graph")

        with patch.object(domain, "river", side_effect=river), patch.object(spirit, "observe") as observe:
            with self.assertRaisesRegex(ValueError, "invalid domain graph"):
                sources.run_program(sources.PROGRAMS["recover-file"], {}, self.root)
            observe.assert_not_called()
        self.assertEqual(snapshots["shacl"], snapshots["rdf-query"])

    def test_query_resolves_role_scope_and_typed_case_criteria(self):
        result, case = domain.domain_program(sources.PROGRAMS['recover-file'])
        knowledge = result["knowledge"]
        self.assertEqual(knowledge["owner"], result["roles"]["judge"])
        self.assertEqual(knowledge["owner"], "bhgman:trinity:son")
        self.assertEqual(result["roles"]["observer"], "bhgman:trinity:spirit")
        self.assertEqual(result["roles"]["executor"], "bhgman:trinity:father")
        self.assertEqual(knowledge["domain"], "bhgman:domain:document-recovery")
        self.assertEqual(knowledge["applies_when"], {"case": "after-create", "policy": "inspect-file"})
        self.assertEqual(knowledge["required"]["resumed"], 0)
        self.assertEqual(case["accept_if"], knowledge["applies_when"] | knowledge["required"])
        self.assertEqual(result["constitution"]["user_source"]["authority"], "USER_PRIMARY")
        self.assertEqual(result["tool"], "urn:harness-engineering:op-recover-file")

    def test_shapes_reject_wrong_ownership_missing_scope_and_misplaced_judgment(self):
        original = self.graph.read_text()
        changes = [
            ("t:ownedBy person:son", "t:ownedBy person:father"),
            ("t:ownedBy person:son", "t:ownedBy person:son, person:spirit"),
            ("t:nativeRevision ", "t:unboundRevision "),
            ("t:judgedBy person:son", "t:judgedBy person:spirit"),
            ("t:usesKnowledge <bhgman:knowledge:file-recovery>", "t:missing <bhgman:knowledge:file-recovery>"),
            ("person:father a t:Person .", 'person:father a t:Person ; t:statement "현장 기준" .'),
            ("a t:Tool ;", 'a t:Tool ; t:criteriaDocument "몰래 둔 기준" ;'),
            ("t:scope ", "t:unregisteredScope "),
            ("prov:wasDerivedFrom <bhgman:evidence:file-recovery-observer>", "t:missing <bhgman:evidence:file-recovery-observer>"),
            ("t:observesDomain <bhgman:domain:document-recovery>", "t:observesDomain <bhgman:domain:test-report>"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            trial = Path(tmp) / "trial.ttl"
            for old, new in changes:
                with self.subTest(change=new):
                    self.assertIn(old, original)
                    trial.write_text(original.replace(old, new, 1))
                    with self.assertRaisesRegex(ValueError, "Conforms: False"):
                        domain.river("shacl", "--input", trial, "--shapes", self.shapes)

    def test_missing_program_cannot_pass_vacuously_and_changed_criteria_fail(self):
        with self.assertRaisesRegex(ValueError, "한 건"):
            domain.domain_program("bhgman:program:missing")
        original_file = domain.local_file
        with tempfile.TemporaryDirectory() as tmp:
            different = Path(tmp) / "program.json"
            different.write_text("{}")
            def wrong_record(root, value):
                return different if value == "programs/recover-file.json" else original_file(root, value)
            with patch.object(domain, "local_file", side_effect=wrong_record):
                with self.assertRaisesRegex(ValueError, "SHA-256"):
                    domain.domain_program(sources.PROGRAMS['recover-file'])

    def test_other_domain_can_keep_same_execution_and_observation_roles(self):
        recovery, _ = domain.domain_program(sources.PROGRAMS["recover-file"])
        report, _ = domain.domain_program(sources.PROGRAMS["check-report"])
        self.assertEqual(report["roles"], recovery["roles"])
        self.assertEqual(report["graph_sha256"], recovery["graph_sha256"])
        self.assertEqual(report["knowledge"]["owner"], recovery["knowledge"]["owner"])
        self.assertNotEqual(report["tool"], recovery["tool"])
        self.assertNotEqual(report["knowledge"]["domain"], recovery["knowledge"]["domain"])
        self.assertEqual(report["knowledge"]["applies_when"], {"name": "unit"})
        self.assertEqual(report["knowledge"]["required"], {"passed": 2, "failed": 0})

    def test_run_holds_on_foreign_scope_and_rejects_stale_tool_before_effect(self):
        from scripts import harness_catalog as harness, spirit
        contract, case = domain.domain_program(sources.PROGRAMS['recover-file'])
        evidence = contract["evidence"]
        module = {"module_uid": evidence["module"], "development_revision": evidence["revision"]}
        pins = {person: {} for person in case["role_articles"]}
        def docs(directory, person, pin):
            return {"articles": [{"id": case["role_articles"][person], "title": person}]}
        route = {"kind": "none", "operation": contract["tool"]}
        observed = {**case["accept_if"], "case": "another-run", "resumed": 3}
        with (patch.object(sources, "domain_program", return_value=(contract, case)),
              patch.object(sources, "read_source", side_effect=docs),
              patch.object(harness, "resolve_home", return_value=(module, self.root, None)),
              patch.object(harness, "development_tasks", return_value=({case["harness_task"]: route}, {})),
              patch.object(spirit, "binary", return_value=self.root / "binary") as binary,
              patch.object(spirit, "observe", return_value=observed) as execute):
            with patch.object(sources, "verify_tool_source"):
                result = sources.run_program(sources.PROGRAMS['recover-file'], pins, self.root)
            self.assertEqual(result["state"], "HOLD")
            self.assertEqual(result["scope_mismatches"], ["case"])
            self.assertEqual(result["unmet"], ["case"])
            self.assertFalse(result["criteria_evaluated"])
            reading = result["gyro_reading"]
            self.assertEqual(reading["son"]["model_tokens"], 0)
            self.assertEqual(reading["system_direction"], "UNMEASURED")
            self.assertIsNone(reading["spirit"]["gpu_ms"])
            for stage in (reading["son"]["judgment"], reading["spirit"]["catalog_search"], reading["spirit"]["tool_execution"]):
                self.assertGreaterEqual(stage["wall_ms"], 0)
                self.assertGreaterEqual(stage["cpu_ms"], 0)
            execute.assert_called_once_with(binary.return_value, contract["implementation"]["revision"],
                                            "recover-file", b"")
            self.assertEqual(result["tool_revision"], contract["implementation"]["revision"])
            execute.reset_mock()
            binary.reset_mock()
            with patch.object(domain, "git_blob", return_value=b"another tool source"):
                with self.assertRaisesRegex(ValueError, "해시"):
                    sources.run_program(sources.PROGRAMS['recover-file'], pins, self.root)
            execute.assert_not_called()
            binary.assert_not_called()
            module["development_revision"] = "0" * 40
            with self.assertRaisesRegex(ValueError, "판본"):
                sources.run_program(sources.PROGRAMS['recover-file'], pins, self.root)
            execute.assert_not_called()
            binary.assert_not_called()
