# ADR 0002: GitLab is the primary repository and CI/CD platform

**Status:** accepted, 2026-12-06

## Context
The target role manages pipelines in GitLab with CI/CD, so GitLab CI is a learning objective
and GitHub Actions will not be substituted. The author's other portfolio labs live in the
`minimascientific` GitHub organization, where reviewers already look.

## Decision
- The canonical repository is a public GitLab.com project,
  `aerospace-manufacturing-integration-lab`. Merge requests, CI/CD pipelines, scheduled
  pipelines and CI/CD variables all live there.
- Optionally, a GitLab **push mirror** keeps a read-only copy in
  `github.com/minimascientific` for discoverability. The mirror carries no workflows, and its
  README states that CI runs on GitLab.
- Pipelines run on GitLab-hosted Linux x86-64 runners (`saas-linux-small-amd64` by default).
  SQL Server runs as a CI `services:` container.
- Stages grow with the milestones: `check` (docs, lint, secret scan) → `unit` → `integration`
  (SQL Server) → `kpi-validation` → `failure-injection`. Expensive stages run only for merge
  requests and the default branch.

## Consequences
- The CI/CD evidence is real GitLab evidence (pipeline graphs, job logs, merge request
  pipelines), not a translation of GitHub Actions.
- Compute minutes are limited on the Free tier; the pipeline is designed to stay well inside
  them, and a self-managed runner on the Mac is a possible extra (not needed for M00–M04).
- Two remotes to keep in step if the mirror is enabled; the mirror is one-way to avoid
  divergence.
