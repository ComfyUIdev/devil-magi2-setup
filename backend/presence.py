"""See which MAGI-2 files are already in the ComfyUI models folders."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .constants import LORA_FILENAME, QUANT_INFO
from .locate import models_dir


def _exists_file(path: Path, min_bytes: int = 1) -> bool:
    try:
        return path.is_file() and path.stat().st_size >= min_bytes
    except OSError:
        return False


def _sharded_ready(folder: Path) -> bool:
    index = folder / "model.safetensors.index.json"
    if not index.is_file():
        return False
    try:
        shards = list(folder.glob("*.safetensors"))
    except OSError:
        return False
    return len(shards) >= 1


def _dir_has_files(folder: Path) -> bool:
    if not folder.is_dir():
        return False
    try:
        return any(folder.iterdir())
    except OSError:
        return False


def transformer_ready(models: Path, quant: str, fmt: str) -> bool:
    info = QUANT_INFO[quant]
    diff = models / "diffusion_models"
    if quant == "lf-ternary":
        backbone = diff / "lf_progressive" / "magi2_lf_non_moe_w6a8.safetensors"
        experts = diff / "lf_progressive" / "lf_experts_ternary_sharded"
        return _exists_file(backbone, 1024) and _sharded_ready(experts)
    if fmt == "single" and info["single"]:
        if _exists_file(diff / str(info["single"]), 1024):
            return True
        source = info.get("source_single")
        return bool(source) and _exists_file(diff / str(source), 1024)
    folder = diff / str(info["folder"])
    if info.get("entropack"):
        return _entropack_sharded_ready(folder)
    return _sharded_ready(folder)


def _entropack_sharded_ready(folder: Path) -> bool:
    index = folder / "model.safetensors.index.json"
    if not index.is_file():
        return False
    try:
        meta = __import__("json").loads(index.read_text(encoding="utf-8")).get("metadata") or {}
    except (OSError, ValueError):
        return False
    if meta.get("format") not in ("magi2_entropack_v1", "magi2_entropack_v2"):
        return False
    return _sharded_ready(folder)


def files_status(
    quant: str,
    fmt: str,
    include_lora: bool,
    models: Path | None = None,
) -> dict[str, Any]:
    root = models or models_dir()
    tokenizer = root / "text_encoders" / "Qwen3.5-27B"
    checks = {
        "transformer": transformer_ready(root, quant, fmt),
        "audio_stats": _exists_file(root / "diffusion_models" / "audio_latent_stats.safetensors"),
        "text_encoder": _exists_file(
            root / "text_encoders" / "qwen3.5_27b_w4a8_int.safetensors", 1024
        ),
        "tokenizer": _exists_file(tokenizer / "config.json")
        and (
            _exists_file(tokenizer / "tokenizer.json")
            or _exists_file(tokenizer / "tokenizer_config.json")
        ),
        "video_decoder": _dir_has_files(root / "vae" / "turbo_vae"),
        "audio_decoder": _exists_file(
            root / "vae" / "ear_vae" / "pretrained_weight" / "ear_vae_44k.pyt", 1024
        )
        or _exists_file(root / "vae" / "ear_vae_44k.pyt", 1024),
        "wan_vae": _exists_file(root / "vae" / "Wan2.2_VAE.pth", 1024),
        "preview_decoder": _exists_file(root / "vae_approx" / "lighttaew2_2_v2.safetensors", 1024)
        or _exists_file(root / "vae_approx" / "lighttaew2_2.safetensors", 1024),
        "speed_lora": _exists_file(root / "loras" / LORA_FILENAME, 1024),
    }
    needed = [
        "transformer",
        "audio_stats",
        "text_encoder",
        "tokenizer",
        "video_decoder",
        "audio_decoder",
        "wan_vae",
        "preview_decoder",
    ]
    if include_lora:
        needed.append("speed_lora")
    missing = [name for name in needed if not checks[name]]
    return {
        "checks": checks,
        "missing": missing,
        "complete": not missing,
        "models_dir": str(root),
    }


def watched_paths(models: Path, include_lora: bool) -> list[Path]:
    paths = [
        models / "diffusion_models",
        models / "text_encoders",
        models / "vae",
        models / "vae_approx",
    ]
    if include_lora:
        paths.append(models / "loras")
    return paths


def folder_bytes(paths: list[Path]) -> int:
    total = 0
    for root in paths:
        if not root.exists():
            continue
        if root.is_file():
            try:
                total += root.stat().st_size
            except OSError:
                pass
            continue
        try:
            for path in root.rglob("*"):
                if path.is_file():
                    try:
                        total += path.stat().st_size
                    except OSError:
                        continue
        except OSError:
            continue
    return total
