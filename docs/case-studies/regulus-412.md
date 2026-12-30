# Case study: joining two hash-chained agent records as evidence

## Contribution snapshot

| Field | Evidence |
| --- | --- |
| Repository | [`esploro-group/regulus`](https://github.com/esploro-group/regulus) |
| Issue | [`#412` - Evidence import: read mpl interaction records and link them to tool_execution audit events](https://github.com/esploro-group/regulus/issues/412) |
| Pull request | [`#417` - feat(grc): read mpl interaction records into evidence and link their tool_execution audit events](https://github.com/esploro-group/regulus/pull/417) |
| Result | Approved by `@dipankar`; merged at `2026-12-30T05:01:02Z`; issue closed at `2026-12-30T05:01:04Z` |
| Merge commit | [`a1497b7`](https://github.com/esploro-group/regulus/commit/a1497b77edced90f3f3d29a5eadaa239a6cef974) |
| Scope | 16 files: 1,344 insertions, 3 deletions |

This external contribution joins evidence produced by **mpl** with Regulus's
sealed audit trail. The maintainer suggested it after the lexcore #78 hash
verification work, approved the design before implementation, and reviewed the
final change. The coding-agent session and AI assistance were disclosed; the
account owner confirmed reading and understanding the full change before the
PR checklist was completed.

## Problem

mpl writes one regulog-format proof record per MCP tool call with
`inputs.kind = "mpl.interaction"`. It also posts a Regulus `tool_execution`
audit event carrying that record's `record_sha256`. Regulus needed to:

- map the mpl record into a framework-mapped evidence envelope;
- recompute and verify the record's hash independently;
- link it to the audit event only when both sides check out; and
- preserve records whose evidence is incomplete while reporting why.

The task was initially blocked on mpl's record shape and was unblocked by mpl
#45. The maintainer directed that fixtures be taken from mpl's test fixtures,
not invented.

## Agreed design

Three points were checked with the maintainer before implementation:

1. Keep `read(Path directory)` unchanged. Add
   `read(Path directory, Path auditChain)` using the same sealed-event JSONL
   export that `regulus audit verify` reads.
2. Report findings on the envelope, never drop the record or throw. A tampered
   record gets `result="fail"`, `attributes.finding="record-sha256-mismatch"`
   and `tampered=true`, and is never linked.
3. Verify the chain's own seal first. An unverified chain links nothing and
   reports `audit-chain-unverified`. Multiple matching `TOOL_EXECUTION` events
   report `ambiguous-audit-link` with the event ids rather than picking one.

The maintainer added that only a verified, linked, forwarded record can be
`result="pass"`, and that a Regulus denial is `POLICY_ENFORCEMENT`.

## Implementation

- `RegulogProofImporter` maps `mpl.interaction` records to one
  `GrcEvidenceEnvelope` each. It carries tool and actor, closegate decision and
  audit id, Regulus control and clause, `record_sha256`, and only
  `arguments_sha256`—never raw arguments.
- `ProofRecordCanonicalJson` reproduces regulog's canonical JSON
  (`sort_keys`, compact separators, non-ASCII preservation) and recomputes the
  record digest from the record text. Float formatting is derived from the
  exact decimal text because Java's `Double.toString` is not Python's float
  representation.
- `AuditChainLink` verifies the sealed audit chain with Regulus's existing
  `HashChainAuditChain` verifier, indexes `TOOL_EXECUTION` events by
  `details.record_sha256`, and links only a uniquely verified match as
  `regulus-audit://<eventId>`.
- Tests, mpl's own fixtures, a new governance evidence-import page, navigation
  entry, changelog bullet and agent session log complete the change.

## Verification

- `./gradlew --no-daemon :platform:core:regulus-ai-grc-adapters:test`:
  `BUILD SUCCESSFUL`.
- `RegulogProofImporterMplTest`: **16 tests, 0 failures**; the existing
  `RegulogProofImporterTest`: **3 tests, 0 failures**.
- `MPL-fixture-interaction.json` and six regulog cross-language fixtures are
  copied byte for byte from mpl. Tampered, refused and decided cases are derived
  from the fixture in the test and re-sealed rather than hand-edited.
- The canonical-JSON tests reproduce the published `record_sha256` values in
  mpl's copies of regulog's escapes, numbers, non-finite, Unicode, nested and
  realistic fixtures.
- `mkdocs build --strict` passed.
- GitHub CI passed all four jobs: `build`, `docs`, `python-adapter` and
  `go-adapter`.
- The full local Gradle build was not run; the module task and CI build covered
  the change. A pre-existing Windows file-lock flake in the unrelated
  `FileEvidenceOutboxTest` was observed and passed on a re-run.

## Maintainer review and outcome

The maintainer approved the implementation with:

> the seal is verified first, and an unverified chain links nothing; a tampered
> record is caught first (`record-sha256-mismatch`) and never linked; linking
> uses the *computed* hash; an ambiguous match is a finding; a refusal is
> `POLICY_ENFORCEMENT`.

He independently checked the mpl fixtures against the upstream repository and
confirmed they were byte-identical. After the PR description and coding-agent
attestation were completed, CI passed and he merged it as `a1497b7` at
`2026-12-30T05:01:02Z`; issue #412 closed two seconds later.

## What this demonstrates

- Verification-first integration: checking both the record hash and the sealed
  audit chain before creating a cross-system link.
- Turning failure modes—tampered, unverified chain, missing link, ambiguous
  link—into explicit evidence findings rather than exceptions or silent drops.
- Reproducing another language's canonical serialization and recomputing
  SHA-256 digests from real third-party fixtures.
- Keeping secrets out of evidence by retaining a hash of arguments rather than
  the argument contents.
- Raising design questions before coding and implementing the maintainer's
  added edge cases, including ambiguity and chain-seal verification.

## Evidence

- [Issue #412](https://github.com/esploro-group/regulus/issues/412)
- [Pull request #417](https://github.com/esploro-group/regulus/pull/417)
- [Merge commit](https://github.com/esploro-group/regulus/commit/a1497b77edced90f3f3d29a5eadaa239a6cef974)
- [Agent session log](https://github.com/esploro-group/regulus/blob/main/docs/agent-work/sessions/2026-12-30-0230-hermes.md)
- [Contribution tracker](../../CONTRIBUTION_TRACKER.md)
