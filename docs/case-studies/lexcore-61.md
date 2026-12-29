# Case study: independent Lean kernel replay in lexcore CI

## Contribution snapshot

| Field | Evidence |
| --- | --- |
| Repository | [`esploro-group/lexcore`](https://github.com/esploro-group/lexcore) |
| Issue | [`#61` - CI: independent kernel replay (leanchecker and nanoda) and --wfail](https://github.com/esploro-group/lexcore/issues/61) |
| Pull request | [`#177` - ci: add independent kernel replay job](https://github.com/esploro-group/lexcore/pull/177) |
| Result | Approved by `@dipankar` at `2026-12-29T07:36:19Z`; merged externally at `2026-12-29T07:36:22Z` |
| Merge commit | [`f543a3b`](https://github.com/esploro-group/lexcore/commit/f543a3bb7b4048e655e9b32b4953152bcb06e83d) |
| Scope | 4 files: 115 insertions, 1 deletion |

This is an external contribution to a Lean regulation-as-code project. The
repository's maintainer assigned the issue, approved a compatibility-driven
implementation choice, requested two review corrections, and merged after all
six CI checks passed. AI assistance was disclosed. The account owner explicitly
confirmed reading and understanding the complete change before the required
coding-agent attestation was ticked.

## Problem

The existing Lean CI job builds the project, checks for escape hatches, runs the
repository's own axiom audit, and exercises provenance. The issue asked for a
second, independent check through `leanprover/lean-action@v1`: a build with
warnings treated as errors, an independent axiom audit rooted at `Lexcore`,
`leanchecker`, and `nanoda` with `sorry` disallowed.

## Compatibility finding and design decision

Before claiming the issue, I checked the current `lean-action@v1` documentation
and found that `nanoda` is deprecated beginning with Lean v4.38.0-rc1. On that
version the input only emits a warning, checks nothing, and leaves
`nanoda-status` empty. lexcore pins v4.37.1 today, but a future toolchain bump
could silently remove the independent check.

I raised the issue with the maintainer before writing code. He chose to keep
`nanoda: true` for the current v4.37.x pin and add a guard that fails the job
unless `nanoda-status` is exactly `SUCCESS`. He explicitly rejected relaxing
the AppArmor user-namespace setting on runners; moving to `lake-check: paranoid`
is a separate decision for a future toolchain bump.

## Implementation

The new `kernel-replay` job in `.github/workflows/ci.yml` is separate from the
existing strict Lean job:

- It uses pinned `actions/checkout@v4` and
  `leanprover/lean-action@v1`, with no secrets and only the top-level
  `contents: read` permission.
- `auto-config` is disabled so only the requested checks run. The inputs enable
  `build` with `build-args: "--wfail"`, `axiom-audit` rooted at `Lexcore`,
  `leanchecker`, `nanoda`, and `nanoda-allow-sorry: false`.
- The axiom allow-list is `propext,Classical.choice,Quot.sound`, matching
  `scripts/AuditAxioms.lean`.
- A following shell step reads
  `${{ steps.lean-action.outputs.nanoda-status }}` and exits 1 unless it is
  `SUCCESS`. If a future Lean version makes nanoda a no-op, CI fails loudly
  instead of silently dropping the replay.
- No AppArmor or runner namespace settings are changed.

`tests/test_kernel_replay_workflow.py` pins the action versions, all replay and
audit inputs, the fail-closed status check, read-only permissions, the absence
of secrets and runner-relaxation commands.

## Review and CI correction

During review the maintainer identified two items:

1. An unrelated `.github/dependabot.yml` did not belong in this PR. Commit
   `1b1f27b` removed the configuration and every test, documentation, and
   changelog reference to it. Enabling automated dependency PRs remains a
   separate maintainer decision.
2. The first CI run showed that many existing theorem and generated match
   declarations depend on `Classical.choice`. The build and `nanoda` completed
   successfully; `axiom-audit` failed only because the initial two-axiom
   allow-list omitted `Classical.choice`. Commit `c442adf` updated the allow-list
   to the three standard axioms already accepted by
   `scripts/AuditAxioms.lean`.

The maintainer approved the corrected head and wrote:

> Reviewed: independent build and kernel replay with the same axiom allow-list
> as AuditAxioms.lean, a guard against nanoda silently becoming a no-op, no
> Dependabot, and the agent-help box is ticked.

The merge comment noted that “nanoda now checks every declaration on each CI
run, and the job fails loudly if it ever stops checking.”

## Verification

Local checks at final head `c442adf`:

- `uv run pytest tests/test_kernel_replay_workflow.py -q`: 3 passed.
- `uv run pytest -o addopts='' -q`: **352 passed, 1 skipped**.
- `uv run ruff check .`: passed.
- `uv run ruff format --check .`: passed; 95 files already formatted.
- `actionlint .github/workflows/ci.yml`: passed.
- Guard shell executed directly: `SUCCESS` exits 0; `FAILURE` and empty status
  exit 1.
- `uv run lexcore verify`: 57 documents, 14,507 provisions, 0 withheld.
- `uv run lexcore gen-lean --check`, `check-imports`, and `registry --check`:
  passed.

GitHub CI at the final head passed all six checks: Python 3.10 and 3.13, the
existing Lean job, the new kernel-replay job, the agent plugin, and advisory
Reservoir eligibility. The first replay run had already shown `nanoda` checking
the environment while the axiom audit failed on `Classical.choice`; after the
allow-list correction the entire replay job passed. The maintainer noted that
`nanoda` checked 201,044 declarations cleanly.

The merge commit `f543a3b` changes four files with 115 insertions and one
deletion, and issue #61 closed as completed. Post-merge CI run
[`52474200431`](https://github.com/esploro-group/lexcore/actions/runs/52474200431)
on `main` at `f543a3b` passed all six jobs, including `kernel-replay`, satisfying
the issue's “passes on `main`” condition.

## What this demonstrates

- Layering an independent verification path onto an existing strict CI job
  without replacing its provenance and source checks.
- Investigating upstream action compatibility before implementing an assigned
  issue and stopping to ask when the specification could silently degrade.
- Designing a fail-closed status assertion around an external action output.
- Applying least privilege: no secrets, read-only permissions, pinned actions,
  and no runner-level security relaxation.
- Responding to review by removing out-of-scope automation and aligning a
  verification rule with the repository's existing evidence.
- Using CI results to correct an initial assumption rather than weakening the
  underlying check.

## Evidence

- [Issue #61](https://github.com/esploro-group/lexcore/issues/61)
- [Pull request #177](https://github.com/esploro-group/lexcore/pull/177)
- [Merge commit](https://github.com/esploro-group/lexcore/commit/f543a3bb7b4048e655e9b32b4953152bcb06e83d)
- [Contribution tracker](../../CONTRIBUTION_TRACKER.md)
