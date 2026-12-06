# 04 · Conceptual centralized data model

**Status:** Milestone 00, conceptual. Logical design (columns, types, keys, indexes) follows in
Milestone 01 migrations; the integrated `core` tables are completed in Milestone 03.

## Modelling choices

- **Normalised core, views for reporting.** `core` is a normalised relational model (roughly
  third normal form) because it must enforce referential integrity across systems. Star-shaped
  reporting views in `mart` sit on top of it for Power BI. A separate dimensional warehouse
  would duplicate data at this scale without answering any question better.
- **Surrogate keys in `core`, source keys kept.** Every `core` table has an `INT`/`BIGINT`
  identity key plus the source system and source key it came from. Source keys are never
  overwritten or reused as primary keys, because they are not stable (issue keys change,
  MES serials repeat across parts, ERP vendors are duplicated).
- **Identity is resolved in `xref`, not in `core`.** When two systems describe the same thing
  (an ERP item and a PLM part), the mapping is a row in `xref` with the rule that produced it,
  its confidence and whether a person confirmed it. `core` joins through `xref`. A wrong
  match is fixed by changing one mapping row, and the change is auditable (ADR 0006).
- **History where questions need it.** Part revisions, ECO effectivity, PO promised dates,
  operation states and issue statuses are kept as dated history because Q1, Q4, Q5 and Q7 ask
  "as of when". Other attributes keep only the latest version plus lineage.

## Core entities and their system of record

```mermaid
erDiagram
    SUPPLIER ||--o{ SUPPLIER_SOURCE_RECORD : "known in sources as"
    SUPPLIER ||--o{ PURCHASE_ORDER_LINE : supplies
    SUPPLIER ||--o{ APPROVED_SOURCE : "approved for"

    PART ||--|{ PART_REVISION : has
    PART ||--o{ PART_SOURCE_RECORD : "known in sources as"
    PART_REVISION ||--o{ BOM_LINE : "parent in"
    PART ||--o{ BOM_LINE : "child in"
    PART ||--o{ APPROVED_SOURCE : "may be bought from"
    ENGINEERING_CHANGE ||--|{ CHANGE_AFFECTED_PART : affects
    PART ||--o{ CHANGE_AFFECTED_PART : "changed by"

    PART ||--o{ PURCHASE_ORDER_LINE : "ordered as"
    PURCHASE_ORDER_LINE ||--o{ RECEIPT_LINE : "received as"
    RECEIPT_LINE ||--o{ MATERIAL_LOT : creates
    PART ||--o{ INVENTORY_SNAPSHOT : stocked
    PART ||--o{ COST_TRANSACTION : costed

    WORK_ORDER ||--|{ WORK_ORDER_OPERATION : "routed through"
    WORK_ORDER ||--o| BUILT_UNIT : builds
    WORK_ORDER_OPERATION ||--o{ OPERATION_STATE_INTERVAL : "time in state"
    WORK_ORDER_OPERATION ||--o{ LABOR_ENTRY : charges
    WORK_ORDER_OPERATION ||--o{ INSPECTION_RESULT : inspected
    BUILT_UNIT ||--o{ COMPONENT_INSTALL : "contains"
    MATERIAL_LOT ||--o{ COMPONENT_INSTALL : "consumed in"
    BUILT_UNIT ||--o{ COMPONENT_INSTALL : "installed as child"

    ISSUE ||--o{ ISSUE_STATUS_INTERVAL : "time in status"
    ISSUE ||--o{ ISSUE_REFERENCE : "refers to"
    ISSUE_REFERENCE }o--o| WORK_ORDER : "work order"
    ISSUE_REFERENCE }o--o| PART : "part"
    ISSUE_REFERENCE }o--o| BUILT_UNIT : "serial"
    ISSUE_REFERENCE }o--o| MATERIAL_LOT : "lot"
```

| Core entity | System of record | Other systems that refer to it | Key in `core` |
| --- | --- | --- | --- |
| `supplier` | ERP vendor (after duplicate grouping) | PLM manufacturer, MES (via lot) | `supplier_id` |
| `part`, `part_revision` | PLM | ERP item, MES part number, issue custom field / text | `part_id`, `part_revision_id` |
| `bom_line` | PLM | n/a | `bom_line_id` |
| `engineering_change`, `change_affected_part` | PLM | Issue text | `change_id` |
| `approved_source` | PLM (manufacturer mapped to supplier) | n/a | `approved_source_id` |
| `purchase_order_line` (with PO header attributes) | ERP | Issue text | `po_line_id` |
| `po_line_promise_history` | ERP (each change of expected receipt date) | n/a | `po_line_id`, `valid_from` |
| `receipt_line`, `material_lot` | ERP | MES install (lot / serial) | `receipt_line_id`, `lot_id` |
| `inventory_snapshot` | ERP | n/a | `part_id`, `snapshot_date` |
| `cost_transaction` | ERP | Work order (parsed from memo) | `cost_txn_id` |
| `work_order`, `work_order_operation` | MES | Issue custom field / text, ERP memo | `work_order_id` |
| `operation_state_interval` | MES (derived from events) | n/a | `operation_id`, `valid_from` |
| `built_unit` | MES (identity = part + serial) | Issue, ERP serialized receipts | `unit_id` |
| `component_install` | MES | n/a | `install_id` |
| `inspection_result`, `nonconformance` | MES (in-process); ERP (receiving) | Issue | `inspection_id` |
| `issue`, `issue_status_interval`, `issue_reference` | Issue tracker | MES blocked reason, NCR | `issue_id` (tracker `id`, not key) |

## Cross-system identity (`xref`)

| Mapping | From → To | Match rules, in order | Expected difficulty |
| --- | --- | --- | --- |
| `xref.part_map` | ERP item → PLM part | R1 `custitem_plm_number` exact after normalisation; R2 ERP `itemId` base equals PLM number with dashes removed; R3 supersession chain; R4 manual | ERP-DQ-02, 03, 04 |
| `xref.part_map` | MES part number → PLM part | R1 normalised exact; R2 strip known suffixes (`-FAI`, `-REWORK`); R4 manual | MES-DQ-01 |
| `xref.part_map` | Issue part text → PLM part | R1 normalised exact from custom field; R2 pattern match in summary; low confidence by default | ISS-DQ-03 |
| `xref.supplier_group` | ERP vendor ↔ ERP vendor | Normalised company name (case, punctuation, legal suffixes) + same remit address; never automatic across different tax ids | ERP-DQ-01 |
| `xref.supplier_map` | PLM manufacturer → supplier | Normalised name exact; then token similarity above a threshold → review queue, not automatic | PLM-DQ-05 |
| `xref.lot_map` | MES install lot / serial → ERP lot | (part, lot) exact after normalisation | MES-DQ-08 |
| `xref.work_order_ref` | Issue / ERP memo → MES work order | Custom field exact; pattern `WO-\d{4}-\d{4}` in text | ISS-DQ-01, ERP-DQ-09 |
| `xref.issue_key_history` | Any issue key → tracker `id` | Exact, from tracker key history | ISS-DQ-02, MES-DQ-09 |

Each mapping row stores `rule_id`, `rule_version`, `confidence` (exact, normalised, inferred,
manual), `matched_run_id`, `confirmed_by` and `confirmed_at`. Rows below the automatic
confidence threshold go to a review view and are **not** used by KPIs until confirmed, and the
number waiting for review is a platform KPI (KPI-P2).

Normalisation rules (upper case, trim, remove dashes and spaces, strip documented suffixes) are
one shared, unit-tested function, so the ERP, MES and issue mappings cannot drift apart.

## Preliminary source-to-target mapping (selected)

The full mapping, one row per target column, is a Milestone 02 deliverable
(`docs/mappings/*.csv` plus a generated Markdown view). These rows show the format and the
hardest cases.

| Target | Source | Source field(s) | Transformation | Rule / note |
| --- | --- | --- | --- | --- |
| `core.part.part_number` | PLM | `number` | Trim | System of record |
| `core.part_revision.revision_ordinal` | PLM | `revisionNumber` | Map to ordinal using the PLM revision sequence | PLM-DQ-01 |
| `core.part_revision.effective_from` | PLM | ECO `effectivityDate`, else `effectiveDateTime` | Date in UTC | PLM-DQ-02 |
| `core.purchase_order_line.open_quantity` | ERP | `quantity`, `quantityReceived`, `isClosed` | `0` if closed, else `max(quantity − quantityReceived, 0)` | ERP-DQ-06 |
| `core.material_lot.unit_cost_usd` | ERP | lot `unitCost`, PO line `rate` | Lot cost, else PO line rate; `cost_basis` column records which | KPI-03 |
| `core.work_order_operation.*` state intervals | MES | events | Rebuild from non-void events ordered by local time then `event_seq`; convert to UTC | MES-DQ-02..05 |
| `core.component_install.installed_at_utc` | MES | `installed_at` | Interpret as America/Denver, convert to UTC; ambiguous hour resolved by `event_seq` order | MES-DQ-05 |
| `core.issue.issue_id` | Issue tracker | `id` | As is | Key is display only (ISS-DQ-02) |
| `core.issue_status_interval` | Issue tracker | changelog `status` entries | Interval per status; reopen creates a new open interval | ISS-DQ-04 |
| every `core` row | all | n/a | `source_system`, `source_key`, `source_updated_at`, `first_loaded_run_id`, `last_changed_run_id` | Lineage |

## Integrity rules enforced by the database

- Foreign keys between all `core` tables (`ON DELETE NO ACTION`); source deletes are recorded
  as `is_deleted_in_source`, never as physical deletes, so history and lineage survive.
- `CHECK` constraints: non-negative quantities and money; `quantity_rejected <= quantity`;
  interval `valid_to > valid_from`; status values from the documented set.
- Unique constraints on natural keys per source: `(source_system, source_key)` on every
  source-derived table; `(part_id, serial_number)` on `built_unit`.
- Money as `DECIMAL(19,4)` in USD; quantities as `DECIMAL(18,4)`; all timestamps stored as
  `DATETIME2(3)` in UTC with a `_utc` suffix, local plant time derived in views only.
