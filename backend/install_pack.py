"""Install MAGI-2-ComfyUI from the fixed GitHub URL. No shell, no user paths."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from .constants import PACK_FOLDER_NAME, PACK_GIT_URL
from .jobs import Job
from .locate import custom_nodes_dir, find_magi2_pack


class InstallError(RuntimeError):
    """The pack could not be installed."""


def _git_bin() -> str:
    found = shutil.which("git")
    if not found:
        raise InstallError(
            "Git is not installed, so this node cannot fetch MAGI-2-ComfyUI. "
            "Install Git, then try again."
        )
    return found


def clone_pack(dest: Path, job: Job | None = None) -> None:
    git = _git_bin()
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        raise InstallError(f"{dest.name} is already in custom_nodes.")
    argv = [git, "clone", "--depth", "1", PACK_GIT_URL, str(dest)]
    if job is not None:
        job.update(message="Downloading MAGI-2-ComfyUI from GitHub…", current_file=PACK_FOLDER_NAME)
        proc = subprocess.Popen(
            argv,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        job.process = proc
        output, _ = proc.communicate()
        job.process = None
        if job.cancelled():
            if dest.exists():
                shutil.rmtree(dest, ignore_errors=True)
            raise InstallError("Install cancelled.")
        if proc.returncode != 0:
            if dest.exists():
                shutil.rmtree(dest, ignore_errors=True)
            tail = (output or "").strip().splitlines()[-8:]
            raise InstallError("Git clone failed. " + " ".join(tail))
        return
    proc = subprocess.run(argv, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        if dest.exists():
            shutil.rmtree(dest, ignore_errors=True)
        raise InstallError("Git clone failed.")


def install_requirements(pack: Path, job: Job | None = None) -> None:
    req = pack / "requirements.txt"
    if not req.is_file():
        raise InstallError("MAGI-2-ComfyUI is missing requirements.txt.")
    argv = [sys.executable, "-m", "pip", "install", "-r", str(req)]
    if job is not None:
        job.update(message="Installing MAGI-2 Python packages…", current_file="requirements.txt")
        proc = subprocess.Popen(
            argv,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        job.process = proc
        output, _ = proc.communicate()
        job.process = None
        if job.cancelled():
            raise InstallError("Install cancelled.")
        if proc.returncode != 0:
            tail = (output or "").strip().splitlines()[-12:]
            raise InstallError("Package install failed. " + " ".join(tail))
        return
    proc = subprocess.run(argv, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise InstallError("Package install failed.")


def run_install(job: Job) -> None:
    existing = find_magi2_pack()
    dest = custom_nodes_dir() / PACK_FOLDER_NAME
    if existing is None:
        job.update(percent=5.0, message="Fetching MAGI-2-ComfyUI…")
        clone_pack(dest, job)
        pack = dest
    else:
        pack = existing
        job.update(percent=40.0, message="MAGI-2-ComfyUI is already on disk. Installing its packages…")
    if job.cancelled():
        raise InstallError("Install cancelled.")
    job.update(percent=50.0)
    install_requirements(pack, job)
    job.update(
        percent=100.0,
        status="done",
        message="MAGI-2-ComfyUI is installed. Restart ComfyUI, then come back to this node to download the models.",
        next_step="restart",
        current_file="",
    )


def pack_status() -> dict:
    pack = find_magi2_pack()
    return {
        "installed": pack is not None,
        "folder": pack.name if pack is not None else "",
        "git_url": PACK_GIT_URL,
    }
