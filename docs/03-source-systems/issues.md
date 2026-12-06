# sim-issues · Issue tracker simulator (Jira-inspired)

**System of record for:** engineering tasks, manufacturing defects, production blockers,
corrective actions, and their status history. **Owner persona:** Engineering and Operations.

## Entities

```mermaid
erDiagram
    PROJECT ||--o{ ISSUE : contains
    ISSUE ||--o{ CHANGELOG_ENTRY : "history"
    ISSUE ||--o{ ISSUE_LINK : "links"
    ISSUE ||--o{ KEY_HISTORY : "previous keys"

    PROJECT {
        int id PK
        string key "ENG / MFG / QA / CAPA"
    }
    ISSUE {
        int id PK "stable"
        string key "display, e.g. MFG-123; changes on move"
        string issuetype "Task / Defect / Blocker / Corrective Action"
        string status "To Do / In Progress / Blocked / In Review / Done / Won't Do"
        string priority
        string summary "free text; may contain WO, part or serial"
        string description
        string customfield_10031 "work order number, optional"
        string customfield_10032 "part number, optional, free text"
        string customfield_10033 "serial or lot, optional"
        string customfield_10040 "NCR number, optional"
        datetime created
        datetime updated
        datetime resolutiondate
    }
    CHANGELOG_ENTRY {
        int id PK
        int issue_id FK
        datetime created
        string field "status, assignee, project, ..."
        string fromString
        string toString
    }
    ISSUE_LINK {
        int id PK
        string type "blocks / is blocked by / relates to / causes"
        int inward_issue_id FK
        int outward_issue_id FK
    }
    KEY_HISTORY {
        int issue_id FK
        string old_key
    }
```

## API conventions

| Aspect | Convention |
| --- | --- |
| Base path | `/rest/api/3/search?jql=...`, `/rest/api/3/issue/{idOrKey}`, `/rest/api/3/issue/{id}/changelog` |
| Auth | HTTP Basic: account email + API token |
| Paging | `startAt` / `maxResults` (max 100) / `total`. Changelog is paged separately per issue. |
| Incremental | JQL `updated >= "2026-03-01 00:00" ORDER BY updated ASC`. JQL minute precision: the client must overlap windows and deduplicate. |
| Fields | Response wraps everything in `"fields": { ... }`; custom fields have opaque names, mapped by `/rest/api/3/field` |
| Times | `2026-03-04T17:22:05.123+0000` (UTC, no colon in offset) |
| Rate limits | 429 with `Retry-After: <seconds>` |
| Key changes | Requesting an old key returns the issue (redirect behaviour); search results show only the current key |

## Injected data quality problems

| Code | Problem | Default rate | Pipeline response |
| --- | --- | --- | --- |
| ISS-DQ-01 | Work order only in summary text, custom field empty | 40% of manufacturing issues | Parsed with a documented pattern; confidence recorded |
| ISS-DQ-02 | Issue moved between projects; key changed (`ENG-88` → `MFG-412`) | 3% of issues | Identity is `id`; all keys kept in `xref.issue_key_history` |
| ISS-DQ-03 | Part number in custom field typed inconsistently | 10% of issues with a part | Same normalisation rule as the MES |
| ISS-DQ-04 | Reopened issues (Done → In Progress) | 6% of issues | Open time computed from the changelog, not from `resolutiondate` |
| ISS-DQ-05 | Deleted issues | 0.5% of issues | Periodic full key list marks them deleted in `core`; links retained for audit |
| ISS-DQ-06 | Custom field renamed in a later schema version (`customfield_10031` label changes) | Once, mid-history | Field mapping read from `/field` each run; contract version recorded in `ops` |

## Notes

- Jira's real REST API is far larger; the simulator reproduces search with JQL-style windows,
  separately paged changelogs, custom-field indirection and key changes on move, because those
  are the parts that break integrations.
