"""Devil MAGI-2 Setup — a card that installs MAGI-2 and downloads its models.

Queueing a prompt does not run this node. The buttons talk to this ComfyUI
in the background.
"""

from __future__ import annotations

NODE_ID = "DevilMAGI2Setup"
DISPLAY_NAME = "Devil MAGI-2 Setup"
CATEGORY = "Devil Nodes/MAGI-2"


class DevilMAGI2Setup:
    CATEGORY = CATEGORY
    DESCRIPTION = (
        "Checks this PC, installs MAGI-2-ComfyUI if it is missing, and downloads "
        "the MAGI-2 models into the folders ComfyUI already uses. Nothing runs "
        "until you press a button. MAGI-2 weights are non-commercial."
    )
    SEARCH_ALIASES = [
        "magi-2",
        "magi2",
        "setup",
        "download models",
        "install magi",
        "devil",
    ]

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {}}

    RETURN_TYPES = ()
    FUNCTION = "idle"
    OUTPUT_NODE = False

    def idle(self):
        return ()


NODE_CLASS_MAPPINGS = {
    NODE_ID: DevilMAGI2Setup,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    NODE_ID: DISPLAY_NAME,
}
