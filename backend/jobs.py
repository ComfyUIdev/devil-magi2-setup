"""One background job at a time, saved so a browser refresh can catch up."""

from __future__ import annotations

import json
import threading
import time
from typing import Any, Callable

from .locate import state_file

JobFn = Callable[["Job"], None]


def _blank() -> dict[str, Any]:
    return {
        "id": "",
        "kind": "",
        "status": "idle",
        "message": "",
        "error": "",
        "percent": 0.0,
        "current_file": "",
        "speed_bps": 0.0,
        "eta_seconds": None,
        "bytes_done": 0,
        "bytes_total": 0,
        "quant": "",
        "format": "",
        "include_lora": False,
        "license_accepted": False,
        "started_at": 0.0,
        "updated_at": 0.0,
        "next_step": "",
    }


class Job:
    def __init__(self, manager: "JobManager", data: dict[str, Any]):
        self.manager = manager
        self.data = data
        self.cancel_event = threading.Event()
        self.process = None

    def update(self, **fields: Any) -> None:
        self.data.update(fields)
        self.data["updated_at"] = time.time()
        self.manager.save()

    def cancelled(self) -> bool:
        return self.cancel_event.is_set()


class JobManager:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._job: Job | None = None
        self._thread: threading.Thread | None = None
        self._data = _blank()
        self._load()

    def _load(self) -> None:
        path = state_file()
        if not path.is_file():
            return
        try:
            saved = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return
        if not isinstance(saved, dict):
            return
        data = _blank()
        data.update({key: saved[key] for key in data if key in saved})
        if data["status"] in ("running", "cancelling"):
            data["status"] = "interrupted"
            data["message"] = (
                "The download stopped because ComfyUI closed. Press Resume to continue. "
                "Files already finished are kept."
            )
        self._data = data

    def save(self) -> None:
        path = state_file()
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            payload = dict(self.snapshot())
            path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except OSError:
            pass

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            if self._job is not None:
                return dict(self._job.data)
            return dict(self._data)

    def busy(self) -> bool:
        snap = self.snapshot()
        return snap.get("status") in ("running", "cancelling")

    def start(self, kind: str, fields: dict[str, Any], worker: JobFn) -> dict[str, Any]:
        with self._lock:
            current = self._job.data["status"] if self._job is not None else self._data.get("status")
            if current in ("running", "cancelling"):
                raise RuntimeError("A setup job is already running. Wait for it, or press Cancel.")
            data = _blank()
            data.update(fields)
            data["id"] = f"{kind}-{int(time.time())}"
            data["kind"] = kind
            data["status"] = "running"
            data["started_at"] = time.time()
            data["updated_at"] = data["started_at"]
            job = Job(self, data)
            self._job = job
            self._data = data
        self.save()

        def run() -> None:
            try:
                worker(job)
                if job.cancelled() or job.data.get("status") == "cancelling":
                    job.update(
                        status="cancelled",
                        message="Stopped. Files already downloaded are kept. Press Resume to continue.",
                    )
                elif job.data.get("status") == "running":
                    job.update(status="done", percent=100.0, eta_seconds=0)
            except Exception as exc:
                if job.cancelled():
                    job.update(
                        status="cancelled",
                        message="Stopped. Files already downloaded are kept. Press Resume to continue.",
                        error="",
                    )
                else:
                    job.update(status="error", error=str(exc), message=str(exc))
            finally:
                with self._lock:
                    self._data = dict(job.data)
                    self._job = job
                self.save()

        thread = threading.Thread(target=run, name=f"devil-magi2-{kind}", daemon=True)
        self._thread = thread
        thread.start()
        return self.snapshot()

    def cancel(self) -> dict[str, Any]:
        with self._lock:
            job = self._job
            if job is None or job.data.get("status") not in ("running", "cancelling"):
                raise RuntimeError("Nothing is running.")
            job.cancel_event.set()
            job.data["status"] = "cancelling"
            job.data["message"] = "Stopping…"
            proc = job.process
        if proc is not None:
            try:
                proc.terminate()
            except Exception:
                pass
        self.save()
        return self.snapshot()

    def wait(self, timeout: float = 5.0) -> None:
        thread = self._thread
        if thread is not None:
            thread.join(timeout)


MANAGER = JobManager()


def reset_manager_for_tests() -> JobManager:
    global MANAGER
    MANAGER = JobManager()
    return MANAGER
