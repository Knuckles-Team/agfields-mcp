"""The agfields-mcp connector package.

Agricultural field intelligence for the Knuckles-Team fleet: NWS weather,
the NEXRAD Level II radar archive catalog, USGS 3DEP elevation with
deterministic terrain derivatives, NRCS SSURGO soils, and keyed NASS
QuickStats. One declared connector identity: the fleet name.

The version comes from the installed distribution metadata (never spelled
in a module); :func:`version` reads it.
"""

from __future__ import annotations

from importlib.metadata import version as _distribution_version

from scion_sdk.connector import Connector

from agfields_mcp.api_client import Api
from agfields_mcp.auth import get_client

#: The distribution name the metadata is read from.
DISTRIBUTION = "agfields-mcp"


def version() -> str:
    """The connector version from installed distribution metadata."""
    return _distribution_version(DISTRIBUTION)


#: The one declared connector identity: the fleet name. The served MCP
#: surface is the bare-named tool set ``agfields_mcp.mcp_server`` registers
#: (one thin tool per vendored ``Api`` operation); the SDK is not asked to
#: auto-register the client methods as well, so each operation is served
#: exactly once under its documented stable identifier.
connector = Connector(
    instructions=(
        "Agricultural field-intelligence connector: NWS forecast, "
        "observations and alerts; NEXRAD radar scan listing and AR2 scan "
        "index; USGS 3DEP elevation point queries with deterministic "
        "terrain derivatives (slope, profile, grid, D8 flow, cut-and-fill); "
        "NRCS SSURGO soil map units; and USDA NASS QuickStats (keyed via "
        "AGFIELDS_NASS_API_KEY, resolved server-side). All tools are "
        "read-only."
    ),
    tools="agfields_mcp.mcp_server",
)

__all__ = ["Api", "connector", "get_client", "version"]
