# CONN-AGFIELDS-MCP — Research

Governing spec: [spec.md](spec.md). Plan: [plan.md](plan.md).

## Grounding

- Entry point: `agfields_mcp/__init__.py:35` declares the SDK `Connector`, and line 45 names `agfields_mcp.mcp_server` as the served tool module.
- Caller: the six `register_*_tools` functions at `agfields_mcp/mcp_server.py:30`, `:114`, `:163`, `:283`, `:319` and `:403` register the 21 served tools.
- Annotation: the read-only annotation set at `agfields_mcp/mcp_server.py:23` applies to every served tool.
- Aggregate: `agfields_mcp/api_client.py:19` builds `Api` from the six domain mixins.
- Transport: `agfields_mcp/api/api_client_base.py:44` maps HTTP status 401 and 403 to `AuthError` and other failures to `ApiError`.
- Data store: none. The connector holds no store; `agfields_mcp/api/api_client_base.py:26` reads each service document.
- Credential: `agfields_mcp/auth.py:42` resolves the NASS key and raises `AuthError` at line 46 when the key is unset.
- Transport policy: `agfields_mcp/auth.py:21` builds the client with the contact user agent, a timeout and no redirects.
- Bounds: `agfields_mcp/config.py:40` sets the timeout, and `agfields_mcp/config.py:43` to `:51` set the pre-I/O caps.
- Contract: `agfields_mcp/connector_contracts.py:24` declares `CONTRACTS`, `:366` declares `LOCATIONS` and `:376` declares `ROLES`.
- Source declaration: `agfields_mcp/connector_sources.py:17` holds the one `source_meta` entry for `nexrad_scans_for_day`.
- Pure code: `agfields_mcp/terrain.py:45` (`check_grid`), `agfields_mcp/terrain.py:226` (`cut_fill`) and `agfields_mcp/nexrad_ar2.py:171` (`index_records`).
- Tests: `tests/conftest.py:19` blocks sockets for every test, `tests/test_limits.py:23` binds R013 and `tests/test_api_offline.py:24` binds R010.
- Existing rows: `CONN-AGFIELDS-MCP-R001` to `CONN-AGFIELDS-MCP-R013` in [requirements.md](requirements.md).

## Assumptions

- A-1: The weather, terrain, soils and radar services need no credential. Status: resolved-by-fact `agfields_mcp/auth.py:24` (the shared client sets only the user agent and accept headers). Decision: those clients send no key.
- A-2: The NASS key is the only secret. Status: resolved-by-fact `agfields_mcp/auth.py:42`. Decision: resolve it server-side and never accept it as a tool argument.
- A-3: A contract refusal code appears in the row in upper case. Status: decided D-1. Decision: the row grammar takes `CODE_NAME`, and the contract declares the same name in lower case.
- A-4: The scan byte bound refuses during the request, not before it. Status: resolved-by-fact `agfields_mcp/api/api_client_nexrad.py:139`. Decision: the row text keeps the bound and the spec states the timing.
- A-5: Profile and bbox size limits clamp the ask and do not refuse. Status: resolved-by-fact `agfields_mcp/api/api_client_soils.py:72`. Decision: R013 says "refuses or clamps".
- A-6: Tests never open a network socket. Status: resolved-by-fact `tests/conftest.py:19`. Decision: live evidence stays outside pytest.

## Gap sweep

- crud: `CONN-AGFIELDS-MCP-R011`
- consumers: `CONN-AGFIELDS-MCP-R007`
- config: `CONN-AGFIELDS-MCP-R013`
- docs: `CONN-AGFIELDS-MCP-R007`
- observability: n/a: the SDK serve path owns trace events and metrics for every tool
- security-privacy: `CONN-AGFIELDS-MCP-R012`
- performance: `CONN-AGFIELDS-MCP-R013`
- deploy: n/a: the SDK and pipelines render and publish images; this repository carries no Dockerfile
- non-goals: n/a: the queued domains QR-001 to QR-006 are specified in spec.md and are not served

## Contradictions

- same-repo: none found against the thirteen rows of this repository besides C-1 and C-2
- cross-repo-index: none found with `pipelines-hook spec-id-index`; this connector depends on no cross-repository row
- constitution: none found
- ecosystem-boundaries: none found; the connector owns calls and mappings only
- C-1: The contract declares codes such as `no_coverage` in lower case, and the row grammar takes upper case. Resolution: decided D-1.
- C-2: R013 and FR-013 said oversized asks refuse before any I/O, while profile samples, scan listings and soils counts clamp and the scan byte cap refuses during the download. Resolution: decided D-2.

## Decisions

- D-1: Each row cites the declared code in upper case. The code `unauthorized` has no underscore and cannot take the row grammar, so R006 lists `CREDENTIAL_MISSING` only.
- D-2: A grid beyond its cell cap refuses before any request; profile, listing and soils counts clamp. The scan byte bound refuses from the response headers or during the bounded stream, as `agfields_mcp/api/api_client_nexrad.py:139` shows.

## Alternatives

- One generic tool that routes by an `action` argument. Rejected: the platform serves one tool per operation, and parity tests need the stable identifiers.
- Hold the NASS key in tool arguments. Rejected: a credential never travels in a tool argument or a response field.
- Return a partial grid when cells lack coverage. Rejected: a partial grid misleads the flow and cut-fill math, so the whole grid refuses.
- Decode radar moment values in the scan index. Rejected: the index stays a bounded catalog and decoding belongs to a later row.
- Call the live services inside the test suite. Rejected: tests stay offline and live evidence lives apart.

## Review

Author: connector author agent
Reviewer: independent reviewer agent
- R-1: The contract code `unauthorized` is missing from the R006 refusal list. Closed by: decided D-1
- R-2: The scan byte bound refuses during the download and not before I/O. Closed by: decided D-2
- R-3: FR-013, the plan and the soils edge case claimed that profile samples, bbox record counts and scan listings refuse before any I/O, and the code clamps them (`agfields_mcp/api/api_client_terrain.py:84`, `agfields_mcp/api/api_client_soils.py:72`, `agfields_mcp/api/api_client_nexrad.py:96`); only the grid refuses (`agfields_mcp/api/api_client_terrain.py:162`). Closed by: decided D-2
- R-4: The plan and the NASS edge case said a `401` names the environment reference; `agfields_mcp/api/api_client_base.py:49` raises `AuthError` with the status, URL and body only, and only `agfields_mcp/auth.py:46` names the reference. Closed by: `CONN-AGFIELDS-MCP-R006`
- R-5: A-1 cited a base-URL setting that does not show the absence of a key. Closed by: `CONN-AGFIELDS-MCP-R012`
- The hosting rule and the digest reference implementation are owned in pipelines (PIPE-PAGES-R071): CONN-AGFIELDS-MCP-R016 and CONN-AGFIELDS-MCP-R017 consume them by reference; this connector commits the scene sources, the digest record and the README embed.
