"""USDA NASS QuickStats client — the one keyed domain (FR-006).

Endpoints pinned from the official API page (hash-bound evidence
``.discovery/nass_api_page.html``): ``api_GET/``, ``get_counts/``,
``get_param_values/`` — all authenticated with a free API key sent as the
``key`` query parameter. A dummy key verified 401
``{"error":["unauthorized"]}`` (``.discovery/nass_apiGET_dummy.json``).

The key resolves server-side (:func:`agfields_mcp.auth.nass_api_key`) and is
never a tool argument or response field (FR-012).
"""

from __future__ import annotations

import re
from typing import Any

from scion_sdk.exceptions import ParameterError

from agfields_mcp import config
from agfields_mcp.api.api_client_base import ApiClientBase
from agfields_mcp.auth import nass_api_key

_PARAM_RE = re.compile(r"^[a-z][a-z0-9_]*$")


def _clean(filters: dict[str, Any]) -> dict[str, Any]:
    """Drop None values; reject unexpected empty keys deterministically."""
    return {k: v for k, v in filters.items() if v is not None and v != ""}


class NassApi(ApiClientBase):
    """One method per served NASS tool (catalog parity, FR-011)."""

    def nass_param_values(self, param: str) -> Any:
        """Distinct values a QuickStats parameter can take (e.g. ``sector_desc``)."""
        if not _PARAM_RE.match(param or ""):
            raise ParameterError(
                f"parameter name {param!r} is not a lowercase snake_case identifier"
            )
        return self._get_json(
            f"{config.NASS_BASE_URL}/get_param_values/",
            params={"key": nass_api_key(), "param": param},
        )

    def nass_counts(self, **filters: Any) -> dict[str, Any]:
        """Record counts matching QuickStats filters, grouped per the service."""
        params = {"key": nass_api_key(), **_clean(filters)}
        return self._get_json(f"{config.NASS_BASE_URL}/get_counts/", params=params)

    def nass_quickstats(
        self,
        commodity_desc: str | None = None,
        state_alpha: str | None = None,
        year: int | None = None,
        year_ge: int | None = None,
        year_le: int | None = None,
        statisticcat_desc: str | None = None,
        unit_desc: str | None = None,
        freq_desc: str | None = None,
        source_desc: str | None = None,
    ) -> dict[str, Any]:
        """Query published QuickStats records (JSON, bounded by the service's
        documented 50,000-records-per-call cap)."""
        if year is not None and (year < 1800 or year > 2200):
            raise ParameterError(f"year {year} out of plausible range")
        if year_ge is not None and year_ge < 1800:
            raise ParameterError(f"year_ge {year_ge} out of plausible range")
        if year_le is not None and year_le > 2200:
            raise ParameterError(f"year_le {year_le} out of plausible range")
        filters = _clean(
            {
                "commodity_desc": commodity_desc,
                "state_alpha": state_alpha,
                "year": year,
                "year__GE": year_ge,
                "year__LE": year_le,
                "statisticcat_desc": statisticcat_desc,
                "unit_desc": unit_desc,
                "freq_desc": freq_desc,
                "source_desc": source_desc,
                "format": "JSON",
            }
        )
        params = {"key": nass_api_key(), **filters}
        data = self._get_json(f"{config.NASS_BASE_URL}/api_GET/", params=params)
        if isinstance(data, list):
            records = data
        elif isinstance(data, dict):
            records = data.get("data") or data.get("results") or []
        else:
            records = []
        truncated = len(records) > config.NASS_MAX_RECORDS
        return {
            "count": min(len(records), config.NASS_MAX_RECORDS),
            "records": records[: config.NASS_MAX_RECORDS],
            "truncated": truncated,
            "filters_applied": sorted(filters),
        }
