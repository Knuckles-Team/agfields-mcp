# CONN-AGFIELDS-MCP — Requirements

 Owning spec: [`spec.md`](spec.md). IDs here are the same rows; this file is the requirement inventory view.

| Row | Requirement (summary) | Bound test |
|---|---|---|
| `CONN-AGFIELDS-MCP-R001` | NWS points→gridpoint chain; six served tools | `tests/test_api_nws.py` (4 tests) |
| `CONN-AGFIELDS-MCP-R002` | NEXRAD site catalog, day listing, AR2 scan index | `tests/test_api_nexrad.py`, `tests/test_nexrad_ar2.py` |
| `CONN-AGFIELDS-MCP-R003` | EPQS elevation point, profile, slope | `tests/test_api_terrain.py` |
| `CONN-AGFIELDS-MCP-R004` | Pure deterministic terrain derivatives (grid, D8, cut-fill) | `tests/test_terrain_derivatives.py` |
| `CONN-AGFIELDS-MCP-R005` | NRCS SSURGO map unit point + bbox queries | `tests/test_api_soils.py` |
| `CONN-AGFIELDS-MCP-R006` | NASS QuickStats keyed client (param values, counts, query) | `tests/test_api_nass.py` |
| `CONN-AGFIELDS-MCP-R007` | Stable served-surface identifiers documented | `tests/test_mcp_surface.py` |
| `CONN-AGFIELDS-MCP-R008` | Explicit SDK content registration (entry points, packaged content) | `tests/test_connector_content.py` |
| `CONN-AGFIELDS-MCP-R009` | No retired connector-helper imports; SDK imports resolve | `tests/test_import_hygiene.py` |
| `CONN-AGFIELDS-MCP-R010` | Mocked-transport tests only; live evidence separate and hash-bound | `tests/test_api_offline.py` |
| `CONN-AGFIELDS-MCP-R011` | Deterministic two-directional catalog parity | `tests/test_inventory_parity.py` |
| `CONN-AGFIELDS-MCP-R012` | Credential boundary: server-side resolution only | `tests/test_credentials_boundary.py` |
| `CONN-AGFIELDS-MCP-R013` | Timeouts, contact user agent, pre-I/O bounds | `tests/test_limits.py` |
| QR-001 … QR-006 (queued) | Queued domains (specified, not implemented; see spec.md) | n/a until implemented |

Status is computed by the delivery lifecycle (`status.json`), never written by hand.