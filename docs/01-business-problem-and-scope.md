# 01 · Business problem and project scope

**Status:** Milestone 00, accepted 2026-12-06 · **Owner:** Alison Gorman

## The fictional company

**Larkspur Orbital Systems** is a fictional small-satellite manufacturer. It builds the
**LSO-200**, a 150 kg-class satellite bus, in a single integration facility. Each satellite is a
serialized top-level assembly built from serialized subassemblies (reaction wheel assembly,
battery module, flight computer, solar array wing, star tracker, harness, structure panels) and
lot-controlled hardware (fasteners, connectors, adhesives).

Larkspur runs four business systems that were bought at different times by different
departments. Each system works well for its owners. None of them was designed to talk to the
others.

| System | Owner | Inspired by | What it is the system of record for |
| --- | --- | --- | --- |
| ERP | Finance and Supply Chain | NetSuite | Suppliers, items, purchase orders, receipts, inventory, costs, financial transactions |
| PLM | Engineering | Arena PLM | Engineering parts, revisions, bills of materials, engineering change orders, approved sources |
| MES | Operations | First Resonance ION | Work orders, serialized builds, operations, labor, inspections, as-built genealogy |
| Issue tracker | Engineering and Operations | Jira | Engineering tasks, defects, production blockers, corrective actions |

> **Everything here is synthetic.** Larkspur Orbital Systems, the LSO-200, its suppliers, parts,
> people and records are invented. The four simulated systems are *inspired by* the conventions
> of commercial products so the integration problems are realistic. They do not use, copy or
> connect to any vendor's software, APIs or data, and this project implies no access to any
> real aerospace company's systems.

## The problem

Every important operational question crosses at least two systems, and today people answer
them by exporting spreadsheets and matching rows by hand:

- The **production manager** asks whether satellite SN-0007 will ship on time. The MES knows
  operation progress, but not that a reaction wheel purchase order slipped three weeks in the ERP.
- The **controller** asks what SN-0005 actually cost. The ERP knows what was paid for each lot;
  only the MES knows which lot went into which satellite.
- The **quality engineer** asks whether any satellite contains a component at an outdated
  revision. The PLM knows the released revision; the MES records what was installed, sometimes
  typed slightly differently.
- The **supply chain lead** asks which suppliers have the worst rejection rates. Receiving
  rejects are in the ERP; rejects found later during integration are in the MES and the issue
  tracker.

Each manual reconciliation takes hours, is done differently by each person, and cannot be
reproduced or audited. Numbers presented at the weekly operations review regularly disagree.

## The goal

Build a centralized **Microsoft SQL Server** database, fed by reliable **Python/SQL pipelines**,
that integrates the four systems into one trustworthy, documented model, and use it to answer
the eight business questions below with measurable, validated KPIs, delivered in **Power BI**.

## Business questions

Each question needs at least two systems. KPI definitions are in [06-kpis.md](06-kpis.md).

| # | Question | Systems needed | KPI |
| --- | --- | --- | --- |
| Q1 | Which satellite assemblies are at risk of missing their planned completion dates? | MES, ERP, issue tracker | KPI-01 |
| Q2 | Which missing components or delayed purchase orders are blocking manufacturing? | MES, PLM, ERP | KPI-02 |
| Q3 | What is the actual manufacturing cost compared with the planned cost? | ERP, MES, PLM | KPI-03 |
| Q4 | Which engineering revisions are associated with open work orders? | PLM, MES | KPI-04 |
| Q5 | Are any assemblies using outdated or unapproved component revisions? | MES, PLM, ERP | KPI-05 |
| Q6 | Which suppliers have the highest component rejection rates? | ERP, MES | KPI-06 |
| Q7 | Which unresolved engineering issues are affecting manufacturing throughput? | Issue tracker, MES | KPI-07 |
| Q8 | Can we trace a defective component from its supplier and purchase order through to the affected satellite assemblies? | ERP, MES, PLM, issue tracker | KPI-08 |

Platform health is measured too: data freshness, reconciliation match rate, quarantine rate and
pipeline success rate (KPI-P1 to KPI-P4).

## Stakeholders

These are personas used to shape requirements, not real people.

| Persona | Department | Cares about | Primary questions |
| --- | --- | --- | --- |
| Production manager | Operations | Schedule, blockers, throughput | Q1, Q2, Q7 |
| Controller | Finance | Cost, inventory value, auditability | Q3 |
| Supply chain lead | Supply Chain | Late POs, supplier quality | Q2, Q6 |
| Quality engineer | Quality | Conformance, traceability, corrective actions | Q5, Q6, Q8 |
| Configuration manager | Engineering | Revisions, change orders, effectivity | Q4, Q5 |
| IT / data engineer | IT | Reliability, security, change control, cost | Platform KPIs |

## Scope

### In scope

- Four independently designed source simulators, each with its own identifiers, schema, API
  conventions and deliberately injected data quality problems ([03-source-systems](03-source-systems/README.md)).
- A synthetic, seeded, reproducible dataset generated from a single "ground truth" world, so
  every KPI and every reconciliation can be checked against known answers.
- A SQL Server database with landing, staging, quarantine, cross-reference, core, mart and
  operations schemas, managed by versioned migrations.
- Python extraction and loading with full and incremental modes, authentication, pagination,
  rate-limit handling, retries, idempotency, quarantine, lineage and run history.
- Cross-system identifier reconciliation with explicit, testable match rules.
- KPI reporting views in T-SQL, independently validated.
- GitLab CI/CD: linting, unit tests, integration tests against SQL Server, migration
  validation, failure-injection scenarios.
- Power BI semantic model, DAX measures and three dashboards, stored as a Power BI Project in Git.
- Operational documentation: runbooks, data dictionary, source-to-target mappings, ADRs.

### Out of scope, and why

| Out of scope | Reason |
| --- | --- |
| Connecting to real NetSuite, Arena, ION or Jira instances | No legitimate access; the project must stand alone. Simulators reproduce the integration problems instead. |
| Writing SuiteScript, NetSuite workflows or saved searches | They cannot be run or demonstrated without a NetSuite account. The ERP simulator exposes a saved-search-style endpoint so the extraction side is represented. This is a stated gap, not a hidden one. |
| Real-time streaming (Kafka, CDC) | Hourly to daily freshness is enough for every business question; streaming would add infrastructure without answering a question better (ADR 0010). |
| An orchestration platform (Airflow, Dagster) | A CLI plus GitLab scheduled pipelines covers four sources. Revisit if the dependency graph grows (ADR 0010). |
| Agentic AI features | Intentionally covered by the Agentic Reliability Lab and Enterprise Intelligence Lab. This lab is about data engineering. |
| Production hosting, SSO, row-level security in Power BI | Portfolio scale; noted as future work. |
| ITAR/EAR-controlled technical data | Synthetic data only; no real technical data is modelled. |

## Assumptions

1. One integration facility, one currency (USD), one plant time zone (America/Denver).
2. Six to twelve LSO-200 builds in the synthetic dataset, roughly 400 to 600 distinct parts,
   two years of history. Small enough for a laptop and a free CI runner; large enough to make
   every edge case occur more than once.
3. Freshness target: hourly extraction for MES and issue tracker, every four hours for ERP and
   PLM. These are targets for the design, not service-level agreements.
4. The ERP is the system of record for suppliers and money, the PLM for part identity and
   revisions, the MES for what was physically built, and the issue tracker for problem status.
   The integrated database is the system of record for **nothing**; it is a governed copy
   with lineage back to each source.

## Constraints

- **SQL Server and GitLab CI/CD are fixed learning objectives.** PostgreSQL and GitHub Actions
  will not be substituted.
- Primary development machine is an Apple Silicon Mac. SQL Server has no ARM64 build and
  Power BI Desktop has no macOS build; see [07-technology-feasibility.md](07-technology-feasibility.md).
- Zero or near-zero running cost: free tiers and local containers wherever possible.

## Risks

| Risk | Likelihood | Impact | Mitigation |
| --- | --- | --- | --- |
| SQL Server container unstable under Rosetta on the author's Mac or after a macOS update | Medium | High | Pin a known-good image; Azure SQL Database free offer as fallback; CI runs natively on x86-64 (ADR 0001) |
| Apple ends Rosetta 2 after macOS 27 | Certain, later | Medium | Same fallback; remote x86-64 SQL Server documented |
| Power BI Desktop issues in a Windows on Arm VM | Medium | Medium | Keep KPI logic in SQL views so Power BI is a thin layer; PBIP text files remain reviewable on the Mac (ADR 0008, 0009) |
| GitLab free compute minutes exhausted by SQL Server integration tests | Low | Medium | Fast unit stage first, integration tests only on merge requests and main, cache dependencies |
| Simulators become "too clean" and integration looks trivial | Medium | High | Every source has a documented list of injected defects, measured by reconciliation KPIs |
| Scope creep into a general data platform | Medium | Medium | Every component must serve one of Q1–Q8 or a listed engineering requirement |

## Definition of success

A reviewer can clone the repository, run one command to start SQL Server and the four
simulators, run the pipelines, and see each of the eight questions answered by a SQL view whose
result matches an independently computed expected value, with the same numbers in Power BI,
and a passing GitLab pipeline proving it.
