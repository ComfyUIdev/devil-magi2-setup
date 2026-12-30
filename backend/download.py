"""Drive MAGI-2-ComfyUI's own downloader, then optionally fetch the speed LoRA."""

from __future__ import annotations

import os
import re
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

from .constants import (
    LORA_FILENAME,
    LORA_HTTPS,
    LORA_REPO,
    LORA_REPO_PATH,
    OLD_PACK_MESSAGE,
    QUANT_INFO,
)
from .locate import pack_root
from .jobs import Job
from .locate import find_magi2_pack, models_dir
from .presence import files_status, folder_bytes, watched_paths
from .recommend import needed_gib, recommend_quant
from .hardware import detect_hardware

_LABEL = re.compile(r"Downloading:\s*(.+?)(?:\s*\.\.\.)?\s*$")
_PLAN = re.compile(r"\[\d+/\d+\]\s+(.+)$")
_TQDM_FILE = re.compile(r"^([^:\r\n]{3,120}):\s+\d+%\|")


class DownloadError(RuntimeError):
    """The model download failed."""


def resolve_quant(choice: str) -> str:
    if choice != "auto":
        return choice
    hw = detect_hardware()
    return recommend_quant(hw.get("vram_gb", 0.0), hw.get("ram_total_gb", 0.0))


def is_entropack(quant: str) -> bool:
    return bool(QUANT_INFO.get(quant, {}).get("entropack"))


def pack_supports_entropack(pack: Path) -> bool:
    return (pack / "install_entropack.py").is_file() and (pack / "backend" / "entropack_ops.py").is_file()


def downloader_argv(pack: Path, quant: str, fmt: str) -> list[str]:
    if quant not in QUANT_INFO:
        raise DownloadError("Unknown model version.")
    if is_entropack(quant):
        raise DownloadError("EntroPack uses this pack's own fixed download, not download_models.py.")
    script = pack / "download_models.py"
    if not script.is_file():
        raise DownloadError("MAGI-2-ComfyUI is missing download_models.py.")
    argv = [sys.executable, str(script), "--quant", quant]
    if fmt == "single":
        if QUANT_INFO[quant]["single"] is None:
            raise DownloadError("Ternary only comes as a folder of parts.")
        argv.extend(["--format", "single"])
    return argv


def entropack_fetch_argv(models: Path, quant: str, fmt: str) -> list[str]:
    if not is_entropack(quant):
        raise DownloadError("That version is not an EntroPack tier.")
    script = pack_root() / "backend" / "fetch_entropack.py"
    return [sys.executable, str(script), "--quant", quant, "--format", fmt, "--models", str(models)]


def entropack_install_argv(pack: Path) -> list[str]:
    script = pack / "install_entropack.py"
    if not script.is_file():
        raise DownloadError(OLD_PACK_MESSAGE)
    return [sys.executable, str(script)]


def _ensure_hub() -> None:
    try:
        import huggingface_hub  # noqa: F401
    except ImportError:
        proc = subprocess.run(
            [sys.executable, "-m", "pip", "install", "huggingface_hub"],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise DownloadError(
                "huggingface_hub is missing. Install MAGI-2-ComfyUI requirements, then try again."
            )


def _read_stream(proc: subprocess.Popen, job: Job) -> None:
    stream = proc.stdout
    if stream is None:
        return
    buf = ""
    while True:
        chunk = stream.read(256)
        if not chunk:
            break
        buf += chunk.replace("\r", "\n")
        while "\n" in buf:
            line, buf = buf.split("\n", 1)
            _note_line(job, line.strip())
    if buf.strip():
        _note_line(job, buf.strip())


def _note_line(job: Job, line: str) -> None:
    if not line:
        return
    match = _LABEL.search(line) or _PLAN.search(line)
    if match:
        job.update(current_file=match.group(1).strip(), message=line[:240])
        return
    match = _TQDM_FILE.search(line)
    if match:
        job.update(current_file=match.group(1).strip())


def _watch_bytes(job: Job, models: Path, total_bytes: int, stop: threading.Event) -> None:
    last_bytes = folder_bytes(watched_paths(models, bool(job.data.get("include_lora"))))
    last_time = time.time()
    start_bytes = last_bytes
    while not stop.wait(0.6):
        now = time.time()
        done_now = folder_bytes(watched_paths(models, bool(job.data.get("include_lora"))))
        gained = max(0, done_now - start_bytes)
        dt = max(0.001, now - last_time)
        speed = max(0.0, (done_now - last_bytes) / dt)
        last_bytes, last_time = done_now, now
        percent = 0.0
        eta = None
        if total_bytes > 0:
            percent = min(99.0, 100.0 * gained / total_bytes)
            remain = max(0, total_bytes - gained)
            if speed > 1:
                eta = remain / speed
        job.update(
            bytes_done=int(gained),
            bytes_total=int(total_bytes),
            speed_bps=float(speed),
            eta_seconds=eta,
            percent=percent,
        )


def _run_command(job: Job, argv: list[str], cwd: Path, start_message: str) -> None:
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    env["HF_HUB_DISABLE_TELEMETRY"] = "1"
    job.update(message=start_message, current_file="")
    proc = subprocess.Popen(
        argv,
        cwd=str(cwd),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        env=env,
    )
    job.process = proc
    reader = threading.Thread(target=_read_stream, args=(proc, job), daemon=True)
    reader.start()
    while proc.poll() is None:
        if job.cancelled():
            proc.terminate()
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                proc.kill()
            job.process = None
            raise DownloadError("Download cancelled.")
        time.sleep(0.2)
    reader.join(timeout=2)
    job.process = None
    if proc.returncode != 0:
        raise DownloadError("The download stopped with an error. Press Resume to try again.")


def _run_upstream(job: Job, pack: Path, quant: str, fmt: str) -> None:
    _run_command(job, downloader_argv(pack, quant, fmt), pack, "Starting the MAGI-2 downloader…")


def _run_entropack(job: Job, pack: Path, models: Path, quant: str, fmt: str) -> None:
    if not pack_supports_entropack(pack):
        raise DownloadError(OLD_PACK_MESSAGE)
    _run_command(
        job,
        entropack_install_argv(pack),
        pack,
        "Installing the EntroPack runtime with ComfyUI's Python. PyTorch is left unchanged…",
    )
    if job.cancelled():
        raise DownloadError("Download cancelled.")
    _run_command(
        job,
        entropack_fetch_argv(models, quant, fmt),
        pack_root(),
        "Downloading the EntroPack checkpoint and helper files…",
    )


def _download_lora_hub(dest: Path) -> None:
    from huggingface_hub import hf_hub_download

    dest.parent.mkdir(parents=True, exist_ok=True)
    hf_hub_download(
        repo_id=LORA_REPO,
        filename=LORA_REPO_PATH,
        local_dir=str(dest.parent.parent),
    )
    nested = dest.parent / "loras" / LORA_FILENAME
    if nested.is_file() and not dest.is_file():
        nested.replace(dest)


def _download_lora_https(dest: Path, job: Job) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    request = urllib.request.Request(LORA_HTTPS, method="GET")
    with urllib.request.urlopen(request, timeout=60) as response, tmp.open("wb") as out:
        while True:
            if job.cancelled():
                raise DownloadError("Download cancelled.")
            chunk = response.read(1024 * 256)
            if not chunk:
                break
            out.write(chunk)
    tmp.replace(dest)


def fetch_lora(job: Job, models: Path) -> None:
    dest = models / "loras" / LORA_FILENAME
    if dest.is_file() and dest.stat().st_size > 1024:
        job.update(message="Speed LoRA is already in models/loras.", current_file=LORA_FILENAME)
        return
    job.update(message="Downloading the speed LoRA…", current_file=LORA_FILENAME)
    try:
        _download_lora_hub(dest)
    except Exception:
        _download_lora_https(dest, job)
    if not dest.is_file():
        # huggingface_hub with local_dir=models writes models/loras/<file>
        alt = models / LORA_REPO_PATH
        if alt.is_file() and alt != dest:
            dest.parent.mkdir(parents=True, exist_ok=True)
            alt.replace(dest)
    if not dest.is_file():
        raise DownloadError("The speed LoRA did not land in models/loras.")


def run_download(job: Job) -> None:
    pack = find_magi2_pack()
    if pack is None:
        raise DownloadError("Install MAGI-2-ComfyUI first, then restart ComfyUI.")
    quant = str(job.data.get("quant") or "qtip2")
    fmt = str(job.data.get("format") or "sharded")
    include_lora = bool(job.data.get("include_lora"))
    models = models_dir()
    models.mkdir(parents=True, exist_ok=True)

    if is_entropack(quant) and not pack_supports_entropack(pack):
        raise DownloadError(OLD_PACK_MESSAGE)

    status = files_status(quant, fmt, include_lora, models)
    if status["complete"] and not is_entropack(quant):
        job.update(
            status="done",
            percent=100.0,
            message="Everything for this version is already on disk. Nothing new was downloaded.",
            next_step=_next_step(),
            current_file="",
        )
        return

    _ensure_hub()
    total = int(needed_gib(quant, include_lora) * (1024**3))
    stop = threading.Event()
    watcher = threading.Thread(target=_watch_bytes, args=(job, models, total, stop), daemon=True)
    watcher.start()
    try:
        need_main = any(name != "speed_lora" for name in status["missing"])
        if is_entropack(quant):
            _run_entropack(job, pack, models, quant, fmt)
        elif need_main:
            _run_upstream(job, pack, quant, fmt)
        if include_lora:
            if job.cancelled():
                raise DownloadError("Download cancelled.")
            fetch_lora(job, models)
    finally:
        stop.set()
        watcher.join(timeout=2)

    after = files_status(quant, fmt, include_lora, models)
    if after["complete"]:
        job.update(
            status="done",
            percent=100.0,
            message="Download finished. " + _done_hint(),
            next_step=_next_step(),
            current_file="",
            eta_seconds=0,
        )
        return
    missing = ", ".join(after["missing"])
    raise DownloadError(
        "The download ended, but some files are still missing: "
        + missing
        + ". Press Resume to continue."
    )


def _next_step() -> str:
    from .locate import magi2_nodes_loaded

    return "refresh" if magi2_nodes_loaded() else "restart"


def _done_hint() -> str:
    if _next_step() == "refresh":
        return "The node lists will refresh. Then open a MAGI-2 workflow and pick the model."
    return "Restart ComfyUI so the MAGI-2 nodes load, then open a MAGI-2 workflow."
