## What changes

<!-- One or two sentences. Link the issue or milestone. -->

## Why

## Change control checklist

- [ ] Scope: which business question (Q1–Q8) or engineering requirement (ER-xx) this serves
- [ ] Schema: new migration with upgrade **and** downgrade; no edits to applied migrations
- [ ] Source contracts: contract version bumped if a simulator's API changed; additive vs breaking stated
- [ ] KPI definitions: `docs/06-kpis.md` version bumped and expected-value tests updated if a definition changed
- [ ] Mappings: source-to-target mapping updated for any new or changed `core` column
- [ ] Decisions: ADR added or updated if an architectural choice changed
- [ ] Tests: unit / integration / failure-injection tests added or updated; pipeline green
- [ ] Docs: runbook updated for any new failure mode
- [ ] Data: synthetic only; no secrets, credentials or real business data in the diff

## How it was verified

<!-- Commands run, results, screenshots of dashboards if relevant. -->
