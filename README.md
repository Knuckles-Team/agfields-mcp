# agfields-mcp

![PyPI - Version](https://img.shields.io/pypi/v/agfields-mcp)
![PyPI - License](https://img.shields.io/pypi/l/agfields-mcp)
![GitHub last commit](https://img.shields.io/github/last-commit/Knuckles-Team/agfields-mcp)

> Agricultural field-intelligence connector: NWS weather, NEXRAD radar archive, USGS 3DEP terrain, NRCS soils, NASS QuickStats.

**Narrated overview:** [watch the video (about a minute)](https://github.com/Knuckles-Team/agfields-mcp/releases/download/video-0.1.0/final.mp4) ·
[poster frame](https://github.com/Knuckles-Team/agfields-mcp/releases/download/video-0.1.0/poster.png)

## Overview

**agfields-mcp** serves agricultural field intelligence from five public-source domains behind one governed MCP entry point. Four domains are keyless. The fifth, NASS QuickStats, uses a free key that resolves server-side and never appears in a tool argument or a response field. The SDK serves everything over MCP: tools, prompts, skills, ontology resources and the declared data source (`connector://resources`).

| Domain | Source | Served tools |
|--------|--------|--------------|
| Weather | NWS `api.weather.gov` (keyless) | 6 |
| Radar archive | NEXRAD Level II V06 on anonymous S3 (`unidata-nexrad-level2`) | 3 |
| Terrain | USGS 3DEP EPQS plus deterministic local derivatives | 6 |
| Soils | NRCS SSURGO map units (keyless) | 2 |
| Crop statistics | USDA NASS QuickStats (free key, server-side) | 3 |
| System | connector health | 1 |

- **Typed boundaries.** Pydantic request and response models keep provider data explicit.
- **Deterministic parsing.** The AR2 (NEXRAD Level II V06) record walker and the terrain derivatives (profile, slope, grid sample, D8 flow, cut-fill) are pure functions.
- **Credential boundary.** The NASS key is read from the operator environment at request time, server side only.
- **Bounded requests.** Every request carries a timeout and a contact user agent, and bounded tools refuse or clamp oversized asks before the expensive I/O.

## Tools

The server registers 21 tools in `agfields_mcp/mcp_server.py`, each named like its `Api` method. Every tool is read-only. The table is generated from the served tool list, and [docs/usage.md](docs/usage.md) holds the parameters and examples.

| Tool | What it does |
|---|---|
| `nass_counts` | QuickStats record counts matching filters (grouped as the service returns). Keyed like the other NASS tools. |
| `nass_param_values` | Distinct values a QuickStats parameter can take. Requires the AGFIELDS_NASS_API_KEY environment reference (resolved server-side; never a tool argument). |
| `nass_quickstats` | Published QuickStats records for filters (JSON, bounded by the service's 50,000-records-per-call cap). Keyed like the other NASS tools. |
| `nexrad_scan_index` | Index one archive scan (bounded download): record census, collect-time range decoded from the AR2 volume header, elevation cuts, and moment-block inventory. Moment values are not decoded. |
| `nexrad_scans_for_day` | List one day's NEXRAD Level II archive scans for a site from the anonymous unidata archive, with sizes and the continuation token state. |
| `nexrad_sites_near` | WSR-88D radar sites near a coordinate (the sites whose Level II scans the archive serves), nearest first. |
| `nws_alerts_active` | Active NWS alerts for exactly one query kind: area, zone, or point (keyless). |
| `nws_forecast_daily` | The NWS 7-day daily forecast periods for a coordinate (chains the points lookup; keyless). |
| `nws_forecast_hourly` | The NWS hourly forecast periods for a coordinate (chains the points lookup; keyless). |
| `nws_observations_latest` | The latest observation report from one NWS station (keyless). |
| `nws_points_lookup` | Resolve the NWS grid point for a coordinate: grid id (WFO), grid X/Y, and the forecast URLs the other NWS tools use. Keyless api.weather.gov. |
| `nws_stations_near` | Observation stations near a coordinate with great-circle distances (keyless). |
| `soils_mapunit_at_point` | SSURGO soil map units intersecting a coordinate: symbol, name, kind, survey area, farmland and capability classification. |
| `soils_mapunits_in_bbox` | SSURGO soil map units intersecting a bounding box, with an explicit truncation flag when the cap is reached. |
| `system_health` | Connector liveness: service name and version. |
| `terrain_cut_fill_estimate` | Cut and fill volumes (cubic meters) to grade a sampled 3DEP grid to a target surface — pure deterministic math. |
| `terrain_elevation_point` | Ground elevation at one coordinate from the USGS 3DEP Elevation Point Query Service (keyless), with the source raster id and resolution. |
| `terrain_elevation_profile` | Elevation profile along a line: sampled 3DEP points plus deterministic gain/loss/slope statistics. |
| `terrain_flow_analysis` | D8 flow directions, contributing-cell accumulation, and sink (pond candidate) detection over a sampled 3DEP grid — pure deterministic math. |
| `terrain_grid_sample` | Sample a 3DEP elevation grid over a bounding box (refused if oversized or if any cell lacks coverage). |
| `terrain_slope_at_point` | Slope percent, slope degrees, and downhill aspect at a coordinate from five sampled 3DEP points. |

Resources served beside the tools: `connector://status`, `connector://resources`, `connector://release`, the ontology and contract resources, and the skill `agfields-field-intelligence`.

## Data sources

The connector declares one ingest stream: `nexrad_scans` (record type `RadarScan`, from the tool `nexrad_scans_for_day`) in `agfields_mcp/connector_sources.py`. The NASS records carry no stable service-side id, so the NASS tools declare no stream.

Queued domains are specified and not served: satellite and drone imagery, yield-monitor maps, equipment telemetry, commodity quotes, historical plats and policy feeds (`QR-001` to `QR-006` in [specs/agfields-mcp/spec.md](specs/agfields-mcp/spec.md)).

## Installation

```bash
pip install "agfields-mcp[mcp]"
agfields-mcp --transport stdio
```

For HTTP, run `agfields-mcp --transport streamable-http --host 127.0.0.1 --port 8000`. From a checkout, use `uv sync --locked` and then `uv run agfields-mcp`. The shared release pipeline renders and publishes the container image on version tags, so this repository carries no Dockerfile. See [docs/installation.md](docs/installation.md) and [docs/deployment.md](docs/deployment.md).

## Configuration

Values resolve through the SDK settings, environment first. [`.env.example`](.env.example) lists the operator values.

| Variable | Kind |
|---|---|
| `AGFIELDS_NASS_API_KEY` | Credential (server-side only; the NASS tools refuse without it) |
| `AGFIELDS_NWS_BASE_URL` | Endpoint (default `https://api.weather.gov`) |
| `AGFIELDS_NEXRAD_S3_ENDPOINT` | Endpoint (the anonymous Level II archive) |
| `AGFIELDS_EPQS_BASE_URL` | Endpoint (the 3DEP point service) |
| `AGFIELDS_SOILS_SERVICE_URL` | Endpoint (the SSURGO feature service) |
| `AGFIELDS_NASS_BASE_URL` | Endpoint (the QuickStats API) |
| `AGFIELDS_HTTP_TIMEOUT_SECONDS` | Limit (default 30) |
| `AGFIELDS_CONTACT_EMAIL` | Identity (in the contact user agent) |
| `AGFIELDS_USER_AGENT` | Identity (overrides the built user agent) |

Transport, auth, TLS profile, retries and credential rotation are SDK components. See the scion-sdk documentation for the inherited `SCION_*` and `MCP_*` variables, such as `MCP_ALLOWED_HOSTS` for a networked deployment.

## Specifications

Every behavior is a row in [specs/agfields-mcp/](specs/agfields-mcp/) with a bound test, and [specs/README.md](specs/README.md) indexes the specs. Status is computed, never written. The further documentation is [docs/platform.md](docs/platform.md) and [docs/concepts.md](docs/concepts.md).

## Development

```bash
uv sync --all-extras
uv run pytest -q -p no:cacheprovider
uvx pre-commit run --all-files
```

The suite is offline by construction: every HTTP call goes through a mocked transport, and live endpoint evidence stays separate. `AGENTS.md` holds the contributor guidance and the release steps.

## License

MIT. See [LICENSE](LICENSE).
