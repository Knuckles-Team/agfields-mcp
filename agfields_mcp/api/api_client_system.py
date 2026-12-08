"""System domain — connector self-description (no external I/O)."""

from __future__ import annotations

from typing import Any

from agfields_mcp.api.api_client_base import ApiClientBase


class SystemApi(ApiClientBase):
    def system_health(self) -> dict[str, Any]:
        from agfields_mcp import version

        return {
            "status": "ok",
            "service": "agfields-mcp",
            "version": version(),
        }
