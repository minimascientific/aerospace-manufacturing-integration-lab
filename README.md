# Aerospace Manufacturing Integration Lab

A simulated aerospace manufacturing data platform. It integrates four independently designed
enterprise systems (**ERP, PLM, MES and issue tracking**) into a centralized **Microsoft SQL
Server** database through reliable **Python/SQL pipelines**. The goal is trustworthy
operational intelligence in **Power BI**, built and tested with **GitLab CI/CD**.

The design rule: **no number reaches a dashboard unless it can be traced to source records,
reconciled across systems by an explicit rule, and checked against an independently computed
expected value.**

> **Status: Milestone 00, Project foundation and architecture.** This milestone is documentation
> and decisions only: scope, architecture, source-system models, a conceptual data model, KPI
> definitions, a technology feasibility assessment, ten ADRs, the roadmap and acceptance
> criteria. No pipeline, database or dashboard exists yet. Documentation checks and secret
> detection pass locally and in [GitLab CI](https://gitlab.com/minimascientific/aerospace-manufacturing-integration-lab/-/pipelines/3160947772). See [Roadmap](docs/08-roadmap.md).

> **Canonical repository and CI/CD:**
> [gitlab.com/minimascientific/aerospace-manufacturing-integration-lab](https://gitlab.com/minimascientific/aerospace-manufacturing-integration-lab).
> The GitHub copy is a read-only push mirror; merge requests and pipelines live on GitLab.

> **Synthetic data only.** "Larkspur Orbital Systems", its LSO-200 satellite, suppliers, parts and
> records are fictional. The simulated systems are *inspired by* NetSuite, Arena PLM, First
> Resonance ION and Jira so the integration problems are realistic. They do not use or connect to
> those products, and this project implies no access to any vendor's or employer's systems.

**Planned stack:** Python 3.12 · Microsoft SQL Server 2025 and T-SQL · SQLAlchemy 2.1
(mssql-python driver) · Alembic · FastAPI · Docker Compose · GitLab CI/CD · pytest · Power BI
(PBIP/TMDL, DAX) · Mermaid · structured logging

## The problem in one picture

```mermaid
flowchart LR
    erp["ERP<br/>suppliers · POs · receipts<br/>inventory · costs"]
    plm["PLM<br/>parts · revisions · BOMs<br/>ECOs · approved sources"]
    mes["MES<br/>work orders · operations<br/>inspections · genealogy"]
    iss["Issue tracker<br/>defects · blockers<br/>corrective actions"]
    pipe["Python + T-SQL pipelines<br/>land · validate · quarantine ·<br/>reconcile · load"]
    db[("SQL Server<br/>landing → staging → xref →<br/>core → mart · ops")]
    pbi["Power BI<br/>operations · supply chain ·<br/>quality dashboards"]
    erp --> pipe
    plm --> pipe
    mes --> pipe
    iss --> pipe
    pipe --> db --> pbi
```

Each system has its own identifiers, JSON style, timestamps, authentication, paging, rate limits
and data quality problems ([comparison](docs/03-source-systems/README.md)). A part is `RWA-100-C`
in the ERP, `310-00045` rev C in the PLM, `31000045` on the shop floor and free text in an issue.

## Questions no single system can answer

| # | Question | KPI |
| --- | --- | --- |
| Q1 | Which satellite assemblies are at risk of missing their planned completion dates? | [KPI-01](docs/06-kpis.md#kpi-01-schedule-risk-per-satellite-q1) |
| Q2 | Which missing components or delayed purchase orders are blocking manufacturing? | [KPI-02](docs/06-kpis.md#kpi-02-material-shortages-blocking-manufacturing-q2) |
| Q3 | What is the actual manufacturing cost compared with the planned cost? | [KPI-03](docs/06-kpis.md#kpi-03-actual-vs-planned-manufacturing-cost-q3) |
| Q4 | Which engineering revisions are associated with open work orders? | [KPI-04](docs/06-kpis.md#kpi-04-engineering-revisions-associated-with-open-work-orders-q4) |
| Q5 | Are any assemblies using outdated or unapproved component revisions? | [KPI-05](docs/06-kpis.md#kpi-05-revision-and-source-conformance-of-installed-components-q5) |
| Q6 | Which suppliers have the highest component rejection rates? | [KPI-06](docs/06-kpis.md#kpi-06-supplier-rejection-rate-q6) |
| Q7 | Which unresolved engineering issues are affecting manufacturing throughput? | [KPI-07](docs/06-kpis.md#kpi-07-unresolved-issues-affecting-throughput-q7) |
| Q8 | Can we trace a defective component from supplier and PO to the affected satellites? | [KPI-08](docs/06-kpis.md#kpi-08-traceability-completeness-and-trace-query-q8) |

## Documentation

| Document | Contents |
| --- | --- |
| [01 Business problem and scope](docs/01-business-problem-and-scope.md) | Fictional company, stakeholders, scope and out-of-scope with reasons, assumptions, risks |
| [02 Architecture](docs/02-architecture.md) | Context, data flow through schemas, one pipeline run, environments, security model |
| [03 Source systems](docs/03-source-systems/README.md) | [ERP](docs/03-source-systems/erp.md), [PLM](docs/03-source-systems/plm.md), [MES](docs/03-source-systems/mes.md), [issue tracker](docs/03-source-systems/issues.md): entities, API conventions, injected defects |
| [04 Conceptual data model](docs/04-conceptual-data-model.md) | Core entities, systems of record, cross-system identity rules, preliminary mappings |
| [05 Engineering requirements](docs/05-engineering-requirements.md) | Each requirement traced to design, milestone and planned evidence |
| [06 KPIs](docs/06-kpis.md) | Formulas, assumptions, edge cases, validation method |
| [07 Technology feasibility](docs/07-technology-feasibility.md) | SQL Server on Apple Silicon, Azure SQL fallback, GitLab runners, drivers, Power BI from a Mac |
| [08 Roadmap](docs/08-roadmap.md) | Milestones 00–05 with states |
| [09 Acceptance criteria](docs/09-acceptance-criteria.md) | Milestone 00 results; exit criteria for later milestones |
| [ADRs](docs/adr/README.md) | Ten architecture decisions |
| [Engineering journal](docs/journal/engineering-journal.md) | Dated notes on what was learned and changed |

## Key decisions

- **SQL Server 2025 in a pinned container**, running under Rosetta on Apple Silicon for
  development and natively on x86-64 in GitLab CI, with an Azure SQL Database free-offer
  fallback ([ADR 0001](docs/adr/0001-sql-server-2025-container-with-cloud-fallback.md)).
- **GitLab is the primary repository and CI/CD** ([ADR 0002](docs/adr/0002-gitlab-primary-repository-and-ci.md)).
- **Identity is resolved in an explicit crosswalk**, with the rule and confidence behind every
  match ([ADR 0006](docs/adr/0006-explicit-identity-crosswalk.md)).
- **One seeded world model** feeds four independent simulators and the expected values that
  validate every KPI ([ADR 0007](docs/adr/0007-seeded-world-model-and-independent-simulators.md)).
- **KPI logic lives in SQL views**; Power BI stays thin and is checked against SQL
  ([ADR 0008](docs/adr/0008-kpi-logic-in-sql-views.md)).
- **No orchestrator or streaming platform** until a business question needs one
  ([ADR 0010](docs/adr/0010-no-orchestrator-or-streaming-initially.md)).

## Checks (Milestone 00)

```bash
python3 scripts/check_docs.py       # links, anchors, ADR status lines, KPI/requirement/defect ids
./scripts/render_diagrams.sh        # renders every Mermaid diagram (needs Node.js)
```

GitLab CI runs `check_docs.py` and GitLab secret detection on every merge request
([.gitlab-ci.yml](.gitlab-ci.yml)). Merge requests use a
[change-control checklist](.gitlab/merge_request_templates/Default.md).

## Related labs

This project reuses patterns proven in my earlier portfolio work:

- [University Integration Lab](https://github.com/minimascientific/university-integration-lab):
  staging, quarantine with reason codes, idempotent upserts, run logging.
- [Agentic Reliability Lab](https://github.com/minimascientific/agentic-reliability-lab):
  failure injection, runbooks, audit trails.
- [Enterprise Intelligence Lab](https://github.com/minimascientific/enterprise-intelligence-lab):
  governed metric definitions, least-privilege database roles, values validated against
  independent expected results.

New here: SQL Server and T-SQL instead of PostgreSQL, GitLab CI/CD instead of GitHub Actions,
four heterogeneous sources instead of one, cross-system reconciliation, and Power BI.

## Licence

MIT. See [LICENSE](LICENSE).
