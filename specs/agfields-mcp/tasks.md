# CONN-AGFIELDS-MCP — Tasks

Implementation order (spec rows first, code second, per owner directive). Status is computed by the delivery lifecycle; do not hand-write status here or in `status.json`.

- [x] T001 — Bounded live discovery + hash-bound evidence (`.discovery/`), NEXRAD AR2 format verification.
- [x] T002 — Owning spec rows + bound-test map (`spec.md`, `requirements.md`, `test-spec.md`), queued-domain rows.
- [ ] T003 — Package rewrite to the `scion-sdk` connector template: `pyproject.toml`, `__init__.py` (`Connector`), entry points, console script.
- [ ] T004 — Vendored API clients: `api/api_client_nws.py`, `api_client_nexrad.py`, `api_client_terrain.py`, `api_client_soils.py`, `api_client_nass.py`, `api_client_system.py`, `api_client.py` (`Api` mixin).
- [ ] T005 — Pure modules: `nexrad_ar2.py` (AR2 walker), `terrain.py` (derivatives).
- [ ] T006 — `auth.py` (client factory, NASS key resolution), `config.py` (settings: base URLs, contact, bounds).
- [ ] T007 — Served surface: `mcp_server.py` (`register_*_tools(mcp)` per domain), stable tool identifiers.
- [ ] T008 — Content: prompts, skills, ontology (`ontology/agfields.ttl`, `ontology/mappings/source.yaml`), `connector_sources.py`, `kg_ingest.py`.
- [ ] T009 — Tests per `test-spec.md` (offline, mocked transports, synthetic AR2 fixtures).
- [ ] T010 — Gates: pytest green, ruff clean, pre-commit reported honestly.
- [ ] T011 — Docs: served-surface table in `docs/usage.md`, environment notes (SDK venv borrowing), removal note for the retired scaffold artifacts.
- [ ] T012 — Owner-gated publication remainder (repo, PR) recorded in the lane report; no merge by this lane.