# AGENTS.md

<!-- agent-contract:start -->
## Agent contract

Tool-neutral rules for any AI agent or human working in this repository. This block is maintained by the fleet standard; edit outside the markers.

- **Owner boundary:** this repository owns one external system's calls, mappings and MCP tools (spec prefix `CONN-AGFIELDS-MCP-`); it depends on the connector SDK only. Feature routing across repositories: [ecosystem boundaries](https://github.com/Knuckles-Team/pipelines/blob/main/reference/ecosystem-boundaries.md).
- **Setup:** run `uv sync --locked`, then `uvx pre-commit install --hook-type pre-commit --hook-type pre-push`.
- **Gates:** `uvx pre-commit run --all-files` must pass before you push. Do not bypass hooks to get green.
- **Commits:** one logical change per commit with a `Spec: <ID>` trailer (or `Spec: none (<reason>)`), plus a `Co-Authored-By:` trailer naming the assisting agent. Stage explicit paths only; never `git add -A` or `git add .`. Use your own configured Git identity, never a tool or bot name.
- **Org rules:** [organization AGENTS.md](https://github.com/Knuckles-Team/.github/blob/main/AGENTS.md).
<!-- agent-contract:end -->

> Canonical guidance for any AI coding agent or human; tool-specific entry files
> (for example `CLAUDE.md`) only import this file. Edit this file.

## Tech stack & architecture

- Language/Version: Python `>=3.12, <3.15`
- Core libraries: `scion-sdk[mcp]` (transport, auth references, TLS, server
  policy, registration, content publication, ingestion transport), `httpx`
- Key principles: thin tools over a vendored API client; pure deterministic
  parsing; Pydantic for data validation; offline-by-construction tests.
- Architecture:
  - `agfields_mcp/api/` — one mixin per domain (`api_client_nws.py`,
    `api_client_nexrad.py`, `api_client_terrain.py`, `api_client_soils.py`,
    `api_client_nass.py`, `api_client_system.py`); all vendor request shaping,
    pagination caps, and error mapping lives here.
  - `agfields_mcp/api_client.py` — `Api` aggregates the domain mixins.
  - `agfields_mcp/mcp_server.py` — registers the 21 served tools; a tool
    identifier equals its `Api` method name, two-directionally parity-checked.
  - `agfields_mcp/nexrad_ar2.py`, `agfields_mcp/terrain.py` — pure AR2 record
    walker and terrain derivatives; no I/O, verified against hash-bound
    evidence in `.discovery/`.
  - `agfields_mcp/connector_sources.py`, `kg_ingest.py`, `ontology/` — typed
    source declarations and ingest mappings.
  - `agfields_mcp/prompts/`, `skills/`, `connector_contracts.py` — served
    content and the surface declaration; keep in sync with the served surface.
- Version: `pyproject.toml` is the only version source; the package reads it via
  `importlib.metadata` (`agfields_mcp.version()`). Never spell a `__version__`
  literal in a tracked Python file — SDK conformance rejects it.

## Commands (run these exactly)

```bash
# Installation (locked environment from the tracked uv.lock)
uv sync --locked --extra test

# Quality gates (shared pipelines hooks own scanner versions and gate policy)
uvx pre-commit run --all-files

# Tests (offline by construction: mocked transports, no sockets)
uv run pytest tests -q

# Documentation
uv run mkdocs build --strict
```

## Project structure quick reference

- MCP entry point → `agfields_mcp/mcp_server.py`
- Source code → `agfields_mcp/`
- Specs → `specs/agfields-mcp/` (prefix `CONN-AGFIELDS-MCP-`)
- Served-surface table → `docs/usage.md` (test-bound to the live server)
- Live-endpoint evidence → `.discovery/*.md` (hash-bound; raw probes are not committed)

## Code style & conventions

**Always:**
- Keep tools thin: Pydantic `Field` parameters, `Depends(get_client)`,
  `run_blocking` for sync `httpx` calls; tool docstrings are the LLM-facing
  descriptions.
- Put vendor quirks (URL chaining, pagination, framing, coverage semantics) in
  the `api/` mixins, never in tools.
- Enforce bounds before I/O (`agfields_mcp/config.py` constants).
- Include descriptive docstrings for all tools.

**Good example:**

```python
@mcp.tool()
def nws_points_lookup(latitude: float = Field(...), longitude: float = Field(...)) -> dict:
    """Resolve a coordinate to its NWS grid point and forecast URLs."""
    ...
```

## Dos and don'ts

**Do:**
- Run `pre-commit` before pushing changes.
- Keep served tool identifiers stable — the surface is a contract; rename only
  with a spec row and a parity-test update in the same change.
- Test real contract behavior with fakes at outbound boundaries; keep the suite
  offline (mocked transports).

**Don't:**
- Add new dependencies without checking `optional-dependencies` first; re-lock
  (`uv lock`) in the same change.
- Hardcode secrets. The NASS key is an operator environment reference resolved
  server-side; it is never a tool argument nor a response field.
- Import retired connector helpers (`agent_utilities.*`, `agent-connector-sdk`,
  `native_ingest`) — a negative test rejects them.
- Silence checks (`# noqa`, `SKIP=`, `--no-verify`) to force green.

## Safety & boundaries

**Always do:**
- Run lint/tests via `pre-commit`.
- Use `scion-sdk` base contracts for transport, credentials, TLS, and
  registration.

**Ask first:**
- Renaming or removing served tools; ontology or ingest-contract changes.

**Never do:**
- Commit `.env` files, resolved secrets, or raw discovery probes.
- Modify `scion-sdk` or pipelines files from within this package.

## Quality bar — leave the codebase clean (REQUIRED)

After completing any code change, run the project's pre-commit suite and drive
it **fully green** before committing:

```bash
uvx pre-commit run --all-files
```

Resolve **every** issue it reports — failures, lint errors, and warnings —
**including problems that pre-date the change**. Do not silence checks to force
green unless the exception is documented here as a known, unavoidable
limitation. If a check legitimately cannot pass, stop and explain why rather
than bypassing it.

## Version & lockfile edict

1. **Never hand-edit a version string.** `pyproject.toml` holds the only
   version; the package reads installed metadata. There is no `.bumpversion.cfg`
   and no `__version__` literal by design.
2. **Re-lock on every dependency change.** After editing `pyproject.toml`
   deps/extras, run `uv lock` and commit `uv.lock` in the SAME change. The
   committed `uv.lock` is the Dependabot/security surface.
3. **Patch CVEs with a version floor at the source, then re-lock.**

## Upstream currency edict

Target the newest upstream release. A conservative upstream pin is a hypothesis,
not a fact — test it, don't inherit it. Forward-fix only: when an upgrade
breaks something, fix the break to proceed; do not pin backwards, vendor a
fork, or route around it. Deprecations are fixed on sight, in code AND in
tests — never silenced with a filter. Adopt upstream features rather than
reimplementing them.

## Specs: extend first

Find the spec row that owns the behavior before any code change. Search with
`git grep -n "<term>" -- specs`. Cite the row ID in the commit `Spec:` trailer.
Extend the owning spec before any new spec text. Queued requirements
(`QR-001`…`QR-006`) are specified, not implemented; promoting one to an
active row requires its bound test. Create a new spec only for a capability
that no spec owns. Audits, reviews, and carry-overs land in the owning spec.
The rules are the ecosystem [spec standard](https://github.com/Knuckles-Team/pipelines/blob/main/reference/spec-standard.md).

## ⛔ No scratch or temporary files in repository

**NEVER write any of the following to this repository:**
- Temporary test scripts (`test_*.py`, `debug_*.py` outside of `tests/`)
- Scratch scripts or experimental one-off files
- Log files (`.log`, `.txt` command output)
- Any file that is NOT production source code, tests in `tests/`, or documentation

**Why:** these files expose private filesystem paths, credentials, and internal
infrastructure details when pushed publicly.

**Where to put scratch work instead:** outside the repository; keep test scripts
in `tests/` following proper pytest conventions. Before finishing a task, run
`git status` and confirm no stray root files were added.
