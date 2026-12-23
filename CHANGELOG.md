# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.1] - 2026-12-23

### Added

- Initial connector: NWS weather (points/grid lookup, daily/hourly forecast,
  stations, latest observations, active alerts), NEXRAD Level II archive
  catalog with a pure AR2 record walker, USGS 3DEP elevation with
  deterministic terrain derivatives (profile, slope, grid, D8 flow, cut-fill),
  NRCS SSURGO soil map units, and keyed NASS QuickStats with server-side key
  resolution.
- 21 served MCP tools with stable identifiers, parity-checked two-directionally
  against the client surface; offline mocked-transport test suite; SDK content
  and conformance checks.
- Packaged skills, prompts, ontology mappings, and typed source declarations.
- Queued-domain backlog (`QR-001`…`QR-006`): specified with source-research
  notes, auth posture, and bound-test plans; not implemented, not served.
