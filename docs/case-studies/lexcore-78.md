# Case study: cross-referencing and verifying a Lean U.S. law corpus

## Contribution snapshot

| Field | Evidence |
| --- | --- |
| Repository | [`esploro-group/lexcore`](https://github.com/esploro-group/lexcore) |
| Issue | [`#78` - Cross-reference eCFR Title 17 provisions with lean-us-law](https://github.com/esploro-group/lexcore/issues/78) |
| Pull requests | [`#180` - add lean-us-law identifier crosswalk](https://github.com/esploro-group/lexcore/pull/180); [`#181` - verify pinned 17 CFR hashes against eCFR XML](https://github.com/esploro-group/lexcore/pull/181) |
| Result | Both approved by `@dipankar` and merged externally; issue #78 closed as completed |
| Merge commits | [`dd4b9ea`](https://github.com/esploro-group/lexcore/commit/dd4b9eae3083398fa933c43eac640abf006af175); [`d9d8c51`](https://github.com/esploro-group/lexcore/commit/d9d8c514782ea7342fd7376d36916054d7fd148f) |
| Scope | #180: 7 files, 9,695 insertions. #181: 9 files, 10,336 insertions, 3 deletions |

This is a two-PR external contribution to a Lean regulation-as-code project. The
maintainer assigned the issue and specified the two deliverables and their
boundaries. AI assistance was disclosed in both pull requests.

## Problem

The repository wanted its pinned U.S. Code of Federal Regulations provisions
cross-referenced against `lexifina/lean-us-law` and checked for text-hash
agreement. Inspection before implementation showed two semantic hazards:

- lean-us-law's generated CFR structure contains canonical identifiers,
  statuses and subdivision paths, but no provision text or source-text digest.
  A comparison against its source hash would therefore be fabricated.
- lean-us-law's published eCFR edition was current to **2026-12-03**, while
  lexcore's 37 pinned Title 17 documents have `as_of` dates from 2016 through
  2026. A difference found at the wrong date could be a later amendment rather
  than a data error.

The contributor raised the data gap and two possible scopes before claiming the
issue. The maintainer assigned it and asked for two pull requests: an
identifier/status/subdivision crosswalk with source hashes explicitly marked
unavailable, followed by an authoritative eCFR XML comparison at both projects'
dates. Apparent upstream errors had to be reported factually and checked with
the maintainer before any upstream report.

## Pull request #180: identifier crosswalk

`scripts/lean_us_law_crosswalk.py` is a dependency-free generator. It reads the
pinned eCFR documents from `corpus/MANIFEST.json`, parses the generated
`UsLaw/Cfr/T17/S*.lean` section definitions, and normalises lexcore path
tokens such as `(a)/(1)` to `a/1` for comparison. It records the lexcore hash
and the literal value **`not available from lean-us-law`** on every row rather
than silently omitting the unavailable side of the comparison.

The generated [Markdown report](https://github.com/esploro-group/lexcore/blob/main/docs/ecosystem/lean-us-law-crosswalk.md)
and [JSON crosswalk](https://github.com/esploro-group/lexcore/blob/main/docs/ecosystem/lean-us-law-crosswalk.json)
reported:

- 37 of 37 lexcore Title 17 sections exist in lean-us-law, all `.inForce`.
- 835 of 938 lexcore identifiers match exactly. lean-us-law has 882 comparable
  identifiers.
- 31 sections match identically, four have annotation-only differences, and two
  have structural path differences: `40.1` uses lexcore `def:` identifiers
  versus numbered lean-us-law paths, while `230.506` differs at the `d/`
  level and has additional top-level `i` paths.
- No duplicate subdivision designation occurs in the shared sections, and no
  matched identifier is marked other than `.inForce`.

The two structural cases were written up for review; no upstream issue or
comment was opened. The maintainer approved the PR for its dependency-free
generator, tests, and honest statement of what it did not compare, and merged it
as `dd4b9ea` at `2026-12-29T15:04:41Z`. All seven CI checks passed.

## Pull request #181: eCFR XML hash comparison

`scripts/lean_us_law_hashes.py` reads the shared sections from the merged
crosswalk and fetches each through the official eCFR versioner API:

`https://www.ecfr.gov/api/versioner/v1/full/{date}/title-17.xml?section={section}`

It fetches at each section's lexcore `as_of` date and at lean-us-law's edition
date, parses the XML with lexcore's existing `parse_section_xml`, and compares
the resulting SHA-256 values with the pinned corpus. The fetcher identifies
itself honestly, uses a polite request interval and 429 backoff, and keeps its
cache outside the repository. The comparison used 74 cached XML snapshots
(37 sections at two dates); the cache is not committed.

The generated Markdown report and JSON evidence cover all 938 pinned
identifiers:

- **938 of 938** hashes reproduce from the versioner XML at lexcore's `as_of`
  dates: **0 same date, different text**.
- At lean-us-law's 2026-12-03 edition, **937 of 938** identifiers have the same
  text at both dates. The one different-edition result is the section root of
  `17 CFR 40.11`, whose lexcore `as_of` is 2026-12-09. On that later date the
  root has 60 characters of its own text; on 2026-12-03 it is a container with
  no own text. Its seven other hashes match at both dates.
- Section and provision path sets are identical at all three points, with no
  additions or removals in the comparison.

The report therefore explains the mismatch as an edition difference rather than
claiming a defect. It retains **not available from lean-us-law** for
lean-us-law's own source hash because this work verifies lexcore's pins against
eCFR's authoritative XML.

## Verification

- PR #180: Ruff check and format passed (99 files); pytest passed with
  **363 passed, 1 skipped** under UTF-8; `lexcore verify` reported 57 documents,
  14,507 provisions and 0 withheld; `gen-lean --check`, `check-imports` and
  `registry --check` passed. No Lean source changed. All seven CI checks passed,
  including Lean, kernel replay, lint and both Python versions.
- PR #181: Ruff check and format passed (102 files); pytest passed with
  **373 passed, 1 skipped** under UTF-8; `lexcore verify` and the generated-file,
  import and registry checks passed again. No Lean source, corpus text or
  registry content changed. All seven CI checks passed.
- Both reports are deterministic offline artifacts, and the fetch path and
  offline CLI behavior have unit coverage. The contributor's local environment
  did not have `lake` installed; the repository's Lean CI jobs supplied that
  verification.

## Outcome

The maintainer approved #181 with:

> Reviewed: official versioner API, honest UA, polite interval and 429 backoff,
> cache outside repo, offline tests, 938/938 reproduce.

He merged it as `d9d8c51` at `2026-12-29T17:01:50Z` and closed #78 as completed.
His merge comment called out that the one edition difference was explained
rather than hidden, and that fetching, rate limiting, caching and offline tests
were the expected implementation.

## What this demonstrates

- Finding that a requested comparison lacked one side of the evidence, then
  proposing scoped alternatives before editing.
- Separating same-date text disagreement from edition drift, with dates and
  hashes recorded so each result can be reproduced.
- Reusing the project's own XML parser and whitespace-normalisation semantics
  instead of inventing a second hashing definition.
- Working with an authoritative versioned API responsibly: clear User-Agent,
  request pacing, backoff, external cache and offline tests.
- Reporting structural anomalies as observations and respecting the
  maintainer's gate before any upstream contact.
- Dividing a data-integrity task into two reviewable PRs with independent
  evidence, then recording the complete test and CI trail.

## Evidence

- [Issue #78](https://github.com/esploro-group/lexcore/issues/78)
- [Pull request #180](https://github.com/esploro-group/lexcore/pull/180)
- [Pull request #181](https://github.com/esploro-group/lexcore/pull/181)
- [Crosswalk report](https://github.com/esploro-group/lexcore/blob/main/docs/ecosystem/lean-us-law-crosswalk.md)
- [Hash comparison report](https://github.com/esploro-group/lexcore/blob/main/docs/ecosystem/lean-us-law-hashes.md)
- [Contribution tracker](../../CONTRIBUTION_TRACKER.md)
