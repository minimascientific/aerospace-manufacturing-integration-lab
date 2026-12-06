# ADR 0008: KPI logic lives in SQL `mart` views; Power BI stays thin

**Status:** accepted, 2026-12-06

## Context
KPIs must be validated independently and must give the same answer in SQL queries, tests and
Power BI. Power BI Desktop runs only in a Windows VM for this project (ADR 0009) and cannot
run in CI. Complex DAX would be hard to test from the Mac.

## Decision
- Each KPI is defined once, as a T-SQL view or inline table-valued function in `mart`, created
  by migrations and documented in `docs/06-kpis.md` with a version.
- Power BI imports `mart` views. DAX measures are limited to aggregation, ratios and time
  intelligence over those views; any business rule belongs in SQL.
- Validation in Milestone 05 compares exported DAX results with SQL results for every KPI.

## Consequences
- One definition, testable in CI on every merge request.
- Power BI work is still real (semantic model, relationships, DAX measures, dashboards) but is
  not where correctness lives.
- Some analyses that Power BI could compute interactively are precomputed in views; accepted
  at this data volume.
