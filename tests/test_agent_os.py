"""Territory lookup, the bounded loop and the commit check must reject the failures their articles name."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import agent_os  # noqa: E402

PY = sys.executable


class Territory(unittest.TestCase):
    data = {"catalog_sha256": "c" * 64, "nodes": [
        {"node": "alpha", "host_uid": "host:alpha", "authority": "OWNER_A", "adapter": "connect-only"},
        {"node": "beta", "host_uid": "host:beta", "authority": "OWNER_B", "execution_owner": "OWNER_B"}]}

    def test_registered_node_names_who_decides_and_grants_nothing(self):
        for name in ("alpha", "host:alpha"):
            answer = agent_os.territory(name, self.data)
            self.assertTrue(answer["in_territory"])
            self.assertEqual(answer["authority_decided_by"], "OWNER_A")
            self.assertTrue(answer["grants"].startswith("없음"))

    def test_unregistered_resource_is_outside(self):
        answer = agent_os.territory("gamma", self.data)
        self.assertFalse(answer["in_territory"])
        self.assertNotIn("authority_decided_by", answer)

    def test_probe_rejects_a_node_without_an_authority(self):
        self.assertTrue(agent_os.probe(self.data)["ok"])
        broken = {"nodes": self.data["nodes"] + [{"node": "orphan"}]}
        self.assertFalse(agent_os.probe(broken)["ok"])
        self.assertFalse(agent_os.probe({"nodes": []})["ok"])

    def test_missing_cloud_cli_is_not_ready_rather_than_outside(self):
        def absent(*_args, **_kwargs): raise FileNotFoundError("omc")
        data, problem = agent_os.registry(run=absent)
        self.assertIsNone(data)
        self.assertIn("omc", problem)


class LoopRunner(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.state = self.dir / "loop.json"
        self.log = self.dir / "acts"
        self.act = [PY, "-c", f"open({str(self.log)!r}, 'a').write('x')"]
        # The check reports how many acts happened, so every iteration is a new observation.
        self.count = [PY, "-c", f"import os,sys; n=os.path.getsize({str(self.log)!r}) if os.path.exists({str(self.log)!r}) else 0; print(n); sys.exit(0 if n >= 2 else 1)"]
        self.never = [PY, "-c", f"import os,sys; print(os.path.getsize({str(self.log)!r}) if os.path.exists({str(self.log)!r}) else 0); sys.exit(1)"]
        self.stuck = [PY, "-c", "import sys; print('same'); sys.exit(1)"]

    def run_loop(self, check, **options):
        options.setdefault("max_iterations", 10)
        return agent_os.loop_run(self.state, "goal", check, self.act, **options)

    def acts(self): return self.log.stat().st_size if self.log.exists() else 0

    def test_stops_at_success_and_does_not_repeat_a_finished_loop(self):
        done = self.run_loop(self.count)
        self.assertEqual((done["status"], done["spent"]["iterations"], self.acts()), ("SUCCEEDED", 3, 2))
        again = self.run_loop(self.count)
        self.assertTrue(again["reused"])
        self.assertEqual(self.acts(), 2)

    def test_budget_is_cumulative_and_only_an_explicit_raise_continues(self):
        first = self.run_loop(self.never, max_iterations=3)
        self.assertEqual((first["status"], first["spent"]["iterations"]), ("BUDGET_EXHAUSTED", 3))
        same = self.run_loop(self.never, max_iterations=3)
        self.assertTrue(same["reused"])
        self.assertEqual(self.acts(), 3)
        raised = self.run_loop(self.never, max_iterations=5)
        self.assertEqual((raised["status"], raised["spent"]["iterations"], self.acts()), ("BUDGET_EXHAUSTED", 5, 5))

    def test_no_progress_blocks_and_needs_a_stated_resume(self):
        blocked = self.run_loop(self.stuck, no_progress=2)
        self.assertEqual((blocked["status"], blocked["spent"]["iterations"]), ("BLOCKED", 3))
        self.assertIn("--resume", blocked["resume"])
        self.assertTrue(self.run_loop(self.stuck, no_progress=2)["reused"])
        resumed = self.run_loop(self.stuck, no_progress=2, resume=True)
        # The unchanged observation is remembered, so a resume that changed nothing stops one check sooner.
        self.assertEqual((resumed["status"], resumed["spent"]["iterations"]), ("BLOCKED", 5))

    def test_interrupted_act_is_reconciled_by_checking_first(self):
        calls = []

        def killed(argv, **_kwargs):
            calls.append(argv)
            if argv == self.act: raise KeyboardInterrupt
            return subprocess.CompletedProcess(argv, 1, "0\n", "")
        with self.assertRaises(KeyboardInterrupt):
            self.run_loop(self.never, run=killed)
        saved = json.loads(self.state.read_text(encoding="utf-8"))
        self.assertEqual((saved["status"], saved["in_flight"], saved["spent"]["iterations"]), ("RUNNING", True, 1))
        order = []

        def observed(argv, **_kwargs):
            order.append(argv)
            return subprocess.CompletedProcess(argv, 0, "done\n", "")
        resumed = self.run_loop(self.never, run=observed)
        self.assertEqual(order, [self.never])  # the effect is observed; the act is not repeated
        self.assertEqual((resumed["status"], resumed["spent"]["iterations"]), ("SUCCEEDED", 2))

    def test_unobserved_result_is_never_success(self):
        def hangs(argv, **kwargs): raise subprocess.TimeoutExpired(argv, kwargs["timeout"])
        self.assertEqual(self.run_loop(self.count, run=hangs)["status"], "BLOCKED")

    def test_act_with_unknown_effect_blocks_and_stays_in_flight(self):
        def slow_act(argv, **kwargs):
            if argv == self.act: raise subprocess.TimeoutExpired(argv, kwargs["timeout"])
            return subprocess.CompletedProcess(argv, 1, "0\n", "")
        blocked = self.run_loop(self.never, run=slow_act)
        self.assertEqual((blocked["status"], blocked["in_flight"]), ("BLOCKED", True))

    def test_unstartable_command_fails_instead_of_looping(self):
        failed = self.run_loop([str(self.dir / "missing-command")])
        self.assertEqual((failed["status"], failed["spent"]["iterations"]), ("FAILED", 1))

    def test_state_of_another_loop_or_a_foreign_goal_source_is_refused(self):
        self.run_loop(self.never, max_iterations=1)
        with self.assertRaises(ValueError):
            agent_os.loop_run(self.state, "another goal", self.never, self.act, max_iterations=1)
        with self.assertRaises(ValueError):
            agent_os.loop_run(self.dir / "other.json", "goal", self.never, self.act, max_iterations=1, goal_source="README.md")


class CommitCheck(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "test@example.invalid"); self.git("config", "user.name", "test")
        (self.root / "mine.txt").write_text("one\n"); (self.root / "theirs.txt").write_text("other session\n")
        self.git("add", "mine.txt"); self.git("commit", "-q", "-m", "mine")

    def git(self, *args): subprocess.run(["git", "-C", str(self.root), *args], check=True, capture_output=True)

    def push(self):
        remote = Path(tempfile.mkdtemp())
        subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
        self.git("remote", "add", "origin", str(remote)); self.git("push", "-q", "-u", "origin", "main")

    def test_unpushed_commit_is_not_done(self):
        result = agent_os.commit_check(self.root, ["mine.txt"])
        self.assertEqual((result["ok"], result["on_upstream"]), (False, "NO_UPSTREAM"))

    def test_pushed_commit_of_declared_paths_leaves_other_work_alone(self):
        self.push()
        result = agent_os.commit_check(self.root, ["mine.txt"])
        self.assertTrue(result["ok"])
        self.assertEqual(result["uncommitted_left_in_place"], ["theirs.txt"])

    def test_absorbed_path_is_reported(self):
        self.git("add", "theirs.txt"); self.git("commit", "-q", "-m", "absorbed"); self.push()
        result = agent_os.commit_check(self.root, ["mine.txt"])
        self.assertEqual((result["ok"], result["outside_declared_paths"]), (False, ["theirs.txt"]))

    def test_secret_pattern_is_reported_without_its_value(self):
        value = "gh" + "p_" + "a" * 36
        (self.root / "mine.txt").write_text(f"token = {value}\n")
        self.git("add", "mine.txt"); self.git("commit", "-q", "-m", "leak"); self.push()
        result = agent_os.commit_check(self.root, ["mine.txt"])
        self.assertEqual((result["ok"], result["possible_secrets"]), (False, [{"kind": "GitHub token", "path": "mine.txt"}]))
        self.assertNotIn(value, json.dumps(result))

    def test_copy_without_git_is_not_ready(self):
        self.assertIsNone(agent_os.commit_check(Path(tempfile.mkdtemp()), ["mine.txt"]))


if __name__ == "__main__":
    unittest.main()
