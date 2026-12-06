# sim-erp · ERP simulator (NetSuite-inspired)

**System of record for:** suppliers, items, purchase orders, receipts, inventory, costs and
financial transactions. **Owner persona:** Finance and Supply Chain.

## Entities

```mermaid
erDiagram
    VENDOR ||--o{ PURCHASE_ORDER : "issued to"
    PURCHASE_ORDER ||--|{ PO_LINE : contains
    ITEM ||--o{ PO_LINE : "ordered as"
    PO_LINE ||--o{ RECEIPT_LINE : "received by"
    ITEM_RECEIPT ||--|{ RECEIPT_LINE : contains
    RECEIPT_LINE ||--o{ INVENTORY_LOT : creates
    ITEM ||--o{ INVENTORY_BALANCE : "stocked as"
    ITEM ||--o{ TRANSACTION_LINE : "costed in"
    FIN_TRANSACTION ||--|{ TRANSACTION_LINE : contains

    VENDOR {
        int internalId PK
        string entityId "e.g. V-1042"
        string companyName
        string status "ACTIVE / INACTIVE"
        datetime lastModifiedDate
    }
    ITEM {
        int internalId PK
        string itemId "ERP item name, e.g. RWA-100-C"
        string displayName
        string custitem_plm_number "optional, often missing or stale"
        string itemType "inventoryItem / serializedInventoryItem / lotNumberedInventoryItem"
        decimal standardCost
        decimal averageCost
        string stockUnit
    }
    PURCHASE_ORDER {
        int internalId PK
        string tranId "e.g. PO-2026-00318"
        int vendor FK
        date tranDate
        string status
        datetime lastModifiedDate
    }
    PO_LINE {
        int line PK
        int item FK
        decimal quantity
        decimal quantityReceived
        decimal rate
        date expectedReceiptDate
        bool isClosed
    }
    ITEM_RECEIPT {
        int internalId PK
        string tranId
        int createdFrom FK "purchase order"
        date tranDate
    }
    RECEIPT_LINE {
        int line PK
        int item FK
        decimal quantity
        decimal quantityRejected "receiving inspection"
        string inventoryDetail "lot or serial numbers"
    }
    INVENTORY_LOT {
        string lotOrSerial PK
        int item FK
        int receipt FK
        decimal unitCost
    }
    INVENTORY_BALANCE {
        int item FK
        string location
        decimal quantityOnHand
        decimal quantityCommitted
        date asOfDate
    }
    FIN_TRANSACTION {
        int internalId PK
        string type "vendorBill / inventoryAdjustment / workOrderIssue / journal"
        date tranDate
        string postingPeriod
    }
    TRANSACTION_LINE {
        int line PK
        int item FK
        string account
        decimal amount
        string memo "free text, may mention a work order"
    }
```

## API conventions

| Aspect | Convention |
| --- | --- |
| Base path | `/services/rest/record/v1/{recordType}` and `/services/rest/query/v1/savedsearch/{id}` |
| Auth | `POST /oauth2/token` with client id and secret (client-credentials) returns a bearer token valid for 60 minutes. Expired tokens get 401 `INVALID_LOGIN`. |
| Paging | `?offset=0&limit=200` (max 1000). Response `{ "items": [...], "hasMore": true, "offset": 0, "count": 200, "totalResults": 1450 }`. `totalResults` can change between pages while the source is being edited. |
| Incremental | `?q=lastModifiedDate ON_OR_AFTER "2026-03-01T00:00:00-07:00"` |
| References | `{ "vendor": { "id": "1042", "refName": "Acme Precision" } }`: ids arrive as strings even though they are integers |
| Rate limits | Maximum 2 concurrent requests per credential; above that or above 60 requests per minute, 429 with `Retry-After: <seconds>` |
| Errors | `{ "type": "...", "title": "...", "status": 500, "o:errorDetails": [...] }` |
| Saved search | `savedsearch/customsearch_open_po_lines` returns a flat, column-labelled result set, mimicking how ERP analysts usually expose data |

## Injected data quality problems

| Code | Problem | Default rate | Pipeline response |
| --- | --- | --- | --- |
| ERP-DQ-01 | Duplicate vendors (`Acme Precision`, `ACME Precision Inc.`) | 5 of 35 vendors | Supplier match rule groups them under one `core.supplier`; group is reviewable |
| ERP-DQ-02 | `custitem_plm_number` missing | 12% of items | Fallback match rules (ADR 0006) |
| ERP-DQ-03 | `custitem_plm_number` stale (points at superseded number) | 3% of items | Detected via PLM supersession; flagged in xref |
| ERP-DQ-04 | `itemId` has trailing spaces or lower case | 4% of items | Normalisation in staging; original kept |
| ERP-DQ-05 | Receipt dated before its PO's last modification (backdated) | 2% of receipts | Accepted; ordered by business date, not load order |
| ERP-DQ-06 | PO line quantity reduced after partial receipt (cancel remainder) | 5% of lines | Open quantity recomputed from latest version; never negative |
| ERP-DQ-07 | Hard-deleted draft POs | 1% of POs | Weekly full key extract marks them `is_deleted_in_source` |
| ERP-DQ-08 | Receipt line with `quantityRejected > quantity` | 0.5% of lines | Quarantined (`QTY_REJECTED_EXCEEDS_RECEIVED`) |
| ERP-DQ-09 | Work-order number only in free-text `memo` of cost lines | 30% of issue transactions | Parsed with a documented pattern; unparsed lines kept unallocated, reported |

## Notes

- NetSuite's real REST API, SuiteQL and saved searches are richer than this. The simulator
  only reproduces patterns that matter for extraction: record endpoints, a saved-search
  endpoint, token auth, offset paging and concurrency limits.
- Cost method in the simulator: lot-specific purchase price recorded on each lot; standard
  cost per item maintained separately. KPI-03 explains how each is used.
