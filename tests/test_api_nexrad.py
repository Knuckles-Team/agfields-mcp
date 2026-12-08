"""NEXRAD archive client tests — mocked S3 + synthetic AR2 (row R002)."""

from __future__ import annotations

import hashlib

import httpx
import pytest
from helpers import (
    RequestCatcher,
    build_api,
    build_ar2_file,
    bytes_resp,
    fixed_record,
    json_resp,
    msg31_record,
    refusing_responder,
    s3_list_xml,
)
from scion_sdk.exceptions import ApiError, ParameterError

from agfields_mcp import config

pytestmark = pytest.mark.spec("CONN-AGFIELDS-MCP-R002")

SCAN_KEY = "2026/12/07/KNQA/KNQA20261207_000225_V06"


def _records() -> bytes:
    return b"".join(
        [
            fixed_record(5),
            msg31_record(145_864, 20_795, 1, 309.25, 0.4, {"REF": (1832, 2125, 250)}),
            fixed_record(0),
        ]
    )


def test_scans_for_day_lists_prefix():
    def responder(request):
        params = dict(request.url.params)
        assert params["list-type"] == "2"
        assert params["prefix"] == "2026/12/07/KNQA/"
        return bytes_resp(
            s3_list_xml(
                [
                    ("2026/12/07/KNQA/KNQA20261207_000225_V06", 6_149_925),
                    ("2026/12/07/KNQA/KNQA20261207_000005_V06", 6_100_000),
                ],
                prefix="2026/12/07/KNQA/",
            )
        )

    catcher = RequestCatcher(responder)
    api = build_api(catcher)
    result = api.nexrad_scans_for_day("KNQA", "2026-12-07")
    assert catcher.count == 1
    assert result["count"] == 2
    assert result["scans"][0]["key"].endswith("KNQA20261207_000225_V06")
    assert result["scans"][0]["size_bytes"] == 6_149_925
    assert result["truncated"] is False
    assert result["prefix"] == "2026/12/07/KNQA/"


def test_scans_for_day_paginates_with_continuation_token():
    calls = {"n": 0}

    def responder(request):
        calls["n"] += 1
        params = dict(request.url.params)
        if calls["n"] == 1:
            assert "continuation-token" not in params
            return bytes_resp(
                s3_list_xml(
                    [("2026/12/07/KNQA/KNQA20261207_000005_V06", 6_100_000)],
                    prefix="2026/12/07/KNQA/",
                    truncated=True,
                    token="TOKEN1",  # sanitizer:ignore - synthetic S3 continuation-token, not a credential
                )
            )
        assert params.get("continuation-token") == "TOKEN1"
        return bytes_resp(
            s3_list_xml(
                [("2026/12/07/KNQA/KNQA20261207_000225_V06", 6_149_925)],
                prefix="2026/12/07/KNQA/",
            )
        )

    api = build_api(RequestCatcher(responder))
    # max_keys=3 keeps the loop paging after a short-but-truncated first page
    # and leaves the final result untruncated (2 scans < the 3-key cap).
    result = api.nexrad_scans_for_day("KNQA", "2026-12-07", max_keys=3)
    assert calls["n"] == 2
    assert result["count"] == 2
    assert result["truncated"] is False


def test_scans_for_day_refuses_bad_inputs_before_io():
    catcher = RequestCatcher(refusing_responder("listing request escaped"))
    api = build_api(catcher)
    with pytest.raises(ParameterError):
        api.nexrad_scans_for_day("BAD", "2026-12-07")
    with pytest.raises(ParameterError):
        api.nexrad_scans_for_day("KNQA", "2026-13-45")
    assert catcher.count == 0


def test_scan_index_on_synthetic_ar2():
    data = build_ar2_file(_records())

    def responder(request):
        assert str(request.url).endswith(SCAN_KEY)
        return bytes_resp(data)

    catcher = RequestCatcher(responder)
    api = build_api(catcher)
    result = api.nexrad_scan_index(SCAN_KEY)
    assert catcher.count == 1
    assert result["site"] == "KNQA"
    assert result["radials"] == 1
    assert result["moments"]["REF"]["ngates"] == 1832
    assert result["source"]["bytes"] == len(data)
    assert result["source"]["sha256"] == hashlib.sha256(data).hexdigest()


def test_scan_index_refuses_malformed_keys_before_io():
    catcher = RequestCatcher(refusing_responder("index download escaped"))
    api = build_api(catcher)
    for bad in (
        "../etc/passwd",
        "2026/12/07/KNQA/KMEM20261207_000225_V06",
        "KNQA20261207",
    ):
        with pytest.raises(ParameterError):
            api.nexrad_scan_index(bad)
    assert catcher.count == 0


def test_scan_index_refuses_oversized_download():
    data = build_ar2_file(_records())

    def responder(request):
        response = httpx.Response(200, content=data)
        response.headers["Content-Length"] = str(config.SCAN_MAX_BYTES + 1000)
        return response

    api = build_api(responder)
    with pytest.raises(ApiError, match="bound"):
        api.nexrad_scan_index(SCAN_KEY, max_bytes=config.SCAN_MAX_BYTES)


def test_sites_near_filters_wsr88d_and_sorts():
    payload = {
        "features": [
            {
                "geometry": {"coordinates": [-90.25, 35.42]},
                "properties": {
                    "id": "KAWM",
                    "name": "Osceola",
                    "stationType": "WSR-88D",
                },
            },
            {
                "geometry": {"coordinates": [-74.27, 40.59]},
                "properties": {"id": "TEWR", "name": "Newark", "stationType": "TDWR"},
            },
            {
                "geometry": {"coordinates": [-90.0, 35.1]},
                "properties": {
                    "id": "KMEM",
                    "name": "Memphis",
                    "stationType": "WSR-88D",
                },
            },
        ]
    }
    api = build_api(lambda request: json_resp(payload))
    result = api.nexrad_sites_near(35.3034, -90.1094, max_distance_km=100.0)
    sites = result["sites"]
    assert [s["site"] for s in sites] == [
        "KAWM",
        "KMEM",
    ]  # TDWR excluded, sorted by distance
    assert sites[0]["distance_km"] < sites[1]["distance_km"]
    assert config.SITE_MAX_DISTANCE_KM == 500.0
