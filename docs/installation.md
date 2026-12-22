# Installation

`agfields-mcp` is a standard Python package and a prebuilt container image.

## Requirements

- **Python 3.12–3.14**.
- For the crop-statistics domain only: a free NASS QuickStats key configured
  operator-side (`AGFIELDS_NASS_API_KEY`, resolved server-side). Every other
  domain is keyless.

## From the repository (recommended)

The connector is not on a package index yet, so install it from the repository.

```bash
pip install "agfields-mcp @ git+https://github.com/Knuckles-Team/agfields-mcp"
```

### Optional extras

| Extra | Install | Pulls in |
|---|---|---|
| `mcp` | `pip install "agfields-mcp[mcp] @ git+https://github.com/Knuckles-Team/agfields-mcp"` | MCP runtime + SDK graph client |
| `all` | `pip install "agfields-mcp[all] @ git+https://github.com/Knuckles-Team/agfields-mcp"` | Everything above |

## From source (locked environment)

```bash
git clone https://github.com/Knuckles-Team/agfields-mcp.git
cd agfields-mcp
uv sync --locked --extra test   # or: pip install -e ".[mcp,test]"
```


## Docker

```bash
IMAGE_REF='<registry>/agfields-mcp@sha256:<digest>'
docker pull "$IMAGE_REF"
```
