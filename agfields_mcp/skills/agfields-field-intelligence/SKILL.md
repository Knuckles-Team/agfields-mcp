---
name: agfields-field-intelligence
skill_type: skill
description: >-
  Read agricultural field intelligence through the agfields-mcp MCP server — field weather (NWS forecast, hourly forecast, observations, alerts), the NEXRAD Level II radar archive (sites near a point, one day's scans, AR2 scan index), USGS 3DEP elevation with deterministic terrain derivatives (slope, profile, grid, D8 flow, cut-and-fill), NRCS SSURGO soil map units, and USDA NASS QuickStats. Use when the agent must answer questions about a field's weather, radar coverage, terrain, soils, or published crop statistics.
license: MIT
tags: []
metadata:
  author: Knuckles-Team
  version: '0.1.0'
---
# Agfields field intelligence

## What this connector serves

All 21 tools are read-only. Stable identifiers are documented in
`docs/usage.md` (served-surface table).

- **Weather (keyless)**: `nws_points_lookup` resolves the grid point; then
  `nws_forecast_daily`, `nws_forecast_hourly`, `nws_stations_near`,
  `nws_observations_latest`, `nws_alerts_active` (exactly one of area/zone/
  point).
- **Radar (keyless)**: `nexrad_sites_near` lists WSR-88D sites;
  `nexrad_scans_for_day` lists one day's archive scans for a site;
  `nexrad_scan_index` indexes one scan (record census, collect-time range,
  moment-block inventory — no moment-value decoding).
- **Terrain (keyless, USGS 3DEP)**: `terrain_elevation_point`,
  `terrain_elevation_profile`, `terrain_slope_at_point`,
  `terrain_grid_sample`, `terrain_flow_analysis` (D8 + sinks),
  `terrain_cut_fill_estimate`. Derivatives are pure deterministic functions
  of the sampled elevations.
- **Soils (keyless, NRCS)**: `soils_mapunit_at_point`,
  `soils_mapunits_in_bbox` — SSURGO map units with farmland/capability
  classification.
- **Statistics (keyed, USDA NASS)**: `nass_param_values`, `nass_counts`,
  `nass_quickstats` — the `AGFIELDS_NASS_API_KEY` environment reference is
  resolved server-side; tools never accept a credential.

## Operating notes

- Coverage is honest: points outside 3DEP coverage or the soils survey
  return the service's own miss (the connector refuses rather than
  fabricating), and NASS without a key refuses naming the environment
  reference.
- Bounds are enforced before I/O: profile sample counts, grid cell counts,
  scan download bytes, and listing pages are all capped.
- Archive changes are pinned in `.discovery/DISCOVERY-EVIDENCE.md`: the
  NEXRAD archive is the anonymous `unidata-nexrad-level2` bucket (the old
  NOAA bucket is dead), elevation is the National Map EPQS service, soils
  are the official NRCS geodata platform.