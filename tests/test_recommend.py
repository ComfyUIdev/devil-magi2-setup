from __future__ import annotations

from backend.recommend import build_recommendation, recommend_quant


def test_low_vram_or_low_ram_picks_qtip15():
    assert recommend_quant(12.0, 32.0) == "qtip15"
    assert recommend_quant(16.0, 64.0) == "qtip15"
    assert recommend_quant(24.0, 32.0) == "qtip15"
    assert recommend_quant(32.0, 32.0) == "qtip15"


def test_mid_and_high_ram_picks_qtip2():
    assert recommend_quant(16.0, 128.0) == "qtip2"
    assert recommend_quant(24.0, 64.0) == "qtip2"
    assert recommend_quant(32.0, 128.0) == "qtip2"


def test_5090_with_256gb_picks_w4a8():
    assert recommend_quant(32.0, 256.0) == "w4a8"


def test_user_can_override_recommendation():
    hw = {
        "gpu_name": "NVIDIA GeForce RTX 4090",
        "vram_gb": 24.0,
        "ram_total_gb": 64.0,
        "disk_free_gb": 400.0,
        "has_nvidia": True,
        "ram_limited_by_container": False,
    }
    rec = build_recommendation(hw, "qtip15")
    assert rec["recommended_quant"] == "qtip2"
    assert rec["chosen_quant"] == "qtip15"


def test_warns_when_unsupported_or_disk_short():
    hw = {
        "gpu_name": "No NVIDIA card found",
        "vram_gb": 0.0,
        "ram_total_gb": 16.0,
        "disk_free_gb": 20.0,
        "has_nvidia": False,
        "ram_limited_by_container": False,
    }
    rec = build_recommendation(hw, "auto")
    assert rec["unsupported"] is True
    assert rec["disk_short"] is True
    text = " ".join(rec["warnings"]).lower()
    assert "nvidia" in text
    assert "ram" in text
    assert "disk" in text or "free" in text
