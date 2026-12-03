"""Territory lookup, the bounded loop, its approval gate and the commit check must reject the failures their articles name."""
import json
import subprocess
import sys
import tempfile
import time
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
        options.setdefault("effect", "REVERSIBLE")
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
            agent_os.loop_run(self.state, "another goal", self.never, self.act, max_iterations=1, effect="REVERSIBLE")
        with self.assertRaises(ValueError):
            agent_os.loop_run(self.dir / "other.json", "goal", self.never, self.act, max_iterations=1, effect="REVERSIBLE", goal_source="README.md")


class ApprovalGate(unittest.TestCase):
    """An irreversible act never runs without a committed, recent user utterance; the refusal says what to ask."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "test@example.invalid"); self.git("config", "user.name", "test")
        (self.root / "provenance").mkdir()
        self.write("provenance/go-user.txt", "ㅇㅇ 지워도 됨\n"); self.write("provenance/peer-message.txt", "approved\n")
        self.write("README.md", "you may delete it\n")
        self.git("add", "."); self.git("commit", "-q", "-m", "sources")
        self.dir = Path(tempfile.mkdtemp())
        self.state, self.log = self.dir / "loop.json", self.dir / "acts"
        self.act = [PY, "-c", f"open({str(self.log)!r}, 'a').write('x')"]
        self.check = [PY, "-c", f"import os,sys; n=os.path.getsize({str(self.log)!r}) if os.path.exists({str(self.log)!r}) else 0; print(n); sys.exit(0 if n >= 2 else 1)"]

    def git(self, *args): subprocess.run(["git", "-C", str(self.root), *args], check=True, capture_output=True)

    def write(self, name, text): (self.root / name).write_text(text, encoding="utf-8")

    def run_loop(self, **options):
        options.setdefault("effect", "IRREVERSIBLE")
        return agent_os.loop_run(self.state, "goal", self.check, self.act, max_iterations=10, root=self.root, **options)

    def acts(self): return self.log.stat().st_size if self.log.exists() else 0

    def wanted(self, limit=10): return {"goal": "goal", "act": self.act, "max_iterations": limit}

    def card(self, **changes):
        """What the human-answer service returns for a card a person approved on its own screen."""
        answer = {"interrupt": {"status": "ANSWERED", "response_node": "answer-1", "request_node": "request-1", "thread_id": "thread-1",
                                "actor_id": "agent:asker", "action_request": {"action": "bhgman.loop-run.act", "args": self.wanted()}},
                  "human_authorized": True, "response_authority": "local_operator", "root_status": "ACTIVE", "authorized_args": self.wanted()}
        answer.update(changes)
        return lambda url: self.assertEqual(url, "http://127.0.0.1:1/api/interrupts/card-1") or answer

    def service(self):
        """The service's single-use rule: one record per answer; the same key again returns the record it wrote."""
        self.sent, self.spent_by = [], {}

        def send(url, body, token):
            self.sent.append(body)
            answer, key = body["content"]["permit"]["response_node"], body["idempotency_key"]
            if self.spent_by.setdefault(answer, key) != key: return 422, {"invariant": "HC5", "reason": "permit already consumed"}
            return 201, {"node": {"node_id": "record-1"}}
        return send

    def with_receipt(self, fetch, **options):
        if "send" not in options: options["send"] = self.service()
        return dict(receipt_url="http://127.0.0.1:1/", approval_receipt="card-1", fetch=fetch, **options)

    def refused(self, **options):
        blocked = self.run_loop(**options)
        self.assertEqual((blocked["status"], self.acts()), ("BLOCKED", 0))
        return blocked

    def test_without_an_approval_nothing_runs_and_the_question_is_recorded(self):
        blocked = self.refused()
        self.assertEqual(blocked["ask_user"]["act"], agent_os.shlex.join(self.act))
        self.assertIn("--approval", blocked["resume"])
        self.assertEqual(blocked["ask_user"]["permission_request"], {"action": "bhgman.loop-run.act", "args": self.wanted()})
        self.assertTrue(self.run_loop()["reused"])  # waiting for the answer is not retried on its own

    def test_a_committed_recent_user_utterance_lets_the_act_run_and_is_traced(self):
        self.refused()
        done = self.run_loop(approval_source="provenance/go-user.txt", resume=True)
        self.assertEqual((done["status"], self.acts(), done["spent"]["iterations"]), ("SUCCEEDED", 2, 3))  # the refusal spent nothing
        self.assertEqual(done["approval"]["source"], "provenance/go-user.txt")
        self.assertRegex(done["approval"]["commit"], r"^[0-9a-f]{40}$")
        self.assertNotIn("ask_user", done)

    def test_a_document_or_another_agents_message_is_not_an_approval(self):
        for source in ("README.md", "provenance/peer-message.txt", "provenance/../provenance/go-user.txt", "provenance/missing-user.txt"):
            self.refused(approval_source=source, resume=True)

    def test_an_utterance_written_on_the_spot_or_altered_after_commit_is_refused(self):
        self.write("provenance/new-user.txt", "go\n")
        self.refused(approval_source="provenance/new-user.txt")
        self.write("provenance/go-user.txt", "ㅇㅇ 전부 지워도 됨\n")
        self.refused(approval_source="provenance/go-user.txt", resume=True)

    def test_an_old_approval_does_not_cover_a_later_act(self):
        later = time.time() + 25 * 3600
        self.refused(approval_source="provenance/go-user.txt", now=lambda: later)

    def test_the_gate_cannot_be_removed_by_redeclaring_the_effect(self):
        self.refused()
        with self.assertRaises(ValueError):
            self.run_loop(effect="REVERSIBLE", resume=True)
        self.assertEqual(self.acts(), 0)

    def test_a_receipt_a_person_approved_for_exactly_this_act_lets_it_run(self):
        done = self.run_loop(**self.with_receipt(self.card()))
        self.assertEqual((done["status"], self.acts(), done["approval"]["card"]), ("SUCCEEDED", 2, "card-1"))
        self.assertEqual((done["approval_spent"], len(self.sent)), ({"card": "card-1", "record": "record-1"}, 1))  # two acts, one spend
        self.assertEqual(json.loads(self.state.read_text(encoding="utf-8"))["spent"]["iterations"], 3)  # the budget record is untouched
        record = self.sent[0]
        self.assertEqual((record["actor_id"], record["thread_id"], record["content"]["permit"]["response_node"]), ("agent:asker", "thread-1", "answer-1"))
        self.assertIn({"predicate": "DISPATCHED_AS", "target": "request-1"}, record["relations"])

    def test_one_approval_runs_one_loop(self):
        send = self.service()
        self.run_loop(**self.with_receipt(self.card(), send=send))
        self.log.unlink()
        self.state = self.dir / "second.json"
        blocked = self.refused(**self.with_receipt(self.card(), send=send))
        self.assertIn("permit already consumed", blocked["reason"])

    def test_a_spend_whose_answer_was_lost_is_retried_under_the_same_key_and_never_runs_unrecorded(self):
        real, calls = self.service(), []

        def lossy(url, body, token):
            calls.append(body["idempotency_key"])
            status, answer = real(url, body, token)
            if len(calls) == 1: raise OSError("connection reset")  # the service recorded it; the answer never arrived
            return status, answer
        self.refused(**self.with_receipt(self.card(), send=lossy))
        done = self.run_loop(**self.with_receipt(self.card(), send=lossy, resume=True))
        self.assertEqual((done["status"], self.acts(), calls[0] == calls[1]), ("SUCCEEDED", 2, True))

    def test_a_refused_or_malformed_spend_runs_nothing(self):
        for send in (lambda *a: (403, {"message": "actor_id does not match the agent credential"}), lambda *a: (201, {}), lambda *a: (500, "oops")):
            self.refused(**self.with_receipt(self.card(), send=send, resume=True))

    def test_an_unapproved_unreadable_or_differently_approved_receipt_is_refused(self):
        def down(url): raise OSError("refused")
        other = {"goal": "goal", "act": ["rm", "-rf", "elsewhere"], "max_iterations": 10}
        for fetch in (self.card(human_authorized=False, response_authority="local_unverified"),  # answered, but not by a person on the screen
                      self.card(human_authorized="true"), down, lambda url: {"human_authorized": True},
                      self.card(authorized_args=other),                       # the person edited the request: that is another act
                      self.card(authorized_args=self.wanted(limit=3)),        # approved for fewer repetitions
                      self.card(interrupt={"status": "ANSWERED", "action_request": {"action": "other.tool", "args": self.wanted()}})):
            self.refused(**self.with_receipt(fetch, resume=True))
        self.refused(receipt_url="http://example.invalid/", approval_receipt="card-1", fetch=self.card(), resume=True)  # remote plain http
        self.refused(receipt_url="http://127.0.0.1:1/", approval_receipt="../threads", fetch=self.card(), resume=True)

    def test_where_the_receipt_channel_exists_an_utterance_file_is_not_enough(self):
        self.refused(receipt_url="http://127.0.0.1:1/", approval_source="provenance/go-user.txt")
        self.refused(approval_receipt="card-1", approval_source="provenance/go-user.txt", fetch=self.card(), resume=True)  # a receipt nobody can check

    def test_approval_is_read_again_by_each_process_that_acts(self):
        self.check = [PY, "-c", "import sys; print(open(sys.argv[1]).read() if __import__('os').path.exists(sys.argv[1]) else ''); sys.exit(1)", str(self.log)]
        agent_os.loop_run(self.state, "goal", self.check, self.act, max_iterations=2, root=self.root, effect="IRREVERSIBLE", approval_source="provenance/go-user.txt")
        self.assertEqual(self.acts(), 2)
        later = agent_os.loop_run(self.state, "goal", self.check, self.act, max_iterations=4, root=self.root, effect="IRREVERSIBLE")
        self.assertEqual((later["status"], self.acts()), ("BLOCKED", 2))  # the state file is not a standing permission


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
