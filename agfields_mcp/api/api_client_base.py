"""Shared plumbing for the vendored domain clients.

Every domain mixin talks HTTP through :meth:`ApiClientBase._get_json` /
``_get_text`` so tests can inject an ``httpx.MockTransport`` client and the
served tools share one timeout + contact user agent (FR-010, FR-013).
"""

from __future__ import annotations

from typing import Any

import httpx
from scion_sdk.exceptions import ApiError, AuthError


class ApiClientBase:
    """Holds the injected httpx client; constructed with none in production."""

    def __init__(self, client: httpx.Client | None = None) -> None:
        if client is None:
            from agfields_mcp.auth import build_http_client

            client = build_http_client()
        self._client = client

    @property
    def client(self) -> httpx.Client:
        return self._client

    def _get_json(self, url: str, params: dict[str, Any] | None = None) -> Any:
        resp = self._client.get(url, params=params)
        self._raise_for_status(resp, url)
        try:
            return resp.json()
        except ValueError as exc:
            raise ApiError(f"non-JSON response from {url}") from exc

    def _get_text(self, url: str, params: dict[str, Any] | None = None) -> str:
        resp = self._client.get(url, params=params)
        self._raise_for_status(resp, url)
        return resp.text

    def _get_bytes(self, url: str, params: dict[str, Any] | None = None) -> bytes:
        resp = self._client.get(url, params=params)
        self._raise_for_status(resp, url)
        return resp.content

    def _raise_for_status(self, resp: httpx.Response, url: str) -> None:
        if resp.status_code < 400:
            return
        body = resp.text[:200]
        if resp.status_code in (401, 403):
            raise AuthError(f"{resp.status_code} from {url}: {body}")
        raise ApiError(f"{resp.status_code} from {url}: {body}")
