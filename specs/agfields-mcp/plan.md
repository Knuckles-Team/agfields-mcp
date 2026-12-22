# CONN-AGFIELDS-MCP — Implementation plan

Governing spec: [spec.md](spec.md). Rows: [requirements.md](requirements.md).
Component: Connector
Code: ../../agfields_mcp/mcp_server.py ../../agfields_mcp/api_client.py ../../agfields_mcp/connector_sources.py ../../tests/

## Summary

The connector serves 21 read-only tools over five public-source domains — NWS weather, the NEXRAD Level II archive, USGS 3DEP elevation with deterministic terrain derivatives, NRCS SSURGO soils, and keyed NASS QuickStats — behind one governed boundary. The live caller is a fleet agent reaching the server through arbora; the existing owner of the runtime is `scion-sdk`, whose `Connector` registration and `ApiClientBase` plumbing this package reuses rather than reimplements. Every served tool is thin over a vendored `Api` method, so catalog parity is exact in both directions (`CONN-AGFIELDS-MCP-R011`). Six further domains are specified as queued backlog and are not implemented.

## Technical Context

- **Language/Version**: Python 3.12–3.14 (published wheel verified on 3.14)
- **Primary Dependencies**: `scion-sdk[mcp]>=0.12.1,<0.15`, `httpx>=0.28.1`, `fastmcp-slim[client,server]>=4.1.0`, `pydantic`
- **Storage**: N/A; the connector stores nothing, clients are stateless per request
- **Testing**: pytest with injected `httpx.MockTransport`; served surface through an in-process MCP client; the SDK conformance plugin
- **Target Platform**: Linux containers (fleet pipeline images); a Windows CI lane
- **Project Type**: connector (MCP server)
- **Performance Goals**: bounded requests only; a grid beyond its cell cap refuses before any I/O; profile samples, scan listings and soils bbox counts clamp to their caps; the scan byte bound refuses during the download
- **Constraints**: offline test suite by construction; no credential in a tool argument or response field
- **Scale/Scope**: 21 served tools across five domains plus `system_health`

## Constitution Check

- One owner per concept: pass. The connector owns the five source domains' calls and mappings only; the runtime and content contracts belong to `scion-sdk`, verdicts to the engine.
- Connectors depend on the SDK and are called through the gateway: pass. Every tool is reached through the served MCP surface.
- No ratchets: pass. The rows add no suppression and no scanner gaming.

## Project Structure

```text
agfields_mcp/__init__.py               existing  Connector declaration and SDK entry points
agfields_mcp/mcp_server.py              existing  served surface, register_<domain>_tools(mcp)
agfields_mcp/api_client.py              existing  Api aggregate over the domain mixins
agfields_mcp/api/api_client_base.py     existing  shared httpx plumbing and the _get_json helper
agfields_mcp/api/api_client_nws.py      existing  NWS mixin
agfields_mcp/api/api_client_nexrad.py   existing  NEXRAD mixin
agfields_mcp/api/api_client_terrain.py  existing  terrain (EPQS) mixin
agfields_mcp/api/api_client_soils.py    existing  soils mixin
agfields_mcp/api/api_client_nass.py     existing  NASS mixin
agfields_mcp/api/api_client_system.py   existing  system_health
agfields_mcp/nexrad_ar2.py              existing  pure AR2 record walker
agfields_mcp/terrain.py                 existing  pure terrain derivatives
agfields_mcp/auth.py                    existing  httpx client factory and NASS key resolution
agfields_mcp/config.py                 existing  settings: base URLs, contact, bounds
agfields_mcp/connector_sources.py      existing  typed ingest declarations
agfields_mcp/kg_ingest.py               existing  record mapping for ingest
agfields_mcp/skills/                    existing  packaged agent skill
agfields_mcp/prompts/                   existing  packaged prompts
agfields_mcp/ontology/                  existing  ontology mappings and source declarations
tests/                                 existing  offline suite, surface and parity tests
docs/usage.md                           existing  served-surface table
```

## Phase 0: Research

No unknowns. Each endpoint was verified by bounded live probes recorded hash-bound in `.discovery/`; the AR2 layout was verified against a live sample, and the retired endpoints (the `noaa-nexrad-level2` bucket, the legacy EPQS and soils hosts) are documented as dead so no request targets them.

## Phase 1: Design

- **Owner:** agfields-mcp owns every row; `scion-sdk` owns the runtime, content-registration, and ingest contracts this package consumes.
- **Cohesion:** one domain per mixin under `agfields_mcp/api/`; the AR2 walker and the terrain derivatives are pure modules with no I/O.
- **Dependency direction:** `agfields_mcp` depends on `scion-sdk` and `httpx` only; nothing in the workspace depends on this package.
- **Interface depth:** None — the served surface reuses the SDK `Connector` registration and the FastMCP tool decorators; no additional abstraction layer is introduced.
- **Special cases:** an AR2 walk that desynchronizes refuses; an EPQS point outside coverage surfaces the service error; a NASS `401` or `403` maps to `AuthError` whose message carries the status, the URL and the first 200 bytes of the body; only a missing key names the environment reference.
- **State:** none — clients are stateless per request and the NASS key is resolved from the operator environment at call time.
- **Environment:** Python 3.12–3.14; the offline suite injects mocked transports; live evidence is bounded and hash-bound under `.discovery/`.

## Phase 2: Task approach

`tasks.md` holds one task line per requirement row, producer first: the vendored clients, then the served surface, then the docs and gates. The pure modules (`nexrad_ar2.py`, `terrain.py`) and their unit tests come before the mixins that call them.

## Complexity Tracking

None. The constitution check passed; no row adds a suppression, an exception, or a second client of another connector.

## Build contract

The repository pre-commit hooks apply: ruff check and format, `connector-standard`, `secrets`, `spec`, and `tests-fast`. The offline suite (`pytest -q`) has no live-network dependency, and each served tool has one bound test that exists and runs.

## Production caller chain

1. A fleet agent reaches the `agfields-mcp` server through arbora over MCP.
2. The `Connector` declaration in `agfields_mcp/__init__.py` registers each served tool from `agfields_mcp/mcp_server.py`.
3. The tool calls the matching `Api` method in `agfields_mcp/api/`, which shapes the vendor request and maps the reply.
4. The pure modules `agfields_mcp/nexrad_ar2.py` and `agfields_mcp/terrain.py` decode and derive without I/O; the effect boundary is the read-only vendor response.

## Cross-repo seams

- `CONN-AGFIELDS-MCP-R015` relies on `PIPE-GATES-R014.17`. Contract: [contracts/surface-aggregator-read.md](contracts/surface-aggregator-read.md).
- `CONN-AGFIELDS-MCP-R016` leaves elevation and soils to `CONN-STRATIGRAPH-CONNECTOR-R004` and `CONN-STRATIGRAPH-CONNECTOR-R005`. Contract: [contracts/elevation-and-soils.md](contracts/elevation-and-soils.md).
