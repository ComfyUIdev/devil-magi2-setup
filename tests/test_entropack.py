from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from backend.constants import OLD_PACK_MESSAGE, QUANT_CHOICES
from backend.download import (
    entropack_fetch_argv,
    entropack_install_argv,
    pack_supports_entropack,
    run_download,
)
from backend.jobs import Job, JobManager
from backend.locate import clear_test_roots, set_test_roots
from backend.presence import files_status, transformer_ready
from backend.recommend import build_recommendation, needed_gib, recommend_quant
from backend.security import RequestError, parse_download_body
import pytest


def test_auto_recommendation_stays_on_qtip():
    assert recommend_quant(24.0, 64.0) == "qtip2"
    assert "entropack-2.3b" in QUANT_CHOICES
    assert "entropack-mix" not in QUANT_CHOICES


def test_entropack_sizes_and_manual_choice():
    assert needed_gib("entropack-1.7b", False) == 106.09 + 20.0
    hw = {
        "gpu_name": "NVIDIA GeForce RTX 4090",
        "vram_gb": 24.0,
        "ram_total_gb": 64.0,
        "disk_free_gb": 400.0,
        "has_nvidia": True,
        "ram_limited_by_container": False,
    }
    rec = build_recommendation(hw, "entropack-3.4b")
    assert rec["recommended_quant"] == "qtip2"
    assert rec["chosen_quant"] == "entropack-3.4b"
    assert rec["choice"]["size_gb"] == 212.97
    assert rec["choice"]["entropack"] is True
    text = " ".join(rec["warnings"]).lower()
    assert "slower" in text
    assert "windows" in text
    labels = [item["quant"] for item in rec["versions"]]
    assert labels[-5:] == [
        "entropack-1.7b",
        "entropack-2b",
        "entropack-2.3b",
        "entropack-3b",
        "entropack-3.4b",
    ]


def test_download_accepts_entropack_and_rejects_builder_names():
    parsed = parse_download_body(
        {"quant": "entropack-2b", "format": "single", "include_lora": False, "license_accepted": True}
    )
    assert parsed["quant"] == "entropack-2b"
    with pytest.raises(RequestError):
        parse_download_body(
            {"quant": "entropack-mix", "format": "sharded", "include_lora": False, "license_accepted": True}
        )


def test_presence_detects_sharded_and_unified(tmp_path):
    models = tmp_path / "models"
    folder = models / "diffusion_models" / "entropack_2b_sharded"
    folder.mkdir(parents=True)
    (folder / "model.safetensors.index.json").write_text(
        '{"metadata": {"format": "magi2_entropack_v1"}, "weight_map": {}}',
        encoding="utf-8",
    )
    (folder / "model-00001.safetensors").write_bytes(b"x" * 2048)
    assert transformer_ready(models, "entropack-2b", "sharded") is True
    official = models / "diffusion_models" / "entropack_2b_unified.safetensors"
    official.write_bytes(b"x" * 2048)
    assert transformer_ready(models, "entropack-2b", "single") is True
    listed = models / "diffusion_models" / "magi2_entropack_2b_unified.safetensors"
    official.replace(listed)
    assert transformer_ready(models, "entropack-2b", "single") is True


def test_upstream_discovers_sharded_and_renamed_unified(tmp_path):
    import json
    import struct
    import sys

    upstream = Path("/tmp/study/MAGI-2-ComfyUI")
    if not (upstream / "backend" / "paths.py").is_file():
        pytest.skip("upstream MAGI-2-ComfyUI is not available")
    import importlib.util

    def load(name, relative):
        spec = importlib.util.spec_from_file_location(name, upstream / relative)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        return module

    paths = load("upstream_magi2_paths", "backend/paths.py")
    eo = load("upstream_magi2_entropack_ops", "backend/entropack_ops.py")

    diff = tmp_path / "diffusion_models"
    diff.mkdir()
    shard = diff / "entropack_2b_sharded"
    shard.mkdir()
    (shard / "model.safetensors.index.json").write_text(
        json.dumps({"metadata": {"format": "magi2_entropack_v1"}, "weight_map": {}}),
        encoding="utf-8",
    )
    (shard / "model-00001.safetensors").write_bytes(b"x" * 32)

    def write_st(path: Path) -> None:
        header = {
            "dummy": {"dtype": "U8", "shape": [1], "data_offsets": [0, 1]},
            "__metadata__": {"entropack_format": "magi2_entropack_v1", "entropack_meta": "{}"},
        }
        raw = json.dumps(header).encode()
        path.write_bytes(struct.pack("<Q", len(raw)) + raw + b"\x00")

    write_st(diff / "entropack_2b_unified.safetensors")
    write_st(diff / "magi2_entropack_2b_unified.safetensors")
    paths._folder_roots = lambda categories: [diff]
    paths._found_folders = lambda: []
    found = paths.discover_models("model")
    assert "entropack_2b_sharded" in found
    assert "magi2_entropack_2b_unified.safetensors" in found
    assert "entropack_2b_unified.safetensors" not in found
    assert eo.is_entropack_dir(found["entropack_2b_sharded"]) is True
    assert eo.is_entropack_dir(found["magi2_entropack_2b_unified.safetensors"]) is True


def test_old_pack_is_rejected(tmp_path):
    pack = tmp_path / "MAGI-2-ComfyUI"
    pack.mkdir()
    (pack / "download_models.py").write_text("Alissonerdx/MAGI-2-ComfyUI\n", encoding="utf-8")
    assert pack_supports_entropack(pack) is False
    with pytest.raises(Exception, match="too old"):
        entropack_install_argv(pack)


def test_fetch_and_install_argv_are_fixed(tmp_path):
    pack = tmp_path / "MAGI-2-ComfyUI"
    (pack / "backend").mkdir(parents=True)
    (pack / "install_entropack.py").write_text("# stub\n", encoding="utf-8")
    (pack / "backend" / "entropack_ops.py").write_text("# stub\n", encoding="utf-8")
    install = entropack_install_argv(pack)
    assert install[0].endswith("python") or "python" in install[0]
    assert install[1].endswith("install_entropack.py")
    fetch = entropack_fetch_argv(tmp_path / "models", "entropack-2.3b", "sharded")
    assert fetch[2:] == ["--quant", "entropack-2.3b", "--format", "sharded", "--models", str(tmp_path / "models")]
    assert all("://" not in part for part in fetch)


def test_entropack_job_installs_runtime_then_fetches(tmp_path):
    models = tmp_path / "models"
    models.mkdir()
    pack = tmp_path / "custom_nodes" / "MAGI-2-ComfyUI"
    (pack / "backend").mkdir(parents=True)
    (pack / "download_models.py").write_text("Alissonerdx/MAGI-2-ComfyUI\n", encoding="utf-8")
    (pack / "install_entropack.py").write_text("# stub\n", encoding="utf-8")
    (pack / "backend" / "entropack_ops.py").write_text("# stub\n", encoding="utf-8")
    set_test_roots(custom_nodes=tmp_path / "custom_nodes", models_dir=models, state_file=tmp_path / "job.json")
    calls = []

    def fake_run(job, pack_path, models_dir, quant, fmt):
        calls.append((quant, fmt))
        folder = models_dir / "diffusion_models" / "entropack_2b_sharded"
        folder.mkdir(parents=True)
        (folder / "model.safetensors.index.json").write_text(
            '{"metadata": {"format": "magi2_entropack_v1"}, "weight_map": {}}',
            encoding="utf-8",
        )
        (folder / "shard.safetensors").write_bytes(b"x" * 2048)
        for path, size in (
            (models_dir / "diffusion_models" / "audio_latent_stats.safetensors", 64),
            (models_dir / "text_encoders" / "qwen3.5_27b_w4a8_int.safetensors", 2048),
            (models_dir / "text_encoders" / "Qwen3.5-27B" / "config.json", 16),
            (models_dir / "text_encoders" / "Qwen3.5-27B" / "tokenizer.json", 16),
            (models_dir / "vae" / "turbo_vae" / "config.json", 16),
            (models_dir / "vae" / "ear_vae" / "pretrained_weight" / "ear_vae_44k.pyt", 2048),
            (models_dir / "vae" / "Wan2.2_VAE.pth", 2048),
            (models_dir / "vae_approx" / "lighttaew2_2_v2.safetensors", 2048),
        ):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"x" * size)

    try:
        manager = JobManager()
        job = Job(manager, {"quant": "entropack-2b", "format": "sharded", "include_lora": False, "status": "running"})
        with (
            patch("backend.download._ensure_hub"),
            patch("backend.download._run_entropack", side_effect=fake_run),
            patch("backend.download._run_upstream") as upstream,
        ):
            run_download(job)
            upstream.assert_not_called()
        assert calls == [("entropack-2b", "sharded")]
        assert job.data["status"] == "done"
        assert files_status("entropack-2b", "sharded", False, models)["complete"] is True
    finally:
        clear_test_roots()


def test_old_pack_job_says_so(tmp_path):
    models = tmp_path / "models"
    models.mkdir()
    pack = tmp_path / "custom_nodes" / "MAGI-2-ComfyUI"
    pack.mkdir(parents=True)
    (pack / "download_models.py").write_text("Alissonerdx/MAGI-2-ComfyUI\n", encoding="utf-8")
    set_test_roots(custom_nodes=tmp_path / "custom_nodes", models_dir=models, state_file=tmp_path / "job.json")
    try:
        manager = JobManager()
        job = Job(manager, {"quant": "entropack-2b", "format": "sharded", "include_lora": False, "status": "running"})
        with pytest.raises(Exception, match="too old"):
            run_download(job)
        assert OLD_PACK_MESSAGE
    finally:
        clear_test_roots()
