# ADR 0001: SQL Server 2025 Developer in a pinned container, with Azure SQL Database as fallback

**Status:** accepted, 2026-12-06 (local environment to be verified by the Milestone 01 spike)

## Context
SQL Server and T-SQL are fixed learning objectives; PostgreSQL will not be substituted. The
author develops on an Apple Silicon Mac. SQL Server has no macOS or ARM64 build. The x86-64
Linux container runs under Rosetta 2 but Microsoft does not test or support emulation, the
SQL Server 2025 RTM image crashed under Rosetta on macOS 26 (fixed in CU1), and Apple has
said Rosetta will remain only through macOS 27. Azure SQL Edge, the former ARM option, was
retired in September 2025. Running cost should be zero.

## Decision
- Local development uses the official SQL Server 2025 Linux container with
  `MSSQL_PID=Developer`, under Rosetta (Docker Desktop with Apple Virtualization framework,
  OrbStack, or Colima `vz`), with a named volume.
- The image is pinned to an explicit cumulative-update tag (CU1 or later), never `RTM` and never
  `2025-latest`. Upgrading the tag is a reviewed change.
- GitLab CI runs the same pinned image natively on x86-64 (ADR 0002). CI is the reference
  environment: if local and CI disagree, CI is right.
- The documented fallback is an Azure SQL Database free-offer database with auto-pause on
  exhaustion. The schema avoids features that differ between SQL Server and Azure SQL Database
  (SQL Agent jobs, cross-database queries, server-level objects).

## Consequences
- Zero cost for normal development, and a tested route when emulation breaks.
- Performance locally is lower than native; acceptable at portfolio data volume. Timings in
  the spike set expectations.
- Two targets to keep compatible; a CI job against Azure SQL Database is optional and manual.
- The Rosetta horizon (macOS 27) is a known expiry date for the local route, tracked in the
  roadmap.

Industrial analogy: develop against a simulator, commission against real hardware. The
simulator is convenient; the commissioning test is what counts.
