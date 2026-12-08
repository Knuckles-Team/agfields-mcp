"""Shared test helpers — synthetic AR2 scans and mocked-transport plumbing.

Nothing here touches the network: every client used in tests is built with
``httpx.MockTransport`` (FR-010). Payload shapes mirror the hash-bound
discovery evidence (``.discovery/DISCOVERY-EVIDENCE.md``).
"""

from __future__ import annotations

import bz2
import struct
from collections.abc import Callable
from typing import Any

import httpx

from agfields_mcp.api_client import Api
from agfields_mcp.nexrad_ar2 import (
    COMPRESSION_RECORD_SIZE,
    MSG_HEADER,
    RECORD_SIZE,
    VOLUME_HEADER,
)

Responder = Callable[[httpx.Request], httpx.Response]


def build_api(handler: Responder) -> Api:
    """An Api whose every request goes through the mocked transport."""
    client = httpx.Client(transport=httpx.MockTransport(handler))
    return Api(client)


class RequestCatcher:
    """Records every request; replies come from the wrapped responder."""

    def __init__(self, responder: Responder) -> None:
        self.requests: list[httpx.Request] = []
        self._responder = responder

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        return self._responder(request)

    @property
    def count(self) -> int:
        return len(self.requests)

    def params(self, index: int = 0) -> dict[str, str]:
        return dict(self.requests[index].url.params)

    def url(self, index: int = 0) -> str:
        return str(self.requests[index].url)


def json_resp(payload: Any, status: int = 200) -> httpx.Response:
    return httpx.Response(status, json=payload)


def text_resp(body: str, status: int = 200) -> httpx.Response:
    return httpx.Response(status, text=body)


def bytes_resp(body: bytes, status: int = 200) -> httpx.Response:
    return httpx.Response(status, content=body)


def refusing_responder(message: str = "test reached the network layer"):
    def _refuse(request: httpx.Request) -> httpx.Response:
        raise AssertionError(f"{message}: {request.method} {request.url}")

    return _refuse


# ---------------------------------------------------------------------------
# NWS payload samples (shapes from the live discovery evidence)
# ---------------------------------------------------------------------------

NWS_POINTS = {
    "properties": {
        "gridId": "MEG",
        "gridX": 40,
        "gridY": 74,
        "forecast": "https://api.weather.gov/gridpoints/MEG/40,74/forecast",
        "forecastHourly": "https://api.weather.gov/gridpoints/MEG/40,74/forecast/hourly",
    }
}

NWS_STATIONS = {
    "features": [
        {
            "geometry": {"coordinates": [-90.1457, 35.3034]},
            "properties": {
                "stationIdentifier": "KAWM",
                "name": "Osceola Ranger Station",
            },
        },
        {
            "geometry": {"coordinates": [-90.0337, 35.1037]},
            "properties": {"stationIdentifier": "KMEM", "name": "Memphis Intl"},
        },
        {
            "geometry": {"coordinates": [-90.0, 36.0]},
            "properties": {"stationIdentifier": "KUTA", "name": "Far Away"},
        },
    ]
}


# ---------------------------------------------------------------------------
# Synthetic AR2 (Archive II) scan builder — mirrors the verified layout:
# 24B volume header + 4B pre-stream + multi-stream bzip2 (4-byte control
# words between streams) + 12-byte strip + 2432-byte records.
# ---------------------------------------------------------------------------


def s3_list_xml(
    keys: list[tuple[str, int]],
    *,
    prefix: str = "",
    truncated: bool = False,
    token: str | None = None,
) -> bytes:
    parts = "".join(
        f"<Contents><Key>{key}</Key><Size>{size}</Size>"
        "<LastModified>2026-12-07T00:05:00Z</LastModified></Contents>"
        for key, size in keys
    )
    token_xml = (
        f"<NextContinuationToken>{token}</NextContinuationToken>" if token else ""
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<ListBucketResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/">'
        "<Name>unidata-nexrad-level2</Name>"
        f"<Prefix>{prefix}</Prefix>"
        f"<KeyCount>{len(keys)}</KeyCount>"
        f"<IsTruncated>{'true' if truncated else 'false'}</IsTruncated>"
        f"{token_xml}{parts}"
        "</ListBucketResult>"
    ).encode()


def msg_header(size_words: int, typ: int, *, date: int = 20795, ms: int = 0) -> bytes:
    return MSG_HEADER.pack(size_words, 1, typ, 0, date, ms, 0, 0)


def moment_block(
    name: str,
    ngates: int,
    first_gate: int,
    spacing: int,
    *,
    word_size: int = 1,
    data_bytes: int = 16,
) -> bytes:
    """GENERIC_DATA_BLOCK: 28-byte header then ngates*word_size data bytes.

    Header layout pinned by ``.discovery/AR2-NEXRAD-VERIFIED.md``:
    ``>1s3sIHHhhhhBBff`` — block_type @0, data_name 3s @1, reserved I @4,
    ngates H @8, first_gate h @10, gate_spacing h @12, thresh h @14,
    snr_thres h @16, flags B @18, word_size B @19, scale f @20, offset f @24.
    """
    header = struct.pack(
        ">1s3sIHhhhhBBff",
        b"\x01",
        name.encode("ascii")[:3].ljust(3, b"\0"),
        0,  # reserved
        ngates,
        first_gate,
        spacing,
        0,  # thresh
        0,  # snr_thres
        0,  # flags
        word_size,
        1.0,  # scale
        0.0,  # offset
    )
    assert len(header) == 28
    return header + bytes((i % 251) for i in range(data_bytes))


def msg31_record(
    collect_ms: int,
    collect_date: int,
    elevation_number: int,
    azimuth_deg: float,
    elevation_deg: float,
    moments: dict[str, tuple[int, int, int]],
    *,
    icao: str = "KNQA",
) -> bytes:
    """One 2432-byte radial record with moment blocks after the 72B payload."""
    payload = bytearray(72)
    payload[0:4] = icao.encode("ascii")
    struct.pack_into(">I", payload, 4, collect_ms)  # collect_ms
    struct.pack_into(">H", payload, 8, collect_date)  # collect_date
    struct.pack_into(">f", payload, 12, azimuth_deg)  # azimuth_angle
    payload[22] = elevation_number
    struct.pack_into(">f", payload, 24, elevation_deg)  # elevation_angle
    struct.pack_into(">H", payload, 30, len(moments))  # block_count
    blocks = bytearray()
    offset = 72
    for slot, (name, (ngates, first_gate, spacing)) in enumerate(moments.items()):
        block = moment_block(name, ngates, first_gate, spacing)
        struct.pack_into(">I", payload, 44 + 4 * slot, offset)  # bp4..bp10
        blocks.extend(block)
        offset += len(block)
    record = (
        msg_header(1210, 31, date=collect_date, ms=collect_ms)
        + bytes(payload)
        + bytes(blocks)
    )
    assert len(msg_header(1210, 31)) + 72 + len(blocks) <= RECORD_SIZE
    return record.ljust(RECORD_SIZE, b"\0")[:RECORD_SIZE]


def fixed_record(typ: int, *, date: int = 20795, ms: int = 0) -> bytes:
    """A fixed-advance record (VCP type 5, filler type 0, metadata, ...)."""
    record = msg_header(0, typ, date=date, ms=ms)
    return record.ljust(RECORD_SIZE, b"\0")[:RECORD_SIZE]


def build_ar2_file(
    records: bytes,
    *,
    date: int = 20795,
    time_ms: int = 145864,
    icao: str = "KNQA",
    streams: int = 1,
) -> bytes:
    """Assemble a synthetic AR2 file whose records parse back exactly."""
    volume_header = VOLUME_HEADER.pack(
        b"AR2V0006.", b"522", date, time_ms, icao.encode("ascii")
    )
    pre_stream = b"\x00\x00\x00\x00"
    records_buf = b"\0" * COMPRESSION_RECORD_SIZE + records
    if streams <= 1:
        chunks = [bz2.compress(records_buf)]
    else:
        step = max(1, len(records_buf) // streams)
        parts = [records_buf[i : i + step] for i in range(0, len(records_buf), step)]
        chunks = [bz2.compress(parts[0])]
        chunks.extend(b"\x00\x00\x00\x00" + bz2.compress(part) for part in parts[1:])
    return volume_header + pre_stream + b"".join(chunks)
