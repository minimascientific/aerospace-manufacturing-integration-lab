# Engineering journal

Dated notes on what was learned, decided or changed, newest first.

## 2026-12-06 · Milestone 00

**Reviewed earlier labs (read-only)** for conventions to carry over: README status banner with
honest state, fictional-company disclaimer, Mermaid diagrams, ADR format
(Status / Context / Decision / Consequences), roadmap with explicit states, acceptance criteria
agreed before implementation with named evidence, versioned metric definitions, least-privilege
roles tested in the database, repository hygiene checks. The University Integration Lab's
staging → quarantine → idempotent upsert design is the starting point for Milestone 02.

**Feasibility findings that changed the plan**

- SQL Server 2025 RTM crashed under Rosetta on macOS 26; CU1 fixed it. Decision: pin a CU tag,
  never `RTM` or `latest` (ADR 0001).
- Azure SQL Edge, the old ARM option, is retired. Fallback is the Azure SQL Database free offer,
  which also rules out cross-database designs, hence one database with schemas (ADR 0003).
- Apple plans Rosetta only through macOS 27: the local SQL Server route has a known end date.
- Power BI Desktop has been supported on Windows on Arm since October 2025, which makes a VM on
  the Mac a supported route rather than a workaround (ADR 0009).
- SQLAlchemy 2.1 includes a dialect for Microsoft's `mssql-python` driver, avoiding the ODBC
  driver install on macOS (ADR 0004, to verify).

**Open items for Milestone 01:** the eight-step environment spike in
[07-technology-feasibility.md](../07-technology-feasibility.md#milestone-01-spike-checks-to-run-on-the-authors-mac);
create the GitLab project and confirm the first pipeline; decide whether to enable the GitHub
push mirror.
