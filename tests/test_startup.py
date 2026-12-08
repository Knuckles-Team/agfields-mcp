"""Startup test: the package imports cold, the connector identity resolves,
the whole served surface registers on one FastMCP instance, and the system
tool answers offline through the injected client (test-spec layer 4).
"""

from __future__ import annotations

import asyncio
import pathlib
import tomllib

import anyio
import pytest
from fastmcp import FastMCP
from helpers import build_api, refusing_responder
from test_mcp_surface import REGISTER_FAMILIES, build_surface

import agfields_mcp
from agfields_mcp.api_client import Api

pytestmark = [
    pytest.mark.spec("CONN-AGFIELDS-MCP-R007"),
    pytest.mark.spec("CONN-AGFIELDS-MCP-R011"),
]

ROOT = pathlib.Path(__file__).resolve().parent.parent


def test_package_and_connector_import():
    # The version comes from installed metadata and matches the packaging.
    declared = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"][
        "version"
    ]
    assert agfields_mcp.version() == declared
    assert agfields_mcp.connector is not None
    assert type(agfields_mcp.connector).__name__ == "Connector"
    # No module spells its own version (SDK conformance: metadata is the source).
    assert not hasattr(agfields_mcp, "__version__")


def test_surface_registers_on_one_instance():
    mcp = FastMCP("agfields-mcp")
    for register in REGISTER_FAMILIES:
        register(mcp)
    tools = anyio.run(mcp.list_tools)
    assert len(tools) == 21


def test_system_health_answers_offline():
    tools = {tool.name: tool for tool in anyio.run(build_surface().list_tools)}
    health = tools["system_health"]
    api = build_api(refusing_responder("system_health reached I/O"))
    result = asyncio.run(health.fn(client=api))
    assert result == {
        "status": "ok",
        "service": "agfields-mcp",
        "version": agfields_mcp.version(),
    }
    assert isinstance(api, Api)
