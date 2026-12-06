# 06 · KPI definitions (`mfg-kpi/0`, draft)

**Status:** Milestone 00, draft definitions. They become version `mfg-kpi/1` when implemented as
`mart` views in Milestone 03. Changing a definition after that means bumping the version,
updating this file and updating the expected-value tests (same rule as the Enterprise
Intelligence Lab's `finance-metrics`).

## Conventions for every KPI

- **As-of time.** Every KPI is evaluated at an explicit `as_of_utc` (default: the end of the last
  successful run of every source it needs). Results must not change because one source loaded
  later than another.
- **Only trusted identities.** Joins across systems use only `xref` mappings that are automatic
  above threshold or confirmed by a person. Rows that cannot be mapped are counted and shown
  in an "unmapped" bucket, never silently dropped.
- **Working days.** Monday to Friday, America/Denver, excluding a holiday calendar table.
- **Money** in USD, `DECIMAL(19,4)` internally, displayed to whole dollars; percentages to one
  decimal place. Rounding half away from zero, applied once, at presentation.
- **Freshness gate.** If a required source is older than its freshness target, the KPI is still
  computed but carries `is_stale = 1` and the dashboard shows it.
- **Validation.** Each KPI has an expected value computed in Python from the world model
  (never from SQL) for the default seed and as-of time (Milestone 03, ADR 0007).

## Business KPIs

### KPI-01 Schedule risk per satellite (Q1)

| | |
| --- | --- |
| Grain | One row per open top-level work order (one satellite serial) |
| Inputs | MES operations, standard hours, events, labor; KPI-02 shortages; KPI-07 blockers |
| Formula | `remaining_std_hours` = Σ standard hours of operations not DONE (all levels in the build tree). `earn_rate` = standard hours of operations completed in the last 10 working days ÷ 10 (plant-wide), floor at 50% of planned rate. `projected_finish_labor` = as-of + `remaining_std_hours ÷ earn_rate` working days. `projected_finish_material` = for each open shortage on this build: latest of the PO line's current promised date (or "no PO" → +lead time) plus the standard hours remaining after that operation. `projected_finish` = max of both. `slack_days` = working days from `projected_finish` to `scheduled_end`. |
| Risk band | **High** `slack_days < 0` or any operation BLOCKED by an open issue for more than 3 working days; **Medium** `0 ≤ slack_days ≤ 5`; **Low** otherwise |
| Assumptions | Plant-wide earn rate (one integration crew); subassembly work orders roll up to the satellite through `parent_wo_id`; promised date is the ERP expected receipt date |
| Edge cases | No completed operations in 10 days → planned rate used and flagged; ON_HOLD work orders shown as **On hold**, not risk-scored; work order already late (`scheduled_end` < as-of) → High; missing `scheduled_end` → excluded and counted |

### KPI-02 Material shortages blocking manufacturing (Q2)

| | |
| --- | --- |
| Grain | One row per (open work order, required part) with a shortage |
| Inputs | PLM effective BOM at the work order's planned revision; MES installs; ERP inventory and open PO lines |
| Formula | `required` = BOM quantity × work order quantity (exploded to the level built by this work order). `installed` = Σ non-removed installs of that part on the unit. `remaining_need` = max(required − installed, 0). `available` = on-hand − committed, allocated to work orders in order of earliest operation need date. `shortage` = max(remaining_need − allocated, 0). Shortage is **blocking** if the consuming operation is next or current; **at risk** if its need date is within the part's lead time. |
| PO status | For each shortage, open PO lines for the part in promised-date order cover it; **late PO** if promised date < as-of or promised date > operation need date; **no PO** if uncovered |
| Outputs | Shortage quantity, blocking flag, covering PO line(s), days late, supplier, number of blocked satellites |
| Assumptions | ERP on-hand is a single location; allocation is first-need-first-served, not ERP's own commitments |
| Edge cases | Part on BOM with no ERP item mapping → reported as **unmapped shortage**; BOM changed by ECO after release → work order's planned revision governs until the work order is updated (that gap is KPI-04); alternate parts not modelled in v0 |

### KPI-03 Actual vs planned manufacturing cost (Q3)

| | |
| --- | --- |
| Grain | One row per satellite (completed or in progress), with material and labor split |
| Planned cost | Σ over effective BOM at planned revision (exploded) of quantity × ERP **standard cost** at work-order release, plus Σ routing standard hours × standard labor rate |
| Actual cost | Material: Σ installed quantity × **lot unit cost** of the traced lot (ERP receipt) ; if lot unknown, item **average cost** with `cost_basis = 'average_fallback'`. Labor: Σ non-void labor hours × standard labor rate. Scrap and rework: labor on rework operations and cost of removed components included as actual |
| Variance | `variance_usd = actual − planned`; `variance_pct = variance_usd ÷ planned × 100`; split into price (actual lot cost vs standard), quantity (installed vs BOM quantity) and labor efficiency |
| Assumptions | Single standard labor rate (finance-provided constant); overhead not allocated; freight and tax excluded |
| Edge cases | In-progress builds compare actual-to-date with planned-to-date (operations completed); percentage null when planned is 0; share of actual cost on fallback basis reported (target under 5%) |

### KPI-04 Engineering revisions associated with open work orders (Q4)

| | |
| --- | --- |
| Grain | One row per (open work order, part) where an engineering change is relevant |
| Formula | For every part in the work order's build tree: **revision behind** if the planned revision's ordinal < the latest released revision effective at as-of; **change pending** if an ECO with status APPROVED and future effectivity, or SUBMITTED, affects the part |
| Outputs | ECO number, from/to revision, disposition, effectivity date, operations not yet started that consume the part |
| Assumptions | Effectivity by date only (not by serial number) in v0 |
| Edge cases | WORKING revisions ignored; rejected ECOs ignored; part superseded by a new number treated as revision behind with the supersession shown |

### KPI-05 Revision and source conformance of installed components (Q5)

| | |
| --- | --- |
| Grain | One row per installed component (non-removed), aggregated per satellite |
| Nonconforming if any | (a) **outdated revision:** as-built revision ordinal < revision effective at `installed_at` and the ECO disposition is not USE_AS_IS; (b) **unreleased revision:** revision not released at install time; (c) **unapproved source:** traced lot's supplier is not an APPROVED (or CONDITIONAL) source for the part on the install date |
| Rate | `nonconforming_installs ÷ installs_evaluated × 100`; `installs_evaluated` excludes installs whose part, revision or supplier could not be mapped, which are reported separately |
| Edge cases | Hardware with no tracking (NONE) evaluated for revision only; parts with no approved-source list → **not evaluated**, not conforming |

### KPI-06 Supplier rejection rate (Q6)

| | |
| --- | --- |
| Grain | One row per supplier (after vendor grouping), rolling 180 days, plus a monthly trend |
| Formula | `rejected_units` = receiving `quantityRejected` + in-process rejects traced to the supplier's lots (MES inspections and NCRs on installed lots). `inspected_units` = receiving quantity + in-process units inspected for the supplier's lots. `rejection_rate_ppm = rejected_units ÷ inspected_units × 1,000,000` |
| Ranking rule | Ranked only if `inspected_units ≥ 50` and at least 3 receipts in the window; otherwise shown as **insufficient sample** |
| Assumptions | One rejection per unit counted once (an NCR closing a receiving reject is not double-counted: matched by lot) |
| Edge cases | Duplicate ERP vendors grouped before computing; returns to vendor not modelled; rejects on lots with unknown supplier reported as **unattributed** |

### KPI-07 Unresolved issues affecting throughput (Q7)

| | |
| --- | --- |
| Grain | One row per open issue linked to at least one work order or operation |
| Formula | `blocked_hours` = working hours that linked operations spent in state BLOCKED while the issue was open (interval overlap of `operation_state_interval` and `issue_status_interval`). `std_hours_waiting` = standard hours of the blocked operations plus downstream operations on the same work order. `satellites_affected` = distinct top-level serials. |
| Ranking | By `std_hours_waiting`, then `blocked_hours` |
| Assumptions | Link via custom field, parsed text or MES blocked reason, with confidence shown; only confirmed or high-confidence links counted in totals |
| Edge cases | Reopened issues count all open intervals; issues moved between projects counted once by tracker `id`; operations blocked with no linked issue shown as **unexplained blocks** |

### KPI-08 Traceability completeness and trace query (Q8)

| | |
| --- | --- |
| Trace | Parameterised inline table-valued function: given a supplier, PO, lot or serial, return every affected unit up to the top-level satellite (recursive through `component_install`), with the receipt, inspection and issue history on each link |
| Completeness KPI | For serialized and lot-tracked installs: **complete** if every link exists: supplier → PO line → receipt line → lot/serial → install → parent unit → top-level satellite. `traceability_pct = complete ÷ evaluated × 100` |
| Assumptions | Removed components remain in the trace with a removed flag (a removed defective part still matters) |
| Edge cases | Lot unknown to the ERP (MES-DQ-08) → broken link at receipt; serials repeated across parts resolved by (part, serial); recursion depth limited to 10 with an error if exceeded (cycle protection) |

## Platform KPIs

| ID | KPI | Formula | Target |
| --- | --- | --- | --- |
| KPI-P1 | Data freshness | Minutes since last successful extraction per source | MES and issues ≤ 90; ERP and PLM ≤ 300 |
| KPI-P2 | Reconciliation coverage | Mapped ÷ total identifiers per mapping type; plus count awaiting review | ≥ 98% parts, ≥ 95% suppliers; review queue under 25 |
| KPI-P3 | Quarantine rate | Quarantined ÷ staged records per run, per source and reason code | Matches injected defect rates (± 10% relative) |
| KPI-P4 | Pipeline success rate | Successful ÷ total scheduled runs, rolling 30 days | ≥ 95% |

## Independent validation (Milestone 03)

For each business KPI there will be three numbers, which must agree for the default seed:

1. **Expected:** computed in Python from the world model, before any defect was injected, then
   adjusted only by the documented treatment of each injected defect.
2. **SQL:** the `mart` view result.
3. **Power BI:** the DAX measure result, exported and compared (Milestone 05).

A disagreement is a test failure with the KPI, satellite and both values in the message.
