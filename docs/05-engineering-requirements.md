# 05 · Engineering requirements and how each will be proven

**Status:** Milestone 00. Every requirement from the project brief, the design that meets it,
the milestone that delivers it and the evidence that will prove it. "Evidence" names a test or
artefact that does not exist yet; each becomes an acceptance criterion in its milestone.

| ID | Requirement | Design | Milestone | Planned evidence |
| --- | --- | --- | --- | --- |
| ER-01 | Full and incremental extraction | Each extractor supports `--mode full` and `--mode incremental` (source-specific updated-since field, overlapping window); periodic full key extract detects hard deletes | M02 | Integration test: full load, then incremental with changed records, equals a single full load of the final state |
| ER-02 | API authentication | Four clients: OAuth2 token with refresh on expiry, session login with re-login on timeout, API key, basic token. Credentials from environment only | M02 | Tests where the simulator expires the token or session mid-run; run completes |
| ER-03 | Pagination | Offset, cursor (with expiry and restart), keyset and `startAt` clients behind one iterator interface | M02 | Tests with page sizes 1, 7 and max; record counts equal the world model |
| ER-04 | Rate-limit handling | Honour `Retry-After` and reset headers; client-side concurrency limit for ERP; backoff for header-less 503 | M02 | Simulator rate-limit mode; test asserts no request exceeds limits and run succeeds |
| ER-05 | Retry policy and transient failure recovery | Bounded exponential backoff with jitter for 429, 5xx, timeouts and connection errors; no retry for 4xx contract errors; retry budget per run | M02 | Failure-injection tests; retries recorded in `ops.run_step` |
| ER-06 | Idempotent pipeline execution | Payload hash in `landing`; upsert by source key with "newer `source_updated_at` wins"; watermark advances only after commit | M02 | Test: run twice, database checksum identical; kill mid-run, rerun, identical to clean run |
| ER-07 | Source-to-target mappings | Machine-readable mapping files per target table, rendered to Markdown; checked against the database schema in CI | M02 | CI check: every `core` column has exactly one mapping row |
| ER-08 | Cross-system identifier reconciliation | `xref` tables with versioned match rules and confidence; review queue (ADR 0006) | M02 | Precision and recall per rule versus the world model's true mapping |
| ER-09 | Staging and validation | Typed `stg_*` tables; validation rules as data (rule id, severity, SQL or Python predicate) | M02 | Unit tests per rule; every injected defect code is detected |
| ER-10 | Quarantine | `quarantine.record` with reason code, payload and run; release procedure re-stages after correction | M02 | Test: defect quarantined, corrected in simulator, released, loaded once |
| ER-11 | Duplicate detection and handling | Exact duplicates by hash; source duplicates by key; semantic duplicates (vendors) by grouping rule | M02 | Tests for MES-DQ-02, ERP-DQ-01, PLM-DQ-04 |
| ER-12 | Referential integrity | Foreign keys and checks in `core`; orphans held in staging with reason until parent arrives | M01–M02 | Constraint tests; test for child-before-parent arrival |
| ER-13 | Transactional loading | One transaction per source batch into `core`, with `XACT_ABORT ON`; watermark update in the same transaction | M02 | Failure injected between tables; no partial batch visible |
| ER-14 | Late-arriving and out-of-order data | State rebuilt from event history by event time; late records accepted into closed periods and flagged | M02 | Tests for MES-DQ-03, ERP-DQ-05 against the world model |
| ER-15 | Schema evolution and change control | Versioned migrations (ADR 0005); source contracts versioned in `ops.source_contract`; unknown fields stored, not dropped; breaking changes fail the run loudly; merge request template with change checklist | M01, M04 | Simulator serves contract v2; pipeline detects it, records it, keeps running for additive changes, stops for breaking ones |
| ER-16 | Data lineage and provenance | Lineage columns on every `core` row; `landing` keeps exact payloads; `ops` links runs to steps | M02 | Query from any KPI row back to source payloads, documented in a runbook |
| ER-17 | Pipeline execution history | `ops.pipeline_run`, `ops.run_step` with counts, durations, retries, errors | M02 | Present after every test run |
| ER-18 | Data freshness monitoring | `ops.source_freshness` view vs targets; KPI-P1; nonzero exit for stale sources in a check command | M02–M03 | Test with an artificially old watermark |
| ER-19 | Automated unit and integration testing | pytest; unit tests without a database, integration tests against SQL Server | M01–M04 | GitLab pipeline results |
| ER-20 | Repeatable deployment and CI/CD | Docker Compose locally; GitLab CI with SQL Server service; migrations applied from empty in every pipeline | M04 | Pipeline from clean runner to green in one run |
| ER-21 | Clear operational documentation | Runbooks per failure mode, data dictionary, mappings, ADRs | M02–M05 | Each failure-injection scenario has a runbook entry |
| ER-22 | Structured logging and observability | JSON logs with `run_id`, `source`, `step`; metrics written to `ops`; no secrets or payloads in logs | M02 | Test asserts log records are JSON and contain no secret values |

## Non-functional targets (laptop and free CI scale)

| Target | Value | Why |
| --- | --- | --- |
| Full extract and load, default seed, local | under 10 minutes | Fast feedback |
| Incremental run, typical | under 2 minutes | Hourly schedule leaves headroom |
| GitLab pipeline, merge request | under 15 minutes | Free-tier compute budget |
| Memory for SQL Server container | 2 GB minimum, 4 GB preferred | SQL Server on Linux minimum |
