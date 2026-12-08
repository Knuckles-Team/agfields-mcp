"""Medulla ingestion for agfields records (typed graph nodes).

The record-source twin pattern from the fleet template: this package pushes
its data into the ONE medulla knowledge graph as **typed OWL nodes**
(``:RadarScan``, ``:RadarSite``) + links through ``scion_sdk.ingest`` — the
generated ``SourceStream`` client, not a local ingestion helper. The contract
every binding runs under is keyed by the SHA-256 of the shipped mapping
declaration, so a changed declaration is refused until the engine accepts
the new one.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from scion_sdk.ingest import ContractSource, KnowledgeIngest, SourceStream

#: The local declaration the engine must have accepted: the connector's mappings.
_DECLARATION = Path(__file__).parent / "ontology" / "mappings" / "source.yaml"

#: The contract every binding of this connector runs under; its digest is the
#: SHA-256 of the shipped mapping declaration.
CONTRACT = ContractSource(digest=hashlib.sha256(_DECLARATION.read_bytes()).hexdigest())

STREAM = SourceStream.for_package("agfields_mcp", "agfields", CONTRACT)


async def ingest_nexrad_scans(
    scans: list[dict[str, Any]],
    *,
    ingest: KnowledgeIngest | None = None,
) -> dict[str, int]:
    """Map archive-scan records to ``:RadarScan`` (+ ``:RadarSite``) nodes and ingest."""
    entities: list[dict[str, Any]] = []
    relationships: list[dict[str, Any]] = []
    for scan in scans or []:
        key = scan.get("key")
        if not key:
            continue
        parts = str(key).split("/")
        site = parts[3] if len(parts) >= 4 else None
        entities.append(
            {
                "id": f"agfields:radarscan:{key}",
                "node_type": "RadarScan",
                "name": str(key).rsplit("/", 1)[-1],
                "externalToolId": str(key),
                "site": site,
                "sizeBytes": scan.get("size_bytes"),
                "modifiedAt": scan.get("last_modified"),
            }
        )
        if site:
            entities.append(
                {
                    "id": f"agfields:radarsite:{site}",
                    "node_type": "RadarSite",
                    "name": site,
                }
            )
            relationships.append(
                {
                    "source": f"agfields:radarscan:{key}",
                    "target": f"agfields:radarsite:{site}",
                    "relationship": "scanOfSite",
                }
            )
    return await STREAM.entities(entities, relationships, ingest=ingest)
