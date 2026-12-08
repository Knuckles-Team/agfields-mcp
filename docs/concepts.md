# Concepts — agfields-mcp

> **Spec prefix**: `CONN-AGFIELDS-MCP-`
> **Served surface**: 21 tools, identifiers stable and parity-checked

This page explains the concepts that shape the connector. The
[glossary](glossary.md) defines the domain terms; the
[specification](https://github.com/Knuckles-Team/agfields-mcp/blob/main/specs/agfields-mcp/spec.md)
owns the requirements.

## Served-surface parity

Every served tool identifier equals its vendored `Api` method name, in both
directions: every `Api` method is served, and every served tool has an `Api`
method. `tests/test_inventory_parity.py` proves the correspondence against the
documented surface in `docs/usage.md`, so downstream rows (fleet UIs, agent
skills) can bind the identifiers exactly. Tools are thin: vendor quirks live
in the `api/` mixins, never in tool code.

## Deterministic parsing layers

Two layers are pure functions with no I/O, verified against hash-bound live
evidence:

- **AR2 record walker** (`nexrad_ar2.py`) — NEXRAD Level II V06 scans are
  multi-stream bzip2 archives of 2432-byte records; the walker decodes the
  volume header, message-31 moment blocks, and collect-time semantics, and
  refuses foreign compression or desynchronized records rather than guessing.
- **Terrain derivatives** (`terrain.py`) — elevation grids from the USGS 3DEP
  point service feed deterministic profile statistics, slope/aspect, D8 flow
  direction and accumulation, sink detection, and cut-fill volumes. Coverage
  misses refuse instead of returning partial grids.

## Credential boundary

Four of the five domains are keyless public services. The keyed domain (NASS
QuickStats) resolves its key server-side from the operator environment at
request time: the key is never a tool argument, never a response field, and
never committed. Without the reference, NASS tools refuse naming it.

## Queued backlog

Six domains are specified as queued requirements — satellite/drone imagery,
yield-monitor maps, equipment telemetry/RTK, commodity futures/quotes,
historical plats, and RMA/FSA/ARC-PLC policy feeds (`QR-001`…`QR-006`). Each
queued row carries source-research notes, auth posture, and a bound-test plan.
Queued means specified and not implemented: no served tools, no code, honest
status.
