from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from backend.constants import LORA_FILENAME
from backend.download import downloader_argv, resolve_quant, run_download
from backend.jobs import Job, JobManager
from backend.locate import set_test_roots, clear_test_roots
from backend.presence import files_status


def _write(path: Path, size: int = 2048) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x" * size)


def _ready_tree(models: Path, quant: str = "qtip2") -> None:
    folder = {
        "qtip2": "qtip_2bit_sharded",
        "qtip15": "qtip_15_mix_sharded",
        "w4a8": "w4a8_sharded",
    }[quant]
    shard = models / "diffusion_models" / folder
    _write(shard / "model.safetensors.index.json", 32)
    _write(shard / "model-00001.safetensors")
    _write(models / "diffusion_models" / "audio_latent_stats.safetensors", 64)
    _write(models / "text_encoders" / "qwen3.5_27b_w4a8_int.safetensors")
    _write(models / "text_encoders" / "Qwen3.5-27B" / "config.json", 16)
    _write(models / "text_encoders" / "Qwen3.5-27B" / "tokenizer.json", 16)
    _write(models / "vae" / "turbo_vae" / "config.json", 16)
    _write(models / "vae" / "ear_vae" / "pretrained_weight" / "ear_vae_44k.pyt")
    _write(models / "vae" / "Wan2.2_VAE.pth")
    _write(models / "vae_approx" / "lighttaew2_2_v2.safetensors")
    _write(models / "loras" / LORA_FILENAME)


def test_downloader_argv_is_fixed(tmp_path):
    pack = tmp_path / "MAGI-2-ComfyUI"
    pack.mkdir()
    (pack / "download_models.py").write_text("# stub\n", encoding="utf-8")
    argv = downloader_argv(pack, "qtip15", "single")
    assert argv[1].endswith("download_models.py")
    assert argv[2:] == ["--quant", "qtip15", "--format", "single"]
    assert all("://" not in part for part in argv)


def test_skips_when_files_already_present(tmp_path):
    models = tmp_path / "models"
    pack = tmp_path / "custom_nodes" / "MAGI-2-ComfyUI"
    pack.mkdir(parents=True)
    (pack / "download_models.py").write_text("MAIN_REPO = 'Alissonerdx/MAGI-2-ComfyUI'\n", encoding="utf-8")
    _ready_tree(models, "qtip2")
    set_test_roots(custom_nodes=tmp_path / "custom_nodes", models_dir=models, state_file=tmp_path / "job.json")
    try:
        manager = JobManager()
        job = Job(
            manager,
            {
                "quant": "qtip2",
                "format": "sharded",
                "include_lora": True,
                "status": "running",
            },
        )
        with patch("backend.download._run_upstream") as upstream:
            run_download(job)
            upstream.assert_not_called()
        assert job.data["status"] == "done"
        assert "already" in job.data["message"].lower()
        assert files_status("qtip2", "sharded", True, models)["complete"] is True
    finally:
        clear_test_roots()


def test_mocked_download_runs_upstream_then_lora(tmp_path):
    models = tmp_path / "models"
    models.mkdir()
    pack = tmp_path / "custom_nodes" / "MAGI-2-ComfyUI"
    pack.mkdir(parents=True)
    (pack / "download_models.py").write_text("MAIN_REPO = 'Alissonerdx/MAGI-2-ComfyUI'\n", encoding="utf-8")
    set_test_roots(custom_nodes=tmp_path / "custom_nodes", models_dir=models, state_file=tmp_path / "job.json")

    def fake_upstream(job, pack_path, quant, fmt):
        _ready_tree(models, quant)

    def fake_lora(job, models_dir):
        _write(models_dir / "loras" / LORA_FILENAME)

    try:
        manager = JobManager()
        job = Job(
            manager,
            {"quant": "qtip15", "format": "sharded", "include_lora": True, "status": "running"},
        )
        with (
            patch("backend.download._ensure_hub"),
            patch("backend.download._run_upstream", side_effect=fake_upstream) as upstream,
            patch("backend.download.fetch_lora", side_effect=fake_lora) as lora,
        ):
            run_download(job)
            upstream.assert_called_once()
            lora.assert_called_once()
        assert job.data["status"] == "done"
    finally:
        clear_test_roots()


def test_auto_quant_uses_hardware():
    with patch("backend.download.detect_hardware", return_value={"vram_gb": 12.0, "ram_total_gb": 32.0}):
        assert resolve_quant("auto") == "qtip15"
