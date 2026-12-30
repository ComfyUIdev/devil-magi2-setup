"""Devil MAGI-2 Setup — ComfyUI custom nodes by ComfyUIdev.

Registers through NODE_CLASS_MAPPINGS only. Frontend scripts live in web/.
This pack is installed from GitHub, not from the Comfy Registry.
"""

from .backend.setup_node import NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS

WEB_DIRECTORY = "./web"

try:
    from .backend.routes import setup_routes

    setup_routes()
except Exception as exc:
    print(f"[devil-magi2-setup] Setup routes were not registered: {exc}", flush=True)

__all__ = [
    "NODE_CLASS_MAPPINGS",
    "NODE_DISPLAY_NAME_MAPPINGS",
    "WEB_DIRECTORY",
]
