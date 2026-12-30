"""Restart this ComfyUI process with the same interpreter, args, cwd, and environment.

The browser never supplies a command, path, or flag. The new process is this
Python, plus the argv that started the current one.
"""

from __future__ import annotations

import os
import subprocess
import sys
import threading
import time
from typing import Any, Callable

RESTART_DELAY_SECONDS = 0.6

_EXEC: Callable[[str, list[str]], Any] = os.execv
_SCHEDULED = False


def supervisor_kind(environ: dict[str, str] | None = None) -> str:
    env = environ if environ is not None else os.environ
    if env.get("INVOCATION_ID") or env.get("JOURNAL_STREAM"):
        return "systemd"
    if env.get("SUPERVISOR_ENABLED") or env.get("SUPERVISOR_PROCESS_NAME"):
        return "supervisor"
    return ""


def restart_argv(
    executable: str | None = None,
    argv: list[str] | None = None,
    platform: str | None = None,
) -> list[str]:
    """Build the argv passed to execv. Windows needs each item quoted."""
    exe = executable or sys.executable
    raw = list(sys.argv if argv is None else argv)
    if not raw:
        raw = ["main.py"]
    first = raw[0].replace("\\", "/")
    if first.endswith("/__main__.py") or first.endswith("__main__.py"):
        module = os.path.basename(os.path.dirname(raw[0]))
        cmds = [exe, "-m", module, *raw[1:]]
    else:
        cmds = [exe, *raw]
    plat = platform if platform is not None else sys.platform
    if plat.startswith("win"):
        return [subprocess.list2cmdline([part]) for part in cmds]
    return cmds


def queue_busy() -> bool:
    try:
        from server import PromptServer  # type: ignore

        server = PromptServer.instance
        if server is None:
            return False
        queue = getattr(server, "prompt_queue", None)
        if queue is None:
            return False
        remaining = queue.get_tasks_remaining()
        return int(remaining or 0) > 0
    except Exception:
        return False


def restart_block_reason(job_busy: bool, prompt_busy: bool | None = None) -> str:
    if job_busy:
        return "Wait until the setup install or download finishes, or press Cancel."
    busy = queue_busy() if prompt_busy is None else prompt_busy
    if busy:
        return "A workflow is running or queued. Restart after the queue is empty."
    return ""


def perform_restart(
    *,
    executable: str | None = None,
    argv: list[str] | None = None,
    platform: str | None = None,
    exec_fn: Callable[[str, list[str]], Any] | None = None,
) -> None:
    """Replace this process. cwd and environment stay as they are."""
    exe = executable or sys.executable
    cmds = restart_argv(exe, argv, platform)
    runner = exec_fn or _EXEC
    runner(exe, cmds)


def schedule_restart(delay: float = RESTART_DELAY_SECONDS) -> None:
    """Start the restart after the HTTP response has gone out."""
    global _SCHEDULED
    if _SCHEDULED:
        return
    _SCHEDULED = True

    def run() -> None:
        time.sleep(max(0.0, delay))
        try:
            sys.stdout.flush()
            sys.stderr.flush()
        except Exception:
            pass
        perform_restart()

    threading.Thread(target=run, name="devil-magi2-restart", daemon=True).start()


def reset_restart_for_tests() -> None:
    global _SCHEDULED
    _SCHEDULED = False
