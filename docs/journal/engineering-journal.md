# Engineering journal

Dated notes on what was learned, decided or changed, newest first.

## 2026-12-06 · Milestone 00 close-out: published to GitLab with a GitHub mirror

**Published.** Commit `7292acb` pushed unchanged to the public GitLab.com project
`minimascientific/aerospace-manufacturing-integration-lab` over SSH. A GitLab push mirror
(protected branches only, fine-grained GitHub token limited to one repository, Contents
read/write, expires 2027-12-01) keeps `github.com/minimascientific/aerospace-manufacturing-integration-lab`
in step. Decision on the open journal item: the mirror is enabled (ADR 0002).

**First pipeline.** The push pipeline failed before any job ran ("yaml invalid", 0 jobs) because
the GitLab account needed identity verification before using hosted runners; the YAML itself was
valid. After verification, [pipeline #3160947772](https://gitlab.com/minimascientific/aerospace-manufacturing-integration-lab/-/pipelines/3160947772) passed: `docs`
(`OK: 27 Markdown files, 10 Mermaid diagrams, links, ADRs and ids all valid`) and
`secret_detection` (GitLab secrets analyzer v7.44.0, no leaks found).

**Review fixes (agreed 2026-12-06).** ADR 0002 says "account" rather than "organization";
README names GitLab as canonical; Colima added to the environments diagram; `landing` writer
named as the extractor running as `amil_loader`; status lines updated with the pipeline result.
History is unchanged; future commits use a GitLab-verified email.

**Milestone 00 is complete.** Milestone 01 starts with the environment spike.

## 2026-12-06 · Milestone 00

**Reviewed earlier labs (read-only)** for conventions to carry over: README status banner with
honest state, fictional-company disclaimer, Mermaid diagrams, ADR format
(Status / Context / Decision / Consequences), roadmap with explicit states, acceptance criteria
agreed before implementation with named evidence, versioned metric definitions, least-privilege
roles tested in the database, repository hygiene checks. The University Integration Lab's
staging → quarantine → idempotent upsert design is the starting point for Milestone 02.

**Feasibility findings that changed the plan**

- SQL Server 2025 RTM crashed under Rosetta on macOS 26; CU1 fixed it. Decision: pin a CU tag,
  never `RTM` or `latest` (ADR 0001).
- Azure SQL Edge, the old ARM option, is retired. Fallback is the Azure SQL Database free offer,
  which also rules out cross-database designs, hence one database with schemas (ADR 0003).
- Apple plans Rosetta only through macOS 27: the local SQL Server route has a known end date.
- Power BI Desktop has been supported on Windows on Arm since October 2025, which makes a VM on
  the Mac a supported route rather than a workaround (ADR 0009).
- SQLAlchemy 2.1 includes a dialect for Microsoft's `mssql-python` driver, avoiding the ODBC
  driver install on macOS (ADR 0004, to verify).

**Open items for Milestone 01:** the eight-step environment spike in
[07-technology-feasibility.md](../07-technology-feasibility.md#milestone-01-spike-checks-to-run-on-the-authors-mac);
create the GitLab project and confirm the first pipeline; decide whether to enable the GitHub
push mirror.
