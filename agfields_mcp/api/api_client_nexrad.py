"""NEXRAD archive client — anonymous S3 list/get over the ``unidata-nexrad-
level2`` archive plus the AR2 scan index (FR-002).

The retired ``noaa-nexrad-level2`` bucket is dead (403 since its 2025-09-01
deprecation); this client pins the current archive. Listing is page-bounded;
index downloads are byte-bounded; the AR2 walk refuses desynchronized files
instead of returning partial indices.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from datetime import datetime
from typing import Any

from scion_sdk.exceptions import ApiError, ParameterError

from agfields_mcp import config, nexrad_ar2, terrain
from agfields_mcp.api.api_client_base import ApiClientBase

_S3_NS = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}
_SITE_RE = re.compile(r"^[A-Za-z0-9]{4}$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_SCAN_KEY_RE = re.compile(
    r"^(\d{4})/(\d{2})/(\d{2})/([A-Za-z0-9]{4})/\4\d{8}_\d{6}_V06$"
)


def _check_site(site: str) -> str:
    if not _SITE_RE.match(site or ""):
        raise ParameterError(
            f"radar site {site!r} is not a 4-character WSR-88D identifier"
        )
    return site.upper()


def _check_date(date: str) -> None:
    if not _DATE_RE.match(date or ""):
        raise ParameterError(f"date {date!r} must be YYYY-MM-DD")
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError as exc:
        raise ParameterError(f"date {date!r} is not a real calendar day") from exc


class NexradApi(ApiClientBase):
    """One method per served NEXRAD tool (catalog parity, FR-011)."""

    def nexrad_sites_near(
        self,
        latitude: float,
        longitude: float,
        max_distance_km: float = 200.0,
        limit: int = 10,
    ) -> dict[str, Any]:
        """WSR-88D radar sites near a point (NWS radar catalog + haversine)."""
        if max_distance_km <= 0:
            raise ParameterError("max_distance_km must be positive")
        if limit <= 0:
            raise ParameterError("limit must be positive")
        data = self._get_json(f"{config.NWS_BASE_URL}/radar/stations")
        sites: list[dict[str, Any]] = []
        for feature in (data or {}).get("features") or []:
            props = feature.get("properties") or {}
            if str(props.get("stationType") or "").upper() != "WSR-88D":
                continue  # TDWR and other radar types are not the Level II archive
            coords = (feature.get("geometry") or {}).get("coordinates")
            if not coords or len(coords) < 2:
                continue
            lon, lat = float(coords[0]), float(coords[1])
            distance_km = terrain.haversine_m(latitude, longitude, lat, lon) / 1000.0
            if distance_km > max_distance_km:
                continue
            sites.append(
                {
                    "site": (props.get("id") or "").upper(),
                    "name": props.get("name"),
                    "distance_km": round(distance_km, 2),
                    "latitude": lat,
                    "longitude": lon,
                }
            )
        sites.sort(key=lambda s: (s["distance_km"], s["site"]))
        return {"count": min(len(sites), limit), "sites": sites[:limit]}

    def nexrad_scans_for_day(
        self,
        site: str,
        date: str,
        max_keys: int = config.SCAN_LIST_MAX_KEYS,
    ) -> dict[str, Any]:
        """List one day's archive scans for a site (bounded S3 pagination)."""
        site = _check_site(site)
        _check_date(date)
        max_keys = max(1, min(max_keys, config.SCAN_LIST_MAX_KEYS))
        prefix = f"{date[:4]}/{date[5:7]}/{date[8:10]}/{site}/"
        scans: list[dict[str, Any]] = []
        truncated = False
        token: str | None = None
        for _page in range(config.SCAN_MAX_PAGES):
            params: dict[str, Any] = {
                "list-type": "2",
                "prefix": prefix,
                "max-keys": max_keys,
            }
            if token:
                params["continuation-token"] = token
            root = ET.fromstring(
                self._get_text(f"{config.NEXRAD_S3_ENDPOINT}/", params=params)
            )
            for contents in root.findall("s3:Contents", _S3_NS):
                scans.append(
                    {
                        "key": contents.findtext("s3:Key", namespaces=_S3_NS),
                        "size_bytes": int(
                            contents.findtext("s3:Size", "0", namespaces=_S3_NS) or 0
                        ),
                        "last_modified": contents.findtext(
                            "s3:LastModified", "", namespaces=_S3_NS
                        ),
                    }
                )
            truncated = (
                root.findtext("s3:IsTruncated", "false", namespaces=_S3_NS) or ""
            ).lower() == "true"
            token = root.findtext("s3:NextContinuationToken", None, namespaces=_S3_NS)
            if not truncated or not token or len(scans) >= max_keys:
                break
        return {
            "site": site,
            "date": date,
            "prefix": prefix,
            "count": len(scans),
            "scans": scans[:max_keys],
            "truncated": truncated or len(scans) >= max_keys,
        }

    def _get_bounded_bytes(self, url: str, max_bytes: int) -> bytes:
        with self._client.stream("GET", url) as resp:
            if resp.status_code >= 400:
                body = resp.text[:200]
                raise ApiError(f"{resp.status_code} from {url}: {body}")
            declared = int(resp.headers.get("Content-Length") or 0)
            if declared > max_bytes:
                raise ApiError(
                    f"scan object declares {declared} bytes, above the {max_bytes}-byte bound"
                )
            buf = bytearray()
            for chunk in resp.iter_bytes(65536):
                buf.extend(chunk)
                if len(buf) > max_bytes:
                    raise ApiError(f"scan download exceeded the {max_bytes}-byte bound")
            return bytes(buf)

    def nexrad_scan_index(
        self, scan_key: str, max_bytes: int = config.SCAN_MAX_BYTES
    ) -> dict[str, Any]:
        """Download one scan (bounded) and return the AR2 index (FR-002).

        The index is a catalog: record census, collect-time range decoded
        from the AR2 volume header, elevation cuts, and moment-block
        inventory. Moment values are not decoded in V1.
        """
        match = _SCAN_KEY_RE.match(scan_key or "")
        if not match:
            raise ParameterError(
                f"scan key {scan_key!r} does not match the archive layout "
                "YYYY/MM/DD/SITE/SITE_YYYYMMDD_HHMMSS_V06"
            )
        year, month, day, site = match.groups()
        _check_date(f"{year}-{month}-{day}")
        url = f"{config.NEXRAD_S3_ENDPOINT}/{scan_key}"
        data = self._get_bounded_bytes(url, max_bytes)
        index = nexrad_ar2.index_records(data, filename=scan_key)
        result: dict[str, Any] = index.as_dict()
        result["source"] = {
            "key": scan_key,
            "site": site.upper(),
            "bytes": len(data),
            "sha256": nexrad_ar2.sha256_hex(data),
        }
        return result
