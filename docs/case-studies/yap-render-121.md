# Case study: verifying security headers and cache scope in Yap & Render

## Contribution snapshot

| Field | Evidence |
| --- | --- |
| Repository | [`mitarthpathak/yap-render`](https://github.com/mitarthpathak/yap-render) |
| Issue | [`#120` - Test the security headers](https://github.com/mitarthpathak/yap-render/issues/120) |
| Pull request | [`#121` - test: cover security headers and model caching](https://github.com/mitarthpathak/yap-render/pull/121) |
| Result | Merged externally by `@mitarthpathak` at `2026-12-29T07:13:35Z` |
| Merge commit | [`dd4a5c0`](https://github.com/mitarthpathak/yap-render/commit/dd4a5c01d9b078e57ae11fe4114e78f030f3f5cd) |
| Scope | 1 file: 64 insertions, 0 deletions |

This is an external contribution to a Next.js application owned by another
maintainer. The maintainer assigned the issue, asked two follow-up questions
about what the test suite proves, and merged after the answers and final checks.

## Problem

`next.config.mjs` contains two distinct HTTP-header policies. It sends baseline
security headers with every response and applies a one-day public cache to the
avatar models and MediaPipe `.task` files. A refactor could silently remove a
header or broaden the cache rule to `/models/:path*` or `/mediapipe/:path*`,
which would also cache mutable WASM runtimes and word-recognition weights.

The issue asked for a focused `test/app-headers.test.cjs` using Node's built-in
test runner. The requested check was a unit-level assertion over the object
returned by importing `next.config.mjs`.

## Change

The test imports `next.config.mjs` and checks four contracts:

1. The `/:path*` rule contains all five baseline security headers and their
   expected values.
2. The parsed `Permissions-Policy` allows camera and microphone for this site
   only, while denying geolocation, payment, and USB.
3. `/models/ybot.glb`, `/models/human.glb`, and `/mediapipe/:model.task`
   receive `public, max-age=86400, stale-while-revalidate=604800`.
4. The complete set of rules declaring `Cache-Control` is exactly those three
   sources, so expanding the pattern to cover WASM or the word model fails.

The branch was updated with current upstream `main`, including the new
`human.glb` cache rule. The final PR touches only the test file.

## Maintainer review

The maintainer asked two questions before merging:

- How can the tests verify that headers are actually delivered in HTTP
  responses rather than only inspect the configuration object?
- How does the suite ensure that a one-day cache policy is not accidentally
  applied to WebAssembly or the word-recognition model?

The answer distinguished the automated unit tests from a separate HTTP check.
The unit tests guard the configuration consumed by Next.js, which the local
Next.js documentation says is evaluated before pages and `/public` files. To
verify delivery, I started the production build locally with `next start` and
issued HEAD requests.

All five baseline headers were present on every sampled 200 response. The
actual `Cache-Control` values were:

| Path | Observed `Cache-Control` |
| --- | --- |
| `/models/ybot.glb` | `public, max-age=86400, stale-while-revalidate=604800` |
| `/models/human.glb` | `public, max-age=86400, stale-while-revalidate=604800` |
| `/mediapipe/gesture_recognizer.task` | `public, max-age=86400, stale-while-revalidate=604800` |
| `/models/isl-words.json` | `public, max-age=0` |
| `/mediapipe/wasm/vision_wasm_internal.wasm` | `public, max-age=0` |

The cache test is a negative guard as well as a positive one: any rule with a
`Cache-Control` header outside the three intended sources breaks the exact
equality assertion. Next's single-segment `:model.task` pattern cannot match a
nested `/mediapipe/wasm/...` path, and the production responses confirmed that
the WASM runtime and word-model JSON stay at `max-age=0`.

The committed suite intentionally does not launch a server or own a port. I
offered a separate post-build smoke check if the maintainer wanted permanent
HTTP regression coverage; the unit test remains fast and build-independent.

## Verification and outcome

- `node --test test/app-headers.test.cjs` passed four focused tests.
- Earlier branch verification recorded Prettier, ESLint, and the full
  `npm run check` (209 tests plus production build) passing.
- The repository's `check` workflow was green at `af1e8f4`. The Vercel check
  required team authorization, which was outside the contributor's permissions.
- The maintainer wrote “All checks pass, Merge time” and merged the PR as
  `dd4a5c0`. Issue #120 closed as completed.

## What this demonstrates

- Turning a configuration policy into explicit positive and negative tests.
- Recognising the boundary between unit-level configuration guarantees and
  integration-level HTTP verification, and stating it plainly.
- Measuring real production responses instead of assuming framework behavior.
- Protecting cache correctness for content that must stay in lockstep with its
  runtime or weights.
- Using a cross-platform built-in Node test runner with no added dependencies.
- Answering maintainer questions with concrete evidence and without
  overstating what the committed tests execute.

## Evidence

- [Issue #120](https://github.com/mitarthpathak/yap-render/issues/120)
- [Pull request #121](https://github.com/mitarthpathak/yap-render/pull/121)
- [Merge commit](https://github.com/mitarthpathak/yap-render/commit/dd4a5c01d9b078e57ae11fe4114e78f030f3f5cd)
- [Contribution tracker](../../CONTRIBUTION_TRACKER.md)
