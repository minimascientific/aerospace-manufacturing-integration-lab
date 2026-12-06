# sim-mes · MES simulator (ION-inspired)

**System of record for:** what was physically built: work orders, serialized units, operations,
labor, inspections and as-built genealogy. **Owner persona:** Operations.

## Entities

```mermaid
erDiagram
    WORK_ORDER ||--|{ OPERATION : "routed through"
    WORK_ORDER ||--o| UNIT : "builds"
    OPERATION ||--o{ OPERATION_EVENT : "logs"
    OPERATION ||--o{ LABOR_ENTRY : "charges"
    OPERATION ||--o{ INSPECTION : "verified by"
    UNIT ||--o{ INSTALL : "parent of"
    INSTALL }o--|| UNIT : "installs serialized child"
    INSPECTION ||--o{ NONCONFORMANCE : raises

    WORK_ORDER {
        string id PK "wo_7f3a..."
        string wo_number "e.g. WO-2026-0142"
        string part_number "as typed, e.g. 31000045 or 310-00045"
        string planned_revision
        int quantity
        string status "PLANNED / RELEASED / IN_PROGRESS / ON_HOLD / COMPLETE / CANCELLED"
        datetime scheduled_start "naive local"
        datetime scheduled_end "naive local"
        string parent_wo_id FK "subassembly to top-level"
        datetime updated_at "naive local"
    }
    UNIT {
        string id PK "ser_..."
        string serial_number "unique only per part number"
        string part_number
        string as_built_revision
    }
    OPERATION {
        string id PK
        string wo_id FK
        int sequence
        string name "e.g. Install reaction wheel assembly"
        decimal standard_hours
        string status "NOT_STARTED / IN_PROGRESS / BLOCKED / DONE"
        string blocked_reason "free text, may contain an issue key"
    }
    OPERATION_EVENT {
        bigint event_seq PK "monotonic in the MES"
        string operation_id FK
        string event_type "STARTED / PAUSED / BLOCKED / UNBLOCKED / COMPLETED / VOID"
        datetime occurred_at "naive local; may be earlier than prior event"
        string voids_event_seq "for VOID events"
        bool is_void
    }
    LABOR_ENTRY {
        string id PK
        string operation_id FK
        string technician_code
        decimal hours
        date work_date
    }
    INSTALL {
        string id PK
        string parent_unit_id FK
        string child_part_number
        string child_revision
        string child_serial "for serialized parts"
        string child_lot "for lot-tracked parts"
        decimal quantity
        string operation_id FK
        datetime installed_at "naive local"
        bool removed
    }
    INSPECTION {
        string id PK
        string operation_id FK
        string result "PASS / FAIL"
        int units_inspected
        int units_rejected
        string inspector_code
    }
    NONCONFORMANCE {
        string id PK
        string ncr_number "e.g. NCR-0388"
        string part_number
        string serial_or_lot
        string disposition
        string tracker_key "issue key at time of entry, optional"
    }
```

## API conventions

| Aspect | Convention |
| --- | --- |
| Base path | `/api/work_orders`, `/api/units`, `/api/operations`, `/api/installs`, `/api/inspections`, `/api/nonconformances`, `/api/events` |
| Auth | Static header `X-Api-Key`. Wrong key: 403 (not 401). |
| Paging (records) | Keyset: `?updated_since=2026-03-01T00:00:00&after_id=wo_…&limit=500`. Response is a bare JSON array; an empty array means done. |
| Paging (events) | `?after_seq=81234&limit=1000`: events are an append-only log with a monotonic `event_seq` |
| Times | **Naive local plant time** (America/Denver). The DST fall-back hour is ambiguous; spring-forward hour does not exist. |
| Rate limits | No documented limit. Under bursts the simulator returns 503 with no `Retry-After`. |
| Delivery | Events are at-least-once: the same `event_seq` can be returned twice across pages |

## Injected data quality problems

| Code | Problem | Default rate | Pipeline response |
| --- | --- | --- | --- |
| MES-DQ-01 | Part number typed without dashes or with a suffix (`31000045`, `310-00045-FAI`) | 7% of records | Normalised by documented rule; original kept; unmatched → review |
| MES-DQ-02 | Duplicate events (same `event_seq`) | 2% of events | Deduplicated on `event_seq` (idempotent insert) |
| MES-DQ-03 | `occurred_at` earlier than an event already loaded (late, out of order) | 3% of events | State rebuilt from all events in `occurred_at` order, tie-break `event_seq` |
| MES-DQ-04 | `VOID` events cancelling earlier events | 1% of events | Voided events excluded from state and labor |
| MES-DQ-05 | Ambiguous DST timestamp | All events in the fall-back hour | Resolved using `event_seq` order; documented rule; counted in ops |
| MES-DQ-06 | `as_built_revision` differs from `planned_revision` | 4% of installs | Not a data error: it is what KPI-05 is for |
| MES-DQ-07 | Same serial number on two different part numbers | 0.5% of units | Unit identity is (part, serial), never serial alone |
| MES-DQ-08 | Install with lot number not known to the ERP | 1% of installs | Kept; traceability KPI-08 counts it as a broken link |
| MES-DQ-09 | `blocked_reason` mentions an issue key in free text, possibly an old key | 60% of blocked operations | Parsed; old keys resolved through the tracker's key history |

## Notes

- First Resonance ION has its own API design; this simulator reproduces common MES integration
  patterns (event logs, genealogy, naive local timestamps), not ION's API.
- Satellite planned completion comes from the top-level work order's `scheduled_end`.
