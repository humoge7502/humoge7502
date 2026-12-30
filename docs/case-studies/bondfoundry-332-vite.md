# Case study: upgrading a Vue build toolchain without breaking peer resolution

## Contribution snapshot

| Field | Evidence |
| --- | --- |
| Repository | [`esploro-group/bondfoundry`](https://github.com/esploro-group/bondfoundry) |
| Issue | [`#332` - Web UI migration to Vite 8, Tailwind 4, Pinia 4, vue-router 5 and marked 18](https://github.com/esploro-group/bondfoundry/issues/332) |
| Pull request | [`#345` - feat(web): upgrade Vite and plugin-vue together](https://github.com/esploro-group/bondfoundry/pull/345) |
| Result | Approved by `@dipankar` at `2026-12-30T06:10:18Z`; merged at `2026-12-30T06:10:22Z` |
| Merge commit | [`9da48a4`](https://github.com/esploro-group/bondfoundry/commit/9da48a47cd032edfe7ba5531f489af087e71210e) |
| Scope | 3 files: 1,782 insertions, 552 deletions |

This was one focused part of a larger external migration in BondFoundry's Vue
workspace. The maintainer assigned the build-toolchain part, approved the PR,
and closed the two covered Dependabot PRs after merge. AI assistance was
disclosed in the PR and the account owner confirmed understanding the whole
change before submission.

## Problem

Six Dependabot major upgrades were open for `web/`. The two build-toolchain
upgrades could not pass separately:

- Vite 8 alone failed `npm ci` with `ERESOLVE` because `@vitejs/plugin-vue` 5
  declared a peer range of Vite 5 or 6.
- `@vitejs/plugin-vue` 6 alone installed alongside the old Vite 5, then failed
  the production build with `Cannot read properties of undefined (reading
  'config')` inside the plugin.

The fix therefore had to move both major versions together rather than suppress
peer checks with `--force` or `--legacy-peer-deps`.

## Implementation

The change is deliberately small:

- `web/package.json` moves `vite` from `^5.4.8` to `^8.4.2` and
  `@vitejs/plugin-vue` from `^5.1.4` to `^6.1.1`.
- `web/package-lock.json` resolves Vite 8.4.6, plugin-vue 6.1.2, Rolldown 1.6.0
  and Rollup 4.71.1, including the optional platform packages that Vite 8 needs.
- `CHANGELOG.md` records the move under Unreleased/Changed.

No application-code changes were needed. The existing CI Node 22 and
`Dockerfile.web` Node 26 environments already satisfy Vite 8's supported Node
range, so neither workflow nor container bases changed. Vitest 2 remains on its
nested Vite 5 for now because its peer range does not accept Vite 8; the
production build uses the root Vite 8.4.6. Tailwind, Pinia/vue-router and marked
remain separate parts of #332.

## Verification

- `npm ci --no-audit --no-fund`: clean install from the regenerated lockfile,
  174 packages.
- `npm run build`: `vue-tsc -b && vite build` passed under Vite 8.4.6 and
  transformed 56 modules.
- `npm run typecheck`: passed.
- `docker build -f Dockerfile.web -t bondfoundry-web:vite8-validation .`: the
  Node 26 web image built successfully and produced the same bundle.
- `git diff --check`: passed.
- GitHub CI: all **16 checks passed**, including `Web UI typecheck + build`,
  `Unreleased entry`, dependency audit, integration smoke and `docker-build`.
- `npm test` reports `No test files found` (exit 1). The web package has no unit
  test files and that script is not run by the web CI job; no tests were added
  for this dependency-only migration.

## Outcome

The maintainer approved and merged the PR as `9da48a4` at
`2026-12-30T06:10:22Z`. He wrote:

> Explaining why each Dependabot bump fails on its own (the peer range for #105,
> the config crash for #107) made this easy to review. I checked the new lockfile
> entries; the one unfamiliar package, `napi-windows-process-start-time`, is
> Vite 8's own optional Windows dependency. Closing #105 and #107 as covered.

Dependabot PRs #105 and #107 were closed minutes after the merge. Issue #332
remains open for its other migration parts.

## What this demonstrates

- Diagnosing coupled dependency upgrades from both CI logs and local
  reproduction instead of forcing resolution with unsafe flags.
- Keeping a dependency migration limited to the requested toolchain part while
  documenting the remaining peer boundary with Vitest.
- Validating a lockfile through a clean install, production build, typecheck and
  real container build.
- Reporting accurately that there are no web unit tests rather than implying
  that a no-file test command passed.
- Making a reviewer's job easier by naming the two independent failure modes
  and the exact covered Dependabot changes.

## Evidence

- [Issue #332](https://github.com/esploro-group/bondfoundry/issues/332)
- [Pull request #345](https://github.com/esploro-group/bondfoundry/pull/345)
- [Merge commit](https://github.com/esploro-group/bondfoundry/commit/9da48a47cd032edfe7ba5531f489af087e71210e)
- [Dependabot PR #105](https://github.com/esploro-group/bondfoundry/pull/105)
- [Dependabot PR #107](https://github.com/esploro-group/bondfoundry/pull/107)
- [Contribution tracker](../../CONTRIBUTION_TRACKER.md)
