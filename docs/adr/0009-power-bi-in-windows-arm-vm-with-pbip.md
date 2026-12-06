# ADR 0009: Power BI authored in a Windows 11 on Arm VM and stored as a Power BI Project

**Status:** proposed, 2026-12-06 (verified in the Milestone 01 spike)

## Context
Power BI Desktop is Windows only. Since October 2025 it is supported on Windows on Arm with
the 2025-09 cumulative update, which makes a Windows 11 on Arm VM on the Mac a supported
route. `.pbix` files are binary and cannot be reviewed in merge requests.

## Decision
- Author in Power BI Desktop inside a Windows 11 on Arm VM (VMware Fusion or Parallels),
  connecting to SQL Server on the Mac host in Import mode with the `amil_reader` role.
- Save as a Power BI Project (`.pbip`) with TMDL for the semantic model and PBIR for the report.
  Commit the text definition; ignore `.pbi/localSettings.json` and `.pbi/cache.abf`; never commit
  `.pbix`.
- Publish evidence as screenshots and a PDF export in `docs/`; use the Power BI service only if a
  suitable licence and work account are available.

## Consequences
- Dashboards are versioned and reviewable alongside SQL.
- The VM needs memory (plan for 8 GB to the VM) and a Windows licence.
- If the VM route fails, a borrowed or cloud Windows x86-64 machine is the fallback; the PBIP
  files are portable.
