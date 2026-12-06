# 07 · Technology feasibility assessment

**Status:** Milestone 00, research completed 2026-12-06 from public documentation and
practitioner reports (sources at the end). **Nothing here has yet been run on the author's own
Mac**; the Milestone 01 spike (below) turns each finding into a verified result or a changed
decision. Product behaviour changes often; re-check sources older than six months.

## Summary

| Need | Finding | Decision | Confidence |
| --- | --- | --- | --- |
| SQL Server on Apple Silicon | No macOS build and no ARM64 image. The official x86-64 Linux container runs under Rosetta 2. Microsoft says emulation is not tested or supported. SQL Server 2025 RTM crashed under Rosetta on macOS 26 (AVX); fixed in CU1 (January 2026). | Local dev: SQL Server 2025 Developer container, pinned to a CU ≥ 1 tag, under Rosetta (ADR 0001) | Medium until the M01 spike passes |
| Fallback database | Azure SQL Edge (the former ARM option) retired 30 Sep 2025. Azure SQL Database free offer: 100,000 vCore-seconds, 32 GB data per database per month, up to 10 databases, no expiry. | Azure SQL Database free offer as documented fallback and optional demo host | High |
| Long-term risk | Apple plans Rosetta through macOS 27 only. | Revisit before macOS 28; the fallback already exists | High (that the risk is real) |
| CI database | GitLab.com default hosted runner is Linux x86-64 small (2 vCPU, 8 GB). SQL Server runs natively, no emulation. | SQL Server 2025 as a GitLab CI `services:` container (ADR 0002) | High |
| Python driver | SQLAlchemy 2.1 ships a built-in dialect for Microsoft's `mssql-python` driver (`mssql+mssqlpython://`), which needs no separately installed ODBC driver. `pyodbc` + ODBC Driver 18 remains the long-established option. | `mssql-python` via SQLAlchemy 2.1; keep `pyodbc` as tested fallback (ADR 0004) | Medium: verify on macOS arm64 and in CI |
| Migrations | Alembic continues to work with the mssql-python dialect. | Alembic with hand-written T-SQL in each revision (ADR 0005) | High |
| Power BI Desktop | Windows only, no Mac version. Since the October 2025 release, Power BI Desktop is supported on Windows on Arm with the 2025-09 cumulative update (KB5065789), so a Windows 11 on Arm VM on Apple Silicon is a supported path. | Author in a Windows 11 on Arm VM (Parallels or VMware Fusion) (ADR 0009) | Medium until verified |
| Power BI in Git | Power BI Projects (PBIP) save the model as TMDL text and the report as PBIR JSON, designed for Git diffs. | Commit PBIP/TMDL only, never `.pbix` (ADR 0009) | High; confirm whether PBIP is still a preview option in the installed version |
| Sharing dashboards | Creating a Publish-to-web embed needs Pro or PPU; sharing with named users needs Pro. | Portfolio evidence = PBIP in Git + screenshots + PDF export; Publish to web only if a licence is available | High |

## SQL Server on an Apple Silicon Mac

### What works

Microsoft publishes SQL Server 2025 (17.x) Linux container images for x86-64 only. On Apple
Silicon they run through Rosetta 2 translation:

- **Docker Desktop**: enable *Use Rosetta for x86_64/amd64 emulation*; Rosetta requires the
  Apple Virtualization framework as the VM manager.
- **OrbStack**: uses Rosetta for x86-64 containers; at least one practitioner on macOS 26.5
  needed to enable it explicitly before SQL Server 2025 finished initialising.
- **Colima** (used in the author's earlier labs): supports Rosetta with the `vz` VM type.
  Not yet verified for SQL Server 2025; part of the spike.

The SQL Server 2025 RTM image crashed under Rosetta on macOS 26 Tahoe because of an AVX
requirement; Microsoft fixed this in CU1, and later CUs are reported to start normally under
Docker Desktop. **Therefore: never use the RTM tag, and pin an explicit CU tag** rather than
`2025-latest`, so a future image cannot silently break local development.

### What does not work

- Native ARM64 SQL Server (none exists).
- Azure SQL Edge (retired; its ARM64 build was withdrawn earlier).
- SSMS on macOS. Use the VS Code SQL Server (mssql) extension or `sqlcmd` (go-sqlcmd) on the
  Mac, and SSMS inside the Windows VM when needed.

### Support position

Running under emulation is outside Microsoft's support statement. That is acceptable for a
development environment **only because** every automated test that matters also runs natively
on x86-64 in GitLab CI. If something works locally but fails in CI, CI is right.

### Fallback: Azure SQL Database free offer

| Property | Value |
| --- | --- |
| Monthly allowance per database | 100,000 vCore-seconds (about 28 hours of one vCore), 32 GB data, 32 GB backup |
| Databases | Up to 10 per subscription |
| Duration | Lifetime of the subscription; resets monthly |
| On exhaustion | Choose auto-pause until next month, or continue at paid serverless rates. **Choose auto-pause** to guarantee zero cost |
| Compatibility | Azure SQL Database is not identical to SQL Server: no SQL Agent, no cross-database queries, some server-level features absent. The project avoids those features so both targets work |

Use: when the local container fails, and optionally as a demonstration host that Power BI
Service can refresh from without an on-premises data gateway.

### Option not chosen: remote x86-64 SQL Server VM

A cloud Linux VM running SQL Server works natively but costs money continuously and adds
patching and network security work. Kept as a last resort.

## GitLab CI/CD

- GitLab.com hosted runners: untagged jobs run on `saas-linux-small-amd64` (2 vCPU, 8 GB, 30 GB),
  each job on a fresh, isolated VM. 8 GB is enough for SQL Server plus tests.
- Usage is counted in compute minutes against a monthly quota on the Free tier; the small
  Linux runner has a cost factor of 1. Check the current Free quota on GitLab's pricing page
  before Milestone 04 and design the pipeline to stay well inside it (fast unit stage, SQL Server
  stage only on merge requests and the default branch).
- SQL Server image is pulled from `mcr.microsoft.com` in each job; cost is image pull time
  (about 1 to 2 minutes). Acceptable; caching is not possible for service images on hosted runners.

## Python access to SQL Server

| Option | Pros | Cons | Decision |
| --- | --- | --- | --- |
| `mssql-python` + SQLAlchemy 2.1 | Microsoft's current driver; no external ODBC install; built-in SQLAlchemy dialect | Newer, smaller community | **Primary** |
| `pyodbc` + Microsoft ODBC Driver 18 | Most widely deployed; `fast_executemany` well understood | Needs ODBC driver install on Mac (Homebrew) and in CI image | **Tested fallback** behind one config switch |
| `pymssql` | Simple | Less aligned with Microsoft's direction | Not used |

Bulk loading at this scale (thousands of rows per batch) does not need `bcp` or BULK INSERT;
parameterised `executemany` into staging, then set-based T-SQL into `core`, is enough. Revisit if
a full load exceeds the 10-minute target.

## Power BI from a Mac

| Option | Authoring | Cost | Fit |
| --- | --- | --- | --- |
| **Windows 11 on Arm VM** (Parallels Desktop or VMware Fusion) | Full Power BI Desktop | Hypervisor licence (VMware Fusion is free for personal use; Parallels is paid) + Windows licence | **Chosen.** Supported platform since October 2025 with KB5065789 |
| Power BI service in a browser | Limited model and report editing | Needs a work or school account; sharing needs Pro | Useful for viewing and light edits, not primary authoring |
| Cloud Windows PC (Windows 365, Azure VM) | Full | Monthly cost | Only if the VM route fails |
| Borrowed Windows x86-64 PC | Full | None | Acceptable for one-off validation |

The Windows VM reaches the Mac's SQL Server container through the host network
(port 1433 published on the Mac). Power BI Desktop connects with Import mode; DirectQuery is
unnecessary at this data volume and would make dashboards depend on the container running.

**Version control:** save as a Power BI Project (`.pbip`) with TMDL. Commit
`definition/` folders; ignore `.pbi/localSettings.json` and `.pbi/cache.abf`. The text files can
be reviewed in merge requests from the Mac without Windows.

**Validation:** DAX measures are kept thin (sums and ratios over `mart` views). In Milestone 05,
DAX query results for each KPI are exported from Power BI Desktop and compared with the SQL
results by a pytest that runs on the Mac and in CI (ADR 0008).

## Milestone 01 spike: checks to run on the author's Mac

Record results in `docs/journal/engineering-journal.md` with the exact versions.

1. Record Mac model, chip, memory and macOS version.
2. Docker runtime with Rosetta enabled (Docker Desktop with Apple Virtualization framework, or
   OrbStack, or Colima `vz` + Rosetta). Record which and the version.
3. Start the pinned SQL Server 2025 CU image with `MSSQL_PID=Developer`; confirm
   `SELECT @@VERSION` and survive a container restart with a named volume.
4. Run a 100,000-row insert and a recursive CTE; record timings (baseline for emulation overhead).
5. Connect from Python with `mssql-python` via SQLAlchemy 2.1, then with `pyodbc`.
6. Run the same steps in a throwaway GitLab pipeline on `saas-linux-small-amd64`.
7. Create an Azure SQL Database free-offer database with **auto-pause on exhaustion**; run step 5
   against it; record the remaining vCore-seconds after the test.
8. In the Windows 11 on Arm VM, confirm KB5065789 or later, install Power BI Desktop, and
   import one table from the Mac's SQL Server container.

Exit: all eight pass, or the decision table above is updated with what replaced the failing item.

## Sources (accessed 2026-12-06)

- Microsoft Learn, Azure SQL Edge features (retirement notice, 30 Sep 2025): <https://learn.microsoft.com/en-us/azure/azure-sql-edge/features>
- Anthony Nocentino, *SQL Server 2025 CU1 fixes the Docker Desktop AVX issue on macOS* (2 Feb 2026): <https://www.nocentino.com/posts/2026-02-02-sql-server-2025-cu1-fixes-avx-issue/>
- Prisma Data Guide, *Setting up a local SQL Server database* (Rosetta not tested or supported; CU9 tested under OrbStack): <https://www.prisma.io/dataguide/mssql/setting-up-a-local-sql-server-database>
- Jam SQL, *How to run SQL Server on a Mac (Apple Silicon, 2026)*: <https://jamsql.com/blog/sql-server-on-macos/>
- Born SQL, *macOS Tahoe breaks SQL Server on Docker containers on Apple silicon* (Rosetta through macOS 27): <https://bornsql.ca/blog/macos-tahoe-breaks-sql-server-on-docker-containers-on-apple-silicon/>
- SQLServerCentral, *Install SQL Server 2025 container on macOS using OrbStack*: <https://www.sqlservercentral.com/blogs/install-sql-server-2025-container-on-macos-using-orbstack>
- Microsoft Learn, Azure SQL Database free offer and FAQ: <https://learn.microsoft.com/azure/azure-sql/database/free-offer>, <https://learn.microsoft.com/en-us/azure/azure-sql/database/free-offer-faq>
- Microsoft Azure SQL blog, *SQLAlchemy 2.1 brings built-in support for mssql-python*: <https://devblogs.microsoft.com/azure-sql/sqlalchemy-2-1-brings-built-in-support-for-mssql-python/>
- GitLab Docs, hosted runners on Linux and compute minutes: <https://docs.gitlab.com/ci/runners/hosted_runners/linux/>, <https://docs.gitlab.com/ci/pipelines/compute_minutes/>
- Microsoft Fabric Community, Power BI Desktop on Arm (status: completed, October 2025, KB5065789): <https://community.fabric.microsoft.com/t5/Fabric-Ideas/Make-power-BI-desktop-fully-compatible-with-ARM-CPU-such-as/idc-p/4830205>
- Parallels, *Power BI on Mac*: <https://www.parallels.com/en/apps/power-bi/>
- Microsoft Learn, Power BI Desktop projects (PBIP): <https://learn.microsoft.com/power-bi/developer/projects/projects-overview>
- Microsoft Learn, Power BI features for free-licence users (Publish to web needs Pro or PPU): <https://learn.microsoft.com/en-us/power-bi/fundamentals/end-user-features>
