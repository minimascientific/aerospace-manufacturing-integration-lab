# 03 · Source systems (preliminary models)

**Status:** Milestone 00, preliminary. Contracts become versioned OpenAPI documents and JSON
Schemas in Milestone 01; field lists here may change before then.

Each simulator is a separate FastAPI application with its own database-free, seeded data
store. They are designed by different "vendors": identifiers, naming, time handling, paging,
authentication and failure behaviour differ on purpose, so integration is a real problem and
not a join on a shared key.

| | ERP ([erp.md](erp.md)) | PLM ([plm.md](plm.md)) | MES ([mes.md](mes.md)) | Issue tracker ([issues.md](issues.md)) |
| --- | --- | --- | --- | --- |
| Inspired by | NetSuite | Arena PLM | First Resonance ION | Jira |
| Record identity | Integer `internalId`; human `tranId` / `itemId` | GUID `guid`; human `number` | String ids `wo_…`, `ser_…`; human `WO-2026-0142` | Integer `id`; human `key` (`MFG-123`) that **changes when an issue moves project** |
| Part identifier | `itemId` (ERP item name, e.g. `RWA-100-C`) plus optional custom field `custitem_plm_number` | `number` (e.g. `310-00045`) + `revision` | `part_number` as typed on the floor, `revision` as-built | Free text in summary, or custom field |
| JSON style | camelCase, nested `{ "id", "refName" }` references | camelCase, deeply nested objects | snake_case, flat | Nested `fields` object, `customfield_NNNNN` names |
| Timestamps | ISO 8601 with offset (`-07:00` / `-06:00`) | UTC with `Z` | **Naive local plant time** (America/Denver) | `2026-03-04T17:22:05.123+0000` |
| Money / quantities | Decimal strings, unit of measure per line | Quantities only | Integers and decimals, hours as decimals | n/a |
| Auth | OAuth2 client-credentials token, 60 min expiry | Login endpoint returns session id, 30 min idle timeout | Static API key header | Basic auth: email + API token |
| Paging | `offset` / `limit`, `hasMore`, `totalResults` | Opaque `next` cursor | Keyset: `updated_since` + `after_id` | `startAt` / `maxResults` / `total` |
| Incremental field | `lastModifiedDate` | `modifiedDateTime` | `updated_at` (records); `event_seq` (events) | `updated` (JQL `updated >= …`) |
| Deletes | Hard deletes; records just disappear | Soft: `lifecyclePhase = Obsolete` | Void events (`is_void = true`) | Deleted issues disappear; moved issues change key |
| Rate limit | 429 + `Retry-After` seconds; concurrency limit 2 | 429 + `X-RateLimit-Reset` epoch; hourly quota | 503 under burst, no header | 429 + `Retry-After` |
| Injected failures | Token expiry mid-run, slow pages, 500s | Session timeout, cursor expiry | Duplicate events, out-of-order delivery | Changelog paging, key changes |

## Why the differences matter

These differences each force one engineering requirement from the brief:

| Difference | Requirement it exercises |
| --- | --- |
| Four auth schemes, token and session expiry mid-run | API authentication, transient failure recovery |
| Four paging styles, cursor expiry | Pagination, restartable extraction |
| Four rate-limit signals, including none | Rate-limit handling, retry policies |
| Naive local MES timestamps, mixed offsets elsewhere | Time normalisation, late and out-of-order data |
| Hard deletes in ERP and issue tracker | Full reconciliation extracts alongside incremental ones |
| Part numbers that differ by system | Cross-system identifier reconciliation |
| Duplicate and voided MES events | Duplicate detection, idempotency |
| Issue keys that change on move | Stable vs display identifiers, lineage |
| Each source can change its schema (planned versioned contracts) | Schema evolution and change control |

## Ground truth and defect injection

All four simulators are generated from one seeded **world model** (`simulators/worldgen`, M01).
The world holds the true facts: which part is which in every system, which lot went into which
satellite, what each satellite really cost. Each simulator is a *projection* of that world in its
own format, with defects injected at configured rates. The generator writes a **defect
manifest** listing every injected defect.

This gives two independent checks that a hand-built dataset cannot:

1. **Reconciliation accuracy:** the identity matches the pipeline finds are compared with the
   world's true mapping (precision and recall per rule).
2. **KPI correctness:** each KPI view's result is compared with a value computed directly from
   the world model in Python, never from SQL.

The same seed always produces the same world, the same API responses and the same expected
values.

## Planned world size (default seed)

| Entity | Approximate count |
| --- | --- |
| LSO-200 satellites (top-level serials) | 10 (4 shipped, 4 in build, 2 planned) |
| Engineering parts (PLM) | 450, with 1 to 5 revisions each |
| BOM lines (all levels, all revisions) | 3,000 |
| ECOs | 60 |
| Suppliers | 35, of which 5 have duplicate vendor records in the ERP |
| Purchase orders / lines | 400 / 1,500 |
| Receipts / lines | 600 / 1,800 |
| Work orders | 10 top-level, about 120 subassembly |
| Operation events | 25,000 |
| Installed components (genealogy rows) | 6,000 |
| Issues (all types) | 700 |

Counts are deliberately modest so a full run takes minutes on a laptop and on a free GitLab
runner.
