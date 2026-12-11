"""Build a registered Rust tool revision once and run its fixed CLI operations."""
import fcntl
import json
import os
from pathlib import Path
import platform
import subprocess
import tempfile

from .check_atlas import ROOT, REVISION, git_blob
from .tool_process import run_tool


HARNESS_INPUTS = {
    "check-report": "json", "compare-output": "json", "find-todos": "text",
    "recover-file": "none", "workflow-metrics": "text",
}


# Bootstrap pin: resolving the domain's tool revisions itself requires a graph reader.
GRAPH_REVISION = "2151555520a735aaddb324b8631ae3c8d8a65ea4"


def binary(revision, *, graph=False, allow_build=True):
    return _binary(revision, "graph" if graph else "", allow_build)


def workflow_binary(revision):
    return _binary(revision, "temporal", True)


def _binary(revision, component, allow_build):
    if not REVISION.fullmatch(revision):
        raise ValueError("성령 도구의 Git 판본 형식이 잘못됐습니다.")
    cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    directory = cache / "bhgman" / "spirit" / platform.machine() / revision
    name = f"bhgman-spirit-{component}" if component else "bhgman-spirit"
    executable = directory / name
    if executable.is_file():
        return executable
    if not allow_build:
        return None
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (directory / "build.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not executable.is_file():
            # The checkout can move while another session builds. Use only pinned Git blobs.
            with tempfile.TemporaryDirectory() as scratch, tempfile.TemporaryDirectory(dir=directory) as install:
                crate = Path(scratch)
                (crate / "src").mkdir()
                prefix = f"spirit/{component}/" if component else "spirit/"
                files = ["Cargo.toml", "Cargo.lock", "src/main.rs"]
                if not component:
                    files.append("src/recovery.rs")
                for path in files:
                    (crate / path).write_bytes(git_blob(ROOT, revision, prefix + path))
                build_env = {**os.environ, "BHGMAN_SPIRIT_BUILD_REVISION": revision}
                if component == "temporal":
                    build_env.setdefault("CARGO_BUILD_JOBS", "2")
                result = subprocess.run(
                    ["cargo", "install", "--locked", "--quiet", "--no-track", "--path", ".", "--root", install],
                    cwd=crate, capture_output=True, timeout=2400 if component else 300,
                    env=build_env,
                )
                if result.returncode:
                    raise ValueError("Rust 성령 도구 빌드 실패: " + result.stderr.decode(errors="replace")[-2000:])
                os.replace(Path(install) / "bin" / executable.name, executable)
    return executable


def graph_projection(data_path, query_path, shapes_path=None, *, allow_build=True):
    """Return None only when the reference engine is needed, never on validation failure."""
    try:
        exe = binary(GRAPH_REVISION, graph=True, allow_build=allow_build)
    except FileNotFoundError as exc:
        if exc.filename == "cargo":
            return None  # Existing Python-only installations can still read graphs.
        raise
    if exe is None:
        return None  # A plan can use an existing reader but never triggers a build.
    if query_path is None:
        if shapes_path is None:
            raise ValueError("A validation-only graph request needs shapes")
        args = [exe, "--validate", data_path, shapes_path]
    else:
        args = [exe, data_path, query_path]
        if shapes_path is not None:
            args.append(shapes_path)
    result = subprocess.run(args, capture_output=True, timeout=45,
                            env={**os.environ, "BHGMAN_SPIRIT_EXPECT_REVISION": GRAPH_REVISION})
    if result.returncode == 3:
        return None
    if result.returncode:
        raise ValueError((result.stderr or result.stdout).decode(errors="replace").strip())
    return json.loads(result.stdout)


def observe(executable, revision, operation, data):
    if operation not in HARNESS_INPUTS:
        raise ValueError("등록되지 않은 Rust 성령 도구입니다.")
    process = run_tool(
        [executable, operation], data,
        env={**os.environ, "BHGMAN_SPIRIT_EXPECT_REVISION": revision},
    )
    if process.returncode:
        raise ValueError(f"{operation} 실패: " + process.stderr.decode(errors="replace").strip()[-2000:])
    return json.loads(process.stdout)
