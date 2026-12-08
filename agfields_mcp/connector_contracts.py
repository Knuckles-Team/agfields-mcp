"""Tool-use contracts, surface links, data locations, and business roles of
agfields-mcp.

The SDK serves this declaration as the connector's surface ontology and checks
it against the served tools, prompts, and skills (SCION-CONNECTOR-CONTROL-R916).

V1 declares the one record set the connector ingests (the NEXRAD archive scan
listing) as a data location; the other domains are served read-only without an
ingest declaration (see ``specs/agfields-mcp/spec.md``). Additional data
locations land with future ingest revisions.
"""

from __future__ import annotations

from scion_sdk.surface_contracts import (
    BusinessRole,
    DataLocation,
    Refusal,
    SurfaceLink,
    ToolStep,
    ToolUseContract,
)

CONTRACTS: tuple[ToolUseContract, ...] = (
    ToolUseContract(
        "answer-field-weather",
        description=(
            "Resolve the NWS grid point for a coordinate, then read the daily "
            "and hourly forecasts, nearby stations, the latest observation, and "
            "active alerts."
        ),
        steps=(
            ToolStep(
                "nws_points_lookup",
                params=("latitude", "longitude"),
                result=("properties",),
            ),
            ToolStep(
                "nws_forecast_daily",
                params=("latitude", "longitude"),
                result=("periods",),
                refusals=(
                    Refusal(
                        "no_grid_assignment",
                        "the point has no NWS grid assignment (the points "
                        "response lacks gridId/gridX/gridY)",
                    ),
                ),
            ),
            ToolStep(
                "nws_forecast_hourly",
                params=("latitude", "longitude"),
                result=("periods",),
                refusals=(
                    Refusal(
                        "no_grid_assignment",
                        "the point has no NWS grid assignment",
                    ),
                ),
            ),
            ToolStep(
                "nws_stations_near",
                params=("latitude", "longitude", "max_distance_km", "limit"),
                result=("stations", "distance_km"),
            ),
            ToolStep(
                "nws_observations_latest",
                params=("station_id",),
                result=("properties",),
            ),
            ToolStep(
                "nws_alerts_active",
                params=("area", "zone", "point"),
                result=("features",),
                refusals=(
                    Refusal(
                        "query_kind_required",
                        "exactly one of area, zone, or point is required",
                    ),
                ),
            ),
        ),
    ),
    ToolUseContract(
        "catalog-radar-scans",
        description=(
            "Find the WSR-88D sites near a coordinate, list one day's archive "
            "scans for a site, and index one scan without decoding moment values."
        ),
        steps=(
            ToolStep(
                "nexrad_sites_near",
                params=("latitude", "longitude", "max_distance_km", "limit"),
                result=("sites", "distance_km"),
            ),
            ToolStep(
                "nexrad_scans_for_day",
                params=("site", "date", "max_keys"),
                result=("scans", "key", "size_bytes", "last_modified", "truncated"),
            ),
            ToolStep(
                "nexrad_scan_index",
                params=("scan_key",),
                result=(
                    "record_types",
                    "collect_time_range",
                    "elevations",
                    "moments",
                ),
                refusals=(
                    Refusal(
                        "parse_error",
                        "the AR2 walk desynchronized; the scan is refused "
                        "instead of returning a partial index",
                    ),
                    Refusal(
                        "bound_exceeded",
                        "the scan object exceeds the download byte bound",
                    ),
                ),
            ),
        ),
    ),
    ToolUseContract(
        "read-terrain",
        description=(
            "Read USGS 3DEP elevations and derive slope, profiles, grids, D8 "
            "flow with sink detection, and cut-and-fill volumes — deterministic "
            "functions of the sampled elevations."
        ),
        steps=(
            ToolStep(
                "terrain_elevation_point",
                params=("latitude", "longitude", "units"),
                result=("elevation", "raster_id", "resolution_m"),
                refusals=(
                    Refusal(
                        "no_coverage",
                        "the point is outside 3DEP raster coverage; the service "
                        "returns no value and nothing is fabricated",
                    ),
                ),
            ),
            ToolStep(
                "terrain_elevation_profile",
                params=("lat1", "lon1", "lat2", "lon2", "points"),
                result=("samples", "stats"),
                refusals=(
                    Refusal(
                        "no_coverage",
                        "a profile sample falls outside 3DEP coverage",
                    ),
                ),
            ),
            ToolStep(
                "terrain_slope_at_point",
                params=("latitude", "longitude", "spacing_m"),
                result=("slope_percent", "slope_degrees", "aspect_degrees"),
                refusals=(
                    Refusal(
                        "no_coverage",
                        "the slope neighborhood falls outside 3DEP coverage",
                    ),
                ),
            ),
            ToolStep(
                "terrain_grid_sample",
                params=("north", "west", "south", "east", "spacing_m"),
                result=("grid", "rows", "cols"),
                refusals=(
                    Refusal(
                        "bound_exceeded",
                        "the grid exceeds the cell bound (refused before I/O)",
                    ),
                    Refusal(
                        "no_coverage",
                        "grid cells lack coverage; the grid is refused rather "
                        "than returned partially",
                    ),
                ),
            ),
            ToolStep(
                "terrain_flow_analysis",
                params=("north", "west", "south", "east", "spacing_m"),
                result=("direction_codes", "accumulation", "sinks"),
            ),
            ToolStep(
                "terrain_cut_fill_estimate",
                params=(
                    "north",
                    "west",
                    "south",
                    "east",
                    "spacing_m",
                    "target_elevation_m",
                ),
                result=("cut_m3", "fill_m3", "net_m3"),
            ),
        ),
    ),
    ToolUseContract(
        "read-soils",
        description=(
            "Read SSURGO soil map units at a coordinate or within a bounding "
            "box from the NRCS geodata platform."
        ),
        steps=(
            ToolStep(
                "soils_mapunit_at_point",
                params=("latitude", "longitude"),
                result=("map_units", "muname", "mukey", "areasymbol"),
            ),
            ToolStep(
                "soils_mapunits_in_bbox",
                params=("north", "west", "south", "east", "max_features"),
                result=("map_units", "possibly_truncated"),
            ),
        ),
    ),
    ToolUseContract(
        "query-crop-statistics",
        description=(
            "Discover QuickStats parameter values, count records, and query "
            "published statistics with the server-side key."
        ),
        steps=(
            ToolStep(
                "nass_param_values",
                params=("param",),
                result=("values",),
                refusals=(
                    Refusal(
                        "credential_missing",
                        "the AGFIELDS_NASS_API_KEY environment reference is "
                        "unset; the key is resolved server-side and is never a "
                        "tool argument",
                    ),
                    Refusal(
                        "unauthorized",
                        "the service rejected the key (401 unauthorized)",
                    ),
                ),
            ),
            ToolStep(
                "nass_counts",
                params=(
                    "commodity_desc",
                    "state_alpha",
                    "year",
                    "year_ge",
                    "year_le",
                    "statisticcat_desc",
                    "source_desc",
                ),
                result=("count",),
                refusals=(
                    Refusal(
                        "credential_missing",
                        "the AGFIELDS_NASS_API_KEY environment reference is unset",
                    ),
                ),
            ),
            ToolStep(
                "nass_quickstats",
                params=(
                    "commodity_desc",
                    "state_alpha",
                    "year",
                    "year_ge",
                    "year_le",
                    "statisticcat_desc",
                    "unit_desc",
                    "freq_desc",
                    "source_desc",
                ),
                result=("records", "count", "truncated"),
                refusals=(
                    Refusal(
                        "credential_missing",
                        "the AGFIELDS_NASS_API_KEY environment reference is unset",
                    ),
                    Refusal(
                        "unauthorized",
                        "the service rejected the key (401 unauthorized)",
                    ),
                ),
            ),
        ),
    ),
    ToolUseContract(
        "check-connector-health",
        description="Report connector liveness (service name and version).",
        steps=(
            ToolStep(
                "system_health",
                result=("status", "service", "version"),
            ),
        ),
    ),
)

LINKS: tuple[SurfaceLink, ...] = (
    SurfaceLink(
        "answer-field-weather",
        tools=(
            "nws_points_lookup",
            "nws_forecast_daily",
            "nws_forecast_hourly",
            "nws_stations_near",
            "nws_observations_latest",
            "nws_alerts_active",
        ),
        prompts=("agfields-mcp-field-operator",),
        skills=("agfields-field-intelligence",),
    ),
    SurfaceLink(
        "catalog-radar-scans",
        tools=(
            "nexrad_sites_near",
            "nexrad_scans_for_day",
            "nexrad_scan_index",
        ),
        prompts=("agfields-mcp-field-operator", "agfields-mcp-data-steward"),
        skills=("agfields-field-intelligence",),
    ),
    SurfaceLink(
        "read-terrain",
        tools=(
            "terrain_elevation_point",
            "terrain_elevation_profile",
            "terrain_slope_at_point",
            "terrain_grid_sample",
            "terrain_flow_analysis",
            "terrain_cut_fill_estimate",
        ),
        prompts=("agfields-mcp-field-operator",),
        skills=("agfields-field-intelligence",),
    ),
    SurfaceLink(
        "read-soils",
        tools=(
            "soils_mapunit_at_point",
            "soils_mapunits_in_bbox",
        ),
        prompts=("agfields-mcp-field-operator",),
        skills=("agfields-field-intelligence",),
    ),
    SurfaceLink(
        "query-crop-statistics",
        tools=(
            "nass_param_values",
            "nass_counts",
            "nass_quickstats",
        ),
        prompts=("agfields-mcp-field-operator",),
        skills=("agfields-field-intelligence",),
    ),
    SurfaceLink(
        "check-connector-health",
        tools=("system_health",),
        prompts=("agfields-mcp-data-steward",),
        skills=("agfields-field-intelligence",),
    ),
)

LOCATIONS: tuple[DataLocation, ...] = (
    DataLocation(
        "nexrad-scans",
        ("RadarScan", "RadarSite"),
        "unidata-nexrad-level2",
        "nexrad_scans_for_day",
        federation_key="key",
    ),
)

ROLES: tuple[BusinessRole, ...] = (
    BusinessRole(
        "field-operator",
        tasks=(
            "answer-field-weather",
            "catalog-radar-scans",
            "read-terrain",
            "read-soils",
            "query-crop-statistics",
        ),
        description=(
            "Answers questions about an agricultural field: its weather, radar "
            "coverage, terrain, soils, and published crop statistics."
        ),
    ),
)
