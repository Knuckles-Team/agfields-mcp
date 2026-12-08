"""AR2 (Archive II, NEXRAD Level II V06) record walker — pure parsing, no I/O.

Format verification and evidence: ``.discovery/AR2-NEXRAD-VERIFIED.md``
(sample ``KNQA20261207_000225_V06``, sha256 ``72f6995f…``; layout cross-checked
against the pyart reader shipped in the same directory).

Layout facts pinned empirically:

* 24-byte VOLUME_HEADER ``>9s3sII4s`` (tape ``AR2V0006.``, extension ``522``,
  date ``I``, time ``I``, icao ``4s``).
* 12-byte COMPRESSION_RECORD at offset 24; bytes [4:6] == ``b"BZ"`` mark the
  bzip2 variant (other CTM-era variants are refused, not guessed).
* Multi-stream bzip2: first stream at offset 28; each later stream is preceded
  by a 4-byte control word.
* The first 12 bytes of the decompressed buffer are stripped; records are 2432
  bytes with a 16-byte MSG_HEADER ``>HBBHHIHH`` (size H, channels B, type B, seq_id H, date H, ms I, segments H, seg_num H).
* Time semantics: ``date`` counts days with 1970-01-01 as day 1 (decode
  ``days = date - 1``); ``time``/``collect_ms`` are **milliseconds** since
  midnight UTC. Verified: 20795/145864 -> 2026-12-07T00:02:25.864 == filename.
"""

from __future__ import annotations

import bz2
import hashlib
import struct
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

VOLUME_HEADER = struct.Struct(">9s3sII4s")
MSG_HEADER = struct.Struct(">HBBHHIHH")
RECORD_SIZE = 2432
COMPRESSION_RECORD_SIZE = 12
CONTROL_WORD_SIZE = 4
FIRST_STREAM_OFFSET = VOLUME_HEADER.size + CONTROL_WORD_SIZE  # 28
EPOCH = datetime(1970, 1, 1, tzinfo=UTC)

#: MSG_31 moment block pointers, payload-relative: bp4..bp10 = REF, VEL, SW,
#: ZDR, PHI, RHO, CFP (the record's own block names key the inventory).
_MOMENT_POINTERS = tuple(range(44, 72, 4))  # 44,48,...,68 (7 pointers)


class NexradAr2Error(ValueError):
    """Raised when a scan does not match the verified AR2 layout."""


@dataclass
class MomentBlock:
    name: str
    ngates: int
    first_gate_m: int
    gate_spacing_m: int

    def as_dict(self) -> dict[str, int | str]:
        return {
            "name": self.name,
            "ngates": self.ngates,
            "first_gate_m": self.first_gate_m,
            "gate_spacing_m": self.gate_spacing_m,
        }


@dataclass
class ScanIndex:
    site: str
    observation_time: datetime
    record_count: int
    record_types: dict[int, int] = field(default_factory=dict)
    radials: int = 0
    vcp_records: int = 0
    first_collect_ms: int | None = None
    last_collect_ms: int | None = None
    first_collect_date: int | None = None
    last_collect_date: int | None = None
    elevations: list[int] = field(default_factory=list)
    moments: dict[str, MomentBlock] = field(default_factory=dict)
    truncated: bool = False

    def as_dict(self) -> dict[str, Any]:
        def iso(ms: int | None, date: int | None) -> str | None:
            if ms is None or date is None:
                return None
            return decode_time(date, ms).isoformat()

        return {
            "site": self.site,
            "observation_time": self.observation_time.isoformat(),
            "record_count": self.record_count,
            "record_types": {str(k): v for k, v in sorted(self.record_types.items())},
            "radials": self.radials,
            "vcp_records": self.vcp_records,
            "collect_time_range": {
                "first": iso(self.first_collect_ms, self.first_collect_date),
                "last": iso(self.last_collect_ms, self.last_collect_date),
            },
            "elevations": self.elevations,
            "moments": {k: v.as_dict() for k, v in sorted(self.moments.items())},
            "truncated": self.truncated,
        }


def decode_time(date_days: int, time_ms: int) -> datetime:
    """Decode an AR2 date/time pair to UTC.

    ``date_days`` counts days with 1970-01-01 as day 1; ``time_ms`` is
    milliseconds since midnight UTC. Verified against the sample filename.
    """
    return EPOCH + timedelta(days=date_days - 1, milliseconds=time_ms)


def parse_volume_header(data: bytes) -> dict[str, Any]:
    if len(data) < VOLUME_HEADER.size + COMPRESSION_RECORD_SIZE:
        raise NexradAr2Error("file too small for an AR2 volume header")
    tape, ext, vdate, vtime, icao = VOLUME_HEADER.unpack_from(data, 0)
    if not tape.startswith(b"AR2"):
        raise NexradAr2Error(f"not an AR2 volume (tape={tape!r})")
    return {
        "tape": tape.decode("ascii", "replace"),
        "extension": ext.decode("ascii", "replace"),
        "date": vdate,
        "time_ms": vtime,
        "icao": icao.decode("ascii", "replace"),
        "observation_time": decode_time(vdate, vtime).isoformat(),
    }


def decompress_records(data: bytes) -> bytes:
    """Volume header + compression record check, then the multi-stream bzip2
    walk; returns the 2432-byte record buffer (first 12 decompressed bytes
    stripped, per the verified layout)."""
    parse_volume_header(data)  # validation: refuses foreign tapes before decompressing
    comp = data[VOLUME_HEADER.size : VOLUME_HEADER.size + COMPRESSION_RECORD_SIZE]
    if comp[4:6] != b"BZ":
        raise NexradAr2Error(
            "unsupported compression record variant "
            f"(marker={comp[4:6]!r}; only bzip2 'BZ' is served)"
        )
    decompressor = bz2.BZ2Decompressor()
    buf = bytearray(decompressor.decompress(data[FIRST_STREAM_OFFSET:]))
    streams = 1
    while decompressor.unused_data:
        cbuf = decompressor.unused_data
        decompressor = bz2.BZ2Decompressor()
        buf += decompressor.decompress(cbuf[CONTROL_WORD_SIZE:])
        streams += 1
    if len(buf) < COMPRESSION_RECORD_SIZE:
        raise NexradAr2Error("decompressed buffer smaller than the record strip")
    result = bytes(buf[COMPRESSION_RECORD_SIZE:])
    if not result:
        raise NexradAr2Error("no records after decompression")
    return result


def _advance(
    typ: int, size: int, segments: int, seg_num: int, pos: int, length: int
) -> int:
    if typ == 31:
        nxt = pos + MSG_HEADER.size + size * 2 - 4
    elif typ == 29:
        payload = size if size != 0xFFFF else (segments << 16) | seg_num
        nxt = pos + MSG_HEADER.size + payload
    else:
        nxt = pos + RECORD_SIZE
    if nxt <= pos or nxt > length:
        # A desynchronizing walk refuses rather than reporting a partial index.
        raise NexradAr2Error(f"record walk desynchronized at {pos} (type {typ})")
    return nxt


def index_records(
    data: bytes,
    *,
    filename: str | None = None,
    max_records: int = 200_000,
) -> ScanIndex:
    """Walk every record of a scan and build the served index (FR-002).

    No moment values are decoded in V1 — the index is a catalog: record
    census, collect-time range, elevation cuts, and the moment-block
    inventory from the first radial of each elevation.
    """
    header = parse_volume_header(data)
    recs = decompress_records(data)
    index = ScanIndex(
        site=header["icao"],
        observation_time=decode_time(header["date"], header["time_ms"]),
        record_count=0,
    )
    pos = 0
    seen_elevations: set[int] = set()
    guard = 0
    while pos + MSG_HEADER.size <= len(recs):
        size, _channels, typ, _seq, rdate, rms, segments, seg_num = (
            MSG_HEADER.unpack_from(recs, pos)
        )
        pos = _advance(typ, size, segments, seg_num, pos, len(recs))
        index.record_count += 1
        index.record_types[typ] = index.record_types.get(typ, 0) + 1
        guard += 1
        if guard > max_records:
            index.truncated = True
            break
        if typ == 31:
            index.radials += 1
            payload = pos - MSG_HEADER.size - (size * 2 - 4)  # record start
            _collect_radial(recs, payload, index, seen_elevations)
        elif typ == 5:
            index.vcp_records += 1
    return index


def _collect_radial(recs: bytes, start: int, index: ScanIndex, seen: set[int]) -> None:
    base = start + MSG_HEADER.size  # MSG_31 payload start
    if base + 72 > len(recs):
        raise NexradAr2Error("truncated MSG_31 radial header")
    (cms,) = struct.unpack_from(">I", recs, base + 4)
    (cdate,) = struct.unpack_from(">H", recs, base + 8)
    elev_num = recs[base + 22]
    if index.first_collect_ms is None or cms < index.first_collect_ms:
        index.first_collect_ms = cms
        index.first_collect_date = cdate
    if index.last_collect_ms is None or cms > index.last_collect_ms:
        index.last_collect_ms = cms
        index.last_collect_date = cdate
    if elev_num not in seen:
        seen.add(elev_num)
        index.elevations.append(elev_num)
        for slot in _MOMENT_POINTERS:
            (ptr,) = struct.unpack_from(">I", recs, base + slot)
            if ptr <= 0:
                continue
            block_end = base + ptr + 28
            if block_end > len(recs):
                continue
            block_name = (
                recs[base + ptr + 1 : base + ptr + 4]
                .decode("ascii", "replace")
                .replace("\x00", "")
                .strip()
            )
            ngates, first_gate, gate_spacing = struct.unpack_from(
                ">Hhh", recs, base + ptr + 8
            )
            if block_name:
                index.moments.setdefault(
                    block_name,
                    MomentBlock(block_name, ngates, first_gate, gate_spacing),
                )


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
