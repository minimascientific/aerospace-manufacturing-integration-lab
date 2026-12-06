# 02 · Architecture

**Status:** Milestone 00, target architecture. Nothing below is implemented yet; each part names
the milestone that delivers it.

## Design principles

1. **Sources are independent and imperfect.** The pipeline never assumes two systems agree. Every
   cross-system join goes through an explicit, versioned match rule (ADR 0006).
2. **Land first, judge later.** Raw payloads are stored exactly as received, with a hash and the
   extraction run that fetched them, before any validation. Nothing is lost; everything can be
   replayed (ADR 0003).
3. **Bad records are quarantined, not dropped and not allowed to fail the batch.** Each has a
   reason code and can be released after correction.
4. **Every load is idempotent.** Re-running any extraction window produces the same database
   state. Source timestamps, not load order, decide which version of a record wins.
5. **KPI logic lives in one place:** reviewed T-SQL views in the `mart` schema. Power BI and
   tests read those views (ADR 0008).
6. **Boring technology, deliberately.** Python, SQL Server, Docker Compose, GitLab CI. No
   orchestrator, message bus or streaming platform until a business question needs one (ADR 0010).

## System context

```mermaid
flowchart LR
    subgraph sources["Simulated source systems (FastAPI, synthetic data)"]
        erp["sim-erp<br/>NetSuite-inspired<br/>suppliers, POs, receipts,<br/>inventory, costs"]
        plm["sim-plm<br/>Arena-inspired<br/>parts, revisions, BOMs,<br/>ECOs, approved sources"]
        mes["sim-mes<br/>ION-inspired<br/>work orders, operations,<br/>inspections, genealogy"]
        iss["sim-issues<br/>Jira-inspired<br/>defects, blockers,<br/>corrective actions"]
    end

    pipe["amil pipelines<br/>Python · SQLAlchemy<br/>extract → land → stage →<br/>validate → reconcile → load"]

    db[("SQL Server 2025<br/>amil database")]

    pbi["Power BI<br/>semantic model + dashboards"]
    users["Operations · Finance ·<br/>Engineering · Quality · IT"]
    ci["GitLab CI/CD<br/>lint · tests · migrations ·<br/>failure injection"]

    erp -- "REST, OAuth2 token,<br/>offset paging" --> pipe
    plm -- "REST, session login,<br/>cursor paging" --> pipe
    mes -- "REST, API key,<br/>keyset paging, events" --> pipe
    iss -- "REST, basic token,<br/>startAt paging, changelog" --> pipe
    pipe -- "transactional loads" --> db
    db -- "mart views (read-only role)" --> pbi
    pbi --> users
    ci -. "builds, tests, migrates" .-> pipe
    ci -. "ephemeral SQL Server service" .-> db
```

## Data flow through the database

All layers live in one SQL Server database, separated by schema and by database role.

```mermaid
flowchart LR
    api["Source API pages"] --> landing
    subgraph db["SQL Server · database amil"]
        landing[("landing<br/>raw JSON payloads<br/>+ hash, run_id, source,<br/>extracted_at")]
        staging[("stg_erp · stg_plm ·<br/>stg_mes · stg_issues<br/>typed, source-shaped")]
        quarantine[("quarantine<br/>reason code, payload,<br/>released / resolved")]
        xref[("xref<br/>cross-system identity<br/>match rule + confidence")]
        core[("core<br/>integrated model:<br/>part, supplier, PO, lot,<br/>work order, serial, issue")]
        mart[("mart<br/>KPI views,<br/>reporting views")]
        ops[("ops<br/>runs, watermarks,<br/>freshness, contracts")]
    end
    landing -- "parse + type" --> staging
    staging -- "rule failures" --> quarantine
    staging -- "identity matching" --> xref
    staging -- "valid, reconciled<br/>(one transaction per batch)" --> core
    xref --> core
    core --> mart
    mart --> pbi["Power BI"]
    landing -.-> ops
    staging -.-> ops
    core -.-> ops
```

| Schema | Purpose | Written by | Read by |
| --- | --- | --- | --- |
| `landing` | Exact payload per record per extraction, append-only | Extractor (runs as `amil_loader`) | Stager |
| `stg_<source>` | Typed, source-shaped rows; latest version per source key | Stager | Validator, reconciler, loader |
| `quarantine` | Rejected rows with reason codes and the payload that failed | Validator | Operators, runbooks |
| `xref` | Mappings between identifiers in different systems, with the rule that produced each | Reconciler | Loader, analysts |
| `core` | Integrated, conformed business entities with lineage columns | Loader | Mart views |
| `mart` | KPI and reporting views; the only schema Power BI can read | Migrations (DDL only) | Power BI, validation tests |
| `ops` | Pipeline runs, step results, watermarks, freshness, schema contract versions | All pipeline steps | Monitoring views, runbooks |

Every `core` row carries `source_system`, `source_key`, `source_updated_at`, `first_loaded_run_id`
and `last_changed_run_id`. That is the minimum for lineage: any number in a dashboard can be
traced to the rows, runs and source records behind it.

## One pipeline run

```mermaid
sequenceDiagram
    autonumber
    participant CLI as amil run (CLI or GitLab schedule)
    participant OPS as ops schema
    participant SRC as Source API
    participant LND as landing
    participant STG as stg_<source>
    participant Q as quarantine
    participant X as xref
    participant CORE as core

    CLI->>OPS: start run (source, mode, window from watermark - overlap)
    CLI->>SRC: authenticate (token / session / key)
    loop each page
        CLI->>SRC: GET page (cursor, updated-since)
        alt 429 or 5xx or timeout
            SRC-->>CLI: error (Retry-After)
            CLI->>CLI: bounded retry with backoff + jitter
        else 200
            SRC-->>CLI: records
            CLI->>LND: insert payloads (skip identical hash)
        end
    end
    CLI->>STG: parse + type, keep newest by source_updated_at
    CLI->>Q: rows failing contract or rules (reason codes)
    CLI->>X: match identifiers (rule, confidence), unmatched to review queue
    CLI->>CORE: upsert valid rows in one transaction per batch
    CLI->>OPS: counts, new watermark (only on success), status
```

The watermark only moves forward after the load commits. A failed run therefore leaves the
watermark where it was, and the next run repeats the window safely because every step is
idempotent. The extraction window overlaps the previous one (for example by 30 minutes) to
catch records whose source timestamp was set before a slow commit in the source system.

## Repository layout (target)

```text
aerospace-manufacturing-integration-lab/
├── docs/                    # this documentation; ADRs; runbooks (M02+); data dictionary (M03)
├── simulators/              # M01: one FastAPI app per source, plus the ground-truth generator
│   ├── worldgen/            #   seeded "true" world + defect injection manifest
│   ├── sim_erp/  sim_plm/  sim_mes/  sim_issues/
├── src/amil/                # M02: pipeline package
│   ├── extract/             #   one client per source: auth, paging, rate limits, retries
│   ├── stage/  validate/  reconcile/  load/
│   └── ops/                 #   run history, watermarks, freshness
├── db/
│   ├── migrations/          # M01: versioned T-SQL migrations (ADR 0005)
│   └── mart/                # M03: KPI view definitions
├── powerbi/                 # M05: Power BI Project (PBIP, TMDL), no .pbix binaries
├── tests/                   # unit, integration, failure injection, KPI validation
├── scripts/                 # repository checks (M00), helpers
├── compose.yaml             # M01: SQL Server + simulators
└── .gitlab-ci.yml           # M00: docs checks and secret scan; grows each milestone
```

## Environments

```mermaid
flowchart TB
    subgraph mac["Developer Mac (Apple Silicon)"]
        code["Python, tests, simulators<br/>native arm64"]
        mssql_local["SQL Server 2025 container<br/>x86-64 under Rosetta 2<br/>(Docker Desktop, OrbStack or Colima)"]
        vm["Windows 11 on Arm VM<br/>Power BI Desktop"]
    end
    subgraph gitlab["GitLab.com"]
        repo["Repository + merge requests"]
        runner["Hosted runner<br/>saas-linux-small-amd64<br/>2 vCPU · 8 GB"]
        mssql_ci["SQL Server 2025 service<br/>native x86-64"]
    end
    subgraph azure["Azure (fallback / demo)"]
        azsql["Azure SQL Database<br/>free offer"]
    end
    code --> mssql_local
    vm -- "TDS 1433 via host" --> mssql_local
    repo --> runner --> mssql_ci
    code -. "if local container fails" .-> azsql
    vm -. "if local container fails" .-> azsql
```

Details and evidence for each choice are in [07-technology-feasibility.md](07-technology-feasibility.md).

## Security model (target)

| Principal | Rights | Used by |
| --- | --- | --- |
| `amil_migrator` | DDL on all schemas | Migration step only (local and CI) |
| `amil_loader` | INSERT/UPDATE on `landing`, `stg_*`, `quarantine`, `xref`, `core`, `ops`; no DDL | Pipelines |
| `amil_reader` | SELECT on `mart` only | Power BI, KPI validation tests |
| Simulator credentials | Per-source synthetic secrets in `.env` | Pipelines |

No application connects as `sa`. Secrets live in `.env` locally and in masked, protected GitLab
CI/CD variables in CI; `.env` is git-ignored and secret scanning runs on every pipeline. The
same least-privilege pattern was used and tested in the Enterprise Intelligence Lab.
