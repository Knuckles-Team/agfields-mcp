# agfields-mcp

Agricultural field intelligence as a typed MCP connector — NWS weather, NEXRAD
radar archive, USGS 3DEP terrain, NRCS soils, and USDA NASS QuickStats behind
one governed server.

!!! info "Official documentation"
    This site is the canonical reference for `agfields-mcp`, maintained alongside
    every release.

[![PyPI](https://img.shields.io/pypi/v/agfields-mcp)](https://pypi.org/project/agfields-mcp/)
![MCP Server](https://badge.mcpx.dev?type=server 'MCP Server')
[![License](https://img.shields.io/pypi/l/agfields-mcp)](https://github.com/Knuckles-Team/agfields-mcp/blob/main/LICENSE)
[![GitHub](https://img.shields.io/badge/source-GitHub-181717?logo=github)](https://github.com/Knuckles-Team/agfields-mcp)

## Overview

`agfields-mcp` wraps five public-source domains with typed, deterministic MCP
tools: 21 served tools whose identifiers equal their `Api` method names,
verified two-directionally by the inventory-parity test. Four domains are
keyless; NASS QuickStats uses a free keyed subscription whose key is resolved
server-side from the operator environment (`AGFIELDS_NASS_API_KEY`) and never
appears in a tool argument or response field.

The endpoint defaults are pinned in `agfields_mcp/config.py` and verified by
hash-bound live evidence (`.discovery/`); the test suite is offline by
construction (mocked transports, no sockets).

## Explore the documentation

<div class="grid cards" markdown>

- :material-rocket-launch: **[Installation](installation.md)** — pip, source, and the locked environment.
- :material-server-network: **[Deployment](deployment.md)** — run local transports or connect through an authenticated TLS ingress.
- :material-console: **[Usage](usage.md)** — the served tool surface, the Python client, and the CLI.
- :material-terrain: **[Architecture](architecture.md)** — module ownership and the deterministic parsing layers.
- :material-database-cog: **[Backing Platform](platform.md)** — what this connector sits on.
- :material-graph: **[Concepts](concepts.md)** — the domain concepts and queued backlog.

</div>
