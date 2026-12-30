"""Find ComfyUI folders and the MAGI-2-ComfyUI pack without importing it."""

from __future__ import annotations

from pathlib import Path

from .constants import PACK_FOLDER_NAME, PACK_MARKER

_OVERRIDE: dict[str, Path] = {}


def set_test_roots(
    *,
    pack_root: Path | None = None,
    custom_nodes: Path | None = None,
    comfy_root: Path | None = None,
    models_dir: Path | None = None,
    state_file: Path | None = None,
) -> None:
    """Point lookups at a temporary tree. Tests only."""
    _OVERRIDE.clear()
    if pack_root is not None:
        _OVERRIDE["pack_root"] = Path(pack_root)
    if custom_nodes is not None:
        _OVERRIDE["custom_nodes"] = Path(custom_nodes)
    if comfy_root is not None:
        _OVERRIDE["comfy_root"] = Path(comfy_root)
    if models_dir is not None:
        _OVERRIDE["models_dir"] = Path(models_dir)
    if state_file is not None:
        _OVERRIDE["state_file"] = Path(state_file)


def clear_test_roots() -> None:
    _OVERRIDE.clear()


def pack_root() -> Path:
    if "pack_root" in _OVERRIDE:
        return _OVERRIDE["pack_root"]
    return Path(__file__).resolve().parents[1]


def custom_nodes_dir() -> Path:
    if "custom_nodes" in _OVERRIDE:
        return _OVERRIDE["custom_nodes"]
    return pack_root().parent


def comfy_root() -> Path:
    if "comfy_root" in _OVERRIDE:
        return _OVERRIDE["comfy_root"]
    nodes = custom_nodes_dir()
    if nodes.name == "custom_nodes":
        return nodes.parent
    return nodes


def models_dir() -> Path:
    if "models_dir" in _OVERRIDE:
        return _OVERRIDE["models_dir"]
    try:
        import folder_paths  # type: ignore

        return Path(folder_paths.models_dir)
    except Exception:
        return comfy_root() / "models"


def state_file() -> Path:
    if "state_file" in _OVERRIDE:
        return _OVERRIDE["state_file"]
    return pack_root() / ".job_state.json"


def _looks_like_magi2_pack(folder: Path) -> bool:
    downloader = folder / "download_models.py"
    if not downloader.is_file():
        return False
    try:
        text = downloader.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    return PACK_MARKER in text


def find_magi2_pack() -> Path | None:
    """Return the installed MAGI-2-ComfyUI folder, or None."""
    nodes = custom_nodes_dir()
    preferred = nodes / PACK_FOLDER_NAME
    if _looks_like_magi2_pack(preferred):
        return preferred
    if not nodes.is_dir():
        return None
    try:
        children = list(nodes.iterdir())
    except OSError:
        return None
    for child in children:
        if child.is_dir() and _looks_like_magi2_pack(child):
            return child
    return None


def magi2_nodes_loaded() -> bool:
    """True when ComfyUI already registered a MAGI-2 node from that pack."""
    try:
        import nodes as comfy_nodes  # type: ignore

        mapping = getattr(comfy_nodes, "NODE_CLASS_MAPPINGS", {}) or {}
        return any(str(name).startswith("MAGI2") for name in mapping)
    except Exception:
        return False
