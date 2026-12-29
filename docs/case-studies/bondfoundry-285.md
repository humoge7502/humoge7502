# Case study: preserving an explicit zero rate in BondFoundry

## Contribution snapshot

| Field | Evidence |
| --- | --- |
| Repository | [`esploro-group/bondfoundry`](https://github.com/esploro-group/bondfoundry) |
| Issue | [`#285` - POST /curves/generate-mock?base_rate=0 stores a 3% curve](https://github.com/esploro-group/bondfoundry/issues/285) |
| Pull request | [`#291` - fix(api): preserve zero base rate for mock curves](https://github.com/esploro-group/bondfoundry/pull/291) |
| Result | Approved and merged externally by `@dipankar` at `2026-12-29T02:06:09Z` |
| Merge commit | [`c3b0c2b0`](https://github.com/esploro-group/bondfoundry/commit/c3b0c2b0a066912030ecb6d33ec9a9b0a61ea0a2) |
| Scope | 3 files: 66 insertions, 1 deletion |

The pull request was authored from a fork of this external repository. The
maintainer reviewed the change, requested integration with a concurrently
merged API change, approved it, and merged it.

## Problem

BondFoundry exposes an endpoint that generates mock curve data for tests and
examples. Calling it with an explicit `base_rate=0` silently produced a curve
at the 3% default instead of a flat zero-rate curve.

A zero rate is not an error value. It is a meaningful financial test case, and
silently substituting 3% makes downstream prices look plausible while being
wrong. The same endpoint also accepted non-finite decimal values because the
route did not validate the numeric input.

## Root cause

An earlier internal fix had taught `MockCurveProvider` to distinguish an
explicit value from an omitted one using `is None`. The HTTP router still built
the provider with:

```python
MockCurveProvider(base_rate=base_rate) if base_rate else MockCurveProvider()
```

`Decimal("0")` is falsy in Python, so the router discarded it before the
provider could preserve it. The explicit check was therefore lost at the API
boundary, and the router had no finite-number validation before passing values
to the provider or repository.

## Change

In `packages/bondfoundry_engine/src/bondfoundry/api/routers/curves.py`:

1. Reject a non-`None` value when `Decimal.is_finite()` is false, returning HTTP
   422 with `base_rate must be a finite number` before any repository write.
2. Pass `base_rate` directly to `MockCurveProvider`. Its existing `None` rule
   supplies the 3% default when the parameter is omitted, while `Decimal(0)`
   remains zero.

A new API test file covers the parameter matrix by capturing the points passed
to an `AsyncMock` repository:

| Input | Expected short-end rate |
| --- | --- |
| `Decimal("0")` | `0 + 0.002 * 0.25` |
| `None` | `0.03 + 0.002 * 0.25` |
| `Decimal("0.05")` | `0.05 + 0.002 * 0.25` |
| `Decimal("NaN")`, `Decimal("Infinity")`, `Decimal("-Infinity")` | HTTP 422, repository never awaited |

The Unreleased changelog was updated, and the change remained limited to the
base-rate fix.

## Upstream integration

During review, another pull request merged an `actor: ActorDep` parameter into
`generate_mock_curve`. The maintainer asked for the latest `main` to be merged
and the direct test calls updated with `actor=MagicMock()`. The contribution
integrated that upstream change, kept the new tests explicit about the actor
dependency, and passed the complete CI gate.

## Verification and outcome

The PR's recorded verification:

- Focused mock-curve route tests: 6 passed.
- Curve-provider and response unit tests: 24 passed.
- Broader unit/API run: 315 passed, 4 skipped.
- `ruff check .`: passed.
- All 16 GitHub checks passed.

The maintainer approved with: "Reviewed: zero preserved, default unchanged,
non-finite rejected before storing; tests updated for ActorDep." The merge
comment confirmed the same behavior and welcomed the contributor.

## What this demonstrates

- Finding a remaining truthiness bug at an API boundary after an internal fix.
- Treating an omitted value and an explicit zero as different domain inputs.
- Validating numeric edge cases before persistent side effects.
- Writing direct, deterministic tests with a mocked repository for a FastAPI
  route.
- Responding to a maintainer's upstream-integration request without expanding
  scope.
- Working in Python with decimal arithmetic, FastAPI, pytest and financial
  curve semantics.

## Evidence

- [Issue #285](https://github.com/esploro-group/bondfoundry/issues/285)
- [Pull request #291](https://github.com/esploro-group/bondfoundry/pull/291)
- [Merge commit](https://github.com/esploro-group/bondfoundry/commit/c3b0c2b0a066912030ecb6d33ec9a9b0a61ea0a2)
- [Contribution tracker](../../CONTRIBUTION_TRACKER.md)
