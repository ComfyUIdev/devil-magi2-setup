from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_node_registers_only_through_mappings():
    from backend.setup_node import CATEGORY, DISPLAY_NAME, NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS, NODE_ID

    assert NODE_ID == "DevilMAGI2Setup"
    assert DISPLAY_NAME == "Devil MAGI-2 Setup"
    assert CATEGORY == "Devil Nodes/MAGI-2"
    assert list(NODE_CLASS_MAPPINGS) == ["DevilMAGI2Setup"]
    node = NODE_CLASS_MAPPINGS["DevilMAGI2Setup"]
    assert node.CATEGORY == "Devil Nodes/MAGI-2"
    assert node.RETURN_TYPES == ()
    assert NODE_DISPLAY_NAME_MAPPINGS["DevilMAGI2Setup"] == "Devil MAGI-2 Setup"
    assert node.INPUT_TYPES() == {"required": {}}


def test_pack_init_exports_mappings_and_web_dir():
    text = (ROOT / "__init__.py").read_text(encoding="utf-8")
    assert "NODE_CLASS_MAPPINGS" in text
    assert "WEB_DIRECTORY" in text
    assert "comfy_entrypoint" not in text


def test_source_has_no_shell_eval_or_registry_publish():
    banned = ("shell=True", "eval(", "exec(")
    for path in list((ROOT / "backend").glob("*.py")) + [ROOT / "__init__.py"]:
        text = path.read_text(encoding="utf-8")
        for token in banned:
            assert token not in text, f"{path} contains {token}"
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert "PublisherId" not in pyproject
    tree = ast.parse((ROOT / "backend" / "install_pack.py").read_text(encoding="utf-8"))
    assert tree is not None


def test_checkbox_ids_do_not_use_node_id():
    text = (ROOT / "web" / "magi2_setup.js").read_text(encoding="utf-8")
    assert "node.id" not in text
    assert "nextCardKey" in text
    assert "Download is off" in text
    assert "Restart ComfyUI" in text


def test_example_workflow_uses_the_setup_node():
    import json

    data = json.loads((ROOT / "example_workflows" / "devil_magi2_setup.json").read_text(encoding="utf-8"))
    types = [node["type"] for node in data["nodes"]]
    assert "DevilMAGI2Setup" in types
