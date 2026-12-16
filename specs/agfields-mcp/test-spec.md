# CONN-AGFIELDS-MCP — Test specification

Every implemented row in [`spec.md`](spec.md) binds to tests that exist and run. Tests run **offline** against injected mocked transports (FR-010); live endpoint evidence lives in `.discovery/DISCOVERY-EVIDENCE.md` and is reported separately, never inside pytest.

## Test layers

1. **Unit (pure functions)** — `tests/test_nexrad_ar2.py` (AR2 walker on synthetic byte streams), `tests/test_terrain_derivatives.py` (D8/flow/cut-fill on synthetic grids). No I/O, no mocking needed.
2. **Mocked-transport API tests** — `tests/test_api_*.py`: each vendored client exercised through `httpx.MockTransport` with response fixtures derived from the live discovery evidence (shapes, not secrets). Asserts request URLs, query params, pagination handling, error surfacing, and bound enforcement.
3. **Surface/parity tests** — `tests/test_mcp_surface.py`, `tests/test_inventory_parity.py`: tool identifiers, read-only annotations, two-directional catalog parity generated from code.
4. **Content/hygiene tests** — `tests/test_connector_content.py`, `tests/test_import_hygiene.py`, `tests/test_credentials_boundary.py`, `tests/test_limits.py`, `tests/test_api_offline.py`, `tests/test_startup.py`.

## Row to test entries

| Test ID | Requirement | Proving test |
|---|---|---|
| T-001 | `CONN-AGFIELDS-MCP-R001` | `tests/test_api_nws.py::test_points_lookup_chains_gridpoint` |
| T-002 | `CONN-AGFIELDS-MCP-R001` | `tests/test_api_nws.py::test_forecast_uses_points_urls` |
| T-003 | `CONN-AGFIELDS-MCP-R001` | `tests/test_api_nws.py::test_stations_near_filters_by_distance` |
| T-004 | `CONN-AGFIELDS-MCP-R001` | `tests/test_api_nws.py::test_alerts_query_kinds` |
| T-005 | `CONN-AGFIELDS-MCP-R002` | `tests/test_api_nexrad.py::test_scans_for_day_lists_prefix` |
| T-006 | `CONN-AGFIELDS-MCP-R002` | `tests/test_api_nexrad.py::test_scan_index_on_synthetic_ar2` |
| T-007 | `CONN-AGFIELDS-MCP-R002` | `tests/test_nexrad_ar2.py::test_volume_header_time_decode` |
| T-008 | `CONN-AGFIELDS-MCP-R002` | `tests/test_nexrad_ar2.py::test_multistream_bz2_walk` |
| T-009 | `CONN-AGFIELDS-MCP-R002` | `tests/test_nexrad_ar2.py::test_msg31_block_inventory` |
| T-010 | `CONN-AGFIELDS-MCP-R003` | `tests/test_api_terrain.py::test_elevation_point_parses_value` |
| T-011 | `CONN-AGFIELDS-MCP-R003` | `tests/test_api_terrain.py::test_profile_is_bounded` |
| T-012 | `CONN-AGFIELDS-MCP-R003` | `tests/test_api_terrain.py::test_slope_from_neighborhood` |
| T-013 | `CONN-AGFIELDS-MCP-R004` | `tests/test_terrain_derivatives.py::test_d8_directions_on_synthetic_surface` |
| T-014 | `CONN-AGFIELDS-MCP-R004` | `tests/test_terrain_derivatives.py::test_accumulation_and_sink_detection` |
| T-015 | `CONN-AGFIELDS-MCP-R004` | `tests/test_terrain_derivatives.py::test_cut_fill_volumes` |
| T-016 | `CONN-AGFIELDS-MCP-R004` | `tests/test_terrain_derivatives.py::test_grid_sample_refuses_oversized_bbox` |
| T-017 | `CONN-AGFIELDS-MCP-R005` | `tests/test_api_soils.py::test_mapunit_at_point_returns_attributes` |
| T-018 | `CONN-AGFIELDS-MCP-R005` | `tests/test_api_soils.py::test_bbox_query_is_bounded` |
| T-019 | `CONN-AGFIELDS-MCP-R006` | `tests/test_api_nass.py::test_refuses_without_key` |
| T-020 | `CONN-AGFIELDS-MCP-R006` | `tests/test_api_nass.py::test_key_sent_as_query_param` |
| T-021 | `CONN-AGFIELDS-MCP-R006` | `tests/test_api_nass.py::test_param_values_and_counts_passthrough` |
| T-022 | `CONN-AGFIELDS-MCP-R007` | `tests/test_mcp_surface.py::test_tool_catalog_matches_documented_surface` |
| T-023 | `CONN-AGFIELDS-MCP-R008` | `tests/test_connector_content.py::test_entry_points_declared` |
| T-024 | `CONN-AGFIELDS-MCP-R008` | `tests/test_connector_content.py::test_packaged_content_present` |
| T-025 | `CONN-AGFIELDS-MCP-R009` | `tests/test_import_hygiene.py::test_no_retired_imports` |
| T-026 | `CONN-AGFIELDS-MCP-R009` | `tests/test_import_hygiene.py::test_scion_sdk_imports_resolve` |
| T-027 | `CONN-AGFIELDS-MCP-R010` | `tests/test_api_offline.py::test_clients_use_injected_transport` |
| T-028 | `CONN-AGFIELDS-MCP-R011` | `tests/test_inventory_parity.py::test_api_tools_parity` |
| T-029 | `CONN-AGFIELDS-MCP-R011` | `tests/test_inventory_parity.py::test_inventory_is_deterministic` |
| T-030 | `CONN-AGFIELDS-MCP-R012` | `tests/test_credentials_boundary.py::test_no_credential_arguments` |
| T-031 | `CONN-AGFIELDS-MCP-R012` | `tests/test_credentials_boundary.py::test_key_not_in_responses` |
| T-032 | `CONN-AGFIELDS-MCP-R013` | `tests/test_limits.py::test_user_agent_and_timeout` |
| T-033 | `CONN-AGFIELDS-MCP-R013` | `tests/test_limits.py::test_bounds_refused_before_io` |
| T-034 | `CONN-AGFIELDS-MCP-R016` | `tests/test_repo_video_source.py::test_the_video_source_shape_is_valid` |
| T-035 | `CONN-AGFIELDS-MCP-R016` | `tests/test_repo_video_source.py::test_the_video_source_stays_inside_the_sentence_ceiling` |
| T-036 | `CONN-AGFIELDS-MCP-R016` | `tests/test_repo_video_source.py::test_the_video_source_names_its_grounding` |
| T-037 | `CONN-AGFIELDS-MCP-R016` | `tests/test_repo_video_source.py::test_the_video_source_holds_no_private_content` |
| T-038 | `CONN-AGFIELDS-MCP-R017` | `tests/test_repo_video_source.py::test_the_scene_content_digest_matches_the_sources` |
| T-039 | `CONN-AGFIELDS-MCP-R017` | `tests/test_repo_video_source.py::test_the_readme_links_the_video_by_release_asset_url` |

A row is only claimed implemented when its bound tests pass in the recorded gate run. Queued rows (`QR-*`) bind nothing yet by design.

## Gate commands

- `PYTHONPATH=. <sdk-venv>/bin/python3 -m pytest -q` (offline suite)
- `ruff check . && ruff format --check .`
- pre-commit where installable; unavailable checks are reported honestly, never faked.

## Failure modes

| Row | Invalid input | Missing dependency | Concurrency or race | Partial failure | Retry and idempotency | Timeout or limit | Authz boundary | Upgrade, migration, rollback |
|---|---|---|---|---|---|---|---|---|
| `CONN-AGFIELDS-MCP-R001` | `CONN-AGFIELDS-MCP-R001` (a coordinate or station id outside its range refuses) | `CONN-AGFIELDS-MCP-R001` (a point with no grid assignment refuses) | n/a: the tools hold no state | n/a: a failed chain call raises and returns no partial document | n/a: every call is an idempotent read | `CONN-AGFIELDS-MCP-R013` (every request carries the client timeout) | `CONN-AGFIELDS-MCP-R012` (the weather service needs no credential) | n/a: the tools hold no stored data |
| `CONN-AGFIELDS-MCP-R002` | `CONN-AGFIELDS-MCP-R002` (a bad site, date or scan key refuses) | `CONN-AGFIELDS-MCP-R002` (an unparsable scan refuses) | n/a: the tools hold no state | `CONN-AGFIELDS-MCP-R002` (a truncated listing carries a continuation flag) | n/a: every call is an idempotent read | `CONN-AGFIELDS-MCP-R013` (the scan byte bound and page cap apply) | `CONN-AGFIELDS-MCP-R012` (the archive is anonymous) | n/a: the tools hold no stored data |
| `CONN-AGFIELDS-MCP-R003` | `CONN-AGFIELDS-MCP-R003` (a bad coordinate or unit refuses) | `CONN-AGFIELDS-MCP-R003` (a point outside 3DEP coverage refuses) | n/a: the tools hold no state | `CONN-AGFIELDS-MCP-R003` (a profile with an uncovered sample refuses) | n/a: every call is an idempotent read | `CONN-AGFIELDS-MCP-R013` (the profile sample cap applies) | `CONN-AGFIELDS-MCP-R012` (the elevation service needs no credential) | n/a: the tools hold no stored data |
| `CONN-AGFIELDS-MCP-R004` | `CONN-AGFIELDS-MCP-R004` (an oversized or inverted grid refuses) | `CONN-AGFIELDS-MCP-R003` (the grid samples come from the elevation client) | n/a: the derivatives are pure functions of one grid | n/a: a grid with an uncovered cell refuses whole | `CONN-AGFIELDS-MCP-R004` (identical grids give identical results) | `CONN-AGFIELDS-MCP-R013` (the grid cell cap applies) | `CONN-AGFIELDS-MCP-R012` (no credential is involved) | n/a: the derivatives hold no stored data |
| `CONN-AGFIELDS-MCP-R005` | `CONN-AGFIELDS-MCP-R005` (a bad coordinate or inverted bbox refuses) | n/a: the soils service is the only dependency and its failure raises | n/a: the tools hold no state | `CONN-AGFIELDS-MCP-R005` (a capped answer carries a truncation flag) | n/a: every call is an idempotent read | `CONN-AGFIELDS-MCP-R013` (the feature cap applies) | `CONN-AGFIELDS-MCP-R012` (the soils service needs no credential) | n/a: the tools hold no stored data |
| `CONN-AGFIELDS-MCP-R006` | `CONN-AGFIELDS-MCP-R006` (an implausible year or unknown parameter refuses) | `CONN-AGFIELDS-MCP-R006` (a missing key refuses) | n/a: the tools hold no state | n/a: one request returns one document | n/a: every call is an idempotent read | `CONN-AGFIELDS-MCP-R013` (the client timeout applies) | `CONN-AGFIELDS-MCP-R012` (the key resolves server-side only) | n/a: the tools hold no stored data |
| `CONN-AGFIELDS-MCP-R007` | n/a: the table takes no input | `CONN-AGFIELDS-MCP-R011` (the table is checked against the code inventory) | n/a: the tools hold no state | n/a: the check reads two sources whole | n/a: every call is an idempotent read | n/a: no I/O beyond file reads | n/a: the table holds no credential or data | `CONN-AGFIELDS-MCP-R007` (a renamed tool fails the surface test) |
| `CONN-AGFIELDS-MCP-R008` | n/a: the entry points take no input | `CONN-AGFIELDS-MCP-R008` (a missing packaged file fails the content test) | n/a: the tools hold no state | n/a: content loads whole | n/a: every call is an idempotent read | n/a: no I/O beyond file reads | n/a: the content holds no credential | `CONN-AGFIELDS-MCP-R008` (a missing entry point fails the content test) |
| `CONN-AGFIELDS-MCP-R009` | n/a: the scan takes no input | n/a: the scan reads local sources | n/a: the tools hold no state | n/a: the scan reads local sources | n/a: every call is an idempotent read | n/a: no I/O beyond file reads | n/a: the scan holds no credential | `CONN-AGFIELDS-MCP-R009` (a retired import fails the scan) |
| `CONN-AGFIELDS-MCP-R010` | n/a: the guard takes no input | n/a: every test injects its own transport | n/a: the tools hold no state | n/a: the guard has one step | n/a: every call is an idempotent read | n/a: no network I/O occurs | n/a: the guard holds no credential | `CONN-AGFIELDS-MCP-R010` (a test that opens a socket fails) |
| `CONN-AGFIELDS-MCP-R011` | n/a: the inventory takes no input | `CONN-AGFIELDS-MCP-R007` (the usage table names each tool) | n/a: the tools hold no state | n/a: the inventory reads the code whole | `CONN-AGFIELDS-MCP-R011` (the inventory is deterministic) | n/a: no I/O beyond introspection | n/a: the inventory holds no credential | `CONN-AGFIELDS-MCP-R011` (an added method without a tool fails parity) |
| `CONN-AGFIELDS-MCP-R012` | `CONN-AGFIELDS-MCP-R012` (a credential argument fails the schema scan) | `CONN-AGFIELDS-MCP-R006` (a missing key refuses with a message and no value) | n/a: the tools hold no state | n/a: the scan reads the schema whole | n/a: every call is an idempotent read | n/a: no I/O beyond introspection | `CONN-AGFIELDS-MCP-R012` (the key never appears in a response) | n/a: the tools hold no stored data |
| `CONN-AGFIELDS-MCP-R013` | `CONN-AGFIELDS-MCP-R013` (an oversized ask refuses or clamps) | n/a: the bounds are local constants | n/a: the tools hold no state | n/a: a refused ask makes no request | n/a: every call is an idempotent read | `CONN-AGFIELDS-MCP-R013` (the client timeout applies) | `CONN-AGFIELDS-MCP-R012` (the bounds hold no credential) | n/a: the bounds hold no stored data |
| `CONN-AGFIELDS-MCP-R014` | n/a: the row reads a manifest and a lock, it takes no input | n/a: the dependency set is fixed by pyproject.toml | n/a: resolution is single-threaded at build time | n/a: the manifest and the lock resolve whole or not at all | n/a: reading them is a pure read | n/a: no I/O beyond the local files | n/a: the row holds no credential | `CONN-AGFIELDS-MCP-R014` (the bound test fails when a pin leaves the 0.16 line or the lock resolves another line) |
| `CONN-AGFIELDS-MCP-R015` | `CONN-AGFIELDS-MCP-R015` (a malformed aggregator re-export refuses at the reader, naming the module and the line). | `CONN-AGFIELDS-MCP-R015` (the reader follows the aggregator's in-package imports; without the reachable modules it reads nothing rather than a partial surface). | n/a: the audit reads the package offline and holds no shared state. | n/a: the audit reads every reachable module in one run and reports all gaps at once. | n/a: the read is deterministic over the package content. | n/a: the read sets no limit and walks the package only. | n/a: the audit reads the package and holds no credentials. | n/a: the re-export is a module shape inside the package; a rollback restores the single-module declaration file. |
| `CONN-AGFIELDS-MCP-R016` | `CONN-AGFIELDS-MCP-R016` (an empty sentence or a broken palette color refuses, named by the bound test) | n/a: the bound test reads no external service | n/a: one test process reads the files | n/a: validation refuses before any upload | n/a: the suite reruns identically | n/a: the suite bounds the run | n/a: the test reads the checkout only | n/a: no state persists between releases |
| `CONN-AGFIELDS-MCP-R017` | `CONN-AGFIELDS-MCP-R017` (a stale digest refuses before any upload) | n/a: the README holds a plain release URL | n/a: one release cuts per version | n/a: a missing asset fails the release procedure | n/a: cutting the release is idempotent | n/a: the release procedure bounds the run | n/a: only the owner cuts a release | n/a: a removed release fails the embed check |

## Row test entries

- `CONN-AGFIELDS-MCP-R016`: `tests/test_repo_video_source.py::test_the_video_source_shape_is_valid` (with the ceiling, grounding and privacy tests beside it): the committed source validates against its shape, stays inside the sentence ceiling, names the document each sentence echoes, and holds no private content.
- `CONN-AGFIELDS-MCP-R017`: `tests/test_repo_video_source.py::test_the_scene_content_digest_matches_the_sources` (with the release-asset embed test beside it): the recorded scene content digest matches the committed scene sources, and the README links the video by release asset URL.

- `CONN-AGFIELDS-MCP-R014`: `tests/test_scion_0_16.py::test_the_scion_sdk_0_16_line_is_served` — parses pyproject.toml, asserts every scion-sdk requirement holds >=0.16.0,<0.17, reads uv.lock for a resolved 0.16.x scion-sdk, and imports the SDK RefusalError the served refusals ride on.
- `CONN-AGFIELDS-MCP-R015`: `tests/test_surface_aggregator.py::test_the_served_surface_is_byte_identical` (planned): the served surface reads byte-identical through the declaration module alone and through the aggregator's reachable modules.
