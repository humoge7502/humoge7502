# Case study: a Batteries lint package without runtime dependencies

## Contribution snapshot

| Field | Evidence |
| --- | --- |
| Repository | [`esploro-group/lexcore`](https://github.com/esploro-group/lexcore) |
| Issue | [`#63` - Nested lint/ package with Batteries runLinter, and linter.missingDocs](https://github.com/esploro-group/lexcore/issues/63) |
| Pull request | [`#178` - feat: add Batteries lint package and missingDocs checks](https://github.com/esploro-group/lexcore/pull/178) |
| Result | Approved by `@dipankar` at `2026-12-29T11:17:17Z`; merged externally at `2026-12-29T11:17:20Z` |
| Merge commit | [`21c0ef1`](https://github.com/esploro-group/lexcore/commit/21c0ef1258e6af7698e830c54a5a328f66035d9a) |
| Scope | 29 files: 639 insertions, 6 deletions |

This is an external contribution to a Lean regulation-as-code project. The
maintainer assigned the task, warned about the interaction between
`linter.missingDocs` and the new `--wfail` kernel-replay job, reviewed the final
PR, and merged it. AI assistance was disclosed. The account owner explicitly
confirmed reading and understanding the whole change before the required
agent-assistance attestation was ticked.

## Problem

Batteries provides environment linters and the `runLinter` driver, but adding it
as a root runtime dependency would impose its toolchain cadence on every
downstream consumer, violating lexcore's core-only position. The linters must
live in a nested tooling package instead.

The issue also asked to enable Lean's core `linter.missingDocs` for `Lexcore`.
Because the newly added kernel-replay job builds with `--wfail`, even warnings
become failures. The maintainer explicitly noted that either all existing
findings must be documented or the option must be scoped so the replay remains
green.

## Implementation

The new `lint/` package:

- requires `lexcore` by path and `leanprover-community/batteries` at `v4.37.0`;
- sets `lintDriver = "batteries/runLinter"` and
  `lintDriverArgs = ["Lexcore"]`;
- shares `../.lake/packages` and has its own `lean-toolchain` matching the root;
- pins the resolved Batteries commit `18769424d1fbdc9c879be31a1c59d2f3aa5622b1`
  in a committed `lint/lake-manifest.json`;
- records Batteries' required `lint/scripts/nolints.json` path.

The root `lakefile.toml` still has no `[[require]]`, and the root
`lake-manifest.json` is unchanged. Downstream lexcore consumers never see
Batteries.

The root `[leanOptions]` enables `linter.missingDocs = true`. A real
`lake build --wfail` then produced **429 findings in 19 legacy modules**. Rather
than making this tooling PR a 429-doc rewrite or weakening the global setting,
those 19 modules carry a clearly labeled file-level
`set_option linter.missingDocs false` for the pre-existing backlog. Every other
module, including every future module, remains checked. A test pins the exact
legacy set so a new module cannot silently opt out.

Batteries' environment `docBlame` linter reported **401 existing findings**.
These are recorded as a bounded legacy baseline in `lint/scripts/nolints.json`,
generated with Batteries' own `runLinter --update`; the test enforces that this
baseline cannot grow. They are debt, not a claim that the declarations are
permanently exempt.

CI gains a `lint` job that runs pinned `leanprover/lean-action@v1` with
`lake-package-directory: lint`. A cold-cache check showed that `lake lint` alone
cannot find the dependency's `Lexcore` oleans on a fresh runner, so the job
explicitly builds `Lexcore` before linting. It keeps only `contents: read`, uses
pinned actions, and uses no secrets.

## Verification

Local validation used Lean 4.37.1 and the pinned Batteries checkout:

- Before scoping: root `lake build --wfail` reported 429 findings in 19 modules.
- After scoping: root `lake build --wfail` passed with **0 warnings**.
- `lake build Lexcore.Audit` and
  `lake env lean scripts/AuditAxioms.lean`: **803 theorems**, standard axioms
  only.
- Cold-cache sequence after removing `.lake/build`:
  `cd lint && lake build Lexcore && lake lint` passed with
  `-- Linting passed for Lexcore.`
- `uv run pytest tests/test_lint_configuration.py -q`: 4 passed.
- `uv run pytest -o addopts='' -q`: **356 passed, 1 skipped**.
- Ruff check and format: passed, 96 files formatted.
- `actionlint`: passed.
- `uv run lexcore verify`: 57 documents, 14,507 provisions, 0 withheld.
- `gen-lean --check`, `check-imports`, and `registry --check`: passed.
- `uv run lexcore registry --export` produced no diff in
  `index/registry.json`.
- GitHub CI at head `575f0d1`: all **8 checks passed**, including `lint`,
  `kernel replay`, normal Lean, `doc-gen4`, both Python versions, plugin, and
  advisory Reservoir eligibility.

## Outcome

The maintainer approved with:

> Reviewed: Batteries lint and missingDocs run in CI; checkbox ticked.

He merged #178 and noted that #58, #61, and #63 were all done. The merge commit
is `21c0ef1`; issue #63 closed as completed.

## What this demonstrates

- Adding a valuable tooling dependency without leaking it into downstream
  runtime manifests.
- Measuring linter output on a real Lean build and choosing a bounded,
  reviewable migration over silence or a low-quality mass rewrite.
- Designing a fail-closed policy: global lint coverage for new modules with a
  pinned, explicit set of legacy exemptions.
- Handling a cold-cache CI dependency-build requirement discovered only by
  reproducing the job from clean artifacts.
- Keeping CI least-privileged and action versions pinned.

## Evidence

- [Issue #63](https://github.com/esploro-group/lexcore/issues/63)
- [Pull request #178](https://github.com/esploro-group/lexcore/pull/178)
- [Merge commit](https://github.com/esploro-group/lexcore/commit/21c0ef1258e6af7698e830c54a5a328f66035d9a)
- [Contribution tracker](../../CONTRIBUTION_TRACKER.md)
