# CONN-AGFIELDS-MCP — Agricultural field-intelligence sources

Owner: agfields-mcp. The shared connector SDK owns reusable transport, authentication, MCP, and ingest contracts; pipelines owns quality gates and delivery rendering.

Component: Connector

An operator queries agricultural field intelligence through one governed integration boundary: NWS forecast/observations/alerts, the NEXRAD radar archive scan catalog and per-scan index, USGS 3DEP elevation point queries with deterministic terrain derivatives, NRCS SSURGO soil map units, and keyed NASS QuickStats. Every served tool is thin over a vendored API client; credentials never appear in tool arguments.

## Scope and owner

The `agfields-mcp` repository owns the external-system operations and source mappings below.

Code: `agfields_mcp/` (package), `agfields_mcp/api/` (vendored clients), `agfields_mcp/nexrad_ar2.py`, `agfields_mcp/terrain.py`, `agfields_mcp/mcp_server.py` (served surface), `agfields_mcp/connector_sources.py` (ingest declarations), `tests/`.

Evidence: `.discovery/DISCOVERY-EVIDENCE.md` (bounded live probes, hash-bound) and `.discovery/AR2-NEXRAD-VERIFIED.md` (NEXRAD AR2 format verification).

## Non-goals

This specification grants no service access, credential creation, deployment, or approval exception. The connector must not implement a graph engine, independent policy authority, or duplicate SDK runtime. Publication (registry, package index, fleet registration) is owner-gated and out of scope for this spec.

## User Scenarios & Testing

### User Story 1 - Field weather (Priority: P1)

Given a lat/lon, the operator resolves the NWS grid point and reads forecast, hourly forecast, nearby observation stations, the latest observation, and active alerts.

**Acceptance Scenarios**:

1. **Given** a coordinate, **When** the points lookup runs, **Then** the reply carries the grid id and the forecast URLs used by later calls (no redirect-following needed).
2. **Given** a zone or state, **When** alerts are requested, **Then** active alerts come back for that query kind only (`area`, `zone`, or `point`).

### User Story 2 - Radar scans (Priority: P1)

Given a radar site and day, the operator lists archive scans and indexes one scan without decoding moment values.

**Acceptance Scenarios**:

1. **Given** a site and date, **When** scans are listed, **Then** the reply carries object keys, sizes, and the pagination token.
2. **Given** one scan object, **When** indexed, **Then** the reply carries the record-type census, observation-time range decoded from the AR2 volume header, elevation cuts, and the moment-block inventory (name, gate count, spacing) — no moment-value decoding.

### User Story 3 - Terrain from 3DEP (Priority: P1)

Given coordinates, the operator reads ground elevation and derives slope, a profile, a sampled grid, D8 flow direction/accumulation with sink detection, and a cut-and-fill estimate against a target grade. Derivatives are deterministic functions of sampled elevations.

### User Story 4 - Soils (Priority: P1)

Given a coordinate or bounding box, the operator reads SSURGO map units (symbol, name, key, survey area, farmland classification, capability class) from the NRCS geodata platform.

### User Story 5 - Keyed statistics (Priority: P1)

Given a configured QuickStats key (server-side only), the operator discovers parameter values, counts records, and queries published statistics. Without a key every NASS tool refuses with a configuration error naming the environment reference.

### Edge Cases

- A NEXRAD scan whose AR2 walk desynchronizes refuses with a parse error instead of returning a partial index.
- A terrain sample grid that exceeds its bound refuses before any request is made.
- An EPQS point outside coverage returns the service error, not a fabricated elevation.
- A soils bbox asking for more records than the service maximum clamps the ask to that maximum and sets `possibly_truncated` when the cap is reached.
- NASS `401` or `403` surfaces as `AuthError` with the status and URL, never as a silent empty result. Only a missing key names `AGFIELDS_NASS_API_KEY`.

## Requirements

- **FR-001**: The NWS client chains `/points/{lat},{lon}` to gridpoint endpoints and serves six tools: `nws_points_lookup`, `nws_forecast_daily`, `nws_forecast_hourly`, `nws_stations_near`, `nws_observations_latest`, `nws_alerts_active`. Rows: `CONN-AGFIELDS-MCP-R001`. Tests: `tests/test_api_nws.py::test_points_lookup_chains_gridpoint`, `tests/test_api_nws.py::test_forecast_uses_points_urls`, `tests/test_api_nws.py::test_stations_near_filters_by_distance`, `tests/test_api_nws.py::test_alerts_query_kinds`.
- **FR-002**: The NEXRAD domain serves three tools over the anonymous `unidata-nexrad-level2` archive: `nexrad_sites_near` (WSR-88D catalog filter + haversine), `nexrad_scans_for_day` (bounded S3 list with continuation token), `nexrad_scan_index` (bounded download, AR2 record census, volume-header time decode, moment-block inventory). Rows: `CONN-AGFIELDS-MCP-R002`. Tests: `tests/test_api_nexrad.py::test_scans_for_day_lists_prefix`, `tests/test_api_nexrad.py::test_scan_index_on_synthetic_ar2`, `tests/test_nexrad_ar2.py::test_volume_header_time_decode`, `tests/test_nexrad_ar2.py::test_multistream_bz2_walk`, `tests/test_nexrad_ar2.py::test_msg31_block_inventory`.
- **FR-003**: The terrain client serves `terrain_elevation_point`, `terrain_elevation_profile`, and `terrain_slope_at_point` over the keyless EPQS `/v1/json` endpoint. Rows: `CONN-AGFIELDS-MCP-R003`. Tests: `tests/test_api_terrain.py::test_elevation_point_parses_value`, `tests/test_api_terrain.py::test_profile_is_bounded`, `tests/test_api_terrain.py::test_slope_from_neighborhood`.
- **FR-004**: Terrain derivatives are pure deterministic functions in `agfields_mcp/terrain.py` (no I/O) served by `terrain_grid_sample`, `terrain_flow_analysis` (D8 direction/accumulation, sink detection), and `terrain_cut_fill_estimate` (volume vs target grade). Rows: `CONN-AGFIELDS-MCP-R004`. Tests: `tests/test_terrain_derivatives.py::test_d8_directions_on_synthetic_surface`, `tests/test_terrain_derivatives.py::test_accumulation_and_sink_detection`, `tests/test_terrain_derivatives.py::test_cut_fill_volumes`, `tests/test_terrain_derivatives.py::test_grid_sample_refuses_oversized_bbox`.
- **FR-005**: The soils client serves `soils_mapunit_at_point` and `soils_mapunits_in_bbox` against the NRCS geodata `soils/cg_soils` MUPolygon layer, returning the published SSURGO fields. Rows: `CONN-AGFIELDS-MCP-R005`. Tests: `tests/test_api_soils.py::test_mapunit_at_point_returns_attributes`, `tests/test_api_soils.py::test_bbox_query_is_bounded`.
- **FR-006**: The NASS client serves `nass_param_values`, `nass_counts`, and `nass_quickstats`; the key resolves server-side from the `AGFIELDS_NASS_API_KEY` environment reference and is sent as the `key` query parameter; missing or invalid keys refuse with a credential error. Rows: `CONN-AGFIELDS-MCP-R006`. Tests: `tests/test_api_nass.py::test_refuses_without_key`, `tests/test_api_nass.py::test_key_sent_as_query_param`, `tests/test_api_nass.py::test_param_values_and_counts_passthrough`.
- **FR-007**: Every served tool has a stable documented identifier; `docs/usage.md` carries a served-surface table binding each identifier to its client operation so downstream rows can bind exactly. Rows: `CONN-AGFIELDS-MCP-R007`. Tests: `tests/test_mcp_surface.py::test_tool_catalog_matches_documented_surface`.
- **FR-008**: The connector registers its packaged content explicitly through SDK entry points (`scion_sdk.connector`, `scion_sdk.prompt_providers`) and ships prompts, skills, and ontology in-package. Rows: `CONN-AGFIELDS-MCP-R008`. Tests: `tests/test_connector_content.py::test_entry_points_declared`, `tests/test_connector_content.py::test_packaged_content_present`.
- **FR-009**: The package imports no retired connector helpers: no `agent_utilities.*`, no `agent-connector-sdk`, no `native_ingest`; every `scion_sdk` import resolves at runtime. Rows: `CONN-AGFIELDS-MCP-R009`. Tests: `tests/test_import_hygiene.py::test_no_retired_imports`, `tests/test_import_hygiene.py::test_scion_sdk_imports_resolve`.
- **FR-010**: All API tests run against injected mocked transports and never open a network socket; live endpoint evidence is separate, bounded, and hash-bound in `.discovery/`. Rows: `CONN-AGFIELDS-MCP-R010`. Tests: `tests/test_api_offline.py::test_clients_use_injected_transport`.
- **FR-011**: Catalog parity is deterministic: every vendored client operation has exactly one served tool and every served tool maps to one client operation; the inventory is generated from code, not hand-written. The catalog also serves `system_health` (connector self-description; no external I/O). Rows: `CONN-AGFIELDS-MCP-R011`. Tests: `tests/test_inventory_parity.py::test_api_tools_parity`, `tests/test_inventory_parity.py::test_inventory_is_deterministic`.
- **FR-012**: Credentials never appear in tool arguments or responses; the only secret is the NASS key resolved server-side. Rows: `CONN-AGFIELDS-MCP-R012`. Tests: `tests/test_credentials_boundary.py::test_no_credential_arguments`, `tests/test_credentials_boundary.py::test_key_not_in_responses`.
- **FR-013**: Every outbound request carries a timeout and the configured contact user agent; a grid beyond the cell cap refuses before any I/O, profile samples, scan listings and bbox record counts clamp to their caps, and the scan download refuses once the byte bound is exceeded (from the declared length or during the stream). Rows: `CONN-AGFIELDS-MCP-R013`. Tests: `tests/test_limits.py::test_user_agent_and_timeout`, `tests/test_limits.py::test_bounds_refused_before_io`.

## Queued domains (specified, not implemented)

Status is computed by the delivery lifecycle; these rows record owner-approved backlog with source research so nothing is silently deferred. Each queued row becomes implemented only through a future revision of this spec with bound tests.

- **QR-001 Satellite/drone imagery** (sentinel/harvest windows): source research — public STAC endpoints (Element 84, Microsoft Planetary Computer) vs commercial; auth posture — some public, some keyed; bound-test plan — mocked STAC search + pagination fixtures. Rows: `CONN-AGFIELDS-MCP-QR-001`. Status: QUEUED.
- **QR-002 Yield-monitor maps** (Revere, John Deere Operations Center exports): source research — vendor exports are file-drop, not stable public APIs; auth posture — dealer credentials, not owner-serviceable; bound-test plan — fixture-parser suite once a stable schema exists. Rows: `CONN-AGFIELDS-MCP-QR-002`. Status: QUEUED.
- **QR-003 Equipment telemetry/RTK** (JD Ops Center, RTK corrections): source research — proprietary telemetry APIs; auth posture — OEM/dealer keys; bound-test plan — none until an owner-accessible feed exists. Rows: `CONN-AGFIELDS-MCP-QR-003`. Status: QUEUED.
- **QR-004 Commodity futures and live quotes**: source research — licensed market-data posture (exchange licensing, redistribution limits); auth posture — keyed/licensed; bound-test plan — mocked quote fixtures + license-posture gate. Rows: `CONN-AGFIELDS-MCP-QR-004`. Status: QUEUED.
- **QR-005 Historical plats / georeferenced maps**: source research — county recorder portals are heterogeneous; auth posture — mixed, mostly keyless HTML; bound-test plan — per-county adapter conformance suite. Rows: `CONN-AGFIELDS-MCP-QR-005`. Status: QUEUED.
- **QR-006 RMA/FSA/ARC-PLC policy feeds**: source research — USDA policy documents and farm-service-center data; auth posture — some keyed (data.gov gateway), some bulk files; bound-test plan — mocked document fetch + schema validation. Rows: `CONN-AGFIELDS-MCP-QR-006`. Status: QUEUED.

## Success Criteria

- **SC-001**: All 21 served tools register from one FastMCP surface with read-only annotations and stable identifiers; catalog parity is exact in both directions. Rows: `CONN-AGFIELDS-MCP-R011`.
- **SC-002**: The full test suite passes offline (mocked transports) with zero live-network dependencies; live evidence stays in `.discovery/` with hashes. Rows: `CONN-AGFIELDS-MCP-R010`.
- **SC-003**: A missing NASS key refuses every NASS tool with a message naming `AGFIELDS_NASS_API_KEY`; no tool argument accepts a credential. Rows: `CONN-AGFIELDS-MCP-R006`, `CONN-AGFIELDS-MCP-R012`.
- **SC-004**: Terrain derivatives are bit-identical across runs for identical sampled grids (pure functions, unit-tested without I/O). Rows: `CONN-AGFIELDS-MCP-R004`.

## Assumptions

- The five source services stay keyless and public, except NASS QuickStats, whose free key the operator configures server-side.
- The NEXRAD archive stays anonymously readable on the `unidata-nexrad-level2` bucket; the retired bucket is not used.
- EPQS stays the keyless 3DEP point service; a coverage miss is a service error, not data to fabricate.
- `scion-sdk` owns the connector runtime, content registration, and ingest contracts this package consumes.

## Cross-connector use cases

The onboarding video family follows the fleet's shared video pattern: every connector commits its own narration source and digest record, the explainer-video production skill renders it offline, and the hosting rule owned in pipelines publishes it as a release asset. The competency questions below answer the family's own surface; no cross-connector join enters the source.

### CQ-1 What does the connector video state?

- Join keys: none — the narration source joins no ontology classes; the scene content digest is the family's only identity.
- OWL: none — the family declares no properties and enters no vocabulary; the words are prose, not triples.
- SHACL: none — no shapes are declared; the bound test holds the JSON shape and the sentence ceilings instead.
- UQL: none — no graph queries exist; the surface is the README embed and the release asset.
- Source: `docs/video/script.json` — one sentence per beat; every sentence echoes a beat of this repository's README and the bound test proves the grounding.
- Refusal: an empty sentence or a broken palette color refuses by index or slot, named by the bound test; the family never keeps a half state.
- Bound: the narration adds no claim the connector's own documents do not already state; the ceiling and grounding tests hold the line.

### CQ-2 Where does the video publish and who hosts it?

- Join keys: none — publication joins no classes; the release asset URL is the stable identity.
- OWL: none — the hosting rule declares no ontology; it is a publication policy.
- SHACL: none — the release procedure gates the assets, not a graph; the bound test holds the embed vectors.
- UQL: none — no graph queries exist; consumers read the README link.
- Hosting rule: pipelines' video hosting rule (cited in prose above) — the video publishes as a release asset of the dedicated immutable `video-<version>` release; the Pages deploy carries zero video bytes.
- Embed: the README links the video and its poster by release asset URL; the bound test holds the embed vectors.
- Render: the explainer-video production skill renders offline under its own gates; the connector consumes it by reference and never vendors it.

### CQ-3 When does the video re-render?

- Join keys: none — the re-render rule keys on the scene content digest alone.
- OWL: none — the digest is a hash of the committed JSON, not an ontology record.
- SHACL: none — the digest check in the bound test is the only shape the record holds.
- UQL: none — no graph queries exist; the suite reads the record directly.
- Digest: the scene content digest recorded in `docs/video/digest.json` is the SHA-256 of the canonical JSON of the two scene sources, hashed in name order.
- Rule: a scene edit changes the digest and the video re-renders only when the digest changes; the bound test holds the digest vectors.
- Ownership: this connector owns the words, the palette and the digest record; the encoder and the hosting rule stay with their owners.
