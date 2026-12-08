# CONN-AGFIELDS-MCP — Plan

## Architecture (gitlab-api template, `scion-sdk` 0.12+ generation)

- `agfields_mcp/api/api_client_*.py` — one mixin per domain; all vendor request shaping, pagination, and error mapping lives here (vendored, thin).
- `agfields_mcp/api_client.py` — `Api` aggregates the domain mixins (`__slots__ = ()`).
- `agfields_mcp/auth.py` — `get_client` factory (httpx client with contact user agent + timeout); NASS key resolution server-side from `AGFIELDS_NASS_API_KEY`.
- `agfields_mcp/nexrad_ar2.py`, `agfields_mcp/terrain.py` — pure deterministic parsing/derivation modules, no I/O.
- `agfields_mcp/mcp_server.py` — `register_<domain>_tools(mcp: FastMCP)` functions; tools are thin wrappers (pydantic `Field` params, `Depends(get_client)`, `run_blocking` for sync client calls).
- `agfields_mcp/__init__.py` — `connector = Connector(instructions=..., tools="agfields_mcp.mcp_server")`.
- `agfields_mcp/connector_sources.py` + `kg_ingest.py` + `ontology/mappings/source.yaml` — typed ingest declarations (NEXRAD scan catalog, NASS records).

## SDK generation

Template authority: `gitlab-api` (fleet connector on `scion-sdk >=0.12.1`). This build is verified against the workspace `scion-sdk` source at version 0.14.0 (its `Connector` accepts the template's kwargs). Pyproject floor: `scion-sdk[mcp]>=0.12.1,<0.15`.

Environment: `uv sync --extra test` resolves from the tracked `uv.lock` (published `scion-sdk` 0.14.2 from the index); the full suite, including the SDK conformance checks, is verified against both the workspace source and the published wheel. An earlier standalone-resolution gap is closed; no borrowed interpreter is needed.

## Retired scaffold artifacts (removed, not adapted)

The generated starter shipped `agent-connector-sdk` dependencies, `agent_utilities.*` entry points, placeholder `connector_manifest.yml`, and generic `mcp/`+model modules. Those belong to the retired generation; FR-009's negative test rejects them. Replaced by the template modules above.