"""Terrain client tests — mocked EPQS (row R003).

Response shape mirrors the live evidence ``epqs_pt.json``:
``{"location": {...}, "value": "59.310794830", "rasterId": 19215, "resolution": 1}``.
"""

from __future__ import annotations

import pytest
from helpers import RequestCatcher, build_api, json_resp, refusing_responder
from scion_sdk.exceptions import ApiError, ParameterError

from agfields_mcp import config

pytestmark = pytest.mark.spec("CONN-AGFIELDS-MCP-R003")


def _elevation(value: str | None):
    def responder(request):
        params = dict(request.url.params)
        assert params["units"] in ("Meters", "Feet")
        return json_resp(
            {
                "location": {
                    "x": float(params["x"]),
                    "y": float(params["y"]),
                    "spatialReference": {"wkid": 4326, "latestWkid": 4326},
                },
                "locationId": 0,
                "value": value,
                "rasterId": 19215,
                "resolution": 1,
            }
        )

    return responder


def test_elevation_point_parses_value():
    catcher = RequestCatcher(_elevation("59.310794830"))
    api = build_api(catcher)
    result = api.terrain_elevation_point(35.3034, -90.1094)
    assert catcher.count == 1
    assert catcher.params(0)["x"] == "-90.1094"
    assert catcher.params(0)["y"] == "35.3034"
    assert result["elevation"] == pytest.approx(59.310794830)
    assert result["units"] == "Meters"
    assert result["raster_id"] == 19215
    assert "3DEP" in result["source"]


def test_elevation_point_refuses_uncovered_point():
    api = build_api(_elevation(None))
    with pytest.raises(ApiError, match="coverage"):
        api.terrain_elevation_point(0.0, 0.0)


def test_elevation_point_refuses_bad_units_before_io():
    catcher = RequestCatcher(refusing_responder("bad-units request escaped"))
    api = build_api(catcher)
    with pytest.raises(ParameterError):
        api.terrain_elevation_point(35.0, -90.0, units="Furlongs")
    assert catcher.count == 0


def test_profile_is_bounded():
    catcher = RequestCatcher(_elevation("100.0"))
    api = build_api(catcher)
    result = api.terrain_elevation_profile(35.0, -90.0, 35.5, -89.5, points=5000)
    assert catcher.count <= config.PROFILE_MAX_POINTS
    assert catcher.count == config.PROFILE_MAX_POINTS
    assert result["stats"]["samples"] == config.PROFILE_MAX_POINTS
    assert result["stats"]["length_m"] > 0
    assert len(result["samples"]) == config.PROFILE_MAX_POINTS


def test_profile_refuses_fewer_than_two_points():
    catcher = RequestCatcher(refusing_responder("profile request escaped"))
    api = build_api(catcher)
    with pytest.raises(ParameterError):
        api.terrain_elevation_profile(35.0, -90.0, 35.5, -89.5, points=1)
    assert catcher.count == 0


def test_profile_surfaces_coverage_miss():
    values = iter(["100.0", None])
    catcher = RequestCatcher(lambda request: _elevation(next(values))(request))
    api = build_api(catcher)
    with pytest.raises(ApiError, match="coverage"):
        api.terrain_elevation_profile(35.0, -90.0, 35.5, -89.5, points=3)
    assert catcher.count >= 2


def test_slope_from_neighborhood():
    # Arm order the client uses: center, then N/S/E/W arms.
    values = iter(["100.0", "110.0", "90.0", "105.0", "95.0"])
    catcher = RequestCatcher(lambda request: _elevation(next(values))(request))
    api = build_api(catcher)
    result = api.terrain_slope_at_point(35.3, -90.1, spacing_m=30.0)
    assert catcher.count == 5
    assert result["slope_percent"] > 0
    assert 0.0 <= result["aspect_degrees"] < 360.0
    assert result["spacing_m"] == 30.0
    assert result["center_elevation_m"] == 100.0
