"""Keep setup routes on fixed choices and same-site browser calls."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

from .constants import (
    DOWNLOAD_KEYS,
    FORMAT_CHOICES,
    INSTALL_KEYS,
    QUANT_CHOICES,
    REQUEST_HEADER,
    REQUEST_HEADER_VALUE,
    RESUME_KEYS,
)


class RequestError(ValueError):
    """The browser sent something this pack will not accept."""


def _host_of(url: str) -> str:
    try:
        return urlparse(url).netloc.lower()
    except Exception:
        return ""


def check_mutating_headers(headers: Any, host: str) -> None:
    """Reject cross-site posts. A custom header cannot be sent by a plain form."""
    marker = ""
    try:
        marker = str(headers.get(REQUEST_HEADER) or "")
    except Exception:
        marker = ""
    if marker != REQUEST_HEADER_VALUE:
        raise RequestError("This request is missing the setup header.")

    content_type = str(headers.get("Content-Type") or headers.get("content-type") or "")
    if "application/json" not in content_type.lower():
        raise RequestError("Send this request as JSON.")

    expected = (host or "").lower()
    origin = str(headers.get("Origin") or headers.get("origin") or "")
    if origin:
        if _host_of(origin) != expected:
            raise RequestError("Cross-site request blocked.")
        return
    referer = str(headers.get("Referer") or headers.get("referer") or "")
    if referer and _host_of(referer) and _host_of(referer) != expected:
        raise RequestError("Cross-site request blocked.")


def _as_dict(data: Any) -> dict[str, Any]:
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise RequestError("Expected a JSON object.")
    return data


def _reject_unknown(data: dict[str, Any], allowed: frozenset[str]) -> None:
    extra = [key for key in data if key not in allowed]
    if extra:
        raise RequestError("This request included a field that is not allowed.")
    for key, value in data.items():
        if isinstance(value, str) and (
            "://" in value or value.startswith("/") or "\\" in value or ".." in value
        ):
            raise RequestError("This request included a path or URL, which is not allowed.")


def parse_install_body(data: Any) -> dict[str, Any]:
    body = _as_dict(data)
    _reject_unknown(body, INSTALL_KEYS)
    if body.get("confirm") is not True:
        raise RequestError("Confirm the MAGI-2 pack install before it starts.")
    return {"confirm": True}


def parse_download_body(data: Any) -> dict[str, Any]:
    body = _as_dict(data)
    _reject_unknown(body, DOWNLOAD_KEYS)
    if body.get("license_accepted") is not True:
        raise RequestError("Accept the MAGI-2 license before downloading.")
    quant = str(body.get("quant") or "auto")
    fmt = str(body.get("format") or "sharded")
    if quant not in QUANT_CHOICES:
        raise RequestError("That model version is not one of the allowed choices.")
    if fmt not in FORMAT_CHOICES:
        raise RequestError("That file layout is not one of the allowed choices.")
    include_lora = body.get("include_lora", False)
    if include_lora not in (True, False):
        raise RequestError("The speed LoRA choice must be yes or no.")
    if quant == "lf-ternary" and fmt == "single":
        raise RequestError("Ternary only comes as a folder of parts, not as one file.")
    return {
        "quant": quant,
        "format": fmt,
        "include_lora": bool(include_lora),
        "license_accepted": True,
    }


def parse_resume_body(data: Any) -> dict[str, Any]:
    body = _as_dict(data)
    _reject_unknown(body, RESUME_KEYS)
    if body.get("license_accepted") is not True:
        raise RequestError("Accept the MAGI-2 license before downloading.")
    return {"license_accepted": True}


def parse_cancel_body(data: Any) -> dict[str, Any]:
    body = _as_dict(data)
    if body:
        raise RequestError("Cancel does not take any settings.")
    return {}


def parse_restart_body(data: Any) -> dict[str, Any]:
    body = _as_dict(data)
    if body:
        raise RequestError("Restart does not take any settings.")
    return {}
