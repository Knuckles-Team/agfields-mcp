# Seam: elevation and soils from the one owning connector

Provider: stratigraph-connector CONN-STRATIGRAPH-CONNECTOR-R004
Provider: stratigraph-connector CONN-STRATIGRAPH-CONNECTOR-R005
Consumer: agfields-mcp CONN-AGFIELDS-MCP-R016

## Wire shape

The caller reads an elevation surface or soil map units from the owning connector through arbora.
It then passes the elevation grid to a terrain tool of this connector as an argument.
No call goes from one connector to the other.

## Refusal codes

The codes of the owning connector reach the caller unchanged: `UPSTREAM_UNAVAILABLE`, `RATE_LIMITED` and `INVALID_ARGUMENT`.

## Authoritative types

The records `ElevationSurface` and `SoilMapUnit` of the owning connector (both planned).

## Test vectors

`tests/test_one_source.py` (planned) runs each terrain tool with a stored grid.
