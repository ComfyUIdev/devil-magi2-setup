"""Download one EntroPack tier and the shared helper files from fixed sources.

Invoked only by this pack, with a fixed quant and format. No URL or path comes
from the browser.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.constants import (  # noqa: E402
    EAR_VAE_REPO,
    ENTROPACK_CHOICES,
    MAIN_REPO,
    PREVIEW_FILE,
    PREVIEW_REPO,
    QUANT_INFO,
    QWEN_REPO,
    TURBO_VAE_REPO,
    WAN_VAE_REPO,
)


def _hub():
    try:
        from huggingface_hub import hf_hub_download, snapshot_download
    except ImportError as exc:
        raise SystemExit("Install huggingface_hub first.") from exc
    return hf_hub_download, snapshot_download


def download_checkpoint(models: Path, quant: str, fmt: str) -> None:
    info = QUANT_INFO[quant]
    diff = models / "diffusion_models"
    diff.mkdir(parents=True, exist_ok=True)
    hf_hub_download, snapshot_download = _hub()
    if fmt == "single":
        filename = str(info["single"])
        source_name = str(info.get("source_single") or filename)
        dest = diff / filename
        source = diff / source_name
        if dest.is_file() and dest.stat().st_size > 1024:
            print(f"Already present: {filename}", flush=True)
            return
        if source.is_file() and source.stat().st_size > 1024 and source != dest:
            source.replace(dest)
            print(f"Renamed {source_name} to {filename} so MAGI-2 can list it.", flush=True)
            return
        print(f"Downloading: {info['label']} single file ...", flush=True)
        hf_hub_download(repo_id=MAIN_REPO, filename=source_name, local_dir=str(diff))
        if not source.is_file():
            raise SystemExit(f"The EntroPack file {source_name} did not download.")
        if source != dest:
            source.replace(dest)
        print(f"Saved as {filename} so MAGI-2 can list it.", flush=True)
        return
    folder = str(info["folder"])
    index = diff / folder / "model.safetensors.index.json"
    if index.is_file():
        print(f"Checking existing folder: {folder}", flush=True)
    print(f"Downloading: {info['label']} sharded ...", flush=True)
    snapshot_download(
        repo_id=MAIN_REPO,
        allow_patterns=[f"{folder}/**"],
        local_dir=str(diff),
    )


def download_helpers(models: Path) -> None:
    hf_hub_download, snapshot_download = _hub()
    diff = models / "diffusion_models"
    te = models / "text_encoders"
    vae = models / "vae"
    preview = models / "vae_approx"
    for folder in (diff, te, vae, preview):
        folder.mkdir(parents=True, exist_ok=True)

    jobs = [
        ("Audio latent stats", lambda: hf_hub_download(
            repo_id=MAIN_REPO, filename="audio_latent_stats.safetensors", local_dir=str(diff)
        ), diff / "audio_latent_stats.safetensors"),
        ("Qwen3.5-27B text encoder", lambda: hf_hub_download(
            repo_id=MAIN_REPO, filename="qwen3.5_27b_w4a8_int.safetensors", local_dir=str(te)
        ), te / "qwen3.5_27b_w4a8_int.safetensors"),
        ("Wan2.2 VAE", lambda: hf_hub_download(
            repo_id=WAN_VAE_REPO, filename="Wan2.2_VAE.pth", local_dir=str(vae)
        ), vae / "Wan2.2_VAE.pth"),
        ("Preview decoder", lambda: hf_hub_download(
            repo_id=PREVIEW_REPO, filename=PREVIEW_FILE, local_dir=str(preview)
        ), preview / PREVIEW_FILE),
    ]
    for label, fetch, dest in jobs:
        if dest.is_file() and dest.stat().st_size > 0:
            print(f"Already present: {label}", flush=True)
            continue
        print(f"Downloading: {label} ...", flush=True)
        fetch()

    tok = te / "Qwen3.5-27B"
    if not ((tok / "config.json").is_file() and ((tok / "tokenizer.json").is_file() or (tok / "tokenizer_config.json").is_file())):
        print("Downloading: Qwen3.5-27B tokenizer ...", flush=True)
        snapshot_download(
            repo_id=QWEN_REPO,
            allow_patterns=["*.jinja", "*.json", "*.txt", "tokenizer.model"],
            ignore_patterns=["*.safetensors", "*.safetensors.index.json", "*.bin"],
            local_dir=str(tok),
        )
    else:
        print("Already present: Qwen3.5-27B tokenizer", flush=True)

    turbo = vae / "turbo_vae"
    if not (turbo.is_dir() and any(turbo.iterdir())):
        print("Downloading: TurboVAED video decoder ...", flush=True)
        snapshot_download(repo_id=TURBO_VAE_REPO, local_dir=str(turbo))
    else:
        print("Already present: TurboVAED video decoder", flush=True)

    ear = vae / "ear_vae" / "pretrained_weight" / "ear_vae_44k.pyt"
    if not ear.is_file():
        print("Downloading: EAR_VAE audio decoder ...", flush=True)
        snapshot_download(
            repo_id=EAR_VAE_REPO,
            allow_patterns=["pretrained_weight/ear_vae_44k.pyt", "*.json", "config/**"],
            local_dir=str(vae / "ear_vae"),
        )
    else:
        print("Already present: EAR_VAE audio decoder", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Download one EntroPack tier and helper files.")
    parser.add_argument("--quant", required=True, choices=list(ENTROPACK_CHOICES))
    parser.add_argument("--format", required=True, choices=["sharded", "single"])
    parser.add_argument("--models", required=True)
    args = parser.parse_args()
    models = Path(args.models)
    download_checkpoint(models, args.quant, args.format)
    download_helpers(models)
    print("Done.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
