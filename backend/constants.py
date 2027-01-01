"""Fixed choices for Devil MAGI-2 Setup. The browser may only pick from these."""

from __future__ import annotations

PACK_GIT_URL = "https://github.com/alisson-anjos/MAGI-2-ComfyUI.git"
PACK_FOLDER_NAME = "MAGI-2-ComfyUI"
PACK_MARKER = "Alissonerdx/MAGI-2-ComfyUI"

LICENSE_NAME = "MAGI Model Community License"
LICENSE_URL = "https://github.com/alisson-anjos/MAGI-2-ComfyUI/blob/main/LICENSE"
WEIGHTS_URL = "https://huggingface.co/Alissonerdx/MAGI-2-ComfyUI"
UPSTREAM_URL = "https://github.com/alisson-anjos/MAGI-2-ComfyUI"

LORA_REPO = "Alissonerdx/MAGI-2-ComfyUI"
LORA_REPO_PATH = "loras/magi2_dmd2_v3_4-6step_WIP_g0042.safetensors"
LORA_FILENAME = "magi2_dmd2_v3_4-6step_WIP_g0042.safetensors"
LORA_HTTPS = (
    "https://huggingface.co/Alissonerdx/MAGI-2-ComfyUI/resolve/main/"
    "loras/magi2_dmd2_v3_4-6step_WIP_g0042.safetensors"
)

REQUEST_HEADER = "X-Devil-MAGI2-Setup"
REQUEST_HEADER_VALUE = "1"

ENTROPACK_TIERS = ("1.7b", "2b", "2.3b", "3b", "3.4b")
ENTROPACK_CHOICES = tuple(f"entropack-{tier}" for tier in ENTROPACK_TIERS)
QUANT_CHOICES = ("auto", "qtip2", "qtip15", "w4a8", "lf-ternary", *ENTROPACK_CHOICES)
FORMAT_CHOICES = ("sharded", "single")
MAIN_REPO = "Alissonerdx/MAGI-2-ComfyUI"
QWEN_REPO = "Qwen/Qwen3.5-27B"
TURBO_VAE_REPO = "sand-ai/MAGI-2-TurboVAED"
EAR_VAE_REPO = "earlab/EAR_VAE"
WAN_VAE_REPO = "Wan-AI/Wan2.2-TI2V-5B"
PREVIEW_REPO = "lightx2v/Autoencoders"
PREVIEW_FILE = "lighttaew2_2_v2.safetensors"
OLD_PACK_MESSAGE = (
    "This MAGI-2-ComfyUI is too old for EntroPack. Update that pack, restart ComfyUI, then try again."
)

DOWNLOAD_KEYS = frozenset({"quant", "format", "include_lora", "license_accepted"})
INSTALL_KEYS = frozenset({"confirm"})
RESUME_KEYS = frozenset({"license_accepted"})
CANCEL_KEYS = frozenset()

# Approximate sizes from the MAGI-2-ComfyUI README and setup guide, in GiB.
QUANT_INFO = {
    "qtip2": {
        "label": "QTIP 2-bit",
        "size_gib": 128.0,
        "folder": "qtip_2bit_sharded",
        "single": "magi2_qtip_2bit.safetensors",
        "size_gb": 128.0,
        "plain": "The usual choice. Best picture of the smaller downloads.",
        "entropack": False,
    },
    "qtip15": {
        "label": "QTIP-1.5-Mix",
        "size_gib": 105.0,
        "folder": "qtip_15_mix_sharded",
        "single": "magi2_qtip_15_mix.safetensors",
        "size_gb": 105.0,
        "plain": "A smaller download. The picture is a little softer.",
        "entropack": False,
    },
    "w4a8": {
        "label": "W4A8",
        "size_gib": 256.0,
        "folder": "w4a8_sharded",
        "single": "magi2_w4a8_int.safetensors",
        "size_gb": 256.0,
        "plain": "Closest to the original. Needs a lot of disk and RAM.",
        "entropack": False,
    },
    "lf-ternary": {
        "label": "Ternary",
        "size_gib": 115.0,
        "size_gb": 115.0,
        "folder": "lf_progressive",
        "single": None,
        "plain": "Made for a low-end PC or a slower SSD. Fine detail is softer.",
        "entropack": False,
    },
    "entropack-1.7b": {
        "label": "EntroPack 1.7b",
        "size_gib": 106.09,
        "size_gb": 113.92,
        "folder": "entropack_1.7b_sharded",
        "single": "magi2_entropack_1.7b_unified.safetensors",
        "source_single": "entropack_1.7b_unified.safetensors",
        "plain": "Optional higher-quality EntroPack. Smallest tier, somewhat slower than QTIP.",
        "entropack": True,
    },
    "entropack-2b": {
        "label": "EntroPack 2b",
        "size_gib": 122.28,
        "size_gb": 131.29,
        "folder": "entropack_2b_sharded",
        "single": "magi2_entropack_2b_unified.safetensors",
        "source_single": "entropack_2b_unified.safetensors",
        "plain": "Optional higher-quality EntroPack. Somewhat slower than QTIP.",
        "entropack": True,
    },
    "entropack-2.3b": {
        "label": "EntroPack 2.3b",
        "size_gib": 138.93,
        "size_gb": 149.18,
        "folder": "entropack_2.3b_sharded",
        "single": "magi2_entropack_2.3b_unified.safetensors",
        "source_single": "entropack_2.3b_unified.safetensors",
        "plain": "Optional higher-quality EntroPack. Somewhat slower than QTIP.",
        "entropack": True,
    },
    "entropack-3b": {
        "label": "EntroPack 3b",
        "size_gib": 176.75,
        "size_gb": 189.78,
        "folder": "entropack_3b_sharded",
        "single": "magi2_entropack_3b_unified.safetensors",
        "source_single": "entropack_3b_unified.safetensors",
        "plain": "Optional higher-quality EntroPack. Larger download, somewhat slower than QTIP.",
        "entropack": True,
    },
    "entropack-3.4b": {
        "label": "EntroPack 3.4b",
        "size_gib": 198.35,
        "size_gb": 212.97,
        "folder": "entropack_3.4b_sharded",
        "single": "magi2_entropack_3.4b_unified.safetensors",
        "source_single": "entropack_3.4b_unified.safetensors",
        "plain": "Optional higher-quality EntroPack, close to W4A8. Largest tier, somewhat slower than QTIP.",
        "entropack": True,
    },
}

AUX_GIB = 20.0
LORA_GIB = 0.2
MIN_VRAM_GIB = 12.0
MIN_RAM_GIB = 32.0
