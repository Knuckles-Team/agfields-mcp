# agfields-mcp

![PyPI - Version](https://img.shields.io/pypi/v/agfields-mcp)
![MCP Server](https://badge.mcpx.dev?type=server 'MCP Server')
![PyPI - Downloads](https://img.shields.io/pypi/dd/agfields-mcp)
![GitHub Repo stars](https://img.shields.io/github/stars/Knuckles-Team/agfields-mcp)
![GitHub forks](https://img.shields.io/github/forks/Knuckles-Team/agfields-mcp)
![GitHub contributors](https://img.shields.io/github/contributors/Knuckles-Team/agfields-mcp)
![PyPI - License](https://img.shields.io/pypi/l/agfields-mcp)
![GitHub](https://img.shields.io/github/license/Knuckles-Team/agfields-mcp)
![GitHub last commit (by committer)](https://img.shields.io/github/last-commit/Knuckles-Team/agfields-mcp)
![GitHub pull requests](https://img.shields.io/github/issues-pr/Knuckles-Team/agfields-mcp)
![GitHub closed pull requests](https://img.shields.io/github/issues-pr-closed/Knuckles-Team/agfields-mcp)
![GitHub issues](https://img.shields.io/github/issues/Knuckles-Team/agfields-mcp)
![GitHub top language](https://img.shields.io/github/languages/top/Knuckles-Team/agfields-mcp)
![GitHub language count](https://img.shields.io/github/languages/count/Knuckles-Team/agfields-mcp)
![GitHub repo size](https://img.shields.io/github/repo-size/Knuckles-Team/agfields-mcp)
![GitHub repo file count (file type)](https://img.shields.io/github/directory-file-count/Knuckles-Team/agfields-mcp)
![PyPI - Wheel](https://img.shields.io/pypi/wheel/agfields-mcp)
![PyPI - Implementation](https://img.shields.io/pypi/implementation/agfields-mcp)

> **Documentation** — Installation, deployment, and usage across the API, CLI, and MCP
> interfaces are maintained in the
> [official documentation](https://knuckles-team.github.io/agfields-mcp/).

---

## Overview

**agfields-mcp** is a typed provider package for the agent ecosystem: agricultural
field intelligence from five public-source domains behind one governed MCP entry
point. Four domains are keyless; the fifth (NASS QuickStats) uses a free keyed
subscription whose key is resolved server-side and never appears in a tool
argument or response field.

| Domain | Source | Served tools |
|--------|--------|--------------|
| Weather | NWS `api.weather.gov` (keyless) | 6 |
| Radar archive | NEXRAD Level II V06 on anonymous S3 (`unidata-nexrad-level2`) | 3 |
| Terrain | USGS 3DEP EPQS + deterministic local derivatives | 6 |
| Soils | NRCS SSURGO map units (keyless) | 2 |
| Crop statistics | USDA NASS QuickStats (free key, server-side) | 3 |
| System | connector health | 1 |

## Key capabilities

- **Typed boundaries** — Pydantic request and response models keep provider data
  explicit and validate it before it reaches an agent or graph.
- **One package, shared policy** — transport, credential references, TLS, server
  policy, registration, content publication, and ingestion transport follow the
  `scion-sdk` contracts; this package depends on the SDK only.
- **Deterministic parsing** — the AR2 (NEXRAD Level II V06) record walker and the
  terrain derivatives (elevation profile, slope, grid sampling, D8 flow,
  cut-fill) are pure functions verified against hash-bound live evidence.
- **Credential boundary** — the NASS key is read from the operator environment at
  request time, server-side only.
- **Graph-ready content** — skills, prompts, ontology mappings, and typed source
  declarations are packaged as discoverable data.

## Quick start

From a checkout (works before any publication):

```bash
uv sync --locked
uv run agfields-mcp
```

Once published:

```bash
python -m pip install "agfields-mcp[mcp]"
agfields-mcp
```

For an on-demand run, use `uvx`:

```bash
uvx --from "agfields-mcp[mcp]" agfields-mcp
```

The networked server binds to loopback by default:

```bash
agfields-mcp --transport streamable-http --host 127.0.0.1 --port 8000
```

## Served tool surface

The server registers **21 tools** whose identifiers are the stable served
identifiers — each equals its `Api` method name, verified two-directionally by
the inventory-parity test. Tools are thin: every vendor quirk (URL chaining,
pagination caps, AR2 framing, EPQS coverage semantics) lives in the `api/`
mixins, never in a tool.

- **Weather:** `nws_points_lookup`, `nws_forecast_daily`, `nws_forecast_hourly`,
  `nws_stations_near`, `nws_observations_latest`, `nws_alerts_active`
- **Radar:** `nexrad_sites_near`, `nexrad_scans_for_day`, `nexrad_scan_index`
- **Terrain:** `terrain_elevation_point`, `terrain_elevation_profile`,
  `terrain_slope_at_point`, `terrain_grid_sample`, `terrain_flow_analysis`,
  `terrain_cut_fill_estimate`
- **Soils:** `soils_mapunit_at_point`, `soils_mapunits_in_bbox`
- **Crop statistics:** `nass_param_values`, `nass_counts`, `nass_quickstats`
- **System:** `system_health`

The canonical served-surface table (parameters, responses, examples) is
[docs/usage.md](docs/usage.md); it is checked against the live server surface by
`tests/test_mcp_surface.py`.

## MCP configuration

The server supports local `stdio` and authenticated `streamable-http`
deployments. Keep endpoint, credential, selector, and TLS references in SDK
configuration; do not put resolved values in client configuration.

```json
{
  "mcpServers": {
    "agfields-mcp": {
      "command": "uv",
      "args": ["run", "agfields-mcp"],
      "env": {"TRANSPORT": "stdio"}
    }
  }
}
```

For a networked deployment, use an authenticated TLS ingress and keep the
allowlist in `MCP_ALLOWED_HOSTS`. The NASS key is configured operator-side
(`AGFIELDS_NASS_API_KEY`, see [`.env.example`](.env.example)); the server
refuses NASS tools when it is unset.

Container images are rendered and published by the fleet pipeline on version
tags; this repository intentionally carries no Dockerfiles. Deploy reviewed
images by digest and include `--cap-drop=ALL` in the runtime policy. The
[deployment guide](https://knuckles-team.github.io/agfields-mcp/deployment/)
contains the complete transport and container examples.

## Queued domains (specified, not served)

Satellite/drone imagery, yield-monitor maps, equipment telemetry/RTK,
commodity futures/quotes, historical plats, and RMA/FSA/ARC-PLC policy feeds
are specified as queued requirements (`QR-001`…`QR-006` in
[specs/agfields-mcp/spec.md](specs/agfields-mcp/spec.md)) with source-research
notes, auth posture, and bound-test plans. They are not served tools and have no
implementation yet.

## Documentation

Use the [Pages documentation](https://knuckles-team.github.io/agfields-mcp/) for
installation details, API capabilities, deployment profiles, platform
integration, and the concept glossary. The concise local references remain
available at:

- [Installation](docs/installation.md)
- [Usage](docs/usage.md)
- [Deployment](docs/deployment.md)
- [Platform](docs/platform.md)
- [Concepts](docs/concepts.md)

## Development

Create an isolated branch, install the locked environment, and run the complete
local gate:

```bash
uv sync --locked --extra test
uv run pytest tests -q
uvx pre-commit run --all-files
```

The suite is offline by construction (every HTTP call goes through a mocked
transport); live endpoint evidence is hash-bound and kept separate. Keep MCP
examples and environment documentation aligned with the implemented settings.
Add focused positive and adversarial tests for every behavior change. See
`AGENTS.md` for the current module ownership and release checks.

## License

This project is distributed under the MIT license. See [LICENSE](LICENSE) for
the complete terms.
