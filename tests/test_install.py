from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from backend.install_pack import clone_pack, pack_status
from backend.locate import clear_test_roots, find_magi2_pack, set_test_roots


def test_finds_pack_by_downloader_marker(tmp_path):
    nodes = tmp_path / "custom_nodes"
    pack = nodes / "MAGI-2-ComfyUI"
    pack.mkdir(parents=True)
    (pack / "download_models.py").write_text("MAIN_REPO = 'Alissonerdx/MAGI-2-ComfyUI'\n", encoding="utf-8")
    set_test_roots(custom_nodes=nodes)
    try:
        assert find_magi2_pack() == pack
        assert pack_status()["installed"] is True
    finally:
        clear_test_roots()


def test_clone_uses_fixed_url_and_no_shell(tmp_path):
    dest = tmp_path / "MAGI-2-ComfyUI"
    captured = {}

    def fake_run(argv, capture_output=True, text=True, check=False):
        captured["argv"] = argv
        dest.mkdir()
        (dest / "download_models.py").write_text("Alissonerdx/MAGI-2-ComfyUI\n", encoding="utf-8")
        return type("P", (), {"returncode": 0, "stdout": "", "stderr": ""})()

    with patch("backend.install_pack.shutil.which", return_value="/usr/bin/git"), patch(
        "backend.install_pack.subprocess.run", side_effect=fake_run
    ):
        clone_pack(dest)
    argv = captured["argv"]
    assert argv[0] == "/usr/bin/git"
    assert argv[1:4] == ["clone", "--depth", "1"]
    assert argv[4] == "https://github.com/alisson-anjos/MAGI-2-ComfyUI.git"
    assert argv[5] == str(dest)
