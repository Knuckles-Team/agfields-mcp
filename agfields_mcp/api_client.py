"""``Api`` — the aggregate of the vendored domain clients.

Every public method is one served tool operation (FR-011 catalog parity):
the MCP surface in :mod:`agfields_mcp.mcp_server` registers exactly these
names, and ``tests/test_inventory_parity.py`` proves the correspondence in
both directions by introspection.
"""

from __future__ import annotations

from agfields_mcp.api.api_client_nass import NassApi
from agfields_mcp.api.api_client_nexrad import NexradApi
from agfields_mcp.api.api_client_nws import NwsApi
from agfields_mcp.api.api_client_soils import SoilsApi
from agfields_mcp.api.api_client_system import SystemApi
from agfields_mcp.api.api_client_terrain import TerrainApi


class Api(NwsApi, NexradApi, TerrainApi, SoilsApi, NassApi, SystemApi):
    """All agfields-mcp operations over one injected httpx client.

    Every mixin derives from :class:`ApiClientBase`, so the shared base
    resolves last in the MRO and ``Api(client=...)`` injects one transport
    for every domain (the shape tests and ``Depends(get_client)`` use).
    """
