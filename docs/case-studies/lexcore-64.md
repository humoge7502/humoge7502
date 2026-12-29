# Case study: citation-first provision docstrings in lexcore

## Contribution snapshot

| Field | Evidence |
| --- | --- |
| Repository | [`esploro-group/lexcore`](https://github.com/esploro-group/lexcore) |
| Issue | [`#64` - Generator: emit a docstring for every Provision and Observation](https://github.com/esploro-group/lexcore/issues/64) |
| Pull request | [`#172` - Generate citation-first docstrings for corpus provisions](https://github.com/esploro-group/lexcore/pull/172) |
| Result | Approved by `@dipankar` at `2026-12-29T04:30:40Z`; merged externally at `2026-12-29T04:30:43Z` |
| Merge commit | [`4ef1efd`](https://github.com/esploro-group/lexcore/commit/4ef1efdbba67cf6adaa6e81512703481ef388525) |
| Scope | 59 files: 41,872 insertions, 14,000 deletions across four commits |

This is an external contribution to a Lean regulation-as-code project. The
repository is owned by another maintainer, who reviewed the design, requested
one substantive correction, approved the final head, and performed the merge.
AI assistance was disclosed in the pull request.

## Problem

doc-gen4 and Lean semantic search engines index docstrings. The corpus generator
already repeated each provision's legal text in its docstring, but the first
line identified the provision only by an internal identifier and heading. It did
not present the instrument and section, version date, canonical source URL, and
content hash as a structured header.

The issue asked for generated declarations to read like entries in a register:
the citation first, then the source URL and `sha256`. At the same time, the
provisions had to remain findable by what they say. Removing the legal text
would work against that goal because the text is the searchable content. The
generated Lean also had to preserve the project's redistribution rules and its
large deterministic corpus diff.

## Design and root cause

Before the change, `emit_doc()` assembled each provision's docstring inline:
it began with the backticked internal ID and heading, added a blank line, then
emitted the body using the existing `store_text`, container, and empty-text
rules. The required citation metadata already existed on each `Provision`
(`doc`, `path`, `heading`, `as_of`, `source_url`, and `sha256`), but the
generator did not turn it into a citation header.

The change introduced a single `provision_docstring()` path and a `_citation()`
helper so every declaration receives the same header. The helper avoids
duplicating the instrument when the first path component is already present in
`p.doc` and formats nested paragraph components consistently.

The final format is:

```lean
/-- 17 CFR 230.506(a) — Exemption — as of 2021-06-09
<https://www.ecfr.gov/current/title-17/section-230.506>
sha256: bb57bc541ab5d157684765b2b484bc56fccf4b9f9c906ebc88e75f97d0f511ac

Offers and sales of securities by an issuer that satisfy the conditions in paragraph (b) or (c) of this section shall be deemed to be transactions not involving any public offering within the meaning of section 4(a)(2) of the Act.
-/
```

The body is not simply copied blindly. It deliberately retains the previous
rules:

- A container uses the existing container note, because its text belongs to its
  children and its hash is derived from their IDs and hashes.
- `store_text: true` emits the provision text, escaped through `doc_comment()`
  so Lean block-comment delimiters remain inert.
- `store_text: false` emits only
  `(text not redistributed: see the source URL)`.
- An empty body emits
  `(no text of its own: a heading or container)`.

The module-level comment and Unreleased changelog were reworded to match this
searchable-docstring behavior.

## Review correction

The first revision followed the maintainer's initial assignment note not to
paste provision text into docstrings. It was published as generator commit
`5b00520` and regeneration commit `34c34ca`.

During review, `@dipankar` corrected that earlier instruction: he had not
noticed that the generator intentionally included each provision's verbatim
text, and doc-gen4 and Lean search depend on that content. He asked to keep the
new citation/URL/hash header and restore the exact previous body rules beneath
it. The follow-up kept the change reviewable in two commits:

- [`479f223`](https://github.com/humoge7502/lexcore/commit/479f22314e07ff85a22060d1c2a8b4a76bfc45eb)
  updated the generator, tests, and changelog.
- [`e8c57d9`](https://github.com/humoge7502/lexcore/commit/e8c57d912d64ec268558f53060da03fcd1e3f20d)
  regenerated the 56 Lean corpus modules.

The tests now check every provision's header lines and expected body category:
visible text, container placeholder, redistribution placeholder, or empty-body
placeholder. Synthetic cases exercise `store_text: false`, a container, and an
empty body so those branches do not depend on finding an example in the
current corpus.

## Verification

Local verification was run against final head `e8c57d9`:

- `uv run pytest tests/test_leangen.py -q`: 8 passed.
- `uv run pytest -q`: full Python suite passed with exit status 0.
- `uv run ruff check .`: passed.
- `uv run ruff format --check .`: passed; 89 files already formatted.
- `uv run lexcore verify`: `OK: 56 documents, 13874 provisions (13106
  re-hashed, 768 containers hashed from their children, 0 with text withheld
  under their licence)`.
- `uv run lexcore gen-lean --check`: generated Lean is up to date.
- `uv run lexcore check-imports`: every Lean module is imported and every
  corpus module has its header.
- An independent audit of all 56 generated modules found 13,874 docstrings with
  zero structural mismatches: 13,106 visible-text provisions and 768 container
  provisions.

On this Windows host, Python's default cp1252 decoding failed on one generated
Unicode Lean file; the suite passed with `PYTHONUTF8=1`. `lake` is not installed
locally, so the Lean build, axiom audit, documentation build, and registry and
provenance checks were verified in CI rather than claimed locally.

All six GitHub checks passed at the final head:

- Lean: `lake build`, axiom audit, registry freshness, and provenance.
- doc-gen4: `lake build Lexcore:docs`.
- Python 3.10 and Python 3.13: Ruff, pytest, corpus verification, and generated
  file freshness.
- Agent plugin manifests, skills, and MCP smoke test.
- Advisory reservoir eligibility check.

## Outcome

The maintainer approved the corrected head and wrote:

> Every provision now reads as a register entry in the API docs, and thanks for
> turning the fix round so quickly.

The merge commit is `4ef1efdd` on `main`, with parent `94e086e`; the linked
issue closed as completed immediately afterward. The final diff changes 59
files, including the 56 generated Lean modules, with 41,872 insertions and
14,000 deletions.

## What this demonstrates

- Extending a deterministic Python code generator without hand-editing 56
  generated Lean modules.
- Understanding how documentation tooling and semantic search consume
  docstrings, and treating searchable content as a functional requirement.
- Keeping legal-text redistribution, container hashing, comment escaping, and
  empty-body behavior intact during a format change.
- Separating generator/tests/changelog from large mechanical regeneration so a
  maintainer can review both the design and generated output.
- Responding to a substantive review correction with a focused fix, updated
  tests, and a clear explanation.
- Validating corpus-wide invariants independently and reporting the local Lean
  toolchain limitation instead of implying that CI checks were run locally.

## Evidence

- [Issue #64](https://github.com/esploro-group/lexcore/issues/64)
- [Pull request #172](https://github.com/esploro-group/lexcore/pull/172)
- [Merge commit](https://github.com/esploro-group/lexcore/commit/4ef1efdbba67cf6adaa6e81512703481ef388525)
- [Contribution tracker](../../CONTRIBUTION_TRACKER.md)
