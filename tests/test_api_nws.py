"""NWS client tests — mocked api.weather.gov (row R001).

Shapes mirror the live discovery evidence (Osceola AR point: gridId MEG,
gridX 40, gridY 74; stations KAWM/KMEM/KUTA).
"""

from __future__ import annotations

import pytest
from helpers import (
    NWS_POINTS,
    NWS_STATIONS,
    RequestCatcher,
    build_api,
    json_resp,
    refusing_responder,
)
from scion_sdk.exceptions import ParameterError

pytestmark = pytest.mark.spec("CONN-AGFIELDS-MCP-R001")


def _router(routes: dict[str, object]):
    def responder(request):
        url = str(request.url)
        for prefix, payload in routes.items():
            if url.startswith(prefix) or prefix in url:
                return json_resp(payload if isinstance(payload, dict) else payload)
        raise AssertionError(f"unrouted request: {url}")

    return responder


def test_points_lookup_chains_gridpoint():
    routes = {
        "api.weather.gov/points/35.3034,-90.1094": NWS_POINTS,
        "api.weather.gov/gridpoints/MEG/40,74/forecast": {
            "periods": [{"name": "Today"}]
        },
    }
    catcher = RequestCatcher(_router(routes))
    api = build_api(catcher)
    forecast = api.nws_forecast_daily(35.3034, -90.1094)
    assert catcher.count == 2
    assert catcher.url(0).endswith("/points/35.3034,-90.1094")
    assert catcher.url(1) == "https://api.weather.gov/gridpoints/MEG/40,74/forecast"
    assert forecast == {"periods": [{"name": "Today"}]}


def test_forecast_uses_points_urls():
    routes = {
        "api.weather.gov/points/": NWS_POINTS,
        "forecast/hourly": {"periods": [{"number": 1}]},
        "forecast": {"periods": [{"number": 1}]},
    }
    catcher = RequestCatcher(_router(routes))
    api = build_api(catcher)
    api.nws_forecast_hourly(35.3034, -90.1094)
    hourly_url = catcher.url(catcher.count - 1)
    assert hourly_url.endswith("/gridpoints/MEG/40,74/forecast/hourly")


def test_points_lookup_refuses_bad_coordinates_before_io():
    catcher = RequestCatcher(refusing_responder("bad-coords request escaped"))
    api = build_api(catcher)
    with pytest.raises(ParameterError):
        api.nws_points_lookup(95.0, -90.0)
    with pytest.raises(ParameterError):
        api.nws_points_lookup(35.0, -200.0)
    assert catcher.count == 0


def test_stations_near_filters_by_distance():
    def responder(request):
        url = str(request.url)
        if "/points/" in url:
            return json_resp(NWS_POINTS)
        return json_resp(NWS_STATIONS)

    catcher = RequestCatcher(responder)
    api = build_api(catcher)
    result = api.nws_stations_near(35.3034, -90.1094, max_distance_km=50.0)
    ids = [s["station_id"] for s in result["stations"]]
    assert ids == ["KAWM", "KMEM"]  # KUTA (~78 km) filtered out
    assert result["stations"][0]["distance_km"] < result["stations"][1]["distance_km"]
    assert result["gridpoint"] == {"wfo": "MEG", "x": 40, "y": 74}


def test_stations_near_refuses_nonpositive_radius():
    catcher = RequestCatcher(refusing_responder("radius request escaped"))
    api = build_api(catcher)
    with pytest.raises(ParameterError):
        api.nws_stations_near(35.0, -90.0, max_distance_km=0.0)
    assert catcher.count == 0


def test_observations_latest_validates_station_id():
    catcher = RequestCatcher(
        lambda request: json_resp({"properties": {"tempdir": "8"}})
    )
    api = build_api(catcher)
    result = api.nws_observations_latest("KMEM")
    assert catcher.url(0).endswith("/stations/KMEM/observations/latest")
    assert result["properties"]["tempdir"] == "8"
    with pytest.raises(ParameterError):
        api.nws_observations_latest("not a station!")


def test_alerts_query_kinds():
    catcher = RequestCatcher(lambda request: json_resp({"features": []}))
    api = build_api(catcher)

    api.nws_alerts_active(area="AR")
    assert catcher.params(0)["area"] == "AR"

    api.nws_alerts_active(zone="ARZ051")
    assert catcher.params(1)["zone"] == "ARZ051"

    api.nws_alerts_active(point=(35.3034, -90.1094))
    assert catcher.params(2)["point"] == "35.3034,-90.1094"

    with pytest.raises(ParameterError):
        api.nws_alerts_active(area="AR", zone="ARZ051")  # two kinds
    with pytest.raises(ParameterError):
        api.nws_alerts_active()  # no kind
    assert catcher.count == 3  # refusals happen before I/O
