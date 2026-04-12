# Software Bill of Materials (SBOM)

**Project:** chktm v0.1.1
**License:** Apache-2.0
**Generated:** 2026-04-12
**Format:** Human-readable (CycloneDX JSON export planned for v0.2)

## Direct Dependencies

| Component | Version | License | Purpose |
|-----------|---------|---------|---------|
| [typer](https://github.com/fastapi/typer) | >=0.12 (pinned: 0.24.1) | MIT | CLI framework |
| [rich](https://github.com/Textualize/rich) | >=13 (pinned: 14.3.4) | MIT | Terminal formatting and progress bars |
| [defusedxml](https://github.com/tiran/defusedxml) | >=0.7 (pinned: 0.7.1) | PSF-2.0 | Secure XML parsing (entity expansion protection) |
| [fastapi](https://github.com/fastapi/fastapi) | >=0.115 (pinned: 0.135.3) | MIT | Web framework (REST API + search UI) |
| [uvicorn](https://github.com/encode/uvicorn) | >=0.30 (pinned: 0.44.0) | BSD-3-Clause | ASGI server |
| [mcp](https://github.com/modelcontextprotocol/python-sdk) | >=1.0 (pinned: 1.27.0) | MIT | Model Context Protocol server SDK |
| [fpdf2](https://github.com/py-pdf/fpdf2) | >=2.8 (pinned: 2.8.7) | LGPL-3.0-only | PDF report generation (pure Python, no system deps) |
| [jellyfish](https://github.com/jamesturk/jellyfish) | >=1.0 (pinned: 1.2.1) | MIT | Phonetic + fuzzy matching (Soundex, Levenshtein) |
| [slowapi](https://github.com/laurentS/slowapi) | >=0.1 (pinned: 0.1.9) | MIT | Rate limiting for web API (30 req/min per client) |

## Transitive Dependencies

| Component | Version | License | Pulled by |
|-----------|---------|---------|-----------|
| [click](https://github.com/pallets/click) | 8.3.2 | BSD-3-Clause | typer |
| [shellingham](https://github.com/sarugaku/shellingham) | 1.5.4 | ISC | typer |
| [markdown-it-py](https://github.com/executablebooks/markdown-it-py) | 4.0.0 | MIT | rich |
| [mdurl](https://github.com/executablebooks/mdurl) | 0.1.2 | MIT | markdown-it-py |
| [pygments](https://github.com/pygments/pygments) | 2.20.0 | BSD-2-Clause | rich |
| [starlette](https://github.com/encode/starlette) | 1.0.0 | BSD-3-Clause | fastapi |
| [pydantic](https://github.com/pydantic/pydantic) | 2.12.5 | MIT | fastapi, mcp |
| [pydantic-core](https://github.com/pydantic/pydantic-core) | 2.41.5 | MIT | pydantic |
| [anyio](https://github.com/agronholm/anyio) | 4.13.0 | MIT | starlette, mcp |
| [httptools](https://github.com/MagicStack/httptools) | 0.7.1 | MIT | uvicorn |
| [httpx](https://github.com/encode/httpx) | 0.28.1 | BSD-3-Clause | mcp |
| [sse-starlette](https://github.com/sysid/sse-starlette) | 3.3.4 | BSD-3-Clause | mcp |
| [uvloop](https://github.com/MagicStack/uvloop) | 0.22.1 | MIT | uvicorn |
| [websockets](https://github.com/python-websockets/websockets) | 16.0 | BSD-3-Clause | uvicorn |

## Standard Library (notable)

| Module | Purpose | Security note |
|--------|---------|---------------|
| `sqlite3` | Local database | WAL mode; parameterized queries only; `busy_timeout` 30s writes / 5s reads |
| `xml.etree.ElementTree` | Replaced by `defusedxml` | Not used directly — defusedxml wraps it |
| `threading` | Pipelined download+ingest | Daemon thread for downloads |
| `queue` | Producer/consumer coordination | Bounded `Queue(maxsize=2)` between download and ingest threads |
| `signal` | Graceful SIGINT/SIGTERM shutdown | Handlers restored after pipeline completes |
| `shutil` | Disk space checking (`disk_usage`) | Read-only; no file operations |
| `zipfile` | ZIP extraction + streaming | `BadZipFile` caught for corrupt file handling |
| `logging` | Structured error/warning logging | Used by fetch and pipeline modules |
| `tomllib` / custom | Config file parsing | Minimal TOML reader; no external dependency |

## Data Sources

| Source | URL | Auth | Data classification |
|--------|-----|------|-------------------|
| USPTO Open Data Portal | `api.uspto.gov` | `X-API-Key` (free, per-user) | Public government data |

## License Compatibility

All dependencies use permissive or weak-copyleft licenses compatible with
the project's Apache-2.0 license. `fpdf2` is LGPL-3.0-only — used as an
unmodified library (linked, not modified), which is permitted under LGPL.
All other dependencies are MIT, BSD, ISC, or PSF.

## Security Considerations

- **XML parsing:** `defusedxml` mitigates entity expansion (billion laughs),
  external entity injection (XXE), and DTD retrieval attacks.
- **SQL injection:** All database queries use parameterized statements via
  `sqlite3`'s `?` placeholder syntax. No string interpolation in SQL.
- **API key storage:** The USPTO API key is read from the `CHKTM_USPTO_API_KEY`
  environment variable. It is never logged, committed, or included in output.
- **Web server:** FastAPI + uvicorn serve the web UI and MCP endpoints. The
  application does not process user-uploaded files or execute user-supplied code.
  HTML output is escaped via DOM `textContent` assignment (no `innerHTML` with
  raw user input).
- **MCP transport:** SSE and Streamable HTTP transports are served over the same
  HTTPS route as the web UI. In OpenShift, TLS termination happens at the Route
  (edge termination). No authentication is currently enforced on MCP endpoints —
  deploy behind a network policy or OAuth proxy if needed.
- **Container:** Runs as non-root (UID 1001). OpenShift's SCC enforces this.
  The database PVC is mounted read-only in the server deployment (read-write
  only for init/update jobs).
- **Download integrity:** File sizes verified after download against API metadata.
  Mismatches trigger delete and retry.
- **Resilience:** Per-file retry with exponential backoff (2s, 4s, 8s) on
  transient network errors, HTTP 429 (respects Retry-After), and HTTP 5xx.
  Corrupt ZIPs caught and skipped. Graceful shutdown on SIGINT/SIGTERM.
