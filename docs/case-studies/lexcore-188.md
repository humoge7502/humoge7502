# Case study: formalising MiFID II Article 16(7) recording and retention in Lean

## Contribution snapshot

| Field | Evidence |
| --- | --- |
| Repository | [`esploro-group/lexcore`](https://github.com/esploro-group/lexcore) |
| Issue | [`#188` - MiFID II Art 16(7): formalise the recording and retention duty in Lean, with worked examples and a facts-file evaluator](https://github.com/esploro-group/lexcore/issues/188) |
| Pull request | [`#190` - feat: formalise MiFID II Art 16(7) recording and retention](https://github.com/esploro-group/lexcore/pull/190) |
| Result | Approved by `@dipankar` at `2026-12-30T14:44:13Z`; merged at `2026-12-30T14:44:17Z`; issue closed |
| Merge commit | [`d9613c4`](https://github.com/esploro-group/lexcore/commit/d9613c4d4de3376514cf02f806f2b82f6b1cddc0) |
| Final head | `a4cf0bfd561f85ea1fc9225eb31f1b94294ca2f8` |
| Scope | 8 files: 1,374 insertions, 0 deletions; 3 commits |
| Maintainer outcome | All eight GitHub checks passed; merged after the human contributor's personal attestation |

This contribution adds a Lean model of MiFID II Article 16(7) for recording
telephone conversations and electronic communications, a JSON facts-file
evaluator, observations for the interpretive choices, worked examples,
documentation, and registry export. AI assistance was disclosed in the pull
request. The human contributor reviewed the change and posted the personal
attestation the maintainer required before review.

## Problem

lexcore already pinned Directive 2014/65/EU (MiFID II) in its corpus but had no
formalisation of Article 16(7), one of the directive's most operational duties.
The related voicegate project was adding retention presets and needed a Lean
model to check them against. There was no reusable model and no documented way
to evaluate it from a JSON facts file outside Lean.

The task was not just to transcribe the paragraph. Every interpretive choice
had to be recorded with a pinned provision and a description of its effect,
unknown facts had to fail closed, and the model had to distinguish compliant,
violation and escalate outcomes with worked examples.

## What was built

`Lexcore/EU/MiFID2/Art16_7.lean` follows the project's
`Rule144Conditions` pattern:

- 20 facts covering the investment firm, communication channel, business
  category, equipment, recording result, reasonable steps, client notice,
  private-equipment use, other-channel orders, record access, and retention.
- 7 rules: recording, client notification, the telephone-service prohibition,
  prevention of unrecordable private-equipment use, durable-medium orders,
  client record access, and retention.
- 21 observations. Each records the chosen reading, alternatives where they
  were considered, the pinned provision and the effect on the model.
- Worked `compliant`, `violation`, and partial-facts `escalate` examples, plus
  fail-closed and provenance theorems.

The model does not hide operational or legal limits. The issue asked for a
hold input even though Article 16(7) does not use the word "hold"; `obsHold`
records it as an issue-specific preservation input rather than statutory text.
National transposition and Delegated Regulation (EU) 2017/565 Article 76 are
not pinned or encoded, and `obsCrossReferences` records that boundary. The
telephone-service prohibition is separate from the general notification duty,
and taking reasonable steps to record does not excuse a missing recording.

`scripts/EvalMiFID2Art16_7.lean` evaluates a flat JSON facts file without
constructing a Lean environment by hand. Missing or null facts remain unknown,
unknown keys and wrong value types are rejected, and the output reports the
verdict, each rule's `yes`/`no`/`unknown` result, and every unknown fact. The
documented exit codes are `0` for compliant or not applicable, `1` for
violation, `2` for input error, and `3` for escalate. The record format, example
JSON and invocation are documented in
[`docs/integrations/mifid2-art16-7.md`](https://github.com/esploro-group/lexcore/blob/main/docs/integrations/mifid2-art16-7.md).

The change also imports the module from `Lexcore.lean`, updates the README and
changelog, and regenerates `index/registry.json` through
`uv run lexcore registry --export`.

## Independent review and correction

The shared implementation pipeline produced the initial model and opened a
PR. This session independently reviewed the committed model against the pinned
Article 16(7) text and reproduced a scope gap in the notification rule.

The notification sentence covers telephone communications between the firm and
its clients that result or may result in transactions. The initial rule
applied only to client-order services or intended covered business. A facts
file with a concluded own-account transaction, a client, no notification, and
different values for `intended_covered_business` exposed the problem:

- `own_account_transaction=true`, `intended_covered_business=false`, and
  `client.notified=false` returned `compliant`;
- setting `intended_covered_business=true` made the same uncontested facts
  return `violation`.

The fix changes `notificationRule` to apply to `coveredBusiness`, so concluded
own-account transactions are covered alongside client-order services and
intended business. The observation text now explains the reading, and
`exOwnAccountUnnotified` plus its theorem prove that the full pack returns
`violation` for an unnotified client on a concluded own-account transaction.
The registry was regenerated through the project's exporter.

That work was committed in the isolated review clone as `9f0a872` and pushed
after checking the live PR head, so no concurrent pipeline commit was
overwritten.

## Upstream integration

While the fix was being reviewed, upstream main advanced with PR #192, adding a
read-only `verify_refs` MCP tool. Merging main into the PR branch produced one
conflict in `CHANGELOG.md`. The conflict was resolved by keeping both entries:
the MiFID II formalisation and the upstream `verify_refs` entry. The resolved
merge was committed as `a4cf0bf`; no upstream code, tests or documentation
changes were dropped.

A second pull request, #191, had been opened from a parallel session. It was
closed without merge and is not counted as a contribution. The general
`lexcore eval` CLI interface mentioned from that work was parked for later
discussion rather than included in this PR.

## Verification

Checks executed on the final merged branch in an isolated clone:

| Check | Result |
| --- | --- |
| `lake build` | Build completed successfully (163 jobs) |
| `lake env lean scripts/AuditAxioms.lean` | `axiom audit: 816 theorems, standard axioms only` |
| `uv run lexcore verify` | 57 documents, 14,507 provisions, 0 withheld; passed |
| `uv run lexcore gen-lean --check` | Generated Lean is up to date |
| `uv run lexcore check-imports` | Every Lean module imported; every corpus module has its header |
| `uv run lexcore registry --export` | 16 modules, 262 citations, 209 observations; no diff after export |
| `PYTHONUTF8=1 uv run pytest` | 392 passed, 1 skipped |
| `uv run ruff check .` | All checks passed |
| `uv run ruff format --check .` | 105 files already formatted |
| Evaluator, documented example | `compliant`, exit 0 |
| Evaluator, retention set to 3 years | `violation`, exit 1 |
| Evaluator, retention omitted | `escalate`, exit 3, unknown fact listed |
| Evaluator, unknown fact key | input error, exit 2 |
| Evaluator, own-account-unnotified regression | `violation`, notification rule fires, exit 1 |

The first full pytest run in the isolated Windows shell hit seven
`UnicodeDecodeError` failures because Python defaulted to the local `cp1252`
encoding while reading corpus files. Rerunning with `PYTHONUTF8=1` passed the
complete suite. These were environment failures, not model regressions.

All eight GitHub checks passed at the final head: `doc-gen4`, Python 3.10 and
3.13, Lean build/audit/registry, kernel replay, Batteries lint, agent plugin,
and the advisory reservoir eligibility check.

## Review outcome

`dipankar` approved and merged the PR after the human contributor posted the
required personal attestation. In the merge comment he wrote that this is the
first MiFID II pack in lexcore and called it a careful one. He specifically
highlighted three choices:

1. splitting the telephone-service ban from the notification duty;
2. not letting reasonable steps excuse a missing recording; and
3. recording the hold as an issue-driven input instead of presenting it as
   Article text.

He also said voicegate #34 can now check its retention presets against the
model. A possible follow-up, not required for this merge, is to pin the
Article 4(1)(1), (2) and (62) definitions next to Article 16(7).

## What this demonstrates

- Formalising a regulatory paragraph in Lean with explicit facts, three-valued
  proofs, fail-closed behaviour and provenance checks.
- Independent code review that found a counterexample through the shipped
  evaluator rather than relying on the implementation's own tests.
- Adding a regression example and theorem before changing a rule that is
  already under review.
- Resolving an upstream merge conflict without dropping another contributor's
  work.
- Documenting legal and operational judgment calls directly in observations,
  including limits the statute does not settle.
- Respecting the human-attestation boundary for a coding-agent-assisted
  contribution.

## Evidence

- [Issue #188](https://github.com/esploro-group/lexcore/issues/188)
- [Pull request #190](https://github.com/esploro-group/lexcore/pull/190)
- [Notification-scope fix commit](https://github.com/humoge7502/lexcore/commit/9f0a872c59d1091c495cc37bba7f8f633351577b)
- [Merge-conflict resolution commit](https://github.com/humoge7502/lexcore/commit/a4cf0bfd561f85ea1fc9225eb31f1b94294ca2f8)
- [Merged commit](https://github.com/esploro-group/lexcore/commit/d9613c4d4de3376514cf02f806f2b82f6b1cddc0)
- [Duplicate PR #191 (closed without merge)](https://github.com/esploro-group/lexcore/pull/191)
- [Contribution tracker](../../CONTRIBUTION_TRACKER.md)
