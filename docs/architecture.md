# Connector architecture

The `agfields-mcp` package owns external-system operations and source mappings.
The [shared connector SDK](https://github.com/Knuckles-Team/scion-sdk) owns
reusable runtime contracts: transport, credential references, TLS, server
policy, registration, content publication, and ingestion transport.

```mermaid
flowchart LR
    Caller[Authorized caller] --> Server[MCP server]
    Server --> Tools[21 thin tools]
    Tools --> Client[Api client: domain mixins]
    Client --> Vendor[Public data services]
    Resolver[Credential references and TLS policy] --> Client
    Content[Packaged skills prompts ontology sources] --> Server
    Source[Authorized source observations] --> Mapper[Connector ingest mapper]
    Mapper --> SDK[Shared connector ingest service]
```

The two deterministic layers are pure functions with no I/O: the AR2 record
walker (`nexrad_ar2.py`) turns an Archive II scan into a record/moment census,
and the terrain derivatives (`terrain.py`) turn elevation grids into profiles,
slope, D8 flow, and cut-fill volumes. Both are verified against hash-bound live
evidence kept in `.discovery/` (evidence notes committed; raw probes are not).

## Source and verification map

| Boundary | Source | Verification |
|---|---|---|
| MCP entry and served surface | `agfields_mcp/mcp_server.py` | `tests/test_mcp_surface.py`, `tests/test_startup.py` |
| Credentials and the NASS boundary | `agfields_mcp/auth.py`, `agfields_mcp/config.py` | `tests/test_credentials_boundary.py` |
| Outbound requests (all domains) | `agfields_mcp/api/api_client_*.py` | `tests/test_api_nws.py`, `test_api_nexrad.py`, `test_api_terrain.py`, `test_api_soils.py`, `test_api_nass.py`, `test_api_offline.py` |
| AR2 record walker | `agfields_mcp/nexrad_ar2.py` | `tests/test_nexrad_ar2.py` |
| Terrain derivatives | `agfields_mcp/terrain.py` | `tests/test_terrain_derivatives.py` |
| Pre-I/O bounds and limits | `agfields_mcp/config.py` | `tests/test_limits.py` |
| Content registration | `agfields_mcp/connector_contracts.py`, `prompts/`, `skills/`, `ontology/` | `tests/test_connector_content.py` |
| Source declarations and ingest | `agfields_mcp/connector_sources.py`, `kg_ingest.py` | `tests/test_source_conformance.py` |
| Catalog parity (both directions) | `agfields_mcp/api_client.py` + `docs/usage.md` | `tests/test_inventory_parity.py` |
| Import hygiene (negative) | package imports | `tests/test_import_hygiene.py` |

The [capability specification](https://github.com/Knuckles-Team/agfields-mcp/blob/main/specs/agfields-mcp/spec.md)
defines the behavior and acceptance targets; requirement status is computed by
the delivery lifecycle (`pipelines-hook spec-status`), never hand-written.

The generated source does not prove live service behavior, published artifacts,
or deployed operation.
