# 08 · Development roadmap

States: **planned** · **in progress** · **implemented** · **locally tested** · **CI tested** · **validated** (results match independent expected values).
A milestone is done only when every acceptance criterion in [09-acceptance-criteria.md](09-acceptance-criteria.md) has evidence.

| Milestone | Scope | State |
| --- | --- | --- |
| 00 Project foundation and architecture | Scope, architecture, source models, conceptual model, KPIs, feasibility, ADRs, roadmap, acceptance criteria, GitLab docs pipeline | Implemented; documentation checks and secret detection pass locally and in GitLab CI ([pipeline #3160947772](https://gitlab.com/minimascientific/aerospace-manufacturing-integration-lab/-/pipelines/3160947772)) |
| 01 SQL Server and simulated enterprise systems | Environment spike; Compose stack; world generator; four simulators with contracts; migrations for `landing`, `stg_*`, `ops`, roles | Planned |
| 02 Reliable ETL pipelines | Four extract clients; staging, validation, quarantine; `xref` reconciliation; transactional loads to `core`; idempotency, recovery, run history, freshness; mappings | Planned |
| 03 Integrated manufacturing analytics | Complete `core`; `mart` KPI views (KPI-01 to 08, P1 to P4); trace function; independent validation against the world model | Planned |
| 04 GitLab CI/CD and reliability | Full pipeline stages; migration up/down/up check; failure-injection suite; scheduled pipeline; reproducible environment from clean clone | Planned |
| 05 Power BI operational dashboards | PBIP semantic model, DAX measures, three dashboards, DAX-vs-SQL validation, screenshots and PDF | Planned |

## Milestone detail

### 01 · SQL Server and simulated enterprise systems

1. Run the environment spike ([07](07-technology-feasibility.md#milestone-01-spike-checks-to-run-on-the-authors-mac)); update ADRs 0001, 0004, 0009.
2. `compose.yaml`: pinned SQL Server 2025, four simulators, health checks.
3. `worldgen`: seeded world, projections, defect manifest, expected-value hooks.
4. Simulators with OpenAPI contracts (v1), auth, paging, rate-limit and failure modes.
5. Alembic migrations: schemas, roles, `landing`, `ops`, first `stg_*` tables.
6. Tests: generator determinism, contract conformance per simulator, migration up/down.
7. `.gitlab-ci.yml` gains `unit` and `integration` stages with the SQL Server service.

### 02 · Reliable ETL pipelines

1. Extract clients behind one interface; full and incremental modes; watermarks.
2. Landing with hash dedupe; staging parsers; validation rules as data; quarantine and release.
3. Reconciliation rules with precision/recall report against the world.
4. Transactional load to first `core` tables; lineage columns; run history; structured logs.
5. Runbooks for each failure mode; mapping files and generated mapping doc.

### 03 · Integrated manufacturing analytics

1. Remaining `core` tables and history intervals.
2. `mart` views for all KPIs, trace function, data dictionary.
3. Expected values from the world model; KPI validation tests; reconciliation and freshness views.

### 04 · GitLab CI/CD and reliability

1. Stage layout and rules; caching; artifacts (test reports, KPI validation report).
2. Migration check: empty → head → base → head, schema snapshot comparison.
3. Failure injection: token expiry, rate limits, 5xx bursts, kill mid-load, contract v2, late events.
4. Scheduled pipeline running an incremental cycle against simulators.
5. Optional manual job against Azure SQL Database.

### 05 · Power BI operational dashboards

1. Semantic model on `mart` views (star layout); DAX measures.
2. Dashboards: **Manufacturing performance** (Q1, Q3, Q7), **Supply chain and production
   readiness** (Q2, Q6), **Quality and engineering change** (Q4, Q5, Q8), plus a data health page
   (P1 to P4).
3. Export DAX results; pytest comparison with SQL; screenshots and PDF in `docs/`.

## Known risks carried

- Rosetta availability ends after macOS 27 (ADR 0001).
- Power BI on Windows on Arm not yet verified on the author's hardware (ADR 0009).
- GitLab Free compute quota not yet measured against the real pipeline (ADR 0002).
- SuiteScript, NetSuite workflows and saved-search authoring are out of scope (see
  [01](01-business-problem-and-scope.md#out-of-scope-and-why)).
