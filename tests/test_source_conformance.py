"""Ingest declaration + contract conformance (row R008 support, source adapter).

Checks the connector's declared ingestible sources against the SDK spec
validation that ``source_meta`` performs at import, binds every declaration
to a real served tool, and proves the ingest contract digest is bound to the
shipped mapping declaration.
"""

from __future__ import annotations

import asyncio
import hashlib

import pytest
from scion_sdk.ingest.live_declaration import (
    source_meta,  # noqa: F401 (proves the import path)
)
from scion_sdk.ingest.source_metadata import META_KEY

from agfields_mcp import connector_sources, kg_ingest
from agfields_mcp.api_client import Api

pytestmark = pytest.mark.spec("CONN-AGFIELDS-MCP-R008")


def test_sources_declare_valid_specs():
    assert connector_sources.SOURCES, (
        "connector must declare at least one ingestible source"
    )
    for declaration in connector_sources.SOURCES:
        assert META_KEY in declaration
        (entry,) = declaration[META_KEY]
        # Every declared source names a real served operation.
        assert hasattr(Api, entry["tool"]), (
            f"declared tool {entry['tool']!r} is not served"
        )
        assert entry["source_id"] and entry["record_type"] and entry["id_field"]


def test_declared_records_path_matches_tool_output():
    (entry,) = connector_sources.SOURCES[0][META_KEY]
    assert entry["tool"] == "nexrad_scans_for_day"
    assert entry["records_path"] == "scans"
    assert entry["id_field"] == "key"
    # The served tool's result really carries that path (mocked, offline).
    from helpers import build_api, s3_list_xml

    api = build_api(
        lambda request: __import__("helpers").bytes_resp(
            s3_list_xml([("2026/12/07/KNQA/KNQA20261207_000225_V06", 1024)])
        )
    )
    result = api.nexrad_scans_for_day("KNQA", "2026-12-07")
    assert entry["records_path"] in result
    assert entry["id_field"] in result[entry["records_path"]][0]


def test_ingest_contract_digest_binds_declaration():
    declaration_bytes = (kg_ingest._DECLARATION).read_bytes()
    assert kg_ingest.CONTRACT.digest == hashlib.sha256(declaration_bytes).hexdigest()
    assert kg_ingest.STREAM is not None


def test_ingest_mapping_shapes_nodes_and_edges(monkeypatch):
    captured: dict = {}

    class _FakeStream:
        async def entities(self, entities, relationships, ingest=None):
            captured["entities"] = entities
            captured["relationships"] = relationships
            return {"ingested": len(entities)}

    monkeypatch.setattr(kg_ingest, "STREAM", _FakeStream())
    scans = [
        {
            "key": "2026/12/07/KNQA/KNQA20261207_000225_V06",
            "size_bytes": 6149925,
            "last_modified": "2026-12-07T00:05:00Z",
        }
    ]
    result = asyncio.run(kg_ingest.ingest_nexrad_scans(scans))
    assert result == {"ingested": 2}
    nodes = {e["id"]: e for e in captured["entities"]}
    scan_node = nodes["agfields:radarscan:2026/12/07/KNQA/KNQA20261207_000225_V06"]
    assert scan_node["node_type"] == "RadarScan"
    assert scan_node["site"] == "KNQA"
    assert nodes["agfields:radarsite:KNQA"]["node_type"] == "RadarSite"
    (edge,) = captured["relationships"]
    assert edge["relationship"] == "scanOfSite"
    assert edge["source"].endswith("KNQA20261207_000225_V06")


def test_ingest_skips_records_without_keys(monkeypatch):
    captured: dict = {}

    class _FakeStream:
        async def entities(self, entities, relationships, ingest=None):
            captured["entities"] = entities
            return {"ingested": len(entities)}

    monkeypatch.setattr(kg_ingest, "STREAM", _FakeStream())
    result = asyncio.run(
        kg_ingest.ingest_nexrad_scans([{"no_key": True}, {"key": "x"}])
    )
    assert result["ingested"] >= 1
    assert all(
        e["id"].startswith("agfields:radarscan:")
        for e in captured["entities"]
        if e["node_type"] == "RadarScan"
    )
