"""USGS 3DEP terrain client — keyless EPQS point service + deterministic
derivations from sampled elevations (FR-003, FR-004).

Sampling is bounded before any I/O: profiles cap at ``PROFILE_MAX_POINTS``
samples, grids cap at ``GRID_MAX_CELLS`` cells, and spacing must sit inside
``GRID_SPACING_M_BOUNDS``. All derivative math lives in
:mod:`agfields_mcp.terrain` (pure functions).
"""

from __future__ import annotations

import math
from typing import Any

from scion_sdk.exceptions import ApiError, ParameterError

from agfields_mcp import config, terrain
from agfields_mcp.api.api_client_base import ApiClientBase

_UNITS = {"Meters", "Feet"}
_METERS_PER_DEGREE_LAT = 111_320.0


def _check_latlon(latitude: float, longitude: float) -> tuple[float, float]:
    if not (-90.0 <= latitude <= 90.0):
        raise ParameterError(f"latitude {latitude} out of range")
    if not (-180.0 <= longitude <= 180.0):
        raise ParameterError(f"longitude {longitude} out of range")
    return latitude, longitude


class TerrainApi(ApiClientBase):
    """One method per served terrain tool (catalog parity, FR-011)."""

    def terrain_elevation_point(
        self, latitude: float, longitude: float, units: str = "Meters"
    ) -> dict[str, Any]:
        latitude, longitude = _check_latlon(latitude, longitude)
        if units not in _UNITS:
            raise ParameterError(f"units must be one of {sorted(_UNITS)}")
        data = self._get_json(
            f"{config.EPQS_BASE_URL}/v1/json",
            params={"x": longitude, "y": latitude, "units": units},
        )
        raw = data.get("value") if isinstance(data, dict) else None
        if raw in (None, ""):
            raise ApiError(
                f"no 3DEP coverage at {latitude},{longitude} (EPQS returned no value); "
                "the service refuses points outside its raster coverage"
            )
        return {
            "latitude": latitude,
            "longitude": longitude,
            "elevation": float(raw),
            "units": units,
            "raster_id": data.get("rasterId"),
            "resolution_m": data.get("resolution"),
            "source": "USGS 3DEP Elevation Point Query Service (The National Map)",
        }

    def _elevation_or_none(
        self, latitude: float, longitude: float, units: str
    ) -> float | None:
        try:
            return float(
                self.terrain_elevation_point(latitude, longitude, units)["elevation"]
            )
        except ApiError:
            return None

    def terrain_elevation_profile(
        self,
        lat1: float,
        lon1: float,
        lat2: float,
        lon2: float,
        points: int = 61,
        units: str = "Meters",
    ) -> dict[str, Any]:
        lat1, lon1 = _check_latlon(lat1, lon1)
        lat2, lon2 = _check_latlon(lat2, lon2)
        if points < 2:
            raise ParameterError("points must be >= 2")
        count = min(points, config.PROFILE_MAX_POINTS)  # bound before I/O (FR-013)
        distances: list[float] = []
        elevations: list[float] = []
        samples: list[dict[str, Any]] = []
        previous: tuple[float, float] | None = None
        for i in range(count):
            fraction = i / (count - 1)
            lat = lat1 + (lat2 - lat1) * fraction
            lon = lon1 + (lon2 - lon1) * fraction
            elevation = self._elevation_or_none(lat, lon, units)
            if previous is not None:
                distances.append(
                    distances[-1]
                    + terrain.haversine_m(previous[0], previous[1], lat, lon)
                )
            else:
                distances.append(0.0)
            previous = (lat, lon)
            if elevation is None:
                raise ApiError(
                    f"no 3DEP coverage at profile sample {i} ({lat:.5f},{lon:.5f})"
                )
            elevations.append(elevation)
            samples.append(
                {"distance_m": round(distances[-1], 2), "elevation": elevation}
            )
        stats = terrain.profile_stats(distances, elevations)
        return {"units": units, "stats": stats, "samples": samples}

    def terrain_slope_at_point(
        self, latitude: float, longitude: float, spacing_m: float = 30.0
    ) -> dict[str, Any]:
        latitude, longitude = _check_latlon(latitude, longitude)
        terrain.check_spacing(spacing_m, config.GRID_SPACING_M_BOUNDS)
        center = self._elevation_or_none(latitude, longitude, "Meters")
        if center is None:
            raise ApiError(f"no 3DEP coverage at {latitude},{longitude}")
        d_lat = spacing_m / _METERS_PER_DEGREE_LAT
        d_lon = spacing_m / (
            _METERS_PER_DEGREE_LAT * max(math.cos(math.radians(latitude)), 1e-6)
        )
        arms = {
            "north": self._elevation_or_none(latitude + d_lat, longitude, "Meters"),
            "south": self._elevation_or_none(latitude - d_lat, longitude, "Meters"),
            "east": self._elevation_or_none(latitude, longitude + d_lon, "Meters"),
            "west": self._elevation_or_none(latitude, longitude - d_lon, "Meters"),
        }
        missing = [name for name, value in arms.items() if value is None]
        if missing:
            raise ApiError(f"no 3DEP coverage for slope neighborhood arms: {missing}")
        result = terrain.neighborhood_slope(
            center, arms["north"], arms["south"], arms["east"], arms["west"], spacing_m
        )  # type: ignore[arg-type]
        result["spacing_m"] = spacing_m
        result["latitude"] = latitude
        result["longitude"] = longitude
        result["source"] = "USGS 3DEP Elevation Point Query Service (The National Map)"
        return result

    def _check_extent(
        self, north: float, west: float, south: float, east: float, spacing_m: float
    ) -> tuple[int, int]:
        if not (-90.0 <= north <= 90.0 and -90.0 <= south <= 90.0):
            raise ParameterError("bbox latitudes out of range")
        if not (-180.0 <= west <= 180.0 and -180.0 <= east <= 180.0):
            raise ParameterError("bbox longitudes out of range")
        if south > north or east < west:
            raise ParameterError("bbox must satisfy south <= north and west <= east")
        terrain.check_spacing(spacing_m, config.GRID_SPACING_M_BOUNDS)
        rows = max(
            2, int(math.ceil((north - south) * _METERS_PER_DEGREE_LAT / spacing_m)) + 1
        )
        mid_lat = math.cos(math.radians((north + south) / 2))
        cols = max(
            2,
            int(math.ceil((east - west) * _METERS_PER_DEGREE_LAT * mid_lat / spacing_m))
            + 1,
        )
        terrain.check_grid(rows, cols, config.GRID_MAX_CELLS)
        return rows, cols

    def terrain_grid_sample(
        self,
        north: float,
        west: float,
        south: float,
        east: float,
        spacing_m: float = 100.0,
        units: str = "Meters",
    ) -> dict[str, Any]:
        rows, cols = self._check_extent(north, west, south, east, spacing_m)
        if units not in _UNITS:
            raise ParameterError(f"units must be one of {sorted(_UNITS)}")
        d_lat = (north - south) / (rows - 1)
        d_lon = (east - west) / (cols - 1)
        grid: list[list[float]] = []
        missing = 0
        for r in range(rows):
            row: list[float] = []
            lat = north - d_lat * r
            for c in range(cols):
                lon = west + d_lon * c
                elevation = self._elevation_or_none(lat, lon, units)
                if elevation is None:
                    missing += 1
                    row.append(float("nan"))
                else:
                    row.append(elevation)
            grid.append(row)
        if missing:
            raise ApiError(
                f"{missing} of {rows * cols} grid cells have no 3DEP coverage; "
                "the grid is refused rather than returned partially"
            )
        return {
            "grid": grid,
            "units": units,
            "spacing_m": spacing_m,
            "rows": rows,
            "cols": cols,
            "north": north,
            "west": west,
            "south": south,
            "east": east,
            "source": "USGS 3DEP Elevation Point Query Service (The National Map)",
        }

    def terrain_flow_analysis(
        self,
        north: float,
        west: float,
        south: float,
        east: float,
        spacing_m: float = 100.0,
    ) -> dict[str, Any]:
        sampled = self.terrain_grid_sample(north, west, south, east, spacing_m)
        result = terrain.flow_analysis(sampled["grid"])  # type: ignore[arg-type]
        return {
            **result.as_dict(),
            "spacing_m": spacing_m,
            "cells": sampled["rows"] * sampled["cols"],
            "source": sampled["source"],
        }

    def terrain_cut_fill_estimate(
        self,
        north: float,
        west: float,
        south: float,
        east: float,
        spacing_m: float = 100.0,
        target_elevation_m: float = 0.0,
    ) -> dict[str, Any]:
        sampled = self.terrain_grid_sample(north, west, south, east, spacing_m)
        volumes = terrain.cut_fill(sampled["grid"], target_elevation_m, spacing_m)  # type: ignore[arg-type]
        return {
            **volumes,
            "target_elevation_m": target_elevation_m,
            "cell_size_note": "prism volumes use the nominal grid spacing as cell size",
            "spacing_m": spacing_m,
            "source": sampled["source"],
        }
