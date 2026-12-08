"""NRCS soils client — SSURGO map units from the official NRCS geodata
platform (``soils/cg_soils`` MUPolygon layer), keyless (FR-005).

The retired ``rest.nrcs.usda.gov`` host no longer resolves; community
ArcGIS Online mirrors were probed and rejected (county-clipped extents, empty
queries at test points). Evidence: ``.discovery/DISCOVERY-EVIDENCE.md``.
"""

from __future__ import annotations

from typing import Any

from scion_sdk.exceptions import ParameterError

from agfields_mcp import config
from agfields_mcp.api.api_client_base import ApiClientBase

#: Published SSURGO map-unit attributes worth serving (service exposes 14).
OUT_FIELDS = (
    "objectid,areasymbol,muname,mukind,musym,nationalmusym,mukey,"
    "farmlndcl,nirrcapcl,farmlndbi,spatialver"
)
_SERVICE_MAX_RECORDS = 2000  # observed maxRecordCount on the MUPolygon layer
_SOURCE = "USDA NRCS SSURGO via the NRCS geodata platform (soils/cg_soils MUPolygon)"


def _check_latlon(latitude: float, longitude: float) -> tuple[float, float]:
    if not (-90.0 <= latitude <= 90.0):
        raise ParameterError(f"latitude {latitude} out of range")
    if not (-180.0 <= longitude <= 180.0):
        raise ParameterError(f"longitude {longitude} out of range")
    return latitude, longitude


class SoilsApi(ApiClientBase):
    """One method per served soils tool (catalog parity, FR-011)."""

    def soils_mapunit_at_point(
        self, latitude: float, longitude: float
    ) -> dict[str, Any]:
        latitude, longitude = _check_latlon(latitude, longitude)
        params = {
            "geometry": f"{longitude},{latitude}",
            "geometryType": "esriGeometryPoint",
            "spatialRel": "esriSpatialRelIntersects",
            "outFields": OUT_FIELDS,
            "returnGeometry": "false",
            "f": "json",
        }
        data = self._get_json(f"{config.SOILS_SERVICE_URL}/0/query", params=params)
        features = (data or {}).get("features") or []
        return {
            "count": len(features),
            "map_units": [f.get("attributes") or {} for f in features],
            "source": _SOURCE,
        }

    def soils_mapunits_in_bbox(
        self,
        north: float,
        west: float,
        south: float,
        east: float,
        max_features: int = config.SOILS_MAX_FEATURES,
    ) -> dict[str, Any]:
        if not (-90.0 <= south <= 90.0 and -90.0 <= north <= 90.0):
            raise ParameterError("bbox latitudes out of range")
        if not (-180.0 <= west <= 180.0 and -180.0 <= east <= 180.0):
            raise ParameterError("bbox longitudes out of range")
        if south > north or east < west:
            raise ParameterError("bbox must satisfy south <= north and west <= east")
        max_features = max(1, min(max_features, _SERVICE_MAX_RECORDS))
        params = {
            "geometry": f"{west},{south},{east},{north}",
            "geometryType": "esriGeometryEnvelope",
            "spatialRel": "esriSpatialRelEnvelopeIntersects",
            "outFields": OUT_FIELDS,
            "returnGeometry": "false",
            "resultRecordCount": max_features,
            "resultOffset": 0,
            "f": "json",
        }
        data = self._get_json(f"{config.SOILS_SERVICE_URL}/0/query", params=params)
        features = (data or {}).get("features") or []
        return {
            "count": len(features),
            "map_units": [f.get("attributes") or {} for f in features],
            "possibly_truncated": len(features) >= max_features,
            "max_features": max_features,
            "source": _SOURCE,
        }
