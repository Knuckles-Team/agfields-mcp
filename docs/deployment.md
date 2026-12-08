# Deployment

This page covers running `agfields-mcp` as long-lived servers.

> `agfields-mcp` ships an **MCP server** (console script `agfields-mcp`,
> implemented by `scion_sdk.cli:serve`).

## Images and publication

Container images are rendered and published by the fleet pipeline on version
tags; this repository intentionally carries no Dockerfiles (they are central
render artifacts, and committing them is a gate finding). Build and publish only
through the repository's approved process, then deploy the returned image
manifest digest. A source commit does not freeze the index-resolved dependency
closure; the tracked `uv.lock` is the qualified dependency surface.

## Deployment options

`agfields-mcp` exposes its MCP server four ways. Pick the row that matches
where the server runs relative to your MCP client, then copy the matching
`mcp_config.json` entry.

| # | Option | Transport | Where it runs | `mcp_config.json` key |
|---|--------|-----------|---------------|------------------------|
| 1 | stdio | `stdio` | client launches a subprocess | `command` |
| 2 | Streamable-HTTP (local) | `streamable-http` | a local network port | `command` or `url` |
| 3 | Local container | `stdio` | reviewed image on this host | `command` |
| 4 | Remote URL | `streamable-http` | operator-owned authenticated TLS ingress | `url` |

### 1. stdio (local subprocess)

```json
{
  "mcpServers": {
    "agfields-mcp": {
      "command": "uv",
      "args": ["run", "agfields-mcp"],
      "env": {
        "TRANSPORT": "stdio"
      }
    }
  }
}
```

### 2. Streamable-HTTP (local process)

```bash
agfields-mcp --transport streamable-http --host 127.0.0.1 --port 8000
curl -s http://127.0.0.1:8000/health
```

Connect to the running process by URL:

```json
{
  "mcpServers": {
    "agfields-mcp": { "url": "http://127.0.0.1:8000/mcp" }
  }
}
```

### 3. Local container

Launch a container directly from `mcp_config.json` (swap `docker` for `podman`
for a daemonless runtime):

```json
{
  "mcpServers": {
    "agfields-mcp": {
      "command": "docker",
      "args": [
        "run", "-i", "--rm", "--read-only", "--cap-drop=ALL",
        "--security-opt=no-new-privileges", "--pids-limit=256",
        "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=64m",
        "-e", "TRANSPORT=stdio",
        "<registry>/agfields-mcp@sha256:<digest>"
      ]
    }
  }
}
```

Supply the operator configuration (including the NASS key reference) through
the connector configuration mount or secret projection. The image and this
document contain no endpoint, credential, or trust material.

### 4. Remote URL (authenticated TLS ingress)

When the server is deployed remotely, connect through its operator-supplied
authenticated HTTPS ingress; no local process or image is required:

```json
{
  "mcpServers": {
    "agfields-mcp": { "url": "https://service.example.invalid/mcp" }
  }
}
```

Configure outbound MCP identity and trust references in SDK configuration. The
server must use direct TLS or an explicitly trusted TLS-terminating ingress and
an exact `MCP_ALLOWED_HOSTS` policy; do not commit the endpoint, credentials, or
trust paths. Serving HTTP without auth requires an explicit `AUTH_TYPE=none`
choice; plaintext transport requires the explicit
`CONNECTOR_TRANSPORT_ALLOW_PLAINTEXT` opt-in.

## Credentials at runtime

Only the crop-statistics domain is keyed. The NASS QuickStats key is resolved
server-side from the operator environment (`AGFIELDS_NASS_API_KEY`) when a NASS
tool runs; without it, every NASS tool refuses naming that reference. The key is
never a tool argument and never appears in a response field. See
[`.env.example`](https://github.com/Knuckles-Team/agfields-mcp/blob/main/.env.example)
for the full operator-side setting list.
