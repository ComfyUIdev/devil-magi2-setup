# Devil MAGI-2 Setup

A ComfyUI helper card that gets MAGI-2 ready **without a terminal**. It checks your PC, installs [MAGI-2-ComfyUI](https://github.com/alisson-anjos/MAGI-2-ComfyUI) if it is missing, and downloads the models into the folders that pack already uses.

This pack is shared **only on GitHub**. It is not published to the Comfy Registry.

MAGI-2 itself is made by **Sand AI**. The ComfyUI nodes and quantized files are by **Alisson Anjos**. This setup card does not include model weights.

## What you need

- ComfyUI on Windows or Linux
- An NVIDIA card with **12 GB** of memory or more
- **32 GB** of system RAM or more
- About **150 GB** free on an NVMe SSD (the card will tell you if you are short)
- Git, if MAGI-2-ComfyUI is not installed yet

MAGI-2 weights are **non-commercial**. Read the [MAGI Model Community License](https://github.com/alisson-anjos/MAGI-2-ComfyUI/blob/main/LICENSE) before you download.

## Install this pack

### Git

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/ComfyUIdev/devil-magi2-setup
```

Restart ComfyUI. The setup card can do that restart for you.

### ComfyUI-Manager (Git URL)

1. Open **Manager**.
2. Choose **Install via Git URL**.
3. Paste `https://github.com/ComfyUIdev/devil-magi2-setup`
4. Restart ComfyUI.

Do not look for this pack in the Registry list. It is GitHub-only.

## Use the card

1. Double-click the canvas and add **Devil MAGI-2 Setup** (menu **Devil Nodes / MAGI-2**).
2. Or drag [`example_workflows/devil_magi2_setup.json`](example_workflows/devil_magi2_setup.json) onto ComfyUI.
3. Read **This PC**. The card recommends a model version. You can pick another.
4. If MAGI-2-ComfyUI is missing, press **Install MAGI-2-ComfyUI** and confirm.
5. Press **Restart ComfyUI**, confirm on the card, and wait for the page to reload. The button is always there. It is highlighted when the pack is on disk but the nodes are not loaded yet.
6. Tick the license box.
7. Press **Download models**. If the button is off, the card says what is missing: install the pack, or tick the license. Leave the card open, or refresh the browser: the download keeps going. When the download finishes, the card refreshes the model lists once.
8. When it finishes, restart again if a MAGI-2 list still looks empty.
9. Open a MAGI-2 workflow from that pack, for example `t2v_clean.json`, pick the model, and press Run.

**Cancel** stops the current job and keeps files that already finished. **Resume** continues.

**Restart ComfyUI** starts this same ComfyUI again with the same Python, arguments, folder, and environment. It does not need ComfyUI-Manager. It works for a normal launch and when systemd or Supervisor is watching the process. Restart is refused while a setup job is running or a workflow is queued. If the server does not come back, the card says so.

Only one setup job runs at a time. Files that are already in the right folders are skipped.

## Which version?

The card follows the MAGI-2-ComfyUI guide:

| Your PC | Suggested version |
| --- | --- |
| 12 to 16 GB card, or about 32 GB of RAM | QTIP-1.5-Mix |
| 24 GB card with 64 GB of RAM or more, or if you are not sure | QTIP 2-bit |
| RTX 5090-class card with 256 GB of RAM | W4A8 |

Ternary is there if you want the low-end / slower-SSD option. The card warns you when the GPU, RAM, or free disk is not enough.

**EntroPack** is an optional extra choice, not the automatic recommendation. QTIP stays the default for a first install. EntroPack can look better, and it is somewhat slower than QTIP. Windows is less tested.

| Choice | Size |
| --- | ---: |
| EntroPack 1.7b | 113.92 GB (106.09 GiB) |
| EntroPack 2b | 131.29 GB (122.28 GiB) |
| EntroPack 2.3b | 149.18 GB (138.93 GiB) |
| EntroPack 3b | 189.78 GB (176.75 GiB) |
| EntroPack 3.4b | 212.97 GB (198.35 GiB) |

Each tier can be a folder of parts or one file. The published one-file name does not contain `magi`, and MAGI-2 only lists single `.safetensors` files with `magi` in the name. After download, the card saves that file as `magi2_entropack_<tier>_unified.safetensors`. The file itself is unchanged, and MAGI-2 still reads it as EntroPack. The download also fetches the same helper files as the other versions, and it does not download a QTIP model. The card then runs upstream `install_entropack.py` with ComfyUI's Python. That installer does not change PyTorch. If the installed MAGI-2-ComfyUI is too old for EntroPack, the card says so. The mixed EntroPack builder is not included.

Each version also downloads the text encoder, the video and audio decoders, the small preview decoder, and optionally the speed LoRA.

## Credits

- **Sand AI** — MAGI-2 model, TurboVAED decoder, and the MAGI Model Community License
- **Alisson Anjos** — [MAGI-2-ComfyUI](https://github.com/alisson-anjos/MAGI-2-ComfyUI), quantized weights on [Hugging Face](https://huggingface.co/Alissonerdx/MAGI-2-ComfyUI), and `download_models.py`
- Qwen3.5-27B text encoder files from the MAGI-2-ComfyUI download plan
- EAR_VAE, Wan2.2 VAE, and the LightX2V preview decoder, as listed by MAGI-2-ComfyUI

This setup pack is by [ComfyUIdev](https://github.com/ComfyUIdev). It drives the upstream downloader after you click Download. It does not rehost weights.

## License

The code in this repository is MIT. MAGI-2 weights stay under Sand AI's MAGI Model Community License (non-commercial).
