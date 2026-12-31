from __future__ import annotations

import time

from backend.jobs import JobManager
from backend.locate import clear_test_roots, set_test_roots


def test_only_one_job_at_a_time(tmp_path):
    set_test_roots(state_file=tmp_path / "job.json")
    try:
        manager = JobManager()

        def slow(job):
            time.sleep(0.4)
            job.update(message="working")

        manager.start("download", {"quant": "qtip2"}, slow)
        try:
            manager.start("download", {"quant": "qtip2"}, slow)
            raised = False
        except RuntimeError:
            raised = True
        assert raised is True
        manager.wait(2)
        assert manager.snapshot()["status"] == "done"
    finally:
        clear_test_roots()


def test_cancel_marks_job_cancelled(tmp_path):
    set_test_roots(state_file=tmp_path / "job.json")
    try:
        manager = JobManager()

        def slow(job):
            for _ in range(20):
                if job.cancelled():
                    return
                time.sleep(0.05)

        manager.start("download", {"quant": "qtip2", "kind": "download"}, slow)
        time.sleep(0.05)
        manager.cancel()
        manager.wait(2)
        for _ in range(20):
            if manager.snapshot()["status"] == "cancelled":
                break
            time.sleep(0.05)
        assert manager.snapshot()["status"] == "cancelled"
    finally:
        clear_test_roots()


def test_finished_job_keeps_its_id(tmp_path):
    set_test_roots(state_file=tmp_path / "job.json")
    try:
        manager = JobManager()

        def finish(job):
            job.update(message="Download finished.", percent=100.0)

        started = manager.start("download", {"quant": "qtip2"}, finish)
        manager.wait(2)
        first = manager.snapshot()
        second = manager.snapshot()
        assert first["status"] == "done"
        assert first["id"] == started["id"]
        assert first["id"]
        assert first["updated_at"]
        assert second == first
    finally:
        clear_test_roots()


def test_interrupted_job_survives_reload(tmp_path):
    state = tmp_path / "job.json"
    set_test_roots(state_file=state)
    try:
        state.write_text(
            '{"id":"download-1","kind":"download","status":"running","quant":"qtip2","format":"sharded"}',
            encoding="utf-8",
        )
        manager = JobManager()
        snap = manager.snapshot()
        assert snap["status"] == "interrupted"
        assert "Resume" in snap["message"]
    finally:
        clear_test_roots()
