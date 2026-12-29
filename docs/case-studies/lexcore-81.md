# Case study: a weekly Lean release-candidate canary in lexcore

## Contribution snapshot

| Field | Evidence |
| --- | --- |
| Repository | [`esploro-group/lexcore`](https://github.com/esploro-group/lexcore) |
| Issue | [`#81` - Weekly non-blocking CI job against the latest Lean release candidate](https://github.com/esploro-group/lexcore/issues/81) |
| Pull request | [`#174` - ci: add weekly Lean RC canary](https://github.com/esploro-group/lexcore/pull/174) |
| Result | Approved by `@dipankar` at `2026-12-29T05:56:43Z`; merged externally at `2026-12-29T05:56:46Z` |
| Merge commit | [`2fc6ed0`](https://github.com/esploro-group/lexcore/commit/2fc6ed0a31567be731a3f7310d7d7bf872375884) |
| Scope | 5 files: 348 insertions, 2 deletions across two commits |

This is an external contribution to a Lean regulation-as-code project. The
repository is owned by another maintainer, who assigned the issue, reviewed the
implementation, requested least-privilege and attestation changes, approved the
final head, and performed the merge. AI assistance was disclosed. The account
owner confirmed reading and understanding the complete change before the
required coding-agent attestation was ticked.

## Problem

Lean release candidates appear about four weeks before the stable release. The
main CI workflow intentionally pins a stable toolchain, and the automatic bump
workflow intentionally ignores `-rc` releases. A future Lean release could
therefore break lexcore's build, axiom audit, registry output, or provenance
checks without being noticed until the stable release arrived.

The issue asked for an optional weekly workflow that builds against the latest
`-rcN` and makes the result visible in the Actions tab without gating `main`.
The repository's CI design document also required stable releases to remain the
only toolchain committed on the default branch.

## Design and constraints

The solution is a separate workflow rather than a new condition in the required
`ci.yml` job:

- `.github/workflows/lean-rc.yml` has only `schedule` and `workflow_dispatch`
  triggers. It runs Mondays at 07:17 UTC, so an RC failure appears in Actions
  without becoming a required pull-request check.
- The job is named **Lean RC canary** so its result is easy to find.
- Permissions are `contents: read`. There are no repository secrets, write
  permissions, or code paths that commit, push, open issues, or open PRs.
- The workflow reuses the same action versions and checksum-verified elan
  installation as the main CI job. It downloads the pinned elan release with
  `curl`, verifies its SHA-256 checksum, and only then runs `elan-init`; it does
  not pipe a download into a shell.

The selector is a small standard-library script,
`scripts/lean_rc.py`. It reads the JSON produced by:

```sh
gh release list --repo leanprover/lean4 --limit 100 --exclude-drafts \
  --json tagName,isPrerelease
```

It considers only entries marked as prereleases whose tag matches
`vX.Y.Z-rcN`. It parses the four number components and compares them
numerically, avoiding string ordering mistakes such as placing `rc9` after
`rc10`. A release candidate is eligible only when its base version `X.Y.Z` is
strictly newer than the stable version in `lean-toolchain`; a candidate for the
same base version is already superseded by that stable release.

If no eligible candidate exists, the workflow emits a notice, writes the
message to the step summary, sets `skip=true`, and exits successfully. Every
following step is conditioned on that output, so a no-op week does not download
or run Lean.

When a candidate exists, the selector writes its tag only to the runner
checkout's `lean-toolchain`. Nothing is committed, and the repository's stable
pin is untouched. The job then runs the same Lean verification stack as main
CI:

1. `lexcore gen-lean --check`
2. `lake build` and `lake build Lexcore.Audit`
3. the Lean-source escape-hatch test
4. `lake env lean scripts/AuditAxioms.lean`
5. registry export plus a clean `index/registry.json` diff
6. the provenance test that deliberately re-pins s21(3) and expects a failure

## Review follow-up

Maintainer `@dipankar` described the first head as exactly what the issue
needed, then requested two focused improvements:

1. Move the automatic read-only `GH_TOKEN` from job scope to the one step that
   runs `gh`. The follow-up commit moves it to **Find latest Lean release
   candidate**, so `uv sync`, `lake build`, and all other steps never receive
   it. A regression test asserts that the token appears only on that step.
2. Tick the project's required coding-agent attestation. The account owner
   explicitly confirmed reading and understanding the full change before the
   checkbox was ticked.

The maintainer approved the follow-up at `2026-12-29T05:56:43Z` and merged at
`2026-12-29T05:56:46Z`, writing: “Thanks for the careful guardrails and for
ticking the attestation. Merged.”

## Verification

Two commits make up the contribution:

- `7f95ac0` adds the workflow, selector, tests, documentation, and changelog.
- `d95ddd4` scopes the token to the release-lookup step and adds the regression.

Local verification at the final head:

- `uv run pytest -o addopts='' -q`: **333 passed, 1 skipped**.
- The focused workflow suite covers eight cases: numeric RC ordering, same-base
  and older RC exclusion, selected and skipped CLI paths, invalid stable pins,
  schedule/dispatch/read-only triggers, shared elan checksum parity, skip guards
  on all later steps, and token scoping.
- `uv run ruff check .`: passed.
- `uv run ruff format --check .`: passed; 91 files already formatted.
- `actionlint .github/workflows/lean-rc.yml`: passed.
- `uv run lexcore verify`: 56 documents, 13,874 provisions, 0 withheld.
- `uv run lexcore gen-lean --check`: generated Lean is up to date.
- `uv run lexcore check-imports`: OK.
- `uv run lexcore registry --check`: OK for 15 modules, 261 pinned citations,
  and 188 observations.
- Running the selector against the live release feed selected
  `v4.38.0-rc2` over stable `v4.37.1`.
- The workflow's exact selection shell block was executed in Git Bash. The
  selected path wrote `tag=v4.38.0-rc2`; a forced no-newer-RC path emitted the
  notice, wrote `skip=true`, and exited successfully.
- GitHub CI at `d95ddd4`: all five checks passed, including the normal Lean
  build, axiom audit, registry freshness, and provenance job.

The merge commit has five changed files, 348 insertions, and two deletions. It
is present on `main` as `2fc6ed0`, and issue #81 closed as completed.

## Post-merge limitation

The workflow is present on `main`. A contributor account cannot trigger
`workflow_dispatch` directly: GitHub returned HTTP 403 because repository admin
rights are required. That is a platform permission boundary, not a workflow
failure. The first end-to-end run will be the scheduled Monday 07:17 UTC run, or
a manual dispatch by a maintainer.

## What this demonstrates

- Designing an advisory CI signal that is visible without becoming a required
  branch-protection check.
- Applying least privilege to GitHub Actions: read-only permissions, no
  secrets, no write actions, and a scoped ephemeral token.
- Testing release-selection logic as a pure function and validating shell
  behavior for both normal and skip paths.
- Reusing a repository's checksum-verified toolchain installation and existing
  verification stack rather than introducing a second CI architecture.
- Separating a stable production pin from an experimental release channel and
  making a no-candidate week an explicit successful no-op.
- Responding to maintainer review with a focused security-hardening commit and
  regression test.

## Evidence

- [Issue #81](https://github.com/esploro-group/lexcore/issues/81)
- [Pull request #174](https://github.com/esploro-group/lexcore/pull/174)
- [Merge commit](https://github.com/esploro-group/lexcore/commit/2fc6ed0a31567be731a3f7310d7d7bf872375884)
- [Contribution tracker](../../CONTRIBUTION_TRACKER.md)
