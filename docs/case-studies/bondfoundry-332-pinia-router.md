# Case study: upgrading Pinia and vue-router with runtime route checks

## Contribution snapshot

| Field | Evidence |
| --- | --- |
| Repository | [`esploro-group/bondfoundry`](https://github.com/esploro-group/bondfoundry) |
| Issue | [`#332` - migrate the web build stack](https://github.com/esploro-group/bondfoundry/issues/332), part 3 |
| Pull request | [`#347` - feat(web): upgrade pinia to 4.1 and vue-router to 5.7](https://github.com/esploro-group/bondfoundry/pull/347) |
| Result | Approved and merged by `@dipankar` at `2026-12-30T08:34:36Z` |
| Merge commit | [`be3c27a`](https://github.com/esploro-group/bondfoundry/commit/be3c27aa8b920f79876a712ad7c36051540404f1) |
| Scope | 3 files: 191 insertions, 139 deletions |

This is part 3 of BondFoundry's staged web-toolchain migration. It follows the
Vite/plugin-vue and Tailwind migrations. The maintainer assigned the Pinia and
vue-router majors together and stressed runtime route checking over build-only
verification. AI assistance was disclosed and the account owner confirmed
understanding the full change before submission.

## Problem

Pinia 2.3 → 4.1 and vue-router 4.6 → 5.7 are both major upgrades. They drop
`vue-demi` and move their dependency to `@vue/devtools-api` 8.x. Upgrading them
together gives the application one resolved devtools API and lets the typecheck
and runtime route checks run against the pair that will actually ship.

Router and store majors can fail only when a route is exercised, so a passing
build was not sufficient evidence for this change.

## Implementation

- `web/package.json` moves `pinia` from `^2.2.4` to `^4.1.1` and `vue-router`
  from `^4.4.5` to `^5.7.7`; `web/package-lock.json` was regenerated.
- The lock resolves Pinia 4.1.1, vue-router 5.7.7 and `@vue/devtools-api` 8.2.1,
  and no longer installs `vue-demi`; Vue remains 3.5.47.
- No `web/src` changes were required. The workspace uses `createPinia()` and
  options-form `defineStore` calls, plus `createRouter`, `createWebHistory`,
  `RouterLink` and `RouterView`; it does not use `useRoute` or `useRouter`.
- `CHANGELOG.md` records the migration under Unreleased/Changed.

## Verification

- `npm ci --no-audit --no-fund`: clean install from the regenerated lockfile,
  136 packages.
- `npm run build`: `vue-tsc -b && vite build` passed; 54 modules transformed,
  JS 117.98 kB (gzip 44.13 kB), CSS 12.63 kB.
- `npm run typecheck`: passed.
- `docker build -f Dockerfile.web -t bf-web-pinia-router-validation .`: the web
  image built successfully.
- `git diff --check`: passed.
- **Route click-through in Chromium:** ran the Vite dev server against a local
  stub of the agent JSON/SSE API and exercised:
  - login, session display, sign-in and sign-out;
  - workspace KPIs, portfolio picker, policy banner, positions and chat;
  - SSE text, a tool trace and the approvals card;
  - approval rationale validation and POSTing an approval;
  - eval results and run history;
  - advanced audit/MCP/resource views;
  - SPA navigation, `active-class`, retained chat history and no console errors.
- The stub was not the real Docker Compose agent stack; the PR stated that
  limitation explicitly.
- GitHub CI: all **16 checks passed**, including web typecheck/build, changelog,
  dependency audit, integration smoke, docs and Docker build.
- `npm test` reports no web test files, a pre-existing limitation.

## Outcome

The maintainer approved and merged the PR as `be3c27a` at
`2026-12-30T08:34:36Z`. He wrote:

> The route click-through against a stubbed API is exactly the check I was
> after, and it is honest about not being the real agent. I checked the new
> lockfile entries: the unfamiliar ones (`nostics`, `birpc`, `hookable`) are
> vue-router and devtools dependencies from the Vue maintainers. Closing #103
> and #104 as covered.

Dependabot PRs #103 and #104 were closed as covered. The shared workstream then
claimed part 4 (`marked` 18), the final web migration part.

## What this demonstrates

- Upgrading coupled major dependencies as one reviewable change and inspecting
  their transitive lockfile consequences.
- Distinguishing compile-time compatibility from runtime behavior and testing
  real route transitions and state retention.
- Stating an explicit test boundary—stubbed agent API rather than full Docker
  stack—without overstating coverage.
- Keeping an application migration small when APIs are source-compatible while
  proving that conclusion through typecheck, build, container and route checks.

## Evidence

- [Issue #332](https://github.com/esploro-group/bondfoundry/issues/332)
- [Pull request #347](https://github.com/esploro-group/bondfoundry/pull/347)
- [Merge commit](https://github.com/esploro-group/bondfoundry/commit/be3c27aa8b920f79876a712ad7c36051540404f1)
- [Dependabot PR #103](https://github.com/esploro-group/bondfoundry/pull/103)
- [Dependabot PR #104](https://github.com/esploro-group/bondfoundry/pull/104)
- [Contribution tracker](../../CONTRIBUTION_TRACKER.md)
