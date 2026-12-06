# sim-plm · PLM simulator (Arena-inspired)

**System of record for:** engineering part identity, revisions, bills of materials, engineering
change orders and approved sources. **Owner persona:** Engineering (configuration management).

## Entities

```mermaid
erDiagram
    PART ||--|{ PART_REVISION : "has"
    PART_REVISION ||--o{ BOM_LINE : "parent of"
    PART ||--o{ BOM_LINE : "used as child"
    CHANGE_ORDER ||--|{ AFFECTED_ITEM : changes
    PART ||--o{ AFFECTED_ITEM : "affected"
    PART ||--o{ APPROVED_SOURCE : "may be bought as"
    MANUFACTURER ||--o{ APPROVED_SOURCE : "makes"

    PART {
        guid guid PK
        string number "e.g. 310-00045"
        string name
        string category "Assembly / Electrical / Mechanical / Hardware"
        string trackingType "SERIAL / LOT / NONE"
        string supersededBy "number, optional"
        datetime modifiedDateTime
    }
    PART_REVISION {
        guid guid PK
        guid partGuid FK
        string revisionNumber "A, B, ... Y, AA (I, O, Q, S, X, Z skipped)"
        string status "WORKING / EFFECTIVE / SUPERSEDED"
        string lifecyclePhase "In Design / Production / Obsolete"
        datetime effectiveDateTime
        guid changeGuid FK "ECO that released it"
    }
    BOM_LINE {
        guid guid PK
        guid parentRevisionGuid FK
        guid childPartGuid FK
        decimal quantity
        string unitOfMeasure
        int lineNumber "find number"
        string refDes "reference designators"
    }
    CHANGE_ORDER {
        guid guid PK
        string number "e.g. ECO-000123"
        string title
        string status "DRAFT / SUBMITTED / APPROVED / REJECTED / IMPLEMENTED"
        datetime approvedDateTime
        date effectivityDate "may be in the future"
    }
    AFFECTED_ITEM {
        guid changeGuid FK
        guid partGuid FK
        string fromRevision
        string toRevision
        string disposition "USE_AS_IS / REWORK / SCRAP"
    }
    MANUFACTURER {
        guid guid PK
        string name "e.g. ACME PRECISION INC"
    }
    APPROVED_SOURCE {
        guid partGuid FK
        guid manufacturerGuid FK
        string manufacturerPartNumber
        string approvalStatus "APPROVED / CONDITIONAL / DISQUALIFIED"
        date approvedThrough
    }
```

## API conventions

| Aspect | Convention |
| --- | --- |
| Base path | `/v1/items`, `/v1/items/{guid}/revisions`, `/v1/items/{guid}/revisions/{revGuid}/bom`, `/v1/changes`, `/v1/changes/{guid}/affecteditems`, `/v1/items/{guid}/sourcing` |
| Auth | `POST /v1/login` with email, password and workspace id returns `{ "sessionId": ... }`; send it as header `X-PLM-Session`. Sessions expire after 30 minutes idle (401 `SESSION_EXPIRED`). |
| Paging | Opaque cursor: `{ "results": [...], "count": 100, "next": "eyJvIjoxMDB9" }`. Cursors expire after 10 minutes (410 `CURSOR_EXPIRED`): the client must restart from its last committed watermark. |
| Incremental | `?modifiedDateTime.gte=2026-03-01T07:00:00Z` |
| Nesting | Revisions, BOMs and sourcing are separate sub-resources: a full extract is many small calls (N+1 by design) |
| Rate limits | 1,000 calls per hour per session; `X-RateLimit-Remaining` on every response; on exhaustion 429 with `X-RateLimit-Reset: <epoch seconds>` |
| Times | UTC, `Z` suffix |

## Injected data quality problems

| Code | Problem | Default rate | Pipeline response |
| --- | --- | --- | --- |
| PLM-DQ-01 | Revision letters compared as text sort wrongly (`Y` < `AA` must hold) | All revisions | Revision ordinal computed in staging from the documented sequence |
| PLM-DQ-02 | ECO approved with a future `effectivityDate` | 15% of ECOs | KPI-04/05 use effectivity at the time of build, not approval |
| PLM-DQ-03 | Part superseded by a new number (`supersededBy`) | 4% of parts | Supersession chain in `xref`; KPI-05 treats superseded part as outdated unless dispositioned `USE_AS_IS` |
| PLM-DQ-04 | Duplicate BOM lines for the same child and find number | 1% of BOM lines | Quarantined (`DUPLICATE_BOM_LINE`) unless quantities agree, then de-duplicated with a note |
| PLM-DQ-05 | Manufacturer names differ from ERP vendor names (`ACME PRECISION INC` vs `Acme Precision`) | Most manufacturers | Supplier match rule with normalisation; low-confidence matches go to review |
| PLM-DQ-06 | `WORKING` revision present alongside `EFFECTIVE` | 8% of parts | Only `EFFECTIVE` and `SUPERSEDED` revisions count as released |
| PLM-DQ-07 | Approved source expired (`approvedThrough` in the past) | 5% of sources | KPI-05 treats installs after expiry as unapproved |

## Notes

- Arena's real API has its own resource names and behaviours; this simulator reproduces the
  *patterns* (session login, nested sub-resources, GUIDs, revision lifecycle), not the API.
- Revision sequence follows a common aerospace convention of skipping letters that are easily
  confused with numerals. The exact sequence is part of the PLM contract and is tested.
