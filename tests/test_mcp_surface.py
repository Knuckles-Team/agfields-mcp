"""Served-surface tests (FR-007, SC-001).

The served surface is introspected from one FastMCP instance built by the
six ``register_*_tools`` families, and bound to the served-surface table in
``docs/usage.md``: every documented stable identifier is served, and every
served tool is documented. Every tool is read-only and carries a description.
"""

from __future__ import annotations

import pathlib
import re

import anyio
import pytest
from fastmcp import FastMCP

from agfields_mcp import mcp_server

pytestmark = pytest.mark.spec("CONN-AGFIELDS-MCP-R007")

DOCS_USAGE = pathlib.Path(__file__).resolve().parent.parent / "docs" / "usage.md"

REGISTER_FAMILIES = (
    mcp_server.register_nws_tools,
    mcp_server.register_nexrad_tools,
    mcp_server.register_terrain_tools,
    mcp_server.register_soils_tools,
    mcp_server.register_nass_tools,
    mcp_server.register_system_tools,
)

#: The served-surface table rows in docs/usage.md: | `tool_id` | ... |
_TABLE_ROW = re.compile(r"^\|\s*`([a-z0-9_]+)`\s*\|")


def build_surface() -> FastMCP:
    mcp = FastMCP("agfields-mcp")
    for register in REGISTER_FAMILIES:
        register(mcp)
    return mcp


def documented_surface() -> set[str]:
    """The stable identifiers documented in the served-surface table."""
    documented: set[str] = set()
    for line in DOCS_USAGE.read_text().splitlines():
        match = _TABLE_ROW.match(line)
        if match:
            documented.add(match.group(1))
    return documented


def test_tool_catalog_matches_documented_surface():
    tools = anyio.run(build_surface().list_tools)
    served = {tool.name for tool in tools}
    documented = documented_surface()
    assert documented, "docs/usage.md carries no served-surface table"
    # Exact parity between the served surface and the documented surface.
    assert served == documented, (
        f"served-but-undocumented: {sorted(served - documented)}; "
        f"documented-but-unserved: {sorted(documented - served)}"
    )
    assert len(served) == 21  # SC-001
    for tool in tools:
        assert tool.annotations.read_only_hint is True, f"{tool.name} is not read-only"
        assert tool.description, f"{tool.name} has no description"
        # Every declared parameter carries a Field description.
        properties = (tool.parameters or {}).get("properties", {})
        for pname, schema in properties.items():
            assert schema.get("description"), f"{tool.name}.{pname} has no description"
