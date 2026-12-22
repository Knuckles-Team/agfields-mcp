# CONN-AGFIELDS-MCP — Tasks

Governing spec: [spec.md](spec.md). Design: [plan.md](plan.md). Rows: [requirements.md](requirements.md).

Each task line reads `- [ ] T001 [P] [US1] <ID>-R012.4 description`. One task per requirement row; order is producer first — clients, then the served surface, then docs and gates.

- [x] T001 [US1] CONN-AGFIELDS-MCP-R001 NWS points→gridpoint chain and six served tools.
- [x] T002 [US2] CONN-AGFIELDS-MCP-R002 NEXRAD site catalog, day listing, AR2 scan index.
- [x] T003 [US3] CONN-AGFIELDS-MCP-R003 EPQS elevation point, profile, slope.
- [x] T004 [US3] CONN-AGFIELDS-MCP-R004 Pure deterministic terrain derivatives.
- [x] T005 [US4] CONN-AGFIELDS-MCP-R005 NRCS SSURGO map unit point and bbox queries.
- [x] T006 [US5] CONN-AGFIELDS-MCP-R006 NASS QuickStats keyed client.
- [x] T007 [US1] CONN-AGFIELDS-MCP-R007 Stable served-surface identifiers documented.
- [x] T008 [US1] CONN-AGFIELDS-MCP-R008 Explicit SDK content registration.
- [x] T009 [US1] CONN-AGFIELDS-MCP-R009 No retired connector-helper imports.
- [x] T010 [US1] CONN-AGFIELDS-MCP-R010 Mocked-transport tests only; live evidence separate.
- [x] T011 [US1] CONN-AGFIELDS-MCP-R011 Deterministic two-directional catalog parity.
- [x] T012 [US5] CONN-AGFIELDS-MCP-R012 Credential boundary: server-side resolution only.
- [x] T013 [US1] CONN-AGFIELDS-MCP-R013 Timeouts, contact user agent, pre-I/O bounds.
- [x] T014 [US1] CONN-AGFIELDS-MCP-R014 Serve the scion-sdk 0.16 line: move the pin, relock, and bind the test.
- [ ] T015 [US1] CONN-AGFIELDS-MCP-R015 Serve the surface through the package aggregator: keep the declaration module as the re-export, keep the served surface byte-identical and bind the differential test.
- [ ] T016 [US1] CONN-AGFIELDS-MCP-R016 Leave elevation and soils to the one owning connector.
  - Files: `agfields_mcp/api/api_client_terrain.py` (deleted), `agfields_mcp/api/api_client_soils.py` (deleted), `agfields_mcp/terrain.py`, new: `tests/test_one_source.py`.
  - Outcome: The test must read the served tool list and run each terrain tool with a given grid.
  - Refusal triggers: n/a: the row states no refusal.
  - Accept: `pytest tests/test_one_source.py::test_no_elevation_or_soil_client_is_left -q`.
