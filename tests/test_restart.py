from __future__ import annotations

import json
from unittest.mock import patch

import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from backend.jobs import reset_manager_for_tests
from backend.locate import clear_test_roots, set_test_roots
from backend.restart import (
    perform_restart,
    reset_restart_for_tests,
    restart_argv,
    restart_block_reason,
    supervisor_kind,
)
from backend.routes import register_on
from backend.security import RequestError, parse_restart_body


def test_restart_argv_keeps_launch_args():
    argv = restart_argv(
        "/opt/venv_cu130/bin/python3",
        [
            "main.py",
            "--listen",
            "127.0.0.1",
            "--port",
            "8189",
            "--use-pytorch-cross-attention",
            "--enable-cors-header",
            "--enable-manager",
        ],
        platform="linux",
    )
    assert argv[0] == "/opt/venv_cu130/bin/python3"
    assert argv[1] == "main.py"
    assert argv[-1] == "--enable-manager"
    assert "--port" in argv and "8189" in argv


def test_restart_argv_quotes_windows_spaces():
    argv = restart_argv(
        r"C:\Program Files\Python\python.exe",
        ["main.py", "--extra-model-paths-config", r"C:\my configs\extra.yaml"],
        platform="win32",
    )
    assert argv[0].startswith('"')
    assert "my configs" in argv[-1]


def test_restart_argv_module_launch():
    argv = restart_argv("/usr/bin/python3", ["/tmp/comfy/__main__.py", "--cpu"], platform="linux")
    assert argv[1:3] == ["-m", "comfy"]
    assert argv[-1] == "--cpu"


def test_supervisor_kind_detects_systemd_and_supervisor():
    assert supervisor_kind({"INVOCATION_ID": "abc"}) == "systemd"
    assert supervisor_kind({"SUPERVISOR_PROCESS_NAME": "comfyui"}) == "supervisor"
    assert supervisor_kind({}) == ""


def test_restart_block_reason():
    assert "setup" in restart_block_reason(True, False).lower()
    assert "queue" in restart_block_reason(False, True).lower()
    assert restart_block_reason(False, False) == ""


def test_parse_restart_body_accepts_no_arguments():
    parse_restart_body({})
    with pytest.raises(RequestError):
        parse_restart_body({"cmd": "reboot"})


def test_perform_restart_calls_execv_with_built_argv():
    seen = {}

    def fake_exec(exe, cmds):
        seen["exe"] = exe
        seen["cmds"] = cmds

    perform_restart(
        executable="/usr/bin/python3",
        argv=["main.py", "--port", "8188"],
        platform="linux",
        exec_fn=fake_exec,
    )
    assert seen["exe"] == "/usr/bin/python3"
    assert seen["cmds"] == ["/usr/bin/python3", "main.py", "--port", "8188"]


@pytest.fixture
async def client(tmp_path):
    set_test_roots(
        custom_nodes=tmp_path / "custom_nodes",
        models_dir=tmp_path / "models",
        state_file=tmp_path / "job.json",
        comfy_root=tmp_path,
    )
    (tmp_path / "custom_nodes").mkdir()
    (tmp_path / "models").mkdir()
    reset_manager_for_tests()
    reset_restart_for_tests()
    app = web.Application()
    register_on(app.router, web)
    server = TestServer(app)
    client = TestClient(server)
    await client.start_server()
    try:
        yield client
    finally:
        await client.close()
        clear_test_roots()
        reset_restart_for_tests()


def _headers(client):
    host = f"{client.server.host}:{client.server.port}"
    return {
        "X-Devil-MAGI2-Setup": "1",
        "Content-Type": "application/json",
        "Origin": f"http://{host}",
        "Host": host,
    }


@pytest.mark.asyncio
async def test_restart_rejects_arguments_and_missing_header(client):
    response = await client.post(
        "/devil-magi2-setup/restart",
        data=json.dumps({}),
        headers={"Content-Type": "application/json"},
    )
    assert response.status == 400
    response = await client.post(
        "/devil-magi2-setup/restart",
        data=json.dumps({"argv": ["evil"]}),
        headers=_headers(client),
    )
    assert response.status == 400


@pytest.mark.asyncio
async def test_restart_refuses_busy_queue(client):
    with patch("backend.routes.restart_block_reason", return_value="A workflow is running or queued. Restart after the queue is empty."):
        response = await client.post(
            "/devil-magi2-setup/restart",
            data=json.dumps({}),
            headers=_headers(client),
        )
    assert response.status == 409
    body = await response.json()
    assert "queue" in body["error"].lower()


@pytest.mark.asyncio
async def test_restart_schedules_when_idle(client):
    with patch("backend.routes.schedule_restart") as scheduled:
        response = await client.post(
            "/devil-magi2-setup/restart",
            data=json.dumps({}),
            headers=_headers(client),
        )
    assert response.status == 200
    body = await response.json()
    assert body["status"] == "restarting"
    scheduled.assert_called_once()
