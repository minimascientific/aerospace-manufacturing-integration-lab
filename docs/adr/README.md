# Architecture decision records

Each record states the context, the decision and its consequences. **Accepted** decisions are
settled for now; **proposed** ones depend on a Milestone 01 verification and may change. A
superseded record is kept and marked, never deleted.

| ADR | Decision | Status |
| --- | --- | --- |
| [0001](0001-sql-server-2025-container-with-cloud-fallback.md) | SQL Server 2025 Developer in a pinned container, Azure SQL Database free offer as fallback | Accepted (verify in M01) |
| [0002](0002-gitlab-primary-repository-and-ci.md) | GitLab is the primary repository and CI/CD platform | Accepted |
| [0003](0003-layered-schemas-in-one-database.md) | Layered schemas in one SQL Server database | Accepted |
| [0004](0004-python-sqlalchemy-core-and-set-based-tsql.md) | Python + SQLAlchemy Core for I/O; set-based T-SQL, no `MERGE` | Proposed |
| [0005](0005-versioned-migrations-with-alembic-and-raw-tsql.md) | Alembic migrations written in T-SQL | Proposed |
| [0006](0006-explicit-identity-crosswalk.md) | Cross-system identity through an explicit, versioned crosswalk | Accepted |
| [0007](0007-seeded-world-model-and-independent-simulators.md) | One seeded world model projected into four independent simulators | Accepted |
| [0008](0008-kpi-logic-in-sql-views.md) | KPI logic in SQL `mart` views; Power BI stays thin | Accepted |
| [0009](0009-power-bi-in-windows-arm-vm-with-pbip.md) | Power BI in a Windows 11 on Arm VM, stored as PBIP/TMDL | Proposed |
| [0010](0010-no-orchestrator-or-streaming-initially.md) | No orchestration platform or streaming in the first release | Accepted |

New ADRs copy the structure of an existing one, take the next number, and are added to this
table in the same merge request.
