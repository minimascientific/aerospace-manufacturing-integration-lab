# ADR 0010: No orchestration platform or streaming in the first release

**Status:** accepted, 2026-12-06

## Context
The brief asks for realistic trade-offs and no technology added for appearance. Four sources,
hourly to four-hourly freshness and a handful of dependent steps do not need Airflow, Dagster,
Kafka or change data capture.

## Decision
- A single CLI (`amil run --source mes --mode incremental`, `amil run --all`) runs steps in a
  fixed order with run history in `ops`.
- Scheduling uses GitLab scheduled pipelines for the demonstration and `launchd`/cron locally.
- Revisit when any of these become true: more than about ten sources, cross-source step
  dependencies that change often, freshness under 15 minutes, or a need for backfill UIs.

## Consequences
- Less infrastructure to run and explain; the reliability features (idempotency, retries,
  watermarks, run history) are visible in the code rather than hidden in a framework.
- The project will not demonstrate a specific orchestrator. The run-history and dependency
  design maps directly onto one if needed later.
