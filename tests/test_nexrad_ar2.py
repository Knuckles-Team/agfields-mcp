"""AR2 walker unit tests — synthetic scans only, no I/O (row R002).

The synthetic builder mirrors the layout verified against the real sample
(``.discovery/AR2-NEXRAD-VERIFIED.md``): 24B volume header, 4B pre-stream,
multi-stream bzip2 with 4-byte control words, 12-byte decompressed strip,
2432-byte records, MSG_HEADER ``>HBBHHIHH``, MSG_31 payload offsets.
"""

from __future__ import annotations

import pytest
from helpers import build_ar2_file, fixed_record, msg31_record, msg_header

from agfields_mcp import nexrad_ar2
from agfields_mcp.nexrad_ar2 import NexradAr2Error

pytestmark = pytest.mark.spec("CONN-AGFIELDS-MCP-R002")

DATE = 20795  # 1970-01-01 as day 1 -> 2026-12-07
TIME_MS = 145_864  # 00:02:25.864 UTC — matches the real sample filename


def _scan() -> bytes:
    records = b"".join(
        [
            fixed_record(5),
            msg31_record(TIME_MS, DATE, 1, 309.25, 0.4, {"REF": (1832, 2125, 250)}),
            msg31_record(
                TIME_MS + 44, DATE, 1, 309.75, 0.4, {"REF": (1832, 2125, 250)}
            ),
            msg31_record(TIME_MS + 136, DATE, 2, 0.25, 0.9, {"REF": (1832, 2125, 250)}),
            fixed_record(0),
        ]
    )
    return build_ar2_file(records, date=DATE, time_ms=TIME_MS)


def test_volume_header_time_decode():
    header = nexrad_ar2.parse_volume_header(_scan())
    assert header["icao"] == "KNQA"
    assert header["tape"].startswith("AR2")
    # Verified against the real sample: filename KNQA20261207_000225_V06.
    assert header["observation_time"] == "2026-12-07T00:02:25.864000+00:00"


def test_volume_header_refuses_foreign_tape():
    data = bytearray(_scan())
    data[0:3] = b"XXX"
    with pytest.raises(NexradAr2Error):
        nexrad_ar2.parse_volume_header(bytes(data))


def test_volume_header_refuses_foreign_compression():
    data = bytearray(_scan())
    data[28:30] = b"XX"  # compression-record marker bytes [4:6]
    with pytest.raises(NexradAr2Error):
        nexrad_ar2.decompress_records(bytes(data))


def test_multistream_bz2_walk():
    records = fixed_record(0) + fixed_record(5) + fixed_record(31 - 31)
    data = build_ar2_file(records, streams=3)
    out = nexrad_ar2.decompress_records(data)
    assert out == records
    assert len(out) == 3 * 2432


def test_msg31_block_inventory():
    index = nexrad_ar2.index_records(_scan(), filename="KNQA20261207_000225_V06")
    assert index.site == "KNQA"
    assert index.record_types[31] == 3
    assert index.radials == 3
    assert index.vcp_records == 1
    assert index.elevations == [1, 2]
    assert index.truncated is False
    assert set(index.moments) == {"REF"}
    ref = index.moments["REF"]
    assert (ref.ngates, ref.first_gate_m, ref.gate_spacing_m) == (1832, 2125, 250)
    payload = index.as_dict()
    assert payload["collect_time_range"]["first"] == "2026-12-07T00:02:25.864000+00:00"
    assert payload["collect_time_range"]["last"] == "2026-12-07T00:02:26+00:00"
    assert payload["observation_time"] == "2026-12-07T00:02:25.864000+00:00"


def test_moment_names_and_order_from_slots():
    moments = {
        "REF": (100, 0, 250),
        "VEL": (100, 0, 250),
        "SW": (100, 0, 250),
        "ZDR": (100, 0, 250),
        "PHI": (100, 0, 250),
        "RHO": (100, 0, 250),
        "CFP": (100, 0, 250),
    }
    records = msg31_record(TIME_MS, DATE, 1, 0.0, 0.5, moments)
    index = nexrad_ar2.index_records(build_ar2_file(records))
    assert list(index.moments) == list(moments)


def test_walk_refuses_desynchronized_records():
    # A type-31 record whose size word overruns the buffer refuses rather than
    # returning a partial index (edge case, spec.md).
    records = msg_header(2000, 31) + b"\0" * (2432 - 16)
    with pytest.raises(NexradAr2Error, match="desynchronized"):
        nexrad_ar2.index_records(build_ar2_file(records))


def test_walk_refuses_truncated_file():
    # Header + compression record intact, but no complete bzip2 stream: the
    # decompressed buffer is smaller than the record strip -> refuse.
    data = _scan()
    with pytest.raises(NexradAr2Error, match="smaller than the record strip"):
        nexrad_ar2.index_records(data[:40])
