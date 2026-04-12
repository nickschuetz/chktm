# Backlog

Items explicitly deferred from v0.1. These are not bugs — they are conscious
scope boundaries. PRs for these items should open an issue for discussion first.

## Search improvements

- **Fuzzy matching** — Levenshtein distance, n-gram similarity for catching
  near-miss typos (e.g., "thundercorp" vs "thundrcorp")
- **Phonetic matching** — Soundex, Metaphone, or Double Metaphone for catching
  sound-alike marks (e.g., "Hella" vs "Hela")
- **Substring decomposition** — Break compound terms into components and match
  individually (e.g., "thundercorp" → "thunder" + "corp")
- **Weighting/scoring** — More nuanced risk scoring beyond the current three-tier
  system (exact match weight, prefix match, class distance)

## Data sources

- **Multi-jurisdiction** — EU (EUIPO), UK (IPO), WIPO Madrid Protocol, Canada
  (CIPO). Each has its own bulk data format.
- **Common-law usage checks** — Search Steam, itch.io, GitHub, app stores for
  unregistered marks in the same space
- **TSDR real-time lookup** — Query `tsdrapi.uspto.gov` for individual case
  details (different API, different key)
- **Official status codes table** — Download and parse
  `Table1TrademarkStatusCodes_20250813.doc` for the definitive live/dead mapping
  instead of the current range-based heuristic

## Distribution

- **PyPI publishing** — `pip install chktm` instead of `pipx install git+...`
- **Homebrew formula** — For macOS users
- **Pre-built container images** — Automated CI/CD to build and push to quay.io
  on tag

## Web UI

- **Saved searches** — Persist search queries for monitoring over time
- **Diff reports** — Compare results between runs to surface new conflicts
- **Authentication** — OAuth proxy or basic auth for the web UI and MCP endpoints
- **Rate limiting** — Per-client rate limiting on the web API

## Infrastructure

- **CI/CD pipeline** — GitHub Actions for tests, linting, container builds
- **Helm chart** — Parameterized OpenShift/Kubernetes deployment
- **CycloneDX SBOM export** — Machine-readable SBOM in addition to the current
  human-readable `SBOM.md`
- **Database backend alternatives** — PostgreSQL or DuckDB for multi-replica
  deployments where SQLite's single-writer limitation is a problem

## Agent integration

- **MCP authentication** — Token-based auth for the MCP endpoints
- **Batch search tool** — MCP tool that accepts a large list of terms and
  returns a consolidated report (currently each term is a separate query)
- **Monitoring tool** — MCP tool to set up alerts when new marks are filed that
  match a watched term

## Documentation

- **Man page** — `chktm(1)` for CLI users
- **API reference** — OpenAPI spec served at `/docs` (FastAPI auto-generates
  this, just needs enabling)
