from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest


def test_finished_download_refreshes_combos_only_once():
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    script = Path(__file__).with_name("job_refresh.mjs")
    result = subprocess.run([node, str(script)], check=False, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "passed" in result.stdout
