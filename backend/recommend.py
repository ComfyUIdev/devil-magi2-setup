"""Pick a MAGI-2 model version from the PC, following MAGI-2-ComfyUI guidance."""

from __future__ import annotations

from typing import Any

from .constants import (
    AUX_GIB,
    LORA_GIB,
    MIN_RAM_GIB,
    MIN_VRAM_GIB,
    QUANT_INFO,
)


def needed_gib(quant: str, include_lora: bool) -> float:
    info = QUANT_INFO[quant]
    extra = LORA_GIB if include_lora else 0.0
    return float(info["size_gib"]) + AUX_GIB + extra


def recommend_quant(vram_gb: float, ram_gb: float) -> str:
    """Match the Your PC table: card size first, then RAM.

    12 to 16 GB cards stay on QTIP-1.5-Mix until RAM is 128 GB or more.
    32 GB of RAM, or a 32 GB card with only 32 GB of RAM, also take the
    smaller download. An RTX 5090-class card with 256 GB of RAM can take W4A8.
    Everyone else gets QTIP 2-bit, which the upstream README also names when
    you are not sure.
    """
    vram = float(vram_gb or 0.0)
    ram = float(ram_gb or 0.0)
    if vram >= 30.0 and ram >= 240.0:
        return "w4a8"
    if ram < 50.0 or (0.0 < vram < 20.0 and ram < 100.0):
        return "qtip15"
    return "qtip2"


def hardware_warnings(hw: dict[str, Any], quant: str, include_lora: bool) -> list[str]:
    warnings: list[str] = []
    vram = float(hw.get("vram_gb") or 0.0)
    ram = float(hw.get("ram_total_gb") or 0.0)
    disk = float(hw.get("disk_free_gb") or 0.0)
    gpu = str(hw.get("gpu_name") or "this PC")

    if not hw.get("has_nvidia") or vram <= 0.0:
        warnings.append(
            "MAGI-2 needs an NVIDIA card. This PC does not look like it has one, "
            "so the video nodes will not run here."
        )
    elif vram < MIN_VRAM_GIB:
        warnings.append(
            f"{gpu} has {vram:.0f} GB of card memory. MAGI-2 needs 12 GB or more."
        )

    if ram <= 0.0:
        warnings.append("Could not read how much system RAM this PC has.")
    elif ram < MIN_RAM_GIB:
        warnings.append(
            f"This PC has {ram:.0f} GB of RAM. MAGI-2 needs 32 GB or more."
        )

    if QUANT_INFO.get(quant, {}).get("entropack"):
        warnings.append(
            "EntroPack is an optional higher-quality alternative. It is somewhat slower than QTIP, "
            "and Windows is less tested."
        )

    if hw.get("ram_limited_by_container"):
        warnings.append(
            "This machine is inside a container, so the RAM shown is the container "
            "limit, not the host's full memory."
        )

    need = needed_gib(quant, include_lora)
    if disk <= 0.0:
        warnings.append("Could not read free disk space on the models drive.")
    elif disk < need:
        warnings.append(
            f"The models drive has {disk:.0f} GB free. This download needs about "
            f"{need:.0f} GB, including the text encoder and decoders."
        )
    elif disk < 150.0 and quant not in ("qtip15", "entropack-1.7b"):
        warnings.append(
            "The MAGI-2 guide asks for about 150 GB free on an NVMe SSD. "
            "A smaller version may fit more easily."
        )
    return warnings


def describe_choice(quant: str) -> dict[str, Any]:
    info = QUANT_INFO[quant]
    return {
        "quant": quant,
        "label": info["label"],
        "size_gib": info["size_gib"],
        "size_gb": info.get("size_gb", info["size_gib"]),
        "plain": info["plain"],
        "allows_single": info["single"] is not None,
        "load_name": info["folder"],
        "single_name": info["single"],
        "entropack": bool(info.get("entropack")),
    }


def build_recommendation(
    hw: dict[str, Any],
    quant_choice: str = "auto",
    include_lora: bool = False,
) -> dict[str, Any]:
    picked = recommend_quant(hw.get("vram_gb", 0.0), hw.get("ram_total_gb", 0.0))
    chosen = picked if quant_choice in ("", "auto") else quant_choice
    if chosen not in QUANT_INFO:
        chosen = picked
    warnings = hardware_warnings(hw, chosen, include_lora)
    unsupported = (not hw.get("has_nvidia")) or float(hw.get("vram_gb") or 0.0) < MIN_VRAM_GIB
    unsupported = unsupported or float(hw.get("ram_total_gb") or 0.0) < MIN_RAM_GIB
    disk_short = float(hw.get("disk_free_gb") or 0.0) < needed_gib(chosen, include_lora)
    return {
        "recommended_quant": picked,
        "chosen_quant": chosen,
        "choice": describe_choice(chosen),
        "recommended": describe_choice(picked),
        "needed_gib": needed_gib(chosen, include_lora),
        "warnings": warnings,
        "unsupported": bool(unsupported),
        "disk_short": bool(disk_short),
        "versions": [
            describe_choice(key)
            for key in (
                "qtip2",
                "qtip15",
                "w4a8",
                "lf-ternary",
                "entropack-1.7b",
                "entropack-2b",
                "entropack-2.3b",
                "entropack-3b",
                "entropack-3.4b",
            )
        ],
    }
