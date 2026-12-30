# Case study: linking a journal to voice recordings without copying them

## Contribution snapshot

| Field | Evidence |
| --- | --- |
| Repository | [`esploro-group/shadowdesk`](https://github.com/esploro-group/shadowdesk) |
| Issue | [`#63` - Journal: a `voice_ref` record kind linking a proposal or approval to a voicegate recording](https://github.com/esploro-group/shadowdesk/issues/63) |
| Pull request | [`#64` - feat: add voice_ref journal records](https://github.com/esploro-group/shadowdesk/pull/64) |
| Result | Approved by `@dipankar` and merged at `2026-12-30T11:32:56Z`; issue #63 closed |
| Merge commit | [`ecbc238`](https://github.com/esploro-group/shadowdesk/commit/ecbc238f8be8a3d13df35d510c044bc9ab9c0b0b) |
| Scope | 4 files: 175 insertions, 4 deletions |

This external contribution connects shadowdesk's hash-chained journal to
voicegate recordings while keeping the recording content outside shadowdesk.
The maintainer assigned the issue and reviewed the final PR. AI assistance was
disclosed, and the account owner confirmed understanding the full change before
submission.

## Problem

A desk that records calls needs to link a proposal, decision or approval to the
relevant recording so trade reconstruction can follow both records. Copying
audio or transcript text into the journal would enlarge its sensitive-data
surface and duplicate another system's evidence.

## Implementation

- Added `voice_ref` to the journal's `KINDS`.
- Payload validation requires `system`, `job_id`, `audio_sha256`,
  `transcript_sha256`, a `window` with finite `from`/`to` bounds and an earlier
  `about_seq`; `record_id` is optional and unknown fields are rejected.
- Both SHA-256 fields must be exactly 64 hexadecimal characters.
- The payload cannot carry audio or transcript text—only references and
  digests.
- `verify_journal` independently revalidates each `voice_ref` shape and
  earlier-record reference as well as the existing whole-record hash chain, so
  a hand-edited record with a recomputed valid chain but a future reference is
  still rejected.
- Tests cover a valid record, malformed payloads, non-earlier references, a
  valid-chain/future-reference edit, tampered `voice_ref` fields, and a removed
  referent.
- Added the record shape and privacy boundary to `docs/architecture.md` and an
  Unreleased changelog line.

The optional `shadowdesk voice link` convenience command was intentionally not
included; this PR scoped itself to the journal record, write validation and
independent verification.

## Verification

- `uv run python -I -m pytest tests/test_journal.py -q`: 17 passed (PR evidence).
- Local verification by the account owner:
  - `uv run pytest tests/test_journal.py tests/test_language.py -q`: 19 passed.
  - `uv run ruff check src tests scripts demo`: passed.
  - `uv run ruff format --check src tests scripts demo`: 87 files formatted.
  - `uv run mypy`: success across 64 source files.
  - `uv run python -I scripts/check_plugin.py`: plugin ok.
  - `uv run shadowdesk try`: completed and every generated journal verified OK.
- The full Windows pytest run reported eight failures in unchanged installer
  and stack tests involving Windows path separators, shebang executables and
  host config keys; all journal and language tests passed.

## Review and outcome

`dipankar` approved and merged the PR as `ecbc238` at
`2026-12-30T11:32:56Z`; issue #63 closed one second later. He wrote:

> Validating the shape again in verify_journal, so a hand-edited record with a
> valid chain still fails, is a nice touch.

The shared workstream had already merged this same commit as #64 while the
account owner was reviewing the change. A second PR, #65, was accidentally
opened from the identical commit and the maintainer promptly closed it as a
duplicate without merging. No code was changed by that duplicate.

## What this demonstrates

- Designing a tamper-evident cross-system evidence reference that preserves
  privacy by storing only identifiers, windows and digests.
- Validating a record both when written and independently during verification,
  including an invariant about earlier records.
- Testing adversarial mutations, not only happy-path creation.
- Keeping scope disciplined and being transparent about a duplicate submission.

## Evidence

- [Issue #63](https://github.com/esploro-group/shadowdesk/issues/63)
- [Pull request #64](https://github.com/esploro-group/shadowdesk/pull/64)
- [Duplicate PR #65 (closed without merge)](https://github.com/esploro-group/shadowdesk/pull/65)
- [Merge commit](https://github.com/esploro-group/shadowdesk/commit/ecbc238f8be8a3d13df35d510c044bc9ab9c0b0b)
- [Contribution tracker](../../CONTRIBUTION_TRACKER.md)
