# agfields-mcp specifications

These specs follow the ecosystem [spec standard](https://github.com/Knuckles-Team/pipelines/blob/main/reference/spec-standard.md): one owning spec per capability, extend an existing spec before creating one, audits and reviews land in the owning spec, one ID and title form, one file set. The `spec-standard` gate enforces it.

## Owner

This repository owns the specs with the ID prefix `CONN-AGFIELDS-MCP`. The connector contract, certification, and transport rules belong to [scion-sdk](https://github.com/Knuckles-Team/scion-sdk/tree/main/specs). The spec-delivery page rules belong to [pipelines](https://github.com/Knuckles-Team/pipelines/tree/main/specs).

## Add a spec

Read the existing specs first. Extend the spec that owns the behavior. Create a spec only for a capability that no spec owns. Start from the templates of the spec standard in `specs/<area>/`, set the ID to `CONN-AGFIELDS-MCP` or `CONN-AGFIELDS-MCP-<AREA>`, and add one index line below.

## Local specifications

- [`CONN-AGFIELDS-MCP`](agfields-mcp/spec.md) — Agricultural field-intelligence sources: NWS forecast/observations/alerts, NEXRAD radar scan catalog and index, USGS 3DEP elevation with deterministic terrain derivatives, NRCS SSURGO soil map units, and keyed NASS QuickStats. Includes the served tool surface and the queued-domain backlog.
