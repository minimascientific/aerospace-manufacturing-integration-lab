# ADR 0005: Versioned migrations with Alembic, written in T-SQL

**Status:** proposed, 2026-12-06

## Context
Schema evolution and change control are requirements. Options: SQL Server Data Tools /
DACPAC (state-based, best on Windows tooling), Flyway (Java, versioned SQL), hand-rolled
numbered scripts, or Alembic (Python, versioned, already the SQLAlchemy companion). The author
works on a Mac and in Python; reviewers should see plain T-SQL.

## Decision
Alembic manages ordering and the version table. Each revision contains hand-written T-SQL
executed with `op.execute()`, plus a matching downgrade. Autogenerate is not used. CI applies
every migration to an empty database, downgrades to base, and upgrades again, then compares
the resulting schema with the committed snapshot.

## Consequences
- One toolchain (Python) on Mac, Windows VM and CI.
- Diffs in merge requests are readable T-SQL.
- No state-based drift detection as DACPAC provides; the schema snapshot comparison in CI
  covers the most important part.
- If the target employer uses DACPAC or Flyway, the concepts transfer directly; the
  decision can be revisited without changing the schema itself.
