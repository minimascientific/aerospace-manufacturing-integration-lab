# ADR 0003: Layered schemas in one SQL Server database

**Status:** accepted, 2026-12-06

## Context
The pipeline must keep raw payloads for replay and lineage, quarantine bad records, resolve
identities across systems and serve validated KPIs. These layers could be separate databases,
separate schemas, or one flat set of tables. Azure SQL Database (the fallback, ADR 0001) does
not support cross-database queries.

## Decision
One database, `amil`, with schemas `landing`, `stg_erp`, `stg_plm`, `stg_mes`, `stg_issues`,
`quarantine`, `xref`, `core`, `mart` and `ops`. Permissions are granted per schema to separate
database roles (`amil_loader`, `amil_reader`, `amil_migrator`). Raw payloads are stored as
`NVARCHAR(MAX)` with an `ISJSON` check constraint, plus a SHA-256 hash; the native SQL Server
2025 `json` type will be evaluated in Milestone 01 and adopted only if it works identically on
the local container, in CI and on Azure SQL Database.

## Consequences
- Transactions can span layers (stage → core → ops watermark) without distributed
  transactions.
- Works unchanged on Azure SQL Database.
- One backup and one migration history.
- Layer separation depends on schema permissions and naming discipline rather than physical
  separation; tests assert the permissions.
