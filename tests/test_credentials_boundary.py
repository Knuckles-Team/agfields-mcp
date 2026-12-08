"""Credential boundary (FR-012, SC-003).

The only secret this connector handles is the NASS QuickStats key. It is
resolved server-side (``agfields_mcp.auth.nass_api_key``) and never appears
as a tool argument, a client-method parameter, or a response field.
"""

from __future__ import annotations

import inspect
import json

import pytest
from helpers import RequestCatcher, build_api, json_resp

from agfields_mcp import config
from agfields_mcp.api_client import Api

pytestmark = pytest.mark.spec("CONN-AGFIELDS-MCP-R012")

#: Parameter names that would mean a credential crossed the boundary
#: (exact names — ``scan_key`` and ``max_keys`` are archive/pagination
#: identifiers, not credentials).
FORBIDDEN_NAMES = {
    "api_key",
    "apikey",
    "key",
    "token",
    "access_token",
    "refresh_token",
    "password",
    "passwd",
    "secret",
    "client_secret",
    "credentials",
    "authorization",
    "auth",
}


def _credential_like(name: str) -> bool:
    return name.lower() in FORBIDDEN_NAMES


def test_no_credential_arguments():
    # Served-tool parameters: the FastMCP schema is the argument contract.
    import anyio
    from test_mcp_surface import build_surface

    tools = anyio.run(build_surface().list_tools)
    for tool in tools:
        properties = (tool.parameters or {}).get("properties", {})
        for pname in properties:
            assert not _credential_like(pname), (
                f"tool {tool.name} accepts credential-like argument {pname!r}"
            )
    # Vendored client method signatures: same rule one layer down.
    for name in sorted(dir(Api)):
        if name.startswith("_") or not callable(getattr(Api, name)):
            continue
        signature = inspect.signature(getattr(Api, name))
        for pname in signature.parameters:
            assert not _credential_like(pname), (
                f"Api.{name} accepts credential-like parameter {pname!r}"
            )


def test_key_not_in_responses(monkeypatch):
    monkeypatch.setenv(config.NASS_API_KEY_SETTING, "SUPERSECRETKEY123")
    catcher = RequestCatcher(lambda request: json_resp({"data": [{"value": "1"}]}))
    api = build_api(catcher)
    result = api.nass_quickstats(commodity_desc="CORN")
    # The key travels only as the request's query parameter ...
    assert catcher.params(0)["key"] == "SUPERSECRETKEY123"
    # ... and never surfaces in the response.
    assert "SUPERSECRETKEY123" not in json.dumps(result)
    assert "key" not in result
    counts = api.nass_counts(state_alpha="AR")
    assert "SUPERSECRETKEY123" not in json.dumps(counts)


def test_missing_key_refusal_names_the_environment_reference(monkeypatch):
    from scion_sdk.exceptions import AuthError

    from agfields_mcp.auth import nass_api_key

    monkeypatch.delenv(config.NASS_API_KEY_SETTING, raising=False)
    with pytest.raises(AuthError) as excinfo:
        nass_api_key()
    assert config.NASS_API_KEY_SETTING in str(excinfo.value)
    assert "server-side" in str(excinfo.value)
