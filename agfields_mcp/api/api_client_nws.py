"""NWS (api.weather.gov) vendored client — keyless public weather API.

Chains ``/points/{lat},{lon}`` to gridpoint endpoints via the returned
properties (gridId/gridX/gridY + forecast URLs); no redirect following is
needed because ``/points/.../stations`` 301s to the gridpoint stations route
(verified during discovery, see ``.discovery/DISCOVERY-EVIDENCE.md``).
"""

from __future__ import annotations

import re
from typing import Any

from scion_sdk.exceptions import ParameterError

from agfields_mcp import config, terrain
from agfields_mcp.api.api_client_base import ApiClientBase

_STATION_ID = re.compile(r"^[A-Za-z0-9-]{3,12}$")


def _check_latlon(latitude: float, longitude: float) -> tuple[float, float]:
    if not (-90.0 <= latitude <= 90.0):
        raise ParameterError(f"latitude {latitude} out of range")
    if not (-180.0 <= longitude <= 180.0):
        raise ParameterError(f"longitude {longitude} out of range")
    return latitude, longitude


class NwsApi(ApiClientBase):
    """One method per served NWS tool (FR-001 catalog parity)."""

    def nws_points_lookup(self, latitude: float, longitude: float) -> dict[str, Any]:
        latitude, longitude = _check_latlon(latitude, longitude)
        return self._get_json(f"{config.NWS_BASE_URL}/points/{latitude},{longitude}")

    def _gridpoint(self, latitude: float, longitude: float) -> dict[str, Any]:
        _check_latlon(latitude, longitude)
        properties = self.nws_points_lookup(latitude, longitude).get("properties") or {}
        wfo, grid_x, grid_y = (
            properties.get("gridId"),
            properties.get("gridX"),
            properties.get("gridY"),
        )
        if not wfo or grid_x is None or grid_y is None:
            raise ParameterError(
                f"point {latitude},{longitude} has no NWS grid assignment (properties lack gridId/gridX/gridY)"
            )
        return {
            "wfo": wfo,
            "x": grid_x,
            "y": grid_y,
            "forecast": properties.get("forecast"),
            "forecast_hourly": properties.get("forecastHourly"),
        }

    def nws_forecast_daily(self, latitude: float, longitude: float) -> dict[str, Any]:
        gridpoint = self._gridpoint(latitude, longitude)
        url = gridpoint["forecast"]
        if not url:
            raise ParameterError(
                "points response carries no forecast URL for this location"
            )
        return self._get_json(url)

    def nws_forecast_hourly(self, latitude: float, longitude: float) -> dict[str, Any]:
        gridpoint = self._gridpoint(latitude, longitude)
        url = gridpoint["forecast_hourly"]
        if not url:
            raise ParameterError(
                "points response carries no hourly forecast URL for this location"
            )
        return self._get_json(url)

    def nws_stations_near(
        self,
        latitude: float,
        longitude: float,
        max_distance_km: float = 50.0,
        limit: int = 25,
    ) -> dict[str, Any]:
        if max_distance_km <= 0:
            raise ParameterError("max_distance_km must be positive")
        gridpoint = self._gridpoint(latitude, longitude)
        url = f"{config.NWS_BASE_URL}/gridpoints/{gridpoint['wfo']}/{gridpoint['x']},{gridpoint['y']}/stations"
        features = (self._get_json(url) or {}).get("features") or []
        stations: list[dict[str, Any]] = []
        for feature in features:
            coords = (feature.get("geometry") or {}).get("coordinates")
            props = feature.get("properties") or {}
            if not coords or len(coords) < 2:
                continue
            lon, lat = float(coords[0]), float(coords[1])
            distance_km = terrain.haversine_m(latitude, longitude, lat, lon) / 1000.0
            if distance_km > max_distance_km:
                continue
            stations.append(
                {
                    "station_id": props.get("stationIdentifier"),
                    "name": props.get("name"),
                    "distance_km": round(distance_km, 2),
                    "latitude": lat,
                    "longitude": lon,
                }
            )
        stations.sort(key=lambda s: (s["distance_km"], str(s["station_id"])))
        return {
            "gridpoint": {
                "wfo": gridpoint["wfo"],
                "x": gridpoint["x"],
                "y": gridpoint["y"],
            },
            "count": min(len(stations), limit),
            "stations": stations[: max(0, limit)],
        }

    def nws_observations_latest(self, station_id: str) -> dict[str, Any]:
        if not _STATION_ID.match(station_id or ""):
            raise ParameterError(
                f"station id {station_id!r} is not a plausible NWS station identifier"
            )
        return self._get_json(
            f"{config.NWS_BASE_URL}/stations/{station_id}/observations/latest"
        )

    def nws_alerts_active(
        self,
        area: str | None = None,
        zone: str | None = None,
        point: tuple[float, float] | None = None,
    ) -> dict[str, Any]:
        kinds = sum(1 for value in (area, zone, point) if value)
        if kinds != 1:
            raise ParameterError(
                "alerts_active requires exactly one of area, zone, or point"
            )
        params: dict[str, Any] = {}
        if area:
            params["area"] = area
        elif zone:
            params["zone"] = zone
        else:
            lat, lon = _check_latlon(*point)  # type: ignore[misc]
            params["point"] = f"{lat},{lon}"
        return self._get_json(f"{config.NWS_BASE_URL}/alerts/active", params=params)
