"""Resolve owner-registered graph data and run the pinned local development profile."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from . import spirit
from .tool_process import run_tool
from .check_atlas import ATLAS, HARNESS_CQ, ROOT, git_blob, harness_home, verify_research_home


def parser(command):
    result = argparse.ArgumentParser(prog=f"cli.py {command}")
    result.add_argument("--flow-repo", type=Path, default=ROOT.parent / "THE_GREAT_FLOW")
    result.add_argument("--harness-repo", type=Path, help="override the registered research checkout location")
    return result


def resolve_home(args):
    atlas = json.loads(ATLAS.read_bytes())
    nodes = {node["uid"]: node for node in atlas["nodes"]}
    question = next((q for q in atlas["competency_queries"] if q["uid"] == HARNESS_CQ), None)
    module = harness_home(nodes, atlas["edges"], question)
    repo, active = verify_research_home(module, args.flow_repo, args.harness_repo)
    return module, repo, active


def query_rows(repo, revision, paths, query_name, *, build_reader=True):
    with tempfile.TemporaryDirectory() as directory:
        graph = Path(directory) / "evidence.ttl"
        query = Path(directory) / "query.rq"
        graph.write_bytes(git_blob(repo, revision, paths["graph"]))
        query.write_bytes(git_blob(repo, revision, paths[query_name]))
        projection = spirit.graph_projection(graph, query, allow_build=build_reader)
        if projection is None:
            result = subprocess.run(
                ["river-graph", "rdf-query", "--input", str(graph), "--query", str(query), "--engine", "oxigraph"],
                capture_output=True, text=True, timeout=45,
            )
            if result.returncode:
                raise ValueError("river-graph query failed: " + (result.stderr or result.stdout).strip())
            projection = json.loads(result.stdout)
    return [{key: item["value"] for key, item in row.items() if item is not None}
            for row in projection["rows"]]


def development_tasks(module, repo, *, build_reader=True):
    routes = {}
    selectors = {}
    revision = module.get("development_revision")
    if revision is None:
        return routes, selectors
    for row in query_rows(repo, revision, module["tool_catalog"], "development_query", build_reader=build_reader):
        key = row["key"]
        properties = {k: row[k] for k in ("task", "operation", "name", "kind", "profile", "description", "verification")}
        route = routes.setdefault(key, {**properties, "key": key, "tools": [], "aliases": [], "commands": []})
        if any(route[k] != value for k, value in properties.items()):
            raise ValueError(f"Ambiguous operation mapping: {key}")
        for field, value in [("tools", row["tool"]), ("aliases", row.get("alias")), ("commands", row.get("command"))]:
            if value and value not in route[field]:
                route[field].append(value)
        for name in (key, route["name"], *route["aliases"]):
            if selectors.setdefault(name.strip().casefold(), key) != key:
                raise ValueError(f"Ambiguous task selector: {name}")
    if not routes:
        raise ValueError("No development tasks registered")
    native = module.get("spirit_development")
    if native:
        for key in native["tasks"]:
            route = routes.get(key)
            required_commands = ["temporal"] if key == "workflow-metrics" else []
            if (key not in spirit.HARNESS_INPUTS or route is None
                    or route["operation"] != f"urn:harness-engineering:op-{key}"
                    or route["profile"] != "urn:harness-engineering:dev-linux"
                    or route["kind"] != spirit.HARNESS_INPUTS[key] or route["commands"] != required_commands):
                raise ValueError(f"Rust implementation does not match the registered route: {key}")
            route["implementation"] = {"language": "Rust", "repository": "gj3447/bhgman",
                                       "revision": native["revision"]}
    return routes, selectors


def catalog(argv):
    options = parser("harness-tools")
    options.add_argument("--check-env", action="store_true", help="measure package versions in the local and locked interpreters")
    args = options.parse_args(argv)
    module, repo, active = resolve_home(args)
    tools = {}
    for row in query_rows(repo, active, module["tool_catalog"], "query"):
        if row["executed"] not in ("true", "false"):
            raise ValueError("invalid execution flag in the harness catalog")
        tool = tools.setdefault(row["tool"], {"uid": row["tool"], "name": row["name"], "code": row["code"],
                                             "used_in_study": row["executed"] == "true", "findings": []})
        tool["findings"].append({"finding": row["finding"], "document": row["document"]})
    if not tools:
        raise ValueError("empty harness catalog at the registered revision")
    routes, _ = development_tasks(module, repo)
    result = {"topic_uid": module["topic_uid"], "module_uid": module["module_uid"], "module_path": str(repo.resolve()),
              "revision": active, "tools": list(tools.values()), "development_revision": module.get("development_revision"),
              "development_tasks": list(routes.values())}
    if args.check_env:
        bindings = module.get("python_distributions", {})
        if set(bindings) != set(tools):
            raise ValueError("Python distribution mapping does not match the registered tools")
        result["environment"] = check_environments(repo, module["development_revision"], bindings)
    return result


def check_environments(repo, revision, bindings):
    # Query distribution metadata without importing or starting any tool.
    probe = """
import importlib.metadata as md, json, sys
versions = {}
for uid, name in json.loads(sys.argv[1]).items():
    try:
        versions[uid] = md.version(name)
    except md.PackageNotFoundError:
        versions[uid] = None
print(json.dumps({"python": sys.version.split()[0], "versions": versions}))
"""
    profiles = {}
    with tempfile.TemporaryDirectory() as directory:
        for label, lock in [("current_python", None), ("recovery", "requirements.txt"), ("development", "dev-requirements.txt")]:
            cmd = [sys.executable]
            if lock:
                (Path(directory) / lock).write_bytes(git_blob(repo, revision, lock))
                cmd = ["uv", "run", "--offline", "--no-project", "--python", "3.13", "--with-requirements", lock, "python"]
            response = subprocess.run([*cmd, "-B", "-c", probe, json.dumps(bindings)],
                                      cwd=directory, capture_output=True, text=True, timeout=60)
            if response.returncode:
                raise ValueError(f"{label} environment check failed: {response.stderr.strip()[-1200:]}")
            profiles[label] = json.loads(response.stdout)
    return {"observed_at": datetime.now(timezone.utc).isoformat(), "profiles": profiles,
            "distributions": bindings, "temporal_cli_path": shutil.which("temporal")}


def read_input(path, kind):
    if path is not None:
        if not path.is_file():
            raise ValueError("--input-file must be a regular file")
        with path.open("rb") as stream:
            data = stream.read(65537)
    elif sys.stdin.isatty():
        if kind != "none":
            raise ValueError("Supply UTF-8 input on stdin or with --input-file")
        data = b""
    else:
        data = sys.stdin.buffer.read(65537)
    if len(data) > 65536 or (kind == "none" and data):
        raise ValueError(f"Invalid input for {kind} operation (limit 65536 bytes)")
    data.decode("utf-8")
    return data


def execute(repo, revision, route, data):
    if sys.platform != "linux":
        raise ValueError("The registered development profile requires Linux")
    for name in ["uv", *route["commands"]]:
        if shutil.which(name) is None:
            raise ValueError(f"Required command missing on PATH: {name}")
    # Only this fixed entrypoint and its pinned dependencies may be launched.
    # Neither graph literals nor paths from the caller become executable commands.
    with tempfile.TemporaryDirectory() as directory:
        for name in ("dev_tasks.py", "recovery.py", "dev-requirements.txt"):
            (Path(directory) / name).write_bytes(git_blob(repo, revision, name))
        cmd = ["uv", "run", "--offline", "--no-project", "--python", "3.13", "--with-requirements",
               "dev-requirements.txt", "python", "-B", "dev_tasks.py", route["key"]]
        proc = run_tool(cmd, data, cwd=directory)
    if proc.returncode:
        message = proc.stderr.decode("utf-8", errors="replace").strip()[-4000:]
        raise ValueError(f"{route['key']} failed: {message}")
    return json.loads(proc.stdout)


def run_task(argv):
    options = parser("harness-run")
    options.add_argument("task", help="registered task key, Korean name or alias")
    options.add_argument("--plan", action="store_true", help="show the selected task without executing it")
    options.add_argument("--reference", action="store_true", help="run the pinned research implementation of this task")
    options.add_argument("--input-file", type=Path, help="UTF-8 input, up to 64 KiB (default: stdin)")
    args = options.parse_args(argv)
    module, repo, _ = resolve_home(args)
    routes, selectors = development_tasks(module, repo, build_reader=not (args.plan or args.reference))
    key = selectors.get(args.task.strip().casefold())
    if key is None:
        raise ValueError("Unknown task. Available: " + ", ".join(routes))
    route = routes[key].copy()
    if args.reference:
        route.pop("implementation", None)
    revision = module["development_revision"]
    result = {"module_uid": module["module_uid"], "revision": revision, "route": route}
    if args.plan:
        return {**result, "state": "PLANNED"}
    data = read_input(args.input_file, route["kind"])
    if "implementation" in route:
        native_revision = route["implementation"]["revision"]
        if key == "workflow-metrics":
            if not shutil.which("temporal"):
                raise ValueError("Required command missing on PATH: temporal")
            executable = spirit.workflow_binary(native_revision)
        else:
            executable = spirit.binary(native_revision)
        output = spirit.observe(executable, native_revision, key, data)
    else:
        output = execute(repo, revision, route, data)
    return {**result, "state": "EXECUTED", "result": output}
