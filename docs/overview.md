# agfields-mcp — Overview

> **Category**: Integration | **Ecosystem Role**: MCP Server
> Built on [`scion-sdk`](https://github.com/Knuckles-Team/scion-sdk) (`mcp` extra) + `httpx`.

## Description

`agfields-mcp` is a typed provider package for agricultural field intelligence.
It combines a small Python API client with a governed MCP entry point over five
public-source domains:

| Domain | Source | Auth | Tools |
|--------|--------|------|-------|
| Weather | NWS `api.weather.gov` | keyless | 6 |
| Radar archive | NEXRAD Level II V06, anonymous S3 (`unidata-nexrad-level2`) | keyless | 3 |
| Terrain | USGS 3DEP EPQS + deterministic local derivatives | keyless | 6 |
| Soils | NRCS SSURGO map units | keyless | 2 |
| Crop statistics | USDA NASS QuickStats | free key, server-side | 3 |
| System | connector health | — | 1 |

## Architecture

The boundary between transport and domain code is explicit:

- **`agfields_mcp/api/`** — one client mixin per domain; all vendor request
  shaping, pagination caps, and error mapping lives here.
- **`agfields_mcp/api_client.py`** — `Api` aggregates the mixins.
- **`agfields_mcp/mcp_server.py`** — registers the 21 served tools; tools are
  thin (Pydantic parameters, dependency-injected client, blocking adapter for
  sync HTTP).
- **`agfields_mcp/nexrad_ar2.py`** — pure AR2 (NEXRAD Level II V06) record
  walker: multi-stream bzip2, 2432-byte records, message-31 moment blocks.
- **`agfields_mcp/terrain.py`** — pure deterministic derivatives: elevation
  profile, slope, grid sampling, D8 flow direction/accumulation, cut-fill
  volumes.
- **Content** — skills, prompts, ontology mappings, and typed source
  declarations are packaged and registered explicitly with the SDK.

## Queued backlog

Satellite/drone imagery, yield-monitor maps, equipment telemetry/RTK,
commodity futures/quotes, historical plats, and RMA/FSA/ARC-PLC policy feeds
are specified as queued requirements (`QR-001`…`QR-006`,
[specs](https://github.com/Knuckles-Team/agfields-mcp/blob/main/specs/agfields-mcp/spec.md))
with source-research notes, auth posture, and bound-test plans — specified, not
implemented, not served.
