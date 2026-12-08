# CONN-AGFIELDS-MCP quickstart

Run the served proof from a fresh checkout after `uv sync --locked --extra test`:

- `uv run pytest tests/test_mcp_surface.py::test_tool_catalog_matches_documented_surface -q`
- `uv run pytest tests/test_inventory_parity.py -q`
- `uv run pytest -q` — the full offline suite; no live-network dependency

The served scenario is the in-process MCP client listing the 21 tools and binding each
identifier to its `Api` method; the parity scenario regenerates the catalog from code and
checks it two-directionally against the documented surface.
