"""Run a local tool and stop its workers together on timeout or interruption."""
import os
import signal
import subprocess


def run_tool(command, data, *, cwd=None, env=None):
    with subprocess.Popen(command, cwd=cwd, env=env, start_new_session=True, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE) as process:
        try:
            out, err = process.communicate(data, timeout=90)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.communicate()
            raise
    return subprocess.CompletedProcess(command, process.returncode, out, err)
