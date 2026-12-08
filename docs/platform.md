# Backing Platform — agfields

`agfields-mcp` is a **client** of public authoritative data services; it has no
backing system to deploy. This page documents what it sits on: the runtime
platform and the five upstream services, with the operational facts verified
during bounded live discovery (hash-bound evidence in `.discovery/`).

## Runtime platform

The connector runs on the shared connector SDK
([`scion-sdk`](https://github.com/Knuckles-Team/scion-sdk), `mcp` extra):
transport, credential references, TLS policy, server policy, tool registration,
content publication, and ingestion transport are SDK contracts. The package
depends on the SDK and `httpx` only.

## Upstream services

| Service | Endpoint (pinned default) | Auth | Operational facts |
|---|---|---|---|
| NWS API | `https://api.weather.gov` | keyless | Coordinate lookup chains to grid point + forecast URLs; the `/points/.../stations` path 301s (avoid); alerts accept exactly one of area/zone/point. |
| NEXRAD Level II archive | anonymous S3 `unidata-nexrad-level2` (us-east-1) | keyless | Layout `YYYY/MM/DD/SITE/SITE_YYYYMMDD_HHMMSS_V06`. The retired `noaa-nexrad-level2` bucket is dead (403 since the 2025-09-01 deprecation). Scans are multi-stream bzip2 AR2 (Archive II V06); the walker refuses non-`BZ` compression records. |
| USGS 3DEP EPQS | `https://epqs.nationalmap.gov/v1/json` | keyless | Elevation comes back as a string; an empty/absent value means no coverage (refused, never interpolated). The old `epqs.usgs.gov` host is dead. |
| NRCS SSURGO | `https://apps.geo.fpac.usda.gov/nrcs-geodata/rest/services/soils/cg_soils/FeatureServer/0` | keyless | Service `maxRecordCount` is 2000; the connector's bbox bound is 500 with an explicit truncation flag. `rest.nrcs.usda.gov` is dead. |
| USDA NASS QuickStats | `https://quickstats.nass.usda.gov/api/{api_GET,get_counts,get_param_values}/` | free key | The `key` query parameter carries the key; an invalid key returns 401. The key resolves server-side from `AGFIELDS_NASS_API_KEY` only. |

## Dead ends (verified, not retried)

`noaa-nexrad-level2` (403), `epqs.usgs.gov`, `rest.nrcs.usda.gov`,
`api.nass.usda.gov`, arcgis SSURGO county clips, and the `3dep` registry entry
(404) were probed and refused; the pinned defaults above are the live paths.

## Managed services, no local recipe

Every upstream service here is offered only as a managed public service, so per
the ecosystem convention there is no local deployment recipe for the backing
systems — the connector integrates with them as-is.
