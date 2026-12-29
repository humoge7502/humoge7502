# Case study: keeping TUI selections visible on short terminals

## Contribution snapshot

| Field | Evidence |
| --- | --- |
| Repository | [`shoaibyazdani/leo-agent`](https://github.com/shoaibyazdani/leo-agent) |
| Issue | [`#495` - Ink TUI: selection menu does not scroll, options below the screen stay invisible on Arrow Down](https://github.com/shoaibyazdani/leo-agent/issues/495) |
| Pull request | [`#503` - fix(tui): keep selected menu rows in view](https://github.com/shoaibyazdani/leo-agent/pull/503) |
| Result | Merged externally by `@shoaibyazdani` at `2026-12-29T09:01:48Z` |
| Merge commit | [`4e701b4`](https://github.com/shoaibyazdani/leo-agent/commit/4e701b451cda81a78d2c4112ad422e0330f09d95) |
| Scope | 2 files: 71 insertions, 22 deletions |

This is an external contribution to a terminal user interface. The maintainer
reviewed the change, confirmed no further changes were requested, and merged it
after CI was green. AI assistance was used and disclosed in the pull request.

## Problem

Two related TUI interactions could hide the user's current selection:

1. The completion menu always rendered `completions.slice(0, 8)`. Arrow Down
   could move `completionIndex` beyond the eighth result, making the highlight
   disappear even though Tab would accept the off-screen item.
2. Approval choices and approval batch jobs rendered every row. On short
   terminals a long list pushed the active row out of view.

The issue asked to make selection menus scroll so the active option remains
visible, and to check the same pattern in the other lists.

## Change

The fix reuses the existing shared `windowAround` helper for three menus:

- completion results are windowed around `completionIndex` using the
  terminal-height-aware overlay height (`min(8, max(3, rows - 18))`);
- approval choices are windowed around `pending.selected`, while preserving
  their absolute one-based labels, highlight, and number-key selection;
- approval batch jobs are windowed around `pending.jobCursor`, while absolute
  row positions remain the source of truth for job lookup, checkbox state,
  status, and number when moving with Arrow Up/Down;
- reserved pending-panel height accounts for the bounded window while keeping
  the previous minimum of ten rows.

Absolute indices and visually selected items stay aligned, so Tab still accepts
the item the user actually sees.

## Tests and CI

Regression coverage in `ui-tui/test/picker.test.mjs` verifies:

- completion selection past the first eight rows stays visible and is accepted
  through `pickAt`;
- approval-choice and batch-job windows keep the selected row visible when only
  three rows fit.

Local results:

- `npm test` in `ui-tui`: **86 passed** (build plus all `node --test` suites).
- `npm run typecheck` in `ui-tui`: passed.

The full repository Python suite could not complete on this Windows host for
pre-existing platform-specific async issues unrelated to these TypeScript
changes; that limitation was disclosed in the PR. The Linux CI matrix passed
`test`, `web-glass-chromium`, `windows-import`, and GitGuardian.

## Outcome

The maintainer's Ready verdict for head `95f7704` at
`2026-12-29T08:47:12Z` confirmed that the completion menu, approval choices, and
batch-job list now keep the highlighted row visible, with absolute indices,
labels, and Tab acceptance intact. The PR was merged by `@shoaibyazdani` as
`4e701b4` at `2026-12-29T09:01:48Z`, and issue #495 closed as completed. The
repository's merge bot also confirmed that the account was added to LEO's
contributors list.

## What this demonstrates

- Reproducing an off-screen selection state where internal state and rendered
  state disagree.
- Reusing one terminal-height-aware windowing abstraction instead of adding
  three bespoke slices.
- Preserving absolute indices and acceptance semantics while changing only what
  is painted.
- Writing short-terminal regression tests that actually exercise the three-row
  window boundary.
- Disclosing local platform limitations and relying on the complete Linux CI
  matrix where a local suite cannot run.

## Evidence

- [Issue #495](https://github.com/shoaibyazdani/leo-agent/issues/495)
- [Pull request #503](https://github.com/shoaibyazdani/leo-agent/pull/503)
- [Merge commit](https://github.com/shoaibyazdani/leo-agent/commit/4e701b451cda81a78d2c4112ad422e0330f09d95)
- [Contribution tracker](../../CONTRIBUTION_TRACKER.md)
