"""Read GPU, RAM, and free disk. Honours container memory limits."""

from __future__ import annotations

import ctypes
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

from .locate import models_dir

GIB = float(1024**3)


def _nvidia_smi() -> tuple[str, float]:
    try:
        proc = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=name,memory.total",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=3.0,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return "", 0.0
    if proc.returncode != 0 or not (proc.stdout or "").strip():
        return "", 0.0
    first = proc.stdout.strip().splitlines()[0]
    parts = [part.strip() for part in first.split(",")]
    if len(parts) < 2:
        return (parts[0] if parts else ""), 0.0
    try:
        vram = round(float(parts[1]) / 1024.0, 1)
    except ValueError:
        vram = 0.0
    return parts[0], vram


def detect_gpu() -> tuple[str, float]:
    name, vram = _nvidia_smi()
    if name:
        return name, vram
    torch = __import__("sys").modules.get("torch")
    if torch is not None:
        try:
            if torch.cuda.is_available():
                props = torch.cuda.get_device_properties(0)
                return str(props.name), round(float(props.total_memory) / GIB, 1)
        except Exception:
            pass
    return "No NVIDIA card found", 0.0


def _read_int_file(path: Path) -> int | None:
    try:
        raw = path.read_text(encoding="utf-8").strip()
    except OSError:
        return None
    if not raw or raw == "max":
        return None
    try:
        value = int(raw)
    except ValueError:
        return None
    if value <= 0 or value >= (1 << 60):
        return None
    return value


def _cgroup_rel_paths() -> list[str]:
    """Relative cgroup paths for this process, including nested container slices."""
    found: list[str] = []
    proc = Path("/proc/self/cgroup")
    if not proc.is_file():
        return found
    try:
        lines = proc.read_text(encoding="utf-8").splitlines()
    except OSError:
        return found
    for line in lines:
        parts = line.split(":")
        if len(parts) < 3:
            continue
        rel = parts[-1].strip() or "/"
        if rel not in found:
            found.append(rel)
    return found


def cgroup_memory() -> tuple[int | None, int | None]:
    """Return (limit_bytes, used_bytes) for the tightest container cap."""
    candidates: list[tuple[Path, Path]] = [
        (Path("/sys/fs/cgroup/memory.max"), Path("/sys/fs/cgroup/memory.current")),
        (
            Path("/sys/fs/cgroup/memory/memory.limit_in_bytes"),
            Path("/sys/fs/cgroup/memory/memory.usage_in_bytes"),
        ),
    ]
    for rel in _cgroup_rel_paths():
        trimmed = rel.lstrip("/")
        base_v2 = Path("/sys/fs/cgroup") / trimmed if trimmed else Path("/sys/fs/cgroup")
        candidates.append((base_v2 / "memory.max", base_v2 / "memory.current"))
        # Walk parents: a limit may sit on the pod slice rather than the leaf.
        for parent in base_v2.parents:
            if parent == Path("/sys/fs") or parent == Path("/"):
                break
            candidates.append((parent / "memory.max", parent / "memory.current"))
            if parent == Path("/sys/fs/cgroup"):
                break
        base_v1 = Path("/sys/fs/cgroup/memory") / trimmed if trimmed else Path("/sys/fs/cgroup/memory")
        candidates.append((base_v1 / "memory.limit_in_bytes", base_v1 / "memory.usage_in_bytes"))

    best_limit: int | None = None
    best_used: int | None = None
    seen: set[Path] = set()
    for limit_path, used_path in candidates:
        if limit_path in seen or not limit_path.is_file():
            continue
        seen.add(limit_path)
        limit = _read_int_file(limit_path)
        if limit is None:
            continue
        used = _read_int_file(used_path) if used_path.is_file() else None
        if best_limit is None or limit < best_limit:
            best_limit, best_used = limit, used
    return best_limit, best_used


def _windows_ram() -> tuple[float, float] | None:
    if os.name != "nt":
        return None
    try:

        class MemoryStatus(ctypes.Structure):
            _fields_ = [
                ("length", ctypes.c_ulong),
                ("load", ctypes.c_ulong),
                ("total_phys", ctypes.c_ulonglong),
                ("avail_phys", ctypes.c_ulonglong),
                ("total_page", ctypes.c_ulonglong),
                ("avail_page", ctypes.c_ulonglong),
                ("total_virt", ctypes.c_ulonglong),
                ("avail_virt", ctypes.c_ulonglong),
                ("avail_ext", ctypes.c_ulonglong),
            ]

        stat = MemoryStatus()
        stat.length = ctypes.sizeof(MemoryStatus)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
        return float(stat.total_phys), float(stat.avail_phys)
    except Exception:
        return None


def _linux_ram() -> tuple[float, float] | None:
    meminfo = Path("/proc/meminfo")
    if not meminfo.is_file():
        return None
    values: dict[str, int] = {}
    try:
        for line in meminfo.read_text(encoding="utf-8").splitlines():
            bits = line.split()
            if len(bits) >= 2 and bits[0].endswith(":"):
                values[bits[0][:-1]] = int(bits[1]) * 1024
    except (OSError, ValueError):
        return None
    total = float(values.get("MemTotal", 0))
    avail = float(values.get("MemAvailable", values.get("MemFree", 0)))
    if total <= 0:
        return None
    return total, avail


def detect_ram() -> tuple[float, float, bool]:
    """Return (total_gib, available_gib, limited_by_container)."""
    raw = _windows_ram() or _linux_ram()
    if raw is None:
        return 0.0, 0.0, False
    total, avail = raw
    limited = False
    limit, used = cgroup_memory()
    if limit is not None and limit < total:
        limited = True
        total = float(limit)
        if used is not None:
            avail = max(0.0, float(limit) - float(used))
        else:
            avail = min(avail, total)
    return round(total / GIB, 1), round(avail / GIB, 1), limited


def detect_disk_free_gib(path: Path | None = None) -> float:
    target = path or models_dir()
    probe = target if target.exists() else target.parent
    if not probe.exists():
        probe = Path.cwd()
    try:
        usage = shutil.disk_usage(probe)
    except OSError:
        return 0.0
    return round(float(usage.free) / GIB, 1)


def detect_hardware() -> dict[str, Any]:
    gpu_name, vram = detect_gpu()
    ram_total, ram_avail, ram_limited = detect_ram()
    disk = detect_disk_free_gib()
    return {
        "gpu_name": gpu_name,
        "vram_gb": vram,
        "ram_total_gb": ram_total,
        "ram_avail_gb": ram_avail,
        "ram_limited_by_container": ram_limited,
        "disk_free_gb": disk,
        "has_nvidia": vram > 0.0,
    }
