"""Offline-by-construction evidence (FR-010, SC-002).

Two guarantees, both checked here:

1. Every domain call in the suite travels the *injected* transport — the
   representative call of each domain records through the catcher, and the
   injected client is a ``httpx.MockTransport``.
2. No package module outside the auth factory constructs its own HTTP
   client (AST scan): the vendored clients only ever talk through
   ``self._client``, so the injected transport is the only path.
"""

from __future__ import annotations

import ast
import pathlib

import httpx
import pytest
from helpers import RequestCatcher, build_api, json_resp

from agfields_mcp import config

pytestmark = pytest.mark.spec("CONN-AGFIELDS-MCP-R010")

PACKAGE_DIR = pathlib.Path(__file__).resolve().parent.parent / "agfields_mcp"

NWS_POINTS = {"properties": {"gridId": "MEG", "gridX": 40, "gridY": 74}}

S3_EMPTY_LIST = (
    b'<?xml version="1.0" encoding="UTF-8"?>'
    b'<ListBucketResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/">'
    b"<KeyCount>0</KeyCount><IsTruncated>false</IsTruncated>"
    b"</ListBucketResult>"
)


def _httpx_constructs(path: pathlib.Path) -> list[str]:
    """Every ``httpx.<Name>(...)`` construction site in one module."""
    tree = ast.parse(path.read_text(), filename=str(path))
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func = node.func
            if (
                isinstance(func, ast.Attribute)
                and isinstance(func.value, ast.Name)
                and func.value.id == "httpx"
            ):
                found.append(func.attr)
    return found


def test_clients_use_injected_transport(monkeypatch):
    monkeypatch.setenv(config.NASS_API_KEY_SETTING, "TESTKEY")

    # Representative call per domain, each through the mocked transport.
    nws_catcher = RequestCatcher(lambda request: json_resp(NWS_POINTS))
    nws = build_api(nws_catcher)
    assert nws.nws_points_lookup(35.0, -90.0)["properties"]["gridId"] == "MEG"
    assert nws_catcher.count == 1

    nexrad_catcher = RequestCatcher(
        lambda request: httpx.Response(200, content=S3_EMPTY_LIST)
    )
    nexrad = build_api(nexrad_catcher)
    assert nexrad.nexrad_scans_for_day("KNQA", "2026-12-07")["count"] == 0
    assert nexrad_catcher.count == 1

    terrain_catcher = RequestCatcher(lambda request: json_resp({"value": "100.0"}))
    terrain = build_api(terrain_catcher)
    assert terrain.terrain_elevation_point(35.0, -90.0)["elevation"] == 100.0
    assert terrain_catcher.count == 1

    soils_catcher = RequestCatcher(lambda request: json_resp({"features": []}))
    soils = build_api(soils_catcher)
    assert soils.soils_mapunit_at_point(35.0, -90.0)["count"] == 0
    assert soils_catcher.count == 1

    nass_catcher = RequestCatcher(lambda request: json_resp({"data": []}))
    nass = build_api(nass_catcher)
    assert nass.nass_quickstats(commodity_desc="CORN")["count"] == 0
    assert nass_catcher.count == 1

    # system_health does no I/O at all.
    def _no_io(request):
        raise AssertionError("system_health reached I/O")

    system_catcher = RequestCatcher(_no_io)
    system = build_api(system_catcher)
    assert system.system_health()["status"] == "ok"
    assert system_catcher.count == 0

    # Every injected client is the mocked transport (httpx keeps it private).
    for api in (nws, nexrad, terrain, soils, nass, system):
        assert isinstance(getattr(api._client, "_transport", None), httpx.MockTransport)


def test_no_http_client_construction_outside_auth():
    for path in sorted(PACKAGE_DIR.rglob("*.py")):
        constructs = _httpx_constructs(path)
        relative = path.relative_to(PACKAGE_DIR)
        if str(relative) == "auth.py":
            assert "Client" in constructs, (
                "the auth factory must build the shared client"
            )
        else:
            assert not constructs, (
                f"{relative} constructs an HTTP client outside auth.build_http_client"
            )
