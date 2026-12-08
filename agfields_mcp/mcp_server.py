"""Served MCP surface — thin tools, one per vendored client operation.

Stable documented identifiers (FR-007): each tool name equals its ``Api``
method name (domain-prefixed), so downstream rows and the catalog-parity
check bind exactly. Parameters carry pydantic ``Field`` descriptions; the
client is injected with ``Depends(get_client)``; synchronous client calls
run through ``run_blocking``. Every tool is read-only.

The served surface (21 tools) is documented in ``docs/usage.md``.
"""

from __future__ import annotations

from typing import Any

from fastmcp import FastMCP
from fastmcp.dependencies import Depends
from pydantic import Field
from scion_sdk.mcp.concurrency import run_blocking

from agfields_mcp.auth import get_client

READ_ONLY = {
    "readOnlyHint": True,
    "idempotentHint": True,
    "openWorldHint": True,
}


def register_nws_tools(mcp: FastMCP) -> None:
    """NWS weather: gridpoint chain, forecasts, stations, observations, alerts."""

    @mcp.tool(tags={"nws", "weather"}, annotations=READ_ONLY)
    async def nws_points_lookup(
        latitude: float = Field(description="WGS84 latitude, -90..90."),
        longitude: float = Field(description="WGS84 longitude, -180..180."),
        client=Depends(get_client),
    ) -> Any:
        """Resolve the NWS grid point for a coordinate: grid id (WFO), grid X/Y, and the forecast URLs the other NWS tools use. Keyless api.weather.gov."""
        return await run_blocking(
            client.nws_points_lookup, latitude=latitude, longitude=longitude
        )

    @mcp.tool(tags={"nws", "weather", "forecast"}, annotations=READ_ONLY)
    async def nws_forecast_daily(
        latitude: float = Field(description="WGS84 latitude, -90..90."),
        longitude: float = Field(description="WGS84 longitude, -180..180."),
        client=Depends(get_client),
    ) -> Any:
        """The NWS 7-day daily forecast periods for a coordinate (chains the points lookup; keyless)."""
        return await run_blocking(
            client.nws_forecast_daily, latitude=latitude, longitude=longitude
        )

    @mcp.tool(tags={"nws", "weather", "forecast"}, annotations=READ_ONLY)
    async def nws_forecast_hourly(
        latitude: float = Field(description="WGS84 latitude, -90..90."),
        longitude: float = Field(description="WGS84 longitude, -180..180."),
        client=Depends(get_client),
    ) -> Any:
        """The NWS hourly forecast periods for a coordinate (chains the points lookup; keyless)."""
        return await run_blocking(
            client.nws_forecast_hourly, latitude=latitude, longitude=longitude
        )

    @mcp.tool(tags={"nws", "stations"}, annotations=READ_ONLY)
    async def nws_stations_near(
        latitude: float = Field(description="WGS84 latitude, -90..90."),
        longitude: float = Field(description="WGS84 longitude, -180..180."),
        max_distance_km: float = Field(
            default=50.0, description="Search radius in km."
        ),
        limit: int = Field(
            default=25, description="Maximum stations returned, nearest first."
        ),
        client=Depends(get_client),
    ) -> Any:
        """Observation stations near a coordinate with great-circle distances (keyless)."""
        return await run_blocking(
            client.nws_stations_near,
            latitude=latitude,
            longitude=longitude,
            max_distance_km=max_distance_km,
            limit=limit,
        )

    @mcp.tool(tags={"nws", "observations"}, annotations=READ_ONLY)
    async def nws_observations_latest(
        station_id: str = Field(description="NWS station identifier, e.g. KMEM."),
        client=Depends(get_client),
    ) -> Any:
        """The latest observation report from one NWS station (keyless)."""
        return await run_blocking(client.nws_observations_latest, station_id=station_id)

    @mcp.tool(tags={"nws", "alerts"}, annotations=READ_ONLY)
    async def nws_alerts_active(
        area: str | None = Field(
            default=None, description="State or marine area code (e.g. AR)."
        ),
        zone: str | None = Field(
            default=None, description="NWS zone code, e.g. ARZ051 (county level)."
        ),
        point: tuple[float, float] | None = Field(
            default=None, description="(latitude, longitude) pair."
        ),
        client=Depends(get_client),
    ) -> Any:
        """Active NWS alerts for exactly one query kind: area, zone, or point (keyless)."""
        return await run_blocking(
            client.nws_alerts_active, area=area, zone=zone, point=point
        )


def register_nexrad_tools(mcp: FastMCP) -> None:
    """NEXRAD Level II archive: site catalog, day listing, AR2 scan index."""

    @mcp.tool(tags={"nexrad", "radar"}, annotations=READ_ONLY)
    async def nexrad_sites_near(
        latitude: float = Field(description="WGS84 latitude, -90..90."),
        longitude: float = Field(description="WGS84 longitude, -180..180."),
        max_distance_km: float = Field(
            default=200.0, description="Search radius in km."
        ),
        limit: int = Field(
            default=10, description="Maximum sites returned, nearest first."
        ),
        client=Depends(get_client),
    ) -> Any:
        """WSR-88D radar sites near a coordinate (the sites whose Level II scans the archive serves), nearest first."""
        return await run_blocking(
            client.nexrad_sites_near,
            latitude=latitude,
            longitude=longitude,
            max_distance_km=max_distance_km,
            limit=limit,
        )

    @mcp.tool(tags={"nexrad", "radar", "archive"}, annotations=READ_ONLY)
    async def nexrad_scans_for_day(
        site: str = Field(description="4-character WSR-88D identifier, e.g. KNQA."),
        date: str = Field(description="Archive day, YYYY-MM-DD (UTC)."),
        max_keys: int = Field(
            default=200, description="Maximum scan keys returned (page-bounded)."
        ),
        client=Depends(get_client),
    ) -> Any:
        """List one day's NEXRAD Level II archive scans for a site from the anonymous unidata archive, with sizes and the continuation token state."""
        return await run_blocking(
            client.nexrad_scans_for_day, site=site, date=date, max_keys=max_keys
        )

    @mcp.tool(tags={"nexrad", "radar", "archive", "index"}, annotations=READ_ONLY)
    async def nexrad_scan_index(
        scan_key: str = Field(
            description="Full archive object key from nexrad_scans_for_day (YYYY/MM/DD/SITE/SITE_YYYYMMDD_HHMMSS_V06)."
        ),
        client=Depends(get_client),
    ) -> Any:
        """Index one archive scan (bounded download): record census, collect-time range decoded from the AR2 volume header, elevation cuts, and moment-block inventory. Moment values are not decoded."""
        return await run_blocking(client.nexrad_scan_index, scan_key=scan_key)


def register_terrain_tools(mcp: FastMCP) -> None:
    """USGS 3DEP elevation and deterministic terrain derivatives."""

    @mcp.tool(tags={"terrain", "elevation", "3dep"}, annotations=READ_ONLY)
    async def terrain_elevation_point(
        latitude: float = Field(description="WGS84 latitude, -90..90."),
        longitude: float = Field(description="WGS84 longitude, -180..180."),
        units: str = Field(default="Meters", description="Meters or Feet."),
        client=Depends(get_client),
    ) -> Any:
        """Ground elevation at one coordinate from the USGS 3DEP Elevation Point Query Service (keyless), with the source raster id and resolution."""
        return await run_blocking(
            client.terrain_elevation_point,
            latitude=latitude,
            longitude=longitude,
            units=units,
        )

    @mcp.tool(tags={"terrain", "elevation", "3dep"}, annotations=READ_ONLY)
    async def terrain_elevation_profile(
        lat1: float = Field(description="Start latitude."),
        lon1: float = Field(description="Start longitude."),
        lat2: float = Field(description="End latitude."),
        lon2: float = Field(description="End longitude."),
        points: int = Field(
            default=61, description="Sample count (bounded before any request)."
        ),
        client=Depends(get_client),
    ) -> Any:
        """Elevation profile along a line: sampled 3DEP points plus deterministic gain/loss/slope statistics."""
        return await run_blocking(
            client.terrain_elevation_profile,
            lat1=lat1,
            lon1=lon1,
            lat2=lat2,
            lon2=lon2,
            points=points,
        )

    @mcp.tool(tags={"terrain", "slope", "3dep"}, annotations=READ_ONLY)
    async def terrain_slope_at_point(
        latitude: float = Field(description="WGS84 latitude, -90..90."),
        longitude: float = Field(description="WGS84 longitude, -180..180."),
        spacing_m: float = Field(
            default=30.0, description="Neighborhood arm spacing in meters."
        ),
        client=Depends(get_client),
    ) -> Any:
        """Slope percent, slope degrees, and downhill aspect at a coordinate from five sampled 3DEP points."""
        return await run_blocking(
            client.terrain_slope_at_point,
            latitude=latitude,
            longitude=longitude,
            spacing_m=spacing_m,
        )

    @mcp.tool(tags={"terrain", "grid", "3dep"}, annotations=READ_ONLY)
    async def terrain_grid_sample(
        north: float = Field(description="North edge latitude."),
        west: float = Field(description="West edge longitude."),
        south: float = Field(description="South edge latitude (must be <= north)."),
        east: float = Field(description="East edge longitude (must be >= west)."),
        spacing_m: float = Field(
            default=100.0, description="Grid spacing in meters (bounded cell count)."
        ),
        client=Depends(get_client),
    ) -> Any:
        """Sample a 3DEP elevation grid over a bounding box (refused if oversized or if any cell lacks coverage)."""
        return await run_blocking(
            client.terrain_grid_sample,
            north=north,
            west=west,
            south=south,
            east=east,
            spacing_m=spacing_m,
        )

    @mcp.tool(tags={"terrain", "flow", "3dep", "d8"}, annotations=READ_ONLY)
    async def terrain_flow_analysis(
        north: float = Field(description="North edge latitude."),
        west: float = Field(description="West edge longitude."),
        south: float = Field(description="South edge latitude."),
        east: float = Field(description="East edge longitude."),
        spacing_m: float = Field(default=100.0, description="Grid spacing in meters."),
        client=Depends(get_client),
    ) -> Any:
        """D8 flow directions, contributing-cell accumulation, and sink (pond candidate) detection over a sampled 3DEP grid — pure deterministic math."""
        return await run_blocking(
            client.terrain_flow_analysis,
            north=north,
            west=west,
            south=south,
            east=east,
            spacing_m=spacing_m,
        )

    @mcp.tool(tags={"terrain", "earthwork", "3dep"}, annotations=READ_ONLY)
    async def terrain_cut_fill_estimate(
        north: float = Field(description="North edge latitude."),
        west: float = Field(description="West edge longitude."),
        south: float = Field(description="South edge latitude."),
        east: float = Field(description="East edge longitude."),
        spacing_m: float = Field(default=100.0, description="Grid spacing in meters."),
        target_elevation_m: float = Field(
            default=0.0, description="Target grade elevation in meters."
        ),
        client=Depends(get_client),
    ) -> Any:
        """Cut and fill volumes (cubic meters) to grade a sampled 3DEP grid to a target surface — pure deterministic math."""
        return await run_blocking(
            client.terrain_cut_fill_estimate,
            north=north,
            west=west,
            south=south,
            east=east,
            spacing_m=spacing_m,
            target_elevation_m=target_elevation_m,
        )


def register_soils_tools(mcp: FastMCP) -> None:
    """NRCS SSURGO soil map units (official NRCS geodata platform, keyless)."""

    @mcp.tool(tags={"soils", "ssurgo"}, annotations=READ_ONLY)
    async def soils_mapunit_at_point(
        latitude: float = Field(description="WGS84 latitude, -90..90."),
        longitude: float = Field(description="WGS84 longitude, -180..180."),
        client=Depends(get_client),
    ) -> Any:
        """SSURGO soil map units intersecting a coordinate: symbol, name, kind, survey area, farmland and capability classification."""
        return await run_blocking(
            client.soils_mapunit_at_point, latitude=latitude, longitude=longitude
        )

    @mcp.tool(tags={"soils", "ssurgo"}, annotations=READ_ONLY)
    async def soils_mapunits_in_bbox(
        north: float = Field(description="North edge latitude."),
        west: float = Field(description="West edge longitude."),
        south: float = Field(description="South edge latitude."),
        east: float = Field(description="East edge longitude."),
        max_features: int = Field(
            default=500, description="Feature cap (service maximum is 2000)."
        ),
        client=Depends(get_client),
    ) -> Any:
        """SSURGO soil map units intersecting a bounding box, with an explicit truncation flag when the cap is reached."""
        return await run_blocking(
            client.soils_mapunits_in_bbox,
            north=north,
            west=west,
            south=south,
            east=east,
            max_features=max_features,
        )


def register_nass_tools(mcp: FastMCP) -> None:
    """USDA NASS QuickStats — the keyed domain (AGFIELDS_NASS_API_KEY, server-side)."""

    @mcp.tool(tags={"nass", "statistics"}, annotations=READ_ONLY)
    async def nass_param_values(
        param: str = Field(
            description="QuickStats parameter name, e.g. sector_desc or commodity_desc."
        ),
        client=Depends(get_client),
    ) -> Any:
        """Distinct values a QuickStats parameter can take. Requires the AGFIELDS_NASS_API_KEY environment reference (resolved server-side; never a tool argument)."""
        return await run_blocking(client.nass_param_values, param=param)

    @mcp.tool(tags={"nass", "statistics"}, annotations=READ_ONLY)
    async def nass_counts(
        commodity_desc: str | None = Field(
            default=None, description="Commodity, e.g. CORN."
        ),
        state_alpha: str | None = Field(
            default=None, description="Two-letter state code."
        ),
        year: int | None = Field(default=None, description="Exact year."),
        year_ge: int | None = Field(default=None, description="Years >= this value."),
        year_le: int | None = Field(default=None, description="Years <= this value."),
        statisticcat_desc: str | None = Field(
            default=None, description="Statistic category, e.g. YIELD."
        ),
        source_desc: str | None = Field(
            default=None, description="Source, e.g. CENSUS."
        ),
        client=Depends(get_client),
    ) -> Any:
        """QuickStats record counts matching filters (grouped as the service returns). Keyed like the other NASS tools."""
        filters = {
            "commodity_desc": commodity_desc,
            "state_alpha": state_alpha,
            "year": year,
            "year__GE": year_ge,
            "year__LE": year_le,
            "statisticcat_desc": statisticcat_desc,
            "source_desc": source_desc,
        }
        return await run_blocking(client.nass_counts, **filters)

    @mcp.tool(tags={"nass", "statistics"}, annotations=READ_ONLY)
    async def nass_quickstats(
        commodity_desc: str | None = Field(
            default=None, description="Commodity, e.g. CORN."
        ),
        state_alpha: str | None = Field(
            default=None, description="Two-letter state code."
        ),
        year: int | None = Field(default=None, description="Exact year."),
        year_ge: int | None = Field(default=None, description="Years >= this value."),
        year_le: int | None = Field(default=None, description="Years <= this value."),
        statisticcat_desc: str | None = Field(
            default=None, description="Statistic category, e.g. YIELD."
        ),
        unit_desc: str | None = Field(
            default=None, description="Unit, e.g. BU or MU ACRES."
        ),
        freq_desc: str | None = Field(
            default=None, description="Frequency, e.g. ANNUAL."
        ),
        source_desc: str | None = Field(
            default=None, description="Source, e.g. CENSUS."
        ),
        client=Depends(get_client),
    ) -> Any:
        """Published QuickStats records for filters (JSON, bounded by the service's 50,000-records-per-call cap). Keyed like the other NASS tools."""
        return await run_blocking(
            client.nass_quickstats,
            commodity_desc=commodity_desc,
            state_alpha=state_alpha,
            year=year,
            year_ge=year_ge,
            year_le=year_le,
            statisticcat_desc=statisticcat_desc,
            unit_desc=unit_desc,
            freq_desc=freq_desc,
            source_desc=source_desc,
        )


def register_system_tools(mcp: FastMCP) -> None:
    """Connector self-description."""

    @mcp.tool(tags={"system"}, annotations=READ_ONLY)
    async def system_health(client=Depends(get_client)) -> Any:
        """Connector liveness: service name and version."""
        return await run_blocking(client.system_health)
