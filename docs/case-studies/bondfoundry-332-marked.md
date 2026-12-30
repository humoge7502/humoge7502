# Case study: finishing a web migration by removing unused dependencies

## Contribution snapshot

| Field | Evidence |
| --- | --- |
| Repository | [`esploro-group/bondfoundry`](https://github.com/esploro-group/bondfoundry) |
| Issue | [`#332` - migrate the web build stack](https://github.com/esploro-group/bondfoundry/issues/332), part 4 and cleanup |
| Pull requests | [`#348` - move marked to 18.4](https://github.com/esploro-group/bondfoundry/pull/348) and [`#349` - drop unused marked and dompurify](https://github.com/esploro-group/bondfoundry/pull/349) |
| Result | Both approved and merged by `@dipankar`; issue #332 completed |
| Merge commits | [`c206982`](https://github.com/esploro-group/bondfoundry/commit/c20698298df9f692694bb7a146442e20908d5ef8) and [`de7d810`](https://github.com/esploro-group/bondfoundry/commit/de7d8104741a3f06d188a2fa5d9764928617683f) |
| Scope | #348: 3 files, 7 insertions, 6 deletions. #349: 3 files, 1 insertion, 32 deletions |

This work completed BondFoundry's five-PR web-toolchain migration. The maintainer
merged both PRs and wrote that all of #332 was done. AI assistance and owner
review were disclosed in both PRs.

## Problem and investigation

Dependabot #109 proposed upgrading `marked` from 14 to 18. The maintainer asked
for evidence that rendered agent output was still sanitised the same way and
for a check involving HTML or script payloads.

Instead of assuming a markdown path existed, the change first inspected actual
usage:

- no file in the repository imported `marked` or `dompurify`;
- `web/src` contained no `v-html` or other HTML injection point;
- chat text was rendered as escaped text in a `whitespace-pre-wrap` element;
- tool inputs were rendered with `JSON.stringify`; and
- the built JavaScript bundle was byte-identical before and after the upgrade.

That evidence changed the right engineering response: the major upgrade was
still needed to close the Dependabot alert and complete issue #332, but the two
dependencies were dead weight rather than a sanitisation path.

## Implementation

### PR #348: complete the requested major upgrade

- `marked` moved from `^14.1.2` to `^18.4.5`; the lock resolves marked 18.4.5
  and no other package.
- `marked` 18 requires Node 20 or newer; CI's Node 22 and the web image's Node
  26 already satisfy it.
- No `web/src` changes were needed, and the changelog recorded the move.
- The PR explained that no HTML rendering path exists, so there was no
  sanitiser output to change.

It was merged as `c206982` at `2026-12-30T08:54:02Z` with all 16 CI checks
passing.

### PR #349: remove the now-unneeded dependency surface

The maintainer explicitly approved the follow-up. It removes `marked` and
`dompurify` from `web/package.json`; the lock drops those packages and
`@types/trusted-types`. No source files change. The clean install falls from
136 to 133 packages, and the production bundle remains byte-identical
(`index-COchzmzE.js`, 117.98 kB; CSS 12.63 kB).

It was merged as `de7d810` at `2026-12-30T09:08:12Z` with all 16 CI checks
passing.

## Verification

- `grep -rn "marked\|dompurify" web` — no application imports; no `v-html` in
  `web/src`.
- PR #348: clean `npm ci` (136 packages), production build, typecheck, Docker
  web image build, and `git diff --check` passed; the bundle matched `main`.
- PR #349: clean `npm ci` (133 packages), production build, typecheck, Docker
  web image build, and `git diff --check` passed; the bundle was byte-identical
  to `main`.
- GitHub CI: **16/16 checks passed** on each PR.
- `npm test` still reports no web test files; this is a pre-existing limitation
  and not part of the web CI job.

## Maintainer review and outcome

The maintainer responded to #348:

> Good catch that nothing imports `marked` or `dompurify`: chat renders escaped
> text, so there is no HTML path to sanitise. Yes please to the follow-up
> removing both unused dependencies; one less thing to patch.

After #349 he wrote:

> Three fewer packages to keep patched, and the byte-identical bundle proves
> nothing used them. All of #332 is done now: nice work across five PRs.

## What this demonstrates

- Checking actual data flow instead of assuming a sanitiser was active: the
  absence of an HTML sink was proved from source and a byte-identical bundle.
- Separating the requested upgrade from the more valuable follow-up cleanup,
  then obtaining explicit maintainer direction before expanding it.
- Reducing supply-chain and patch surface by deleting unused dependencies.
- Verifying a migration with clean installs, builds, typechecks, container
  builds and output hashes while stating the lack of unit tests honestly.

## Evidence

- [Issue #332](https://github.com/esploro-group/bondfoundry/issues/332)
- [Pull request #348](https://github.com/esploro-group/bondfoundry/pull/348)
- [Pull request #349](https://github.com/esploro-group/bondfoundry/pull/349)
- [Dependabot PR #109](https://github.com/esploro-group/bondfoundry/pull/109)
- [Contribution tracker](../../CONTRIBUTION_TRACKER.md)
