# ADR 0006: Cross-system identity through an explicit, versioned crosswalk

**Status:** accepted, 2026-12-06

## Context
The four systems identify the same part, supplier, work order, lot and issue differently, and
imperfectly: missing or stale cross-references, inconsistent typing, duplicate vendors, issue
keys that change. A KPI built on a wrong match is wrong without any visible error.

## Decision
- Identity resolution writes to `xref` tables, never into `core` keys directly.
- Each mapping row records the rule id and version that produced it, a confidence class
  (`exact`, `normalised`, `inferred`, `manual`), the run, and optional human confirmation.
- Rules are ordered, deterministic and unit-tested. Normalisation is one shared function.
- `inferred` matches below threshold go to a review view and are excluded from KPIs until
  confirmed. Unmapped identifiers are counted and shown in KPIs as an explicit bucket.
- Reconciliation accuracy is measured against the world model's true mapping (ADR 0007).

## Consequences
- Every cross-system number can be explained: which rule joined these records, and when.
- A wrong match is corrected in one row, with an audit trail, and KPIs follow on the next run.
- More tables and one more pipeline step than direct joins on cleaned keys.
