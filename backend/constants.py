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

QUANT_CHOICES = ("auto", "qtip2", "qtip15", "w4a8", "lf-ternary")
FORMAT_CHOICES = ("sharded", "single")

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
        "plain": "The usual choice. Best picture of the smaller downloads.",
    },
    "qtip15": {
        "label": "QTIP-1.5-Mix",
        "size_gib": 105.0,
        "folder": "qtip_15_mix_sharded",
        "single": "magi2_qtip_15_mix.safetensors",
        "plain": "A smaller download. The picture is a little softer.",
    },
    "w4a8": {
        "label": "W4A8",
        "size_gib": 256.0,
        "folder": "w4a8_sharded",
        "single": "magi2_w4a8_int.safetensors",
        "plain": "Closest to the original. Needs a lot of disk and RAM.",
    },
    "lf-ternary": {
        "label": "Ternary",
        "size_gib": 115.0,
        "folder": "lf_progressive",
        "single": None,
        "plain": "Made for a low-end PC or a slower SSD. Fine detail is softer.",
    },
}

AUX_GIB = 20.0
LORA_GIB = 0.2
MIN_VRAM_GIB = 12.0
MIN_RAM_GIB = 32.0
