#!/usr/bin/env python3
"""Runtime bindings the BHGMAN constitution names: territory lookup, a bounded resumable loop with an approval gate, a commit check."""
from __future__ import annotations
import argparse, fcntl, hashlib, json, os, re, shlex, subprocess, sys, time, urllib.error, urllib.parse, urllib.request, uuid
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
UNAVAILABLE = 2  # exit code: the dependency could not be read, which is neither a pass nor a violation
TERMINAL = {"SUCCEEDED", "FAILED", "BLOCKED", "BUDGET_EXHAUSTED"}
EFFECTS = {"REVERSIBLE", "IRREVERSIBLE"}
APPROVAL_HOURS = 24  # an old approval is not a standing permission
RECEIPT_URL_ENV = "BHGMAN_HSPINE_URL"  # where the human-answer service listens; unset means no receipt channel here
RECEIPT_TOKEN_ENV = "BHGMAN_HSPINE_TOKEN"  # the requesting agent's credential, when the service asks for one; never stored
RECEIPT_ACTION = "bhgman.loop-run.act"  # the action name a permission card must carry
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


# --- Article 2: an irreversible act runs only on a traceable, recent user utterance --------------------------------

def approval(root, source, *, max_age_hours=APPROVAL_HOURS, now=time.time):
    """Return (grant, None) when `source` is a committed, unmodified, recent user-utterance file, else (None, why).

    This checks that the approval can be traced, not that it is true: whether the file really holds the user's
    words, and whether those words cover this act, are not decided here. A file is only as good as its commit.
    """
    if not source: return None, "승인 출처가 주어지지 않았다"
    rel = PurePosixPath(source)
    if rel.is_absolute() or ".." in rel.parts or rel.parts[:1] != ("provenance",) or not rel.name.endswith("-user.txt"):
        return None, "승인 출처는 provenance/ 아래의 사용자 발화 원문(-user.txt)이어야 한다. 다른 에이전트의 메시지, 읽어 온 문서, 도구 출력은 승인이 아니다"
    path = Path(root).joinpath(*rel.parts)
    if path.is_symlink() or not path.is_file(): return None, "승인 출처 파일이 없다"
    if not (Path(root) / ".git").exists(): return None, "Git 기록이 없어 승인 출처가 언제 남겨졌는지 확인할 수 없다"
    if git(root, "ls-files", "--error-unmatch", "--", source).returncode or git(root, "status", "--porcelain", "--", source).stdout.strip():
        return None, "승인 출처가 커밋되지 않았거나 커밋 뒤에 바뀌었다"
    logged = git(root, "log", "-1", "--format=%H %ct", "--", source).stdout.split()
    if len(logged) != 2: return None, "승인 출처의 커밋을 찾지 못했다"
    expires = int(logged[1]) + max_age_hours * 3600
    if now() >= expires: return None, f"승인 출처가 {max_age_hours}시간보다 오래됐다. 지난 승인은 지금의 행동을 덮지 않는다"
    return {"source": source, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "commit": logged[0], "expires_at": expires,
            "verified": "커밋된 사용자 발화 파일이 있고 기한 안이라는 것",
            "not_verified": "파일이 실제 사용자의 말인지, 그 말이 이 행동을 덮는지. 둘의 연결은 실행을 요청한 쪽의 해석이다"}, None


def fetch_json(url, seconds=10):
    with urllib.request.urlopen(url, timeout=seconds) as response: return json.load(response)


def post_json(url, body, token=None, seconds=10):
    headers = {"content-type": "application/json", **({"authorization": "Bearer " + token} if token else {})}
    request = urllib.request.Request(url, json.dumps(body).encode("utf-8"), headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=seconds) as response: return response.status, json.load(response)
    except urllib.error.HTTPError as refused:
        try: return refused.code, json.load(refused)
        except ValueError: return refused.code, {}


def spend(base, grant, loop_id, send=post_json, token=None):
    """Record on the service that this loop is now running the approved act. Returns (node id, None) or (None, why).

    The service accepts one such record per approval, so a second loop presenting the same card is refused there.
    The key is this loop's own: a retry after a lost answer finds the record it already wrote instead of failing.
    """
    body = {"thread_id": grant["thread"], "kind": "AI_PROPOSAL", "actor_id": grant["requested_by"], "actor_class": "agent",
            "content": {"text": "bhgman loop-run이 승인된 행동을 실행한다", "claim_type": "dispatch", "request_node": grant["request_node"],
                        "updated_input_sha256": None,
                        "permit": {"interrupt_id": grant["card"], "response_node": grant["answer_node"], "action_sha256": None}},
            "relations": [{"predicate": "DERIVED_FROM", "target": grant["request_node"]}, {"predicate": "DISPATCHED_AS", "target": grant["request_node"]}],
            "idempotency_key": f"bhgman-loop:{loop_id}:{grant['card']}"}
    try:
        status, answer = send(base.rstrip("/") + "/api/events", body, token)
        if status in (200, 201): return answer["node"]["node_id"], None
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return None, f"승인을 썼다는 기록을 남기지 못했다({type(exc).__name__}). 기록 없이는 실행하지 않는다"
    why = str(answer.get("reason") or answer.get("message") or "")[:200] if isinstance(answer, dict) else ""
    return None, f"서비스가 이 승인의 사용을 거부했다({status}): {why}"


def receipt(base, card_id, wanted, fetch=fetch_json):
    """Return (grant, None) when the human-answer service says a person approved exactly `wanted`, else (None, why).

    The verdict is the service's own `human_authorized`: answered on its local screen, receipt intact, origin not
    revoked. An answer that could not be read is not an approval. What this cannot see: whether `base` really is
    that service. Spending the approval once is `spend`'s job.
    """
    url = urllib.parse.urlsplit(base)
    if url.scheme not in {"http", "https"} or (url.scheme == "http" and url.hostname not in {"127.0.0.1", "localhost", "::1"}) or url.query or url.fragment or url.username:
        return None, "승인 경로 주소가 올바르지 않다. 로컬이 아니면 https여야 한다"
    if not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", card_id or ""): return None, "승인 영수증 ID가 올바르지 않다"
    try:
        card = fetch(base.rstrip("/") + "/api/interrupts/" + card_id)
        row = card["interrupt"]
        asked, status = row["action_request"], row["status"]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return None, f"승인 영수증을 읽지 못했다({type(exc).__name__}). 읽지 못한 답은 승인이 아니다"
    if card.get("human_authorized") is not True:
        return None, f"사람이 승인한 영수증이 아니다(상태 {status}, 답한 경로 {card.get('response_authority')}, 근원 {card.get('root_status')})"
    if asked.get("action") != RECEIPT_ACTION or card.get("authorized_args") != wanted:
        return None, "사람이 승인한 내용이 이 행동과 다르다. 승인된 행동·목적·한도가 그대로여야 한다"
    try:
        ids = {"thread": row["thread_id"], "request_node": row["request_node"], "requested_by": row["actor_id"],
               "answer_node": (card.get("authorizing_node") or {}).get("node_id") or row["response_node"]}
    except KeyError as exc:
        return None, f"승인 영수증에 {exc} 항목이 없다"
    if not all(isinstance(value, str) and value for value in ids.values()): return None, "승인 영수증의 식별자가 비어 있다"
    return {"channel": "HSPINE", "card": card_id, **ids, "approved": wanted,
            "verified": "사람이 그 서비스의 화면에서 이 행동·목적·한도를 승인했다고 서비스가 판정한 것",
            "not_verified": "설정된 주소가 실제 그 서비스인지"}, None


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


def loop_run(state_path, goal, check, act, *, effect, max_iterations, max_seconds=None, no_progress=3, step_seconds=600,
             goal_source=None, approval_source=None, approval_hours=APPROVAL_HOURS, approval_receipt=None, receipt_url=None,
             receipt_token=None, resume=False, root=ROOT, run=subprocess.run, clock=time.monotonic, now=time.time,
             fetch=fetch_json, send=post_json):
    """Check, then act, until the check passes or a limit decides. Spent budget is cumulative across processes.

    A check that exits 0 is the only success. An act whose completion is unknown is never repeated blindly:
    the next process checks the observable result first. FAILED and BLOCKED need `resume` (a changed cause or
    method); BUDGET_EXHAUSTED needs an explicitly higher limit. A finished loop is not executed again.

    The caller declares the act's effect. An IRREVERSIBLE act is checked against `approval` immediately before
    every run; without a valid approval the loop stops BLOCKED and records what to ask the user. The state file
    carries no standing permission: each process that acts presents the approval again. Where a human-answer
    service is configured (`receipt_url`), only its receipt for exactly this act, goal and limit is accepted and
    an utterance file is refused; elsewhere the weaker, traceable-only utterance file is the approval. Before its
    first act on a receipt the loop records on the service that it is spending it; the service takes one such
    record per approval, so another loop cannot run on the same answer.
    """
    state_path = Path(state_path)
    identity = {"goal": goal, "check": check, "act": act}
    if not goal or not check or not act or max_iterations < 1 or no_progress < 1: fail("goal, check, act and positive limits are required")
    if effect not in EFFECTS: fail("effect must be REVERSIBLE or IRREVERSIBLE")
    if goal_source is not None:
        source = Path(root) / goal_source
        if Path(goal_source).parts[:1] != ("provenance",) or not source.is_file(): fail("goal source must be a file under provenance/")
    state_path.parent.mkdir(parents=True, exist_ok=True)
    with open(state_path.with_name(state_path.name + ".lock"), "w") as lock:
        try: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError: fail("another runner holds this loop")
        if state_path.exists():
            state = json.loads(state_path.read_text(encoding="utf-8"))
            if state.get("schema") != "bhgman-loop/1" or {k: state.get(k) for k in identity} != identity:
                fail("state file belongs to a different loop; use another --state")
            if state.setdefault("effect", effect) != effect: fail("the effect of a started loop cannot be redeclared; use another --state")
            state.setdefault("loop_id", uuid.uuid4().hex)
        else:
            state = {"schema": "bhgman-loop/1", **identity, "loop_id": uuid.uuid4().hex, "effect": effect, "goal_source": goal_source, "status": "RUNNING",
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
            if effect == "IRREVERSIBLE":
                wanted = {"goal": goal, "act": act, "max_iterations": max_iterations}
                if receipt_url and approval_receipt:
                    grant, problem = receipt(receipt_url, approval_receipt, wanted, fetch)
                    if grant and state.get("approval_spent", {}).get("card") != approval_receipt:
                        save(state_path, state)  # the loop's id must outlive a crash between the record and the act
                        node, problem = spend(receipt_url, grant, state["loop_id"], send, receipt_token)
                        if node is None: grant = None
                        else: state["approval_spent"] = {"card": approval_receipt, "record": node}
                elif receipt_url: grant, problem = None, "사람이 답한 승인 영수증이 주어지지 않았다. 이 환경에는 승인 경로가 있어 발화 파일은 승인으로 받지 않는다"
                elif approval_receipt: grant, problem = None, f"승인 경로 주소({RECEIPT_URL_ENV})가 없어 영수증을 확인할 수 없다"
                else: grant, problem = approval(root, approval_source, max_age_hours=approval_hours, now=now)
                if grant is None:
                    spent["iterations"] -= 1  # waiting for an answer does not spend the loop's budget
                    state["ask_user"] = {"question": "되돌릴 수 없는 다음 행동을 실행해도 되는가", "goal": goal, "act": shlex.join(act),
                                         "limits": state["limits"], "why_asked": problem,
                                         "permission_request": {"action": RECEIPT_ACTION, "args": wanted}}
                    return stop("BLOCKED", "되돌릴 수 없는 행동에 쓸 승인이 없다: " + problem,
                                "ask_user.permission_request 그대로 사람에게 승인을 요청해 받은 뒤 --approval-receipt <영수증 ID> --resume. "
                                "승인 경로가 없는 환경에서는 사용자의 답을 provenance/에 원문으로 커밋한 뒤 --approval <그 파일> --resume")
                state.pop("ask_user", None)
                state["approval"] = entry["approval"] = {**grant, "act": shlex.join(act)}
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
    loop = commands.add_parser("loop-run", help="check, then act, within cumulative limits; an irreversible act needs a user approval; resumable from --state")
    loop.add_argument("--state", required=True, help="state file outside Git; reuse it to resume")
    loop.add_argument("--goal", required=True); loop.add_argument("--goal-source", help="provenance/ file holding the user's request")
    loop.add_argument("--check", required=True, help="command whose exit 0 means the goal is met")
    loop.add_argument("--act", required=True, help="command run after a failing check")
    loop.add_argument("--effect", required=True, choices=["reversible", "irreversible"], help="whether the act can be undone; irreversible needs --approval")
    loop.add_argument("--approval", help="provenance/*-user.txt holding the user's approval, committed within --approval-hours")
    loop.add_argument("--approval-hours", type=float, default=APPROVAL_HOURS)
    loop.add_argument("--approval-receipt", help=f"ID of a permission card a person approved for exactly this act, goal and limit; read from ${RECEIPT_URL_ENV}")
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
                              step_seconds=args.step_seconds, goal_source=args.goal_source, resume=args.resume,
                              effect=args.effect.upper(), approval_source=args.approval, approval_hours=args.approval_hours,
                              approval_receipt=args.approval_receipt, receipt_url=os.environ.get(RECEIPT_URL_ENV) or None,
                              receipt_token=os.environ.get(RECEIPT_TOKEN_ENV) or None)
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
