# Glossary

## Arbora

The governed runtime gateway and composition host for user interfaces, messaging
channels, MCP, REST, and A2A clients.

## Meristem

The agent control plane for orchestration, workflows, evaluation, and agent
skills.

## Medulla

The durable multimodal knowledge and reasoning engine for graph data, evidence,
and provenance.

## Scion SDK

The governed source integration boundary for discovering, reading, and
synchronizing external systems; the runtime platform `agfields-mcp` builds on.

## MCP

The Model Context Protocol, a standard interface for exposing tools and context
to AI applications.

## A2A

Agent-to-Agent, a protocol for communication and task exchange between agents.

## OWL / RDF / SHACL

The Web Ontology Language and the Resource Description Framework (graph data
model), plus the Shapes Constraint Language used to validate graph data against
declared shapes.

## NWS

The U.S. National Weather Service; its public API (`api.weather.gov`) serves
forecasts, observations, station metadata, and active alerts.

## Grid point

An NWS internal forecast grid cell identified by WFO, grid X, and grid Y; the
link a coordinate lookup resolves before forecast URLs become available.

## NEXRAD / WSR-88D

The Doppler radar network; each site stores its volume scans as Level II files.

## AR2 (Archive II, V06)

The NEXRAD Level II archive format: a volume header, a compression record, and
multi-stream bzip2-compressed 2432-byte records carrying message types (e.g.
message 31 radar moment blocks).

## Moment

One measured radar variable (reflectivity, velocity, spectrum width,
differential reflectivity, …) stored as per-elevation blocks inside a message-31
record. `agfields-mcp` inventories moments; it does not decode values.

## 3DEP / EPQS

The USGS 3D Elevation Program and its Elevation Point Query Service: keyless
point elevation queries against national elevation coverages.

## SSURGO / map unit

The USDA NRCS Soil Survey Geographic Database; a map unit is the mapped soil
body a coordinate falls in, with symbol, composition, and capability class.

## NASS QuickStats

USDA's National Agricultural Statistics Service published-statistics API; the
connector's only keyed domain (free key, resolved server-side).

## D8 flow

A deterministic drainage model: each grid cell drains to exactly one steeper
neighbour (eight directions), enabling accumulation and sink (pond candidate)
detection.

## Cut-fill

Earthwork volumes to grade a sampled elevation grid to a target surface —
deterministic geometry over the sampled cells.

## Queued requirement (QR)

A specified, not-implemented backlog row: source-research notes, auth posture,
and a bound-test plan exist; no served tool or code does.
