"""Data sources of this connector, declared by tool name.

Each entry is a ``source_meta(...)`` result naming the served read tool it
describes; the SDK serves the assembled declaration live. Regenerate by
editing the declarations, not the tools.

V1 declares the NEXRAD archive-scan listing (a genuinely pageable, stably
identified record set — the S3 object key is the natural id). The NASS
domain is keyed and its records carry no stable service-side id, so it is
served as tools without an ingest declaration in V1 (see spec.md).
"""

from __future__ import annotations

from scion_sdk.ingest.live_declaration import source_meta

SOURCES = (
    source_meta(
        tool="nexrad_scans_for_day",
        source_id="nexrad_scans",
        record_type="RadarScan",
        id_field="key",
        description="NEXRAD Level II archive scans for one site-day from the anonymous unidata archive (object keys, sizes, last-modified).",
        records_path="scans",
        title_field="key",
        text_field="key",
        server="agfields-mcp",
        preset={
            "doc_type": "radar_archive",
            "page_kind": "none",
            "params_style": "args",
        },
    ),
)
