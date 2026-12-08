"""NRCS soils client tests — mocked FeatureServer (row R005).

Response shape mirrors the live evidence ``fpac_query.json`` (Osceola AR
point -> one MUPolygon feature with muname/musym/mukey/areasymbol/... ).
"""

from __future__ import annotations

import pytest
from helpers import RequestCatcher, build_api, json_resp, refusing_responder
from scion_sdk.exceptions import ParameterError

pytestmark = pytest.mark.spec("CONN-AGFIELDS-MCP-R005")

FEATURES = {
    "features": [
        {
            "attributes": {
                "objectid": 1,
                "areasymbol": "TN157",
                "muname": "Water",
                "mukind": "Consociation",
                "musym": "60551",
                "nationalmusym": "60551",
                "mukey": 567324,
                "farmlndcl": "Not prime farmland",
                "nirrcapcl": "0",
                "farmlndbi": 0,
                "spatialver": "110605302",
            }
        }
    ]
}


def test_mapunit_at_point_returns_attributes():
    catcher = RequestCatcher(lambda request: json_resp(FEATURES))
    api = build_api(catcher)
    result = api.soils_mapunit_at_point(35.3034, -90.1094)
    params = catcher.params(0)
    assert params["geometry"] == "-90.1094,35.3034"
    assert params["geometryType"] == "esriGeometryPoint"
    assert params["spatialRel"] == "esriSpatialRelIntersects"
    assert "muname" in params["outFields"]
    assert result["count"] == 1
    assert result["map_units"][0]["muname"] == "Water"
    assert result["map_units"][0]["mukey"] == 567324
    assert "NRCS" in result["source"]


def test_mapunit_at_point_refuses_bad_coordinates_before_io():
    catcher = RequestCatcher(refusing_responder("soils point request escaped"))
    api = build_api(catcher)
    with pytest.raises(ParameterError):
        api.soils_mapunit_at_point(91.0, -90.0)
    assert catcher.count == 0


def test_bbox_query_is_bounded():
    def responder(request):
        params = dict(request.url.params)
        assert params["geometryType"] == "esriGeometryEnvelope"
        assert params["spatialRel"] == "esriSpatialRelEnvelopeIntersects"
        assert int(params["resultRecordCount"]) <= 2000
        return json_resp(FEATURES)

    catcher = RequestCatcher(responder)
    api = build_api(catcher)
    result = api.soils_mapunits_in_bbox(35.5, -90.3, 35.2, -89.9, max_features=5000)
    # Clamped to the observed service maximum.
    assert catcher.params(0)["resultRecordCount"] == "2000"
    assert result["max_features"] == 2000
    assert result["possibly_truncated"] is False

    small = build_api(lambda request: json_resp(FEATURES))
    result2 = small.soils_mapunits_in_bbox(35.5, -90.3, 35.2, -89.9, max_features=1)
    assert result2["possibly_truncated"] is True


def test_bbox_query_refuses_inverted_extent_before_io():
    catcher = RequestCatcher(refusing_responder("soils bbox request escaped"))
    api = build_api(catcher)
    with pytest.raises(ParameterError):
        api.soils_mapunits_in_bbox(35.0, -90.0, 36.0, -89.0)  # south > north
    assert catcher.count == 0
