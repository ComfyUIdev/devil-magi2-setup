from __future__ import annotations

import pytest

from backend.security import (
    RequestError,
    check_mutating_headers,
    parse_cancel_body,
    parse_download_body,
    parse_install_body,
    parse_resume_body,
)


class Headers(dict):
    def get(self, key, default=None):
        for existing, value in self.items():
            if existing.lower() == str(key).lower():
                return value
        return default


def _ok_headers(**extra):
    data = {
        "X-Devil-MAGI2-Setup": "1",
        "Content-Type": "application/json",
        "Origin": "http://127.0.0.1:8188",
    }
    data.update(extra)
    return Headers(data)


def test_mutating_route_needs_header_and_json():
    with pytest.raises(RequestError, match="header"):
        check_mutating_headers(Headers({"Content-Type": "application/json"}), "127.0.0.1:8188")
    with pytest.raises(RequestError, match="JSON"):
        check_mutating_headers(
            Headers({"X-Devil-MAGI2-Setup": "1", "Content-Type": "text/plain"}),
            "127.0.0.1:8188",
        )


def test_cross_site_origin_is_blocked():
    with pytest.raises(RequestError, match="Cross-site"):
        check_mutating_headers(
            _ok_headers(Origin="https://evil.example"),
            "127.0.0.1:8188",
        )


def test_same_origin_is_allowed():
    check_mutating_headers(_ok_headers(), "127.0.0.1:8188")


def test_download_accepts_only_fixed_choices():
    parsed = parse_download_body(
        {"quant": "qtip2", "format": "sharded", "include_lora": True, "license_accepted": True}
    )
    assert parsed["quant"] == "qtip2"
    with pytest.raises(RequestError):
        parse_download_body(
            {
                "quant": "qtip2",
                "format": "sharded",
                "include_lora": False,
                "license_accepted": True,
                "url": "https://evil.example/model",
            }
        )
    with pytest.raises(RequestError, match="license"):
        parse_download_body({"quant": "auto", "format": "sharded", "license_accepted": False})
    with pytest.raises(RequestError):
        parse_download_body(
            {"quant": "qtip2", "format": "sharded", "include_lora": False, "license_accepted": True, "path": "/tmp"}
        )


def test_ternary_cannot_be_single_file():
    with pytest.raises(RequestError, match="Ternary"):
        parse_download_body(
            {"quant": "lf-ternary", "format": "single", "include_lora": False, "license_accepted": True}
        )


def test_install_needs_confirm_and_resume_needs_license():
    with pytest.raises(RequestError, match="Confirm"):
        parse_install_body({"confirm": False})
    parse_install_body({"confirm": True})
    with pytest.raises(RequestError):
        parse_install_body({"confirm": True, "url": "https://evil.example/pack.git"})
    with pytest.raises(RequestError, match="license"):
        parse_resume_body({})
    parse_resume_body({"license_accepted": True})
    parse_cancel_body({})
    with pytest.raises(RequestError):
        parse_cancel_body({"cmd": "rm -rf /"})
    from backend.security import parse_restart_body

    parse_restart_body({})
    with pytest.raises(RequestError):
        parse_restart_body({"path": "/tmp"})
