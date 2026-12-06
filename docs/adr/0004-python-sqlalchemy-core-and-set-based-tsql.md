# ADR 0004: Python with SQLAlchemy Core for I/O; set-based T-SQL for integration logic

**Status:** proposed, 2026-12-06 (driver choice confirmed in the Milestone 01 spike)

## Context
Extraction needs HTTP, authentication, paging and retries: Python's strength. Integration
logic (deduplication, newest-wins upserts, referential checks, KPI calculations) is set-based
and must be reviewable by SQL Server people. SQL Server's `MERGE` statement is concise but has
a history of concurrency and correctness pitfalls that require careful locking hints.

## Decision
- Python 3.12+, `httpx` for APIs, Pydantic for contracts, SQLAlchemy 2.1 **Core** (not ORM) for
  database access, with the `mssql-python` driver (`mssql+mssqlpython://`). `pyodbc` with ODBC
  Driver 18 is a tested alternative behind one setting.
- Python writes to `landing` and `stg_*` with parameterised batched inserts. Movement from
  staging to `core` is done by T-SQL in explicit transactions with `SET XACT_ABORT ON`, using
  separate `UPDATE … FROM` and `INSERT … WHERE NOT EXISTS` statements (with `UPDLOCK,
  HOLDLOCK` where needed), not `MERGE`.
- No ORM models: tables are defined by migrations (ADR 0005), not by Python classes.

## Consequences
- T-SQL carries the integration rules, which is the skill the target role uses daily; Python
  stays thin around it.
- Two languages to test: Python unit tests for clients and parsing; SQL integration tests for
  transformations.
- Avoiding `MERGE` costs a few more lines per table and removes a known class of bugs.
