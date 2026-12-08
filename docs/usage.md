# Usage — API / CLI / MCP

`agfields-mcp` exposes the same capability three ways: as **MCP tools** an agent
calls, as a **Python API** you import, and as a **CLI**. All 21 tools are
read-only over public authoritative sources (plus one keyed USDA domain).

## Served surface

Every tool has a stable documented identifier (the identifier **is** the
vendored client operation name — catalog parity is proven in both directions
by `tests/test_inventory_parity.py`). Downstream rows bind these identifiers
exactly.

| Tool identifier | Domain | What it returns |
|---|---|---|
| `nws_points_lookup` | NWS weather | Grid point for a coordinate: grid id (WFO), grid X/Y, and the forecast URLs the other NWS tools use. |
| `nws_forecast_daily` | NWS weather | The 7-day daily forecast periods for a coordinate (chains the points lookup). |
| `nws_forecast_hourly` | NWS weather | The hourly forecast periods for a coordinate (chains the points lookup). |
| `nws_stations_near` | NWS weather | Observation stations near a coordinate with great-circle distances, nearest first. |
| `nws_observations_latest` | NWS weather | The latest observation report from one NWS station. |
| `nws_alerts_active` | NWS weather | Active alerts for exactly one query kind: `area` (state), `zone` (county), or `point`. |
| `nexrad_sites_near` | NEXRAD archive | WSR-88D radar sites near a coordinate (the sites whose Level II scans the archive serves), nearest first. |
| `nexrad_scans_for_day` | NEXRAD archive | One day's archive scans for a site: object keys, sizes, last-modified, and the pagination state. |
| `nexrad_scan_index` | NEXRAD archive | One scan indexed: record census, collect-time range decoded from the AR2 volume header, elevation cuts, moment-block inventory. Moment values are not decoded. |
| `terrain_elevation_point` | USGS 3DEP | Ground elevation at one coordinate with the source raster id and resolution. |
| `terrain_elevation_profile` | USGS 3DEP | Elevation profile along a line: sampled points plus deterministic gain/loss/slope statistics. |
| `terrain_slope_at_point` | USGS 3DEP | Slope percent, slope degrees, and downhill aspect from five sampled points. |
| `terrain_grid_sample` | USGS 3DEP | An elevation grid over a bounding box (refused if oversized or if any cell lacks coverage). |
| `terrain_flow_analysis` | USGS 3DEP | D8 flow directions, contributing-cell accumulation, and sink (pond candidate) detection — pure deterministic math. |
| `terrain_cut_fill_estimate` | USGS 3DEP | Cut and fill volumes (cubic meters) to grade a sampled grid to a target surface — pure deterministic math. |
| `soils_mapunit_at_point` | NRCS soils | SSURGO soil map units intersecting a coordinate: symbol, name, kind, survey area, farmland and capability classification. |
| `soils_mapunits_in_bbox` | NRCS soils | SSURGO map units intersecting a bounding box, with an explicit truncation flag. |
| `nass_param_values` | NASS QuickStats (keyed) | Distinct values a QuickStats parameter can take. |
| `nass_counts` | NASS QuickStats (keyed) | Record counts matching filters, grouped as the service returns. |
| `nass_quickstats` | NASS QuickStats (keyed) | Published QuickStats records for filters (JSON). |
| `system_health` | Connector | Liveness: service name and version. |

## As an MCP server

The SDK serves the connector declared by the `scion_sdk.connector` entry
point (`agfields_mcp:connector`); the tool surface registers from
`agfields_mcp.mcp_server` through the SDK CLI:

```bash
agfields-mcp --transport stdio
```

## As a Python API

```python
from agfields_mcp.api_client import Api

api = Api()  # or Api(httpx.Client(...)) to inject a transport
points = api.nws_points_lookup(35.3034, -90.1094)
forecast = api.nws_forecast_daily(35.3034, -90.1094)
```

Served tools receive the shared client through `Depends(get_client)`; the
pure derivative math lives in `agfields_mcp.terrain` and the AR2 walker in
`agfields_mcp.nexrad_ar2` (no I/O in either).

## As a CLI

```bash
agfields-mcp --transport stdio   # SDK console script (scion_sdk.cli:serve)
python -m agfields_mcp           # equivalent module entry
```

## Configuration

All settings resolve through the SDK settings layer (environment first, then
the shared config file). There are no TLS-bypass or plaintext switches: every
endpoint is HTTPS.

| Setting | Default | Meaning |
|---|---|---|
| `AGFIELDS_NASS_API_KEY` | *(unset)* | The NASS QuickStats key. **Server-side only** — never a tool argument or response field. Without it every NASS tool refuses naming this reference. Free keys: https://quickstats.nass.usda.gov/api |
| `AGFIELDS_HTTP_TIMEOUT_SECONDS` | `30.0` | Per-request timeout on every outbound call. |
| `AGFIELDS_USER_AGENT` | `agfields-mcp/0.1 (+mailto:connectors@knuckles.team)` | Contact user agent on every request. |
| `AGFIELDS_NWS_BASE_URL` | `https://api.weather.gov` | NWS API. |
| `AGFIELDS_NEXRAD_S3_ENDPOINT` | `https://unidata-nexrad-level2.s3.us-east-1.amazonaws.com` | Anonymous NEXRAD Level II archive (the retired `noaa-nexrad-level2` bucket is dead). |
| `AGFIELDS_EPQS_BASE_URL` | `https://epqs.nationalmap.gov` | USGS 3DEP Elevation Point Query Service. |
| `AGFIELDS_SOILS_SERVICE_URL` | `https://apps.geo.fpac.usda.gov/nrcs-geodata/rest/services/soils/cg_soils/FeatureServer` | NRCS geodata SSURGO MUPolygon layer. |
| `AGFIELDS_NASS_BASE_URL` | `https://quickstats.nass.usda.gov/api` | NASS QuickStats API. |

Bounds are enforced before I/O: profile samples cap at 121, grids at 400
cells (20×20), scan downloads at 24 MiB, listing pages at 200 keys (20
pages), soils bbox features at 500 (the service `maxRecordCount` is 2000).
