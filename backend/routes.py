"""HTTP routes for the setup node. Fixed choices only."""

from __future__ import annotations

from typing import Any

from .hardware import detect_hardware
from .install_pack import pack_status, run_install
from . import jobs
from .locate import magi2_nodes_loaded
from .presence import files_status
from .recommend import build_recommendation
from .download import resolve_quant, run_download
from .restart import queue_busy, restart_block_reason, schedule_restart, supervisor_kind
from .security import (
    RequestError,
    check_mutating_headers,
    parse_cancel_body,
    parse_download_body,
    parse_install_body,
    parse_restart_body,
    parse_resume_body,
)
from .constants import LICENSE_NAME, LICENSE_URL, UPSTREAM_URL, WEIGHTS_URL

_ROUTES_READY = False


def status_payload(quant: str = "auto", fmt: str = "sharded", include_lora: bool = False) -> dict[str, Any]:
    hw = detect_hardware()
    rec = build_recommendation(hw, quant, include_lora)
    chosen = rec["chosen_quant"]
    pack = pack_status()
    files = files_status(chosen, fmt if not (chosen == "lf-ternary" and fmt == "single") else "sharded", include_lora)
    job = jobs.MANAGER.snapshot()
    nodes_loaded = magi2_nodes_loaded()
    return {
        "hardware": hw,
        "recommendation": rec,
        "pack": pack,
        "nodes_loaded": nodes_loaded,
        "files": files,
        "job": job,
        "queue_busy": queue_busy(),
        "restart": {
            "available": True,
            "supervisor": supervisor_kind(),
            "needed": bool(pack.get("installed") and not nodes_loaded),
        },
        "license": {
            "name": LICENSE_NAME,
            "url": LICENSE_URL,
            "non_commercial": True,
            "notice": (
                "MAGI-2 weights are for non-commercial use only, under the "
                "MAGI Model Community License from Sand AI. Read the license, "
                "then tick the box before you download."
            ),
        },
        "links": {
            "upstream": UPSTREAM_URL,
            "weights": WEIGHTS_URL,
            "license": LICENSE_URL,
        },
    }


def start_install() -> dict[str, Any]:
    return jobs.MANAGER.start("install", {"message": "Installing MAGI-2-ComfyUI…"}, run_install)


def start_download(quant: str, fmt: str, include_lora: bool) -> dict[str, Any]:
    resolved = resolve_quant(quant)
    if resolved == "lf-ternary":
        fmt = "sharded"
    hw = detect_hardware()
    rec = build_recommendation(hw, resolved, include_lora)
    already = files_status(resolved, fmt, include_lora)
    if rec["disk_short"] and not already["complete"]:
        disk_notes = [note for note in rec["warnings"] if "free" in note.lower() or "disk" in note.lower()]
        raise RequestError(
            disk_notes[-1]
            if disk_notes
            else "There is not enough free disk space for this download."
        )
    fields = {
        "quant": resolved,
        "format": fmt,
        "include_lora": include_lora,
        "license_accepted": True,
        "message": "Starting download…",
    }
    return jobs.MANAGER.start("download", fields, run_download)


def resume_download() -> dict[str, Any]:
    snap = jobs.MANAGER.snapshot()
    if snap.get("status") not in ("interrupted", "cancelled", "error"):
        raise RequestError("There is no stopped download to resume.")
    if snap.get("kind") != "download":
        raise RequestError("Only a model download can be resumed.")
    quant = str(snap.get("quant") or "qtip2")
    fmt = str(snap.get("format") or "sharded")
    include_lora = bool(snap.get("include_lora"))
    return start_download(quant, fmt, include_lora)


def _json_error(web, message: str, status: int = 400):
    return web.json_response({"error": message}, status=status)


async def _read_json(request) -> Any:
    if request.can_read_body:
        try:
            return await request.json()
        except Exception as exc:
            raise RequestError("Expected a JSON body.") from exc
    return {}


def register_on(routes, web) -> None:
    async def get_status(request):
        query = request.rel_url.query
        quant = query.get("quant", "auto")
        fmt = query.get("format", "sharded")
        include = query.get("include_lora", "0") in ("1", "true", "yes")
        if quant not in ("auto", "qtip2", "qtip15", "w4a8", "lf-ternary"):
            quant = "auto"
        if fmt not in ("sharded", "single"):
            fmt = "sharded"
        return web.json_response(status_payload(quant, fmt, include))

    async def post_install(request):
        try:
            check_mutating_headers(request.headers, request.host)
            parse_install_body(await _read_json(request))
            return web.json_response(start_install())
        except RequestError as exc:
            return _json_error(web, str(exc), 400)
        except RuntimeError as exc:
            return _json_error(web, str(exc), 409)

    async def post_download(request):
        try:
            check_mutating_headers(request.headers, request.host)
            body = parse_download_body(await _read_json(request))
            job = start_download(body["quant"], body["format"], body["include_lora"])
            return web.json_response(job)
        except RequestError as exc:
            return _json_error(web, str(exc), 400)
        except RuntimeError as exc:
            return _json_error(web, str(exc), 409)

    async def post_cancel(request):
        try:
            check_mutating_headers(request.headers, request.host)
            parse_cancel_body(await _read_json(request))
            return web.json_response(jobs.MANAGER.cancel())
        except RequestError as exc:
            return _json_error(web, str(exc), 400)
        except RuntimeError as exc:
            return _json_error(web, str(exc), 409)

    async def post_resume(request):
        try:
            check_mutating_headers(request.headers, request.host)
            parse_resume_body(await _read_json(request))
            return web.json_response(resume_download())
        except RequestError as exc:
            return _json_error(web, str(exc), 400)
        except RuntimeError as exc:
            return _json_error(web, str(exc), 409)

    async def post_restart(request):
        try:
            check_mutating_headers(request.headers, request.host)
            parse_restart_body(await _read_json(request))
            reason = restart_block_reason(jobs.MANAGER.busy())
            if reason:
                return _json_error(web, reason, 409)
            schedule_restart()
            return web.json_response(
                {
                    "status": "restarting",
                    "message": "ComfyUI is restarting. This page will reload when it is back.",
                }
            )
        except RequestError as exc:
            return _json_error(web, str(exc), 400)

    def _bind(method: str, path: str, handler) -> None:
        adder = getattr(routes, f"add_{method}", None)
        if callable(adder):
            adder(path, handler)
            return
        getattr(routes, method)(path)(handler)

    for prefix in ("", "/api"):
        _bind("get", f"{prefix}/devil-magi2-setup/status", get_status)
        _bind("post", f"{prefix}/devil-magi2-setup/install", post_install)
        _bind("post", f"{prefix}/devil-magi2-setup/download", post_download)
        _bind("post", f"{prefix}/devil-magi2-setup/cancel", post_cancel)
        _bind("post", f"{prefix}/devil-magi2-setup/resume", post_resume)
        _bind("post", f"{prefix}/devil-magi2-setup/restart", post_restart)


def setup_routes() -> None:
    global _ROUTES_READY
    if _ROUTES_READY:
        return
    from aiohttp import web  # type: ignore
    from server import PromptServer  # type: ignore

    server = PromptServer.instance
    if server is None:
        raise RuntimeError("ComfyUI's server is not ready")
    register_on(server.routes, web)
    _ROUTES_READY = True
    print("[devil-magi2-setup] Setup routes ready", flush=True)
