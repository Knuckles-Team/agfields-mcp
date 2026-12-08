"""Catalog parity (FR-011, SC-001).

Every vendored client operation has exactly one served tool and every served
tool maps to one client operation — checked in both directions by
introspection, never by a hand-written list. The inventory is generated from
code and deterministic across builds.
"""

from __future__ import annotations

import inspect
import pathlib
import re

import anyio
import pytest

from agfields_mcp import mcp_server
from agfields_mcp.api_client import Api

pytestmark = pytest.mark.spec("CONN-AGFIELDS-MCP-R011")

ROOT = pathlib.Path(__file__).resolve().parent.parent


def api_operations() -> set[str]:
    """The public operations of the vendored ``Api`` aggregate."""
    return {
        name
        for name in dir(Api)
        if not name.startswith("_") and callable(getattr(Api, name))
    }


def served_tools() -> set[str]:
    from test_mcp_surface import build_surface

    return {tool.name for tool in anyio.run(build_surface().list_tools)}


def build_inventory() -> list[dict[str, object]]:
    """The generated catalog inventory: one row per served tool."""
    families = {
        "nws": "weather",
        "nexrad": "radar-archive",
        "terrain": "terrain-3dep",
        "soils": "soils-ssurgo",
        "nass": "statistics-quickstats",
        "system": "self",
    }
    inventory: list[dict[str, object]] = []
    for name in sorted(api_operations()):
        prefix = name.split("_", 1)[0]
        inventory.append(
            {
                "tool": name,
                "family": prefix,
                "domain": families.get(prefix, "unknown"),
                "signature": str(inspect.signature(getattr(Api, name))),
            }
        )
    return inventory


def test_api_tools_parity():
    operations = api_operations()
    tools = served_tools()
    # Both directions, exact: one operation per tool, one tool per operation.
    assert tools == operations, (
        f"served-without-operation: {sorted(tools - operations)}; "
        f"operation-without-tool: {sorted(operations - tools)}"
    )
    assert len(operations) == 21  # SC-001
    # All six register families exist and are callable (one per domain).
    for family in (
        mcp_server.register_nws_tools,
        mcp_server.register_nexrad_tools,
        mcp_server.register_terrain_tools,
        mcp_server.register_soils_tools,
        mcp_server.register_nass_tools,
        mcp_server.register_system_tools,
    ):
        assert callable(family)


def test_inventory_is_deterministic():
    first = build_inventory()
    second = build_inventory()
    assert first == second
    # Generated from code, ordered, and complete.
    assert first == sorted(first, key=lambda row: str(row["tool"]))
    assert len(first) == 21
    assert {row["tool"] for row in first} == api_operations()
    # No hand-written drift: the inventory matches the spec's served surface.
    spec = (ROOT / "specs" / "agfields-mcp" / "spec.md").read_text()
    for row in first:
        assert f"`{row['tool']}`" in spec or row["tool"] in spec, (
            f"{row['tool']} is served but never named in spec.md"
        )


def test_no_stale_scaffold_names_in_docs():
    """The served-surface docs carry the real tool identifiers, not scaffold placeholders."""
    usage = (ROOT / "docs" / "usage.md").read_text()
    assert "agfields-starter" not in usage
    stale = re.findall(r"Agfields Mcp (?:API|MCP Server)", usage)
    assert not stale, f"docs/usage.md still carries scaffold placeholders: {stale[:3]}"
