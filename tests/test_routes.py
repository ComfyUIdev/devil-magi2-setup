from __future__ import annotations

import json
from unittest.mock import patch

import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from backend.jobs import reset_manager_for_tests
from backend.locate import clear_test_roots, set_test_roots
from backend.routes import register_on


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


def _headers(client):
    host = f"{client.server.host}:{client.server.port}"
    return {
        "X-Devil-MAGI2-Setup": "1",
        "Content-Type": "application/json",
        "Origin": f"http://{host}",
        "Host": host,
    }


@pytest.mark.asyncio
async def test_status_is_readable(client):
    response = await client.get("/devil-magi2-setup/status")
    assert response.status == 200
    data = await response.json()
    assert "hardware" in data
    assert "recommendation" in data
    assert data["license"]["non_commercial"] is True


@pytest.mark.asyncio
async def test_download_rejects_missing_header(client):
    response = await client.post(
        "/devil-magi2-setup/download",
        data=json.dumps(
            {"quant": "qtip2", "format": "sharded", "include_lora": False, "license_accepted": True}
        ),
        headers={"Content-Type": "application/json"},
    )
    assert response.status == 400
    body = await response.json()
    assert "header" in body["error"].lower()


@pytest.mark.asyncio
async def test_download_rejects_foreign_origin(client):
    headers = _headers(client)
    headers["Origin"] = "https://evil.example"
    response = await client.post(
        "/devil-magi2-setup/download",
        data=json.dumps(
            {"quant": "qtip2", "format": "sharded", "include_lora": False, "license_accepted": True}
        ),
        headers=headers,
    )
    assert response.status == 400
    body = await response.json()
    assert "cross-site" in body["error"].lower()


@pytest.mark.asyncio
async def test_download_rejects_url_field(client):
    response = await client.post(
        "/devil-magi2-setup/download",
        data=json.dumps(
            {
                "quant": "qtip2",
                "format": "sharded",
                "include_lora": False,
                "license_accepted": True,
                "url": "https://evil.example/weights",
            }
        ),
        headers=_headers(client),
    )
    assert response.status == 400


@pytest.mark.asyncio
async def test_install_requires_confirm(client):
    response = await client.post(
        "/devil-magi2-setup/install",
        data=json.dumps({"confirm": False}),
        headers=_headers(client),
    )
    assert response.status == 400


@pytest.mark.asyncio
async def test_download_without_pack_starts_then_errors(client):
    with patch("backend.routes.detect_hardware", return_value={
        "gpu_name": "NVIDIA GeForce RTX 4090",
        "vram_gb": 24.0,
        "ram_total_gb": 64.0,
        "ram_avail_gb": 40.0,
        "ram_limited_by_container": False,
        "disk_free_gb": 400.0,
        "has_nvidia": True,
    }):
        response = await client.post(
            "/devil-magi2-setup/download",
            data=json.dumps(
                {"quant": "qtip2", "format": "sharded", "include_lora": False, "license_accepted": True}
            ),
            headers=_headers(client),
        )
    assert response.status == 200
    from backend.jobs import MANAGER

    MANAGER.wait(3)
    snap = MANAGER.snapshot()
    assert snap["status"] == "error"
    assert "Install MAGI-2-ComfyUI" in (snap.get("error") or snap.get("message") or "")
