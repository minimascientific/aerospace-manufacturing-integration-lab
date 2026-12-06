# 09 · Acceptance criteria

Criteria are agreed before implementation. "Evidence" names the artefact or automated check.
Milestone 00 criteria are assessed now; later milestones list preliminary exit criteria that
will be refined into numbered tests at the start of each milestone.

## Milestone 00 · Project foundation and architecture

Assessed 2026-12-06 in the author's workspace (`python3 scripts/check_docs.py` passing and
Mermaid diagrams rendered with mermaid-cli), then on GitLab.com: [pipeline #3160947772](https://gitlab.com/minimascientific/aerospace-manufacturing-integration-lab/-/pipelines/3160947772)
on commit `7292acb` passed the `docs` and `secret_detection` jobs on a hosted
`saas-linux-small-amd64` runner, and all ten diagrams rendered on the GitHub mirror.

| # | Criterion | Evidence | Result |
| --- | --- | --- | --- |
| M00-AC1 | The business problem, stakeholders, scope, out-of-scope items with reasons, assumptions, constraints and risks are written down | [01-business-problem-and-scope.md](01-business-problem-and-scope.md) | Done |
| M00-AC2 | Architecture is shown as diagrams: system context, data flow through schemas, one pipeline run, environments | [02-architecture.md](02-architecture.md) | Done |
| M00-AC3 | Each of the four source systems has an independent preliminary model: entities, identifiers, API conventions, and a coded list of injected data quality problems | [03-source-systems/](03-source-systems/README.md) | Done |
| M00-AC4 | No two source systems share an identifier scheme, paging style, timestamp convention or auth scheme | Comparison table in [03-source-systems/README.md](03-source-systems/README.md) | Done |
| M00-AC5 | A conceptual centralized model names each core entity, its system of record, and the cross-system identity rules | [04-conceptual-data-model.md](04-conceptual-data-model.md) | Done |
| M00-AC6 | Every engineering requirement in the brief is traced to a design, a milestone and planned evidence | [05-engineering-requirements.md](05-engineering-requirements.md) (ER-01 to ER-22) | Done |
| M00-AC7 | Each of the eight business questions has a KPI with grain, formula, assumptions and edge cases; platform KPIs defined | [06-kpis.md](06-kpis.md) | Done |
| M00-AC8 | SQL Server on Apple Silicon, a cloud fallback, GitLab CI, Python drivers and Power BI from a Mac are assessed with dated sources and a verification plan | [07-technology-feasibility.md](07-technology-feasibility.md) | Done (research); verification is M01-AC1 |
| M00-AC9 | Significant decisions are recorded as ADRs with context and consequences; unverified ones are marked proposed | [adr/](adr/README.md) (10 ADRs) | Done |
| M00-AC10 | A roadmap lists milestones with states and known risks | [08-roadmap.md](08-roadmap.md) | Done |
| M00-AC11 | Repository is initialised with licence, `.gitignore` (secrets, data files, Power BI caches), README, merge request template and a GitLab pipeline that checks documentation and scans for secrets | Repository root; `.gitlab-ci.yml`; `scripts/check_docs.py` | Done; GitLab pipeline #3160947772 passed |
| M00-AC12 | All Markdown links between documents resolve, every ADR has a status line, every KPI and data quality code referenced is defined | `scripts/check_docs.py` | Pass (local and GitLab CI) |
| M00-AC13 | Every Mermaid diagram renders without errors | mermaid-cli render of all diagrams | Pass (local; GitHub mirror) |
| M00-AC14 | All data is described as synthetic; no document implies access to real vendor or employer systems | Disclaimers in README and 01; review | Done |

## Preliminary exit criteria for later milestones

### Milestone 01
- M01-AC1 All eight environment spike checks pass or the affected ADR is updated.
- M01-AC2 `make up` starts SQL Server and four simulators healthy from a clean clone.
- M01-AC3 The same seed produces byte-identical simulator responses and the same defect manifest.
- M01-AC4 Each simulator conforms to its published contract (schema tests over every endpoint).
- M01-AC5 Migrations apply to an empty database, downgrade and reapply, locally and in CI.
- M01-AC6 Least-privilege roles exist and tests prove the reader cannot write and the loader cannot change schema.

### Milestone 02
- Full then incremental load equals one full load of the final state (ER-01).
- Every injected defect code is detected, quarantined or handled as documented (ER-09 to ER-11, ER-14).
- Rerunning any run, or killing and rerunning it, leaves the database identical (ER-06, ER-13).
- Reconciliation precision ≥ 99% for automatic rules; recall reported per rule (ER-08).
- Run history, freshness and structured logs present for every run (ER-17, ER-18, ER-22).

### Milestone 03
- Each KPI-01 to KPI-08 view matches the world-model expected value for the default seed.
- The trace function returns the true affected satellites for every defective lot in the manifest.
- Platform KPIs computed and within targets for a clean default run.

### Milestone 04
- One GitLab pipeline from a clean runner: lint, unit, integration, migrations, KPI validation, failure injection all green.
- Each failure-injection scenario has a runbook entry and an asserting test.
- Pipeline duration and compute minutes recorded and within the Free-tier plan.

### Milestone 05
- Three dashboards and a data health page built on `mart` views only.
- For every KPI, exported DAX results equal SQL results (pytest).
- PBIP committed as text; no `.pbix`; screenshots and PDF in `docs/`.
