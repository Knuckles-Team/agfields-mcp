# CONN-AGFIELDS-MCP — Test specification

Every implemented row in [`spec.md`](spec.md) binds to tests that exist and run. Tests run **offline** against injected mocked transports (FR-010); live endpoint evidence lives in `.discovery/DISCOVERY-EVIDENCE.md` and is reported separately, never inside pytest.

## Test layers

1. **Unit (pure functions)** — `tests/test_nexrad_ar2.py` (AR2 walker on synthetic byte streams), `tests/test_terrain_derivatives.py` (D8/flow/cut-fill on synthetic grids). No I/O, no mocking needed.
2. **Mocked-transport API tests** — `tests/test_api_*.py`: each vendored client exercised through `httpx.MockTransport` with response fixtures derived from the live discovery evidence (shapes, not secrets). Asserts request URLs, query params, pagination handling, error surfacing, and bound enforcement.
3. **Surface/parity tests** — `tests/test_mcp_surface.py`, `tests/test_inventory_parity.py`: tool identifiers, read-only annotations, two-directional catalog parity generated from code.
4. **Content/hygiene tests** — `tests/test_connector_content.py`, `tests/test_import_hygiene.py`, `tests/test_credentials_boundary.py`, `tests/test_limits.py`, `tests/test_api_offline.py`, `tests/test_startup.py`.

## Row → test map

See [`requirements.md`](requirements.md) — identical bindings. A row is only claimed implemented when its bound tests pass in the recorded gate run; queued rows (`QR-*`) bind nothing yet by design.

## Gate commands

- `PYTHONPATH=. <sdk-venv>/bin/python3 -m pytest -q` (offline suite)
- `ruff check . && ruff format --check .`
- pre-commit where installable; unavailable checks are reported honestly, never faked.
