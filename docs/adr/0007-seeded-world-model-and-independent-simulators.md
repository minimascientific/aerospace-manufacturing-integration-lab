# ADR 0007: One seeded world model, projected into four independent simulators

**Status:** accepted, 2026-12-06

## Context
All data must be synthetic. Hand-written fixtures for four systems would either share a
schema (making integration trivial) or drift apart (making expected answers unknowable).
KPIs and reconciliation must be validated against values that were not produced by the code
under test.

## Decision
- A Python generator builds one seeded "world" of true facts (parts, revisions, suppliers, lots,
  builds, events, issues and their true relationships and costs).
- Each simulator is a separate FastAPI application that projects the world into its own
  identifiers, schema, time handling and API conventions, then injects documented defects at
  configured rates. The generator writes a defect manifest.
- Expected KPI values and the true identity mapping are computed from the world in Python.
- Simulators can run in failure modes (rate limits, token expiry, 5xx, slow pages, contract v2)
  controlled by configuration, for failure-injection tests.

## Consequences
- Independent validation is built in: SQL results are checked against values the pipeline
  could not have influenced.
- The generator is a significant piece of code in Milestone 01; it is kept simple (standard
  library random with a fixed seed, no ML-style synthesis).
- Simulators are not faithful replicas of commercial APIs, and the documentation says so.
