# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Project skeleton: `pyproject.toml` (hatchling), `src/chktm/` package layout
- `schema.py` — SQLite schema (marks, mark_classes, meta tables), text
  normalization, date parsing, status-code live/dead heuristic
- `ingest.py` — Streaming XML parser using `defusedxml.ElementTree.iterparse`
  with batched upserts and memory-bounded processing
- `cli.py` — Typer CLI with commands: `init`, `update`, `search`, `status`,
  `version`. All commands support `--json` for structured machine-readable output
- `disclaimer.py` — Single source of truth for legal disclaimer text
- `bulk_ingest_mode()` context manager for tuned SQLite writes
  (`synchronous=NORMAL`, 64 MB cache)
- `CHKTM_DATA_DIR` environment variable support for overriding default data
  directory
- Stable exit codes: 0 (success), 1 (error), 2 (no database)
- `fetch.py` — Download module for USPTO ODP API with rate limiting
  (4 ZIP/min), progress callbacks, resumability via file-size checks and
  meta table tracking
- `search.py` — Query engine with normalized substring matching, class
  filtering, and risk-tier classification (HIGH/MEDIUM/LOW)
- `report.py` — Markdown and JSON report rendering grouped by risk tier,
  with disclaimer and TSDR links
- `chktm init` — Full pipeline: download annual backfile + daily files,
  extract, ingest into SQLite, with Rich progress bars
- `chktm update` — Incremental daily file download and ingest since last
  update date
- `chktm search` — Fully implemented with `--classes`, `--include-dead`,
  `--out`, and `--json` flags
- Test suite: 54 tests covering schema utilities, ingest, search, and
  report rendering
- Test fixtures: `sample_edge_cases.xml` (synthetic), `sample_daily.xml`
  (extracted from USPTO daily file)
- `web.py` — FastAPI web application with lightweight search UI and REST API
  (`GET /`, `GET /api/status`, `GET /api/search`)
- `mcp_server.py` — MCP (Model Context Protocol) server with `search_trademarks`
  and `corpus_status` tools. Supports stdio, SSE, and Streamable HTTP transports
- `chktm serve` — CLI command to start the combined web UI + MCP server
- `Containerfile` — Multi-stage build for quay.io, runs as non-root (UID 1001),
  PVC mount at `/data` for the SQLite database
- OpenShift deployment manifests in `deploy/openshift/`:
  Namespace, PVC, Secret, init Job, Deployment, Service, Route, update CronJob
- `docs/deployment.md` — Full deployment guide for OpenShift with quay.io,
  including MCP client configuration
- `SBOM.md` — Software Bill of Materials listing all direct and transitive
  dependencies with licenses
- `docs/architecture.md` — Data flow, module responsibilities, database schema,
  security model, AI agent interface contract
- `docs/recon-phase1.md` — Phase 1 recon report documenting USPTO ODP API
  findings, XML schema, status codes, rate limits, and gotchas
- `README.md` — Project overview, quickstart, CLI reference, known limitations
- `CONTRIBUTING.md` — DCO sign-off, scope philosophy, setup, code style
- `BACKLOG.md` — Deferred items: fuzzy matching, multi-jurisdiction, PyPI, etc.
- `CODE_OF_CONDUCT.md` — Contributor Covenant v2.1
- `SECURITY.md` — Threat model, OWASP Top 10 compliance mapping, vuln reporting
- `docs/usage-guide.md` — Search best practices, class selection, risk tier
  interpretation, agent efficiency tips for minimizing tokens/round-trips
- `docs/testing-mcp.md` — Step-by-step MCP Inspector testing guide covering
  Streamable HTTP, SSE, stdio, and CLI modes on all platforms
- Multiplatform documentation: all install, env var, and MCP config examples
  include Linux, macOS, and Windows variants
- Version centralized in `src/chktm/__init__.py` — single source of truth for
  CLI, web app, API responses, MCP protocol handshake, and pyproject.toml
- `--report legal` flag on `chktm search` — generates attorney-ready report
  with executive summary, component word analysis (auto-splits compound terms),
  risk assessment grouped by owner, limitations, and recommended next steps
- `generate_legal_report` MCP tool — same legal report available to AI agents
- PDF output for legal reports — `--out report.pdf` auto-detected from file
  extension. Professional formatting with tables, color-coded risk tiers,
  section headings, and print-ready layout. Uses `fpdf2` (pure Python, LGPL-3.0)
- `config.py` — Persistent config file (`~/.config/chktm/config.toml` on
  Linux/macOS, `%APPDATA%\chktm\config.toml` on Windows). Saves data directory
  during init so subsequent commands find the database automatically.
  Resolution order: `--data-dir` flag > `CHKTM_DATA_DIR` env > config > `./data`

### Security
- XML parsing hardened with `defusedxml` to block entity expansion, XXE, and
  DTD retrieval attacks
- All SQL queries use parameterized statements (`?` placeholders)
- SQL LIKE wildcards (`%`, `_`) escaped in user search terms to prevent
  unintended pattern matching (OWASP A03:2021)
- Security headers on all web responses: CSP, X-Content-Type-Options, 
  X-Frame-Options, Referrer-Policy, Permissions-Policy (OWASP A05:2021)
- Input validation: query length (500 chars), term count (20), class count (45),
  per-term length (200 chars), result cap (1,000 per term) (OWASP A04:2021)
- API key read from environment variable, never logged or committed
- Filename sanitization on downloads to prevent path traversal (OWASP A04)
- International class range validation (1-45) on web API (OWASP A04)
- Generic error messages to clients — internal paths no longer exposed (OWASP A01)
- `Strict-Transport-Security` (HSTS) header added (OWASP A05)
- `Cache-Control: no-store` header to prevent caching of search results
- Container hardened for OpenShift `restricted` SCC: arbitrary UID with GID 0,
  `readOnlyRootFilesystem`, `drop: ALL` capabilities, `runAsNonRoot`,
  `seccompProfile: RuntimeDefault`, `automountServiceAccountToken: false`
- All OpenShift manifests include pod and container security contexts

### Resilience
- Per-file retry with exponential backoff (2s, 4s, 8s) on network errors,
  HTTP 429 (with Retry-After), and HTTP 5xx server errors
- Download integrity check: verifies file size matches API metadata after
  download, deletes and retries on mismatch
- Disk space check before `init` starts (~30 GB required)
- Corrupt ZIP handling: `zipfile.BadZipFile` caught and logged, file deleted
  and skipped instead of crashing the pipeline
- Graceful SIGINT/SIGTERM shutdown: finishes current file, commits to DB,
  exits cleanly. Re-run to resume.
- Non-ZIP files in product listings (`.doc`, `.pdf`) filtered out
- JSON progress events emitted in `--json` mode for container/CI monitoring
- ETA display in progress bar based on running average per file

### Performance
- `pipeline.py` — Pipelined download + ingest using producer/consumer threading;
  overlaps file download with ingest of the previous file (~20-25% faster)
- `--off-peak` flag on `init` and `update` — uses USPTO off-peak rate limits
  (12 req/min vs 4 req/min, ~3x faster downloads between 10pm-5am EST)
- `--stream-ingest` flag — streams XML directly from ZIP to parser without
  writing to disk (lower I/O, same memory via streaming decompression)
- ZIP files deleted after successful ingestion by default to save disk space;
  `--keep-zips` flag on `init` and `update` to retain them
- WAL checkpoint (`PRAGMA wal_checkpoint(TRUNCATE)`) after init/update completes
  to consolidate the WAL file into the main database
- Stack-based parent tracking in iterparse prevents memory leak on large files
- Batched DELETE for class associations using `WHERE IN` (999-element chunks)
  instead of per-row deletes
- N+1 class query elimination — batch-fetches class associations in a single
  chunked `WHERE IN` query instead of one query per match
- Composite index `(is_live, wordmark_normalized)` for faster filtered searches
- MCP server instructions trimmed from ~460 to ~80 tokens per connection
- Legal report component searches exclude dead marks and truncate goods/services
  to reduce MCP response token usage
- SQLite bulk-ingest pragmas (`synchronous=NORMAL`, `cache_size=-64000`)
  applied during ingestion via context manager
