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


HARNESS_INPUTS = {"compare-output": "json", "find-todos": "text"}


def binary(revision):
    if not REVISION.fullmatch(revision):
        raise ValueError("성령 도구의 Git 판본 형식이 잘못됐습니다.")
    cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    directory = cache / "bhgman" / "spirit" / platform.machine() / revision
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    executable = directory / "bhgman-spirit"
    if executable.is_file():
        return executable
    with (directory / "build.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not executable.is_file():
            # The checkout can move while another session builds. Use only pinned Git blobs.
            with tempfile.TemporaryDirectory() as scratch, tempfile.TemporaryDirectory(dir=directory) as install:
                crate = Path(scratch)
                (crate / "src").mkdir()
                for name in ("Cargo.toml", "Cargo.lock", "src/main.rs", "src/recovery.rs"):
                    (crate / name).write_bytes(git_blob(ROOT, revision, "spirit/" + name))
                result = subprocess.run(
                    ["cargo", "install", "--locked", "--quiet", "--no-track", "--path", ".", "--root", install],
                    cwd=crate, capture_output=True, timeout=300,
                    env={**os.environ, "BHGMAN_SPIRIT_BUILD_REVISION": revision},
                )
                if result.returncode:
                    raise ValueError("Rust 성령 도구 빌드 실패: " + result.stderr.decode(errors="replace")[-2000:])
                os.replace(Path(install) / "bin" / executable.name, executable)
    return executable


def observe(executable, revision, operation, data):
    if operation not in HARNESS_INPUTS and operation not in {"check-report", "recover-file"}:
        raise ValueError("등록되지 않은 Rust 성령 도구입니다.")
    process = run_tool(
        [executable, operation], data,
        env={**os.environ, "BHGMAN_SPIRIT_EXPECT_REVISION": revision},
    )
    if process.returncode:
        raise ValueError(f"{operation} 실패: " + process.stderr.decode(errors="replace").strip()[-2000:])
    return json.loads(process.stdout)
