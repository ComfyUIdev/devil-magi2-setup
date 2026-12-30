from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from backend import hardware


def test_cgroup_limit_caps_host_ram(tmp_path, monkeypatch):
    meminfo = tmp_path / "meminfo"
    meminfo.write_text("MemTotal:       65536000 kB\nMemAvailable:   40000000 kB\n", encoding="utf-8")
    limit = tmp_path / "memory.max"
    current = tmp_path / "memory.current"
    limit.write_text(str(32 * 1024**3), encoding="utf-8")
    current.write_text(str(8 * 1024**3), encoding="utf-8")

    monkeypatch.setattr(hardware, "_linux_ram", lambda: (65536000 * 1024, 40000000 * 1024))
    monkeypatch.setattr(hardware, "_windows_ram", lambda: None)
    monkeypatch.setattr(hardware, "cgroup_memory", lambda: (32 * 1024**3, 8 * 1024**3))

    total, avail, limited = hardware.detect_ram()
    assert limited is True
    assert 31.0 <= total <= 33.0
    assert 23.0 <= avail <= 25.0


def test_nvidia_smi_parses_first_gpu():
    fake = type("P", (), {"returncode": 0, "stdout": "NVIDIA GeForce RTX 4090, 24564\n"})()
    with patch("backend.hardware.subprocess.run", return_value=fake):
        name, vram = hardware.detect_gpu()
    assert "4090" in name
    assert 23.0 <= vram <= 25.0


def test_missing_nvidia_smi_reports_no_card():
    with patch("backend.hardware.subprocess.run", side_effect=OSError("missing")):
        name, vram = hardware.detect_gpu()
    assert vram == 0.0
    assert "No NVIDIA" in name


def test_disk_free_reads_a_real_folder(tmp_path):
    free = hardware.detect_disk_free_gib(tmp_path)
    assert free > 0
