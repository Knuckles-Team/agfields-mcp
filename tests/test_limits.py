"""Transport limits (FR-013).

Every outbound request carries the configured contact user agent and a
timeout; every bounded tool refuses or clamps oversized requests before the
expensive I/O happens.
"""

from __future__ import annotations

import httpx
import pytest
from helpers import (
    RequestCatcher,
    build_api,
    json_resp,
    refusing_responder,
    s3_list_xml,
)
from scion_sdk.exceptions import RefusalError

from agfields_mcp import config
from agfields_mcp.auth import build_http_client

pytestmark = pytest.mark.spec("CONN-AGFIELDS-MCP-R013")


def test_user_agent_and_timeout():
    client = build_http_client()
    assert client.headers["User-Agent"] == config.USER_AGENT
    assert "agfields-mcp/0.1" in config.USER_AGENT
    assert "mailto:" in config.USER_AGENT  # contact address, per HTTP etiquette
    assert config.HTTP_TIMEOUT_SECONDS == 30.0
    assert client.timeout == httpx.Timeout(config.HTTP_TIMEOUT_SECONDS)
    assert client.timeout.connect == config.HTTP_TIMEOUT_SECONDS
    assert client.timeout.read == config.HTTP_TIMEOUT_SECONDS


def test_bounds_refused_before_io():
    # Profile: oversized sample counts clamp to the cap before sampling ends.
    catcher = RequestCatcher(lambda request: json_resp({"value": "100.0"}))
    api = build_api(catcher)
    api.terrain_elevation_profile(35.0, -90.0, 35.5, -89.5, points=5000)
    assert catcher.count == config.PROFILE_MAX_POINTS

    # Grid: an oversized extent refuses before any request.
    grid_catcher = RequestCatcher(refusing_responder("grid sampling escaped the bound"))
    grid_api = build_api(grid_catcher)
    with pytest.raises(RefusalError) as error:
        grid_api.terrain_grid_sample(36.0, -91.0, 35.0, -90.0, spacing_m=10.0)
    assert error.value.reason == "bound_exceeded"
    assert grid_catcher.count == 0

    # Soils: bbox feature counts clamp to the observed service maximum.
    soils_catcher = RequestCatcher(lambda request: json_resp({"features": []}))
    soils_api = build_api(soils_catcher)
    soils_api.soils_mapunits_in_bbox(35.5, -90.3, 35.2, -89.9, max_features=10_000)
    assert soils_catcher.params(0)["resultRecordCount"] == "2000"

    # Scan listing: max-keys clamps to the page cap.
    def list_responder(request):
        return httpx.Response(200, content=s3_list_xml([]))

    scan_catcher = RequestCatcher(list_responder)
    scan_api = build_api(scan_catcher)
    scan_api.nexrad_scans_for_day("KNQA", "2026-12-07", max_keys=10_000)
    assert scan_catcher.params(0)["max-keys"] == str(config.SCAN_LIST_MAX_KEYS)
