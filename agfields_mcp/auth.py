"""Client factory and server-side credential resolution.

The only secret this connector handles is the NASS QuickStats key. It is
resolved here — server-side, from the ``AGFIELDS_NASS_API_KEY`` environment
reference — and is never a tool argument or a response field (FR-012).
"""

from __future__ import annotations

import threading

import httpx
from scion_sdk.config import setting
from scion_sdk.exceptions import AuthError

from agfields_mcp import config

_local = threading.local()


def build_http_client() -> httpx.Client:
    """Client with the contact user agent, a timeout, and no redirect chasing."""
    return httpx.Client(
        timeout=httpx.Timeout(config.HTTP_TIMEOUT_SECONDS),
        headers={"User-Agent": config.USER_AGENT, "Accept": "application/json"},
        follow_redirects=False,
    )


def get_client():
    """Thread-local :class:`~agfields_mcp.api_client.Api` reuse for served tool
    calls (the shape served tools receive through ``Depends(get_client)``)."""
    api = getattr(_local, "api", None)
    if api is None:
        from agfields_mcp.api_client import Api

        api = Api(build_http_client())
        _local.api = api
    return api


def nass_api_key() -> str:
    """Resolve the QuickStats key server-side; refuse with a config error."""
    key = setting(config.NASS_API_KEY_SETTING, None)
    if not key or not str(key).strip():
        raise AuthError(
            "NASS QuickStats requires a free API key. Set the "
            f"{config.NASS_API_KEY_SETTING} environment reference (keys are "
            "requested at https://quickstats.nass.usda.gov/api after agreeing "
            "to the NASS terms). Keys are resolved server-side and are never "
            "tool arguments."
        )
    return str(key).strip()
