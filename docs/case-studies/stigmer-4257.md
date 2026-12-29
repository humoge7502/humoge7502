# Case study: measuring line leading before overflow clipping

## Contribution snapshot

| Field | Evidence |
| --- | --- |
| Repository | [`stigmer/stigmer`](https://github.com/stigmer/stigmer) |
| Issue | [`#4257` - The layout audit says a line sits too close to its box's top when a scroll area cuts it](https://github.com/stigmer/stigmer/issues/4257) |
| Pull request | [`#4269` - fix(visual): keep line leading when overflow clips text](https://github.com/stigmer/stigmer/pull/4269) |
| Result | Merged externally by `@whysosuresh` at `2026-12-29T10:21:29Z` |
| Merge commit | [`1c7920b`](https://github.com/stigmer/stigmer/commit/1c7920b900fe1d432cb81c10f50d87f53898f732) |
| Scope | 3 files: 10 insertions, 9 deletions |

This is an external contribution to a visual regression-audit system. The
maintainer requested a more font-robust fixture during review, approved the
final head after the fix-check passed, and merged it.

## Problem

Stigmer's gallery renders React screens and runs an `edge-inset` layout audit
that flags text too close to its container border. When a scrolling ancestor
cut across a bordered box's first line, the audit incorrectly reported the line
as too close to the top even though it sat at its full padding.

The reported example had 12px of padding but produced
`top 6px from its border`, forcing correct screens into `layout-pending.json`
and allowing a real defect of the same shape to hide among false exceptions.

## Root cause

`auditTextPlacement` applies ancestor overflow clipping by mutating each line's
rectangle. It then calculated leading-based spare room from the clipped
rectangle's height instead of the original line height. With 16px leading and a
line clipped to 3px, the audit incorrectly granted extra space above the line.

## Fix

- Capture each line's client-rect height before ancestor clipping and store it
  on the `Line` model.
- Compute the leading spare room from that original height, while continuing to
  use the clipped rectangle for visible edge distances.
- Add a scroll-clipping regression with a 320px-wide, 100px-high scroll area,
  an 84px spacer, and a bordered box with 12px padding and two 12px/16px lines.
  The spacer leaves only a small clipped portion of the first line visible and
  remains effective across font metrics.
- Remove the three pending exceptions that the corrected audit no longer
  reports: `agent-versions-back`, `agent-versions-going`, and the
  `story-in-product` entry for the clipped first line.

## Verification and review

- **Red:** with the original audit implementation and the new regression,
  Playwright failed with
  `edge-inset div "First short line Second short line": top 6px from its border`.
- **Green:** the KIT-15 `story-in-product` scene test passed and the reader
  audit suite passed **37/37**.
- The maintainer requested the 84px spacer because the earlier fixture no
  longer failed under narrower font metrics; the revised case fails without the
  fix across those metrics.
- The maintainer approved the final `21bc8b` head after the automated fix-check
  resolved. The final check set reported 79 successes, 60 skips, and 2 failures:
  `ts-workspace / Visual Suite (Screenshots + A11y, 1/4)` had three
  screenshot-baseline mismatches in other gallery scenes, and the aggregate
  `Gate` failed. The maintainer explained that an earlier run's failures were
  from the project's baseline, not this change, and that he closed and reopened
  the PR to get a run on that day's `main`. He approved and merged the final
  `21bc8b` head at `10:21:29Z`.

## Outcome

The maintainer wrote “Merged, that closes #4257.” The merge commit is `1c7920b`,
the final diff is three files with 10 insertions and 9 deletions, and issue
#4257 closed as completed.

## What this demonstrates

- Diagnosing state mutation at the boundary between measurement and clipping,
  instead of adjusting thresholds to hide the symptom.
- Separating original geometry from visible geometry when both matter for
  different calculations.
- Strengthening a regression fixture after review so it is robust to font
  metric differences rather than passing on one machine.
- Removing stale exceptions when the audit becomes more accurate, preventing
  real defects from hiding among false positives.
- Keeping the production change small while adding the exact regression and
  cleaning its affected pending list.

## Evidence

- [Issue #4257](https://github.com/stigmer/stigmer/issues/4257)
- [Pull request #4269](https://github.com/stigmer/stigmer/pull/4269)
- [Merge commit](https://github.com/stigmer/stigmer/commit/1c7920b900fe1d432cb81c10f50d87f53898f732)
- [Contribution tracker](../../CONTRIBUTION_TRACKER.md)
