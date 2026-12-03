#!/usr/bin/env python3
"""Runtime bindings the BHGMAN constitution names: territory lookup, a bounded resumable loop, a commit check."""
from __future__ import annotations
import argparse, fcntl, hashlib, json, os, re, shlex, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UNAVAILABLE = 2  # exit code: the dependency could not be read, which is neither a pass nor a violation
TERMINAL = {"SUCCEEDED", "FAILED", "BLOCKED", "BUDGET_EXHAUSTED"}
SECRETS = {
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "GitHub token": re.compile(r"\b(ghp|gho|ghs|ghu)_[A-Za-z0-9]{36}\b|\bgithub_pat_[A-Za-z0-9_]{40,}"),
    "API key": re.compile(r"\bsk-[A-Za-z0-9_-]{24,}|\bAKIA[0-9A-Z]{16}\b|\bxox[baprs]-[A-Za-z0-9-]{10,}"),
    "inline credential": re.compile(r"(?i)\b(password|passwd|secret|token|api[_-]?key)\b\s*[:=]\s*[\"'][^\"'\s]{12,}[\"']"),
}


def fail(message): raise ValueError(message)


# --- Article 1: is a resource inside the territory, and who decides its authority -------------------------------

def registry(run=subprocess.run):
    """Read the cloud's own node registry. `omc nodes status` reads the latest snapshot without network access."""
    try:
        done = run(["omc", "nodes", "status"], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as exc:
        return None, f"omc is not callable here: {exc}"
    if done.returncode: return None, "omc nodes status failed: " + done.stderr.strip()[:300]
    data = json.loads(done.stdout)
    if not isinstance(data.get("nodes"), list): return None, "omc registry has no node list"
    return data, None


def territory(name, data):
    """Membership in the registry is the AI's operational reading of 'inside 입운구'; it grants nothing."""
    found = [n for n in data["nodes"] if name in (n.get("node"), n.get("host_uid"))]
    answer = {"resource": name, "registry": "omc nodes status", "catalog_sha256": data.get("catalog_sha256"),
              "reading": "SECONDARY_AI: 입운구에 등록된 노드를 구역 안으로 읽는다"}
    if len(found) != 1:
        return {**answer, "in_territory": False,
                "next": "구역 밖으로 다룬다. 쓰려면 먼저 입체운행구름의 소유 절차로 등록돼야 한다."}
    node = found[0]
    return {**answer, "in_territory": True, "node": node.get("node"), "host_uid": node.get("host_uid"),
            "authority_decided_by": node.get("authority"), "execution_owner": node.get("execution_owner"),
            "adapter": node.get("adapter"), "dispatch_state": node.get("dispatch_state"),
            "freshness": node.get("freshness"),
            "grants": "없음. 등록은 범위이고, 읽기·실행·중단 권한은 위 소유자와 입체운행구름 규칙이 정한다."}


def probe(data):
    """Every registered node must name who decides its authority; an unregistered name must read as outside."""
    answers = [territory(n.get("node"), data) for n in data["nodes"]]
    unowned = [a["resource"] for a in answers if not (a["in_territory"] and a["authority_decided_by"])]
    outside = territory("bhgman:probe:not-a-registered-node", data)
    return {"ok": not unowned and not outside["in_territory"] and bool(answers), "registered": len(answers),
            "without_authority": len(unowned), "unregistered_reads_as_outside": not outside["in_territory"]}


# --- Articles 3 and 4: a bounded loop whose state survives the process -------------------------------------------

def save(path, state):
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def step(argv, seconds, run):
    """Run one command. Returns (exit code or None when its effect is unknown, digest of what was observed)."""
    try:
        done = run(argv, capture_output=True, text=True, timeout=seconds)
    except subprocess.TimeoutExpired:
        return None, "timeout"
    except OSError as exc:
        fail(f"cannot start {argv[0]}: {exc}")
    return done.returncode, hashlib.sha256(f"{done.returncode}\n{done.stdout}".encode()).hexdigest()


def loop_run(state_path, goal, check, act, *, max_iterations, max_seconds=None, no_progress=3, step_seconds=600,
             goal_source=None, resume=False, run=subprocess.run, clock=time.monotonic):
    """Check, then act, until the check passes or a limit decides. Spent budget is cumulative across processes.

    A check that exits 0 is the only success. An act whose completion is unknown is never repeated blindly:
    the next process checks the observable result first. FAILED and BLOCKED need `resume` (a changed cause or
    method); BUDGET_EXHAUSTED needs an explicitly higher limit. A finished loop is not executed again.
    """
    state_path = Path(state_path)
    identity = {"goal": goal, "check": check, "act": act}
    if not goal or not check or not act or max_iterations < 1 or no_progress < 1: fail("goal, check, act and positive limits are required")
    if goal_source is not None:
        source = ROOT / goal_source
        if Path(goal_source).parts[:1] != ("provenance",) or not source.is_file(): fail("goal source must be a file under provenance/")
    state_path.parent.mkdir(parents=True, exist_ok=True)
    with open(state_path.with_name(state_path.name + ".lock"), "w") as lock:
        try: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError: fail("another runner holds this loop")
        if state_path.exists():
            state = json.loads(state_path.read_text(encoding="utf-8"))
            if state.get("schema") != "bhgman-loop/1" or {k: state.get(k) for k in identity} != identity:
                fail("state file belongs to a different loop; use another --state")
        else:
            state = {"schema": "bhgman-loop/1", **identity, "goal_source": goal_source, "status": "RUNNING",
                     "spent": {"iterations": 0, "seconds": 0.0}, "unchanged": 0, "last_observation": None,
                     "in_flight": False, "history": []}
        state["limits"] = {"iterations": max_iterations, "seconds": max_seconds, "no_progress": no_progress}
        spent = state["spent"]

        def over():
            return spent["iterations"] >= max_iterations or (max_seconds is not None and spent["seconds"] >= max_seconds)

        def stop(status, reason, how):
            state.update(status=status, reason=reason, resume=how); save(state_path, state); return state

        if state["status"] == "SUCCEEDED": return {**state, "reused": True}
        if state["status"] in {"FAILED", "BLOCKED"}:
            if not resume: return {**state, "reused": True}
            state.update(status="RUNNING", unchanged=0)
        if state["status"] == "BUDGET_EXHAUSTED":
            if over(): return {**state, "reused": True}
            state["status"] = "RUNNING"
        while True:
            if over(): return stop("BUDGET_EXHAUSTED", "누적 한도에 도달했다", "한도를 명시적으로 올려 같은 상태 파일로 다시 실행한다")
            spent["iterations"] += 1
            started = clock()
            try:
                code, seen = step(check, step_seconds, run)
            except ValueError as exc:
                return stop("FAILED", str(exc), "검사 명령을 고친 뒤 새 상태 파일로 시작한다")
            spent["seconds"] += clock() - started
            entry = {"iteration": spent["iterations"], "check": code, "observation": seen}
            state["history"] = (state["history"] + [entry])[-20:]
            state["in_flight"] = False
            if code == 0: return stop("SUCCEEDED", "검사가 통과했다", None)
            if code is None: return stop("BLOCKED", "검사가 제한 시간 안에 끝나지 않아 결과를 관측하지 못했다", "원인을 확인한 뒤 --resume")
            state["unchanged"] = state["unchanged"] + 1 if seen == state["last_observation"] else 0
            state["last_observation"] = seen
            if state["unchanged"] >= no_progress:
                return stop("BLOCKED", f"같은 관측이 {state['unchanged'] + 1}번 이어져 진전이 없다", "원인이나 방법을 바꾼 뒤 --resume")
            state["in_flight"] = True; save(state_path, state)
            started = clock()
            try:
                entry["act"], _ = step(act, step_seconds, run)
            except ValueError as exc:
                state["in_flight"] = False
                return stop("FAILED", str(exc), "행동 명령을 고친 뒤 새 상태 파일로 시작한다")
            spent["seconds"] += clock() - started
            if entry["act"] is None:
                return stop("BLOCKED", "행동이 제한 시간 안에 끝나지 않아 효과가 불확실하다", "결과를 확인한 뒤 --resume. 재개하면 검사부터 한다")
            state["in_flight"] = False; save(state_path, state)


# --- Article 9: the commit holds only the declared paths, no secret, and is on the remote ------------------------

def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=30)


def commit_check(root, declared, revision="HEAD"):
    if not (Path(root) / ".git").exists(): return None
    names = git(root, "diff-tree", "--no-commit-id", "--name-only", "-r", "-z", revision)
    if names.returncode: fail("unknown revision: " + revision)
    changed = [p for p in names.stdout.split("\0") if p]
    allowed = [p.rstrip("/") for p in declared]
    foreign = [p for p in changed if not any(p == a or p.startswith(a + "/") for a in allowed)]
    found, path = [], None
    for line in git(root, "show", "--format=", "--unified=0", "--no-color", revision).stdout.splitlines():
        if line.startswith("+++ "): path = line[6:] if line.startswith("+++ b/") else None
        elif line.startswith("+") and path:
            found += [{"path": path, "kind": kind} for kind, pattern in SECRETS.items() if pattern.search(line)]
    upstream = git(root, "rev-parse", "--abbrev-ref", "@{upstream}")
    pushed = "NO_UPSTREAM" if upstream.returncode else git(root, "merge-base", "--is-ancestor", revision, "@{upstream}").returncode == 0
    dirty = [line[3:] for line in git(root, "status", "--porcelain").stdout.splitlines()]
    found = [dict(item) for item in {tuple(sorted(x.items())) for x in found}]
    return {"ok": not foreign and not found and pushed is True, "revision": revision, "changed": changed,
            "outside_declared_paths": foreign, "possible_secrets": found, "on_upstream": pushed,
            "uncommitted_left_in_place": dirty, "scope": "경로·비밀 패턴·원격 반영만 본다. 패턴에 없는 비밀과 내용의 옳고 그름은 보지 않는다."}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    area = commands.add_parser("territory", help="is a node inside 입운구, and who decides its authority")
    area.add_argument("resource", nargs="?"); area.add_argument("--probe", action="store_true", help="check the lookup itself; prints counts only")
    loop = commands.add_parser("loop-run", help="check, then act, within cumulative limits; resumable from --state")
    loop.add_argument("--state", required=True, help="state file outside Git; reuse it to resume")
    loop.add_argument("--goal", required=True); loop.add_argument("--goal-source", help="provenance/ file holding the user's request")
    loop.add_argument("--check", required=True, help="command whose exit 0 means the goal is met")
    loop.add_argument("--act", required=True, help="command run after a failing check")
    loop.add_argument("--max-iterations", type=int, required=True); loop.add_argument("--max-seconds", type=float)
    loop.add_argument("--no-progress", type=int, default=3); loop.add_argument("--step-seconds", type=float, default=600)
    loop.add_argument("--resume", action="store_true", help="continue a FAILED or BLOCKED loop after changing its cause")
    commit = commands.add_parser("commit-check", help="a commit holds only the given paths, no secret pattern, and is pushed")
    commit.add_argument("--revision", default="HEAD"); commit.add_argument("paths", nargs="+")
    args = parser.parse_args(argv)
    try:
        if args.command == "territory":
            if bool(args.resource) == args.probe: fail("give one resource or --probe")
            data, problem = registry()
            if data is None:
                print(json.dumps({"ok": False, "state": "NOT_READY", "error": problem}, ensure_ascii=False)); return UNAVAILABLE
            result = probe(data) if args.probe else territory(args.resource, data)
            code = 0 if result.get("ok", True) else 1
        elif args.command == "loop-run":
            result = loop_run(args.state, args.goal, shlex.split(args.check), shlex.split(args.act),
                              max_iterations=args.max_iterations, max_seconds=args.max_seconds, no_progress=args.no_progress,
                              step_seconds=args.step_seconds, goal_source=args.goal_source, resume=args.resume)
            code = 0 if result["status"] == "SUCCEEDED" else 1
        else:
            result = commit_check(ROOT, args.paths, args.revision)
            if result is None:
                print(json.dumps({"ok": False, "state": "NOT_READY", "error": "not a Git checkout"})); return UNAVAILABLE
            code = 0 if result["ok"] else 1
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return code
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError, subprocess.SubprocessError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
