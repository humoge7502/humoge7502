# Case study: one clear diagnostic for a missing Claymation scene

## Contribution snapshot

| Field | Evidence |
| --- | --- |
| Repository | [`fournarin/claymation`](https://github.com/fournarin/claymation) |
| Issue | [`#41` - Say it nicely when the scene file isn't there](https://github.com/fournarin/claymation/issues/41) |
| Pull request | [`#69` - Stop on a missing scene file with one clear line](https://github.com/fournarin/claymation/pull/69) |
| Result | Merged externally by `@fournarin` at `2026-12-28T18:27:00Z` |
| Commit | [`e29f2428`](https://github.com/humoge7502/claymation/commit/e29f2428fdd4cfed9b548274d33c8de0d9d8eaf5) |
| Scope | 3 files: 35 insertions, 1 deletion |

This is an external contribution: the repository is owned by another
maintainer, who tested the change and performed the merge.

## Problem

Running the renderer with a mistyped scene path produced roughly twenty lines of
Node module-loader internals. The maintainer wanted one line naming the missing
path and a non-zero exit code. The requirement had an important boundary: a
scene file that exists but contains a syntax error must still produce Node's
full diagnostic.

## Investigation and root cause

The renderer resolved the scene path after reading the CLI arguments, but the
first filesystem operation on that path was the dynamic `import()` near the end
of startup. Before reaching it, the script loaded `three`, the optional
headless-GL and PNG modules, and the stage libraries. A missing file therefore
surfaced as a loader exception with an import stack instead of a user-facing
error.

The fix belonged at the CLI boundary, not in the module loader:

1. Validate that the caller-supplied scene file exists immediately after parsing
   the positional path.
2. Print `Scene file not found: <path>` to stderr and exit with status 1 when it
   does not exist.
3. Leave the existing dynamic-import path unchanged for files that do exist, so
   syntax and runtime errors keep their complete diagnostics.

## Change

In `skills/claymation/scripts/render.mjs`, the resolved path is checked with
`fs.existsSync()` before any rendering dependency is loaded. The happy path and
error behaviour for existing scene files are unchanged. A one-line Fixed entry
was added to `CHANGELOG.md`.

The regression file `tests/render-scene.test.mjs` covers both sides of the
contract:

| Case | Expected result |
| --- | --- |
| Missing scene path | Exit 1, empty stdout, stderr is exactly `Scene file not found: <path>` |
| Existing scene with a syntax error | Non-zero exit, full `SyntaxError` diagnostic referring to the scene file, no missing-file message |

## Verification and outcome

- `node --test tests/render-scene.test.mjs` passed both regression cases.
- The full local Windows test run had unrelated line-ending and
  command-discovery failures; those limitations were disclosed in the PR rather
  than hidden.
- GitHub Actions checks `test (22)` and `test (24)` both passed.
- The maintainer tested a wrong path and a scene with a typo, confirmed both
  behaviours, and wrote: "Merged, thank you!"

## What this demonstrates

- Diagnosing where an error is introduced rather than patching its symptom.
- Putting argument/path validation before expensive dependency loading.
- Preserving detailed compiler diagnostics for developers while improving the
  common CLI error path.
- Keeping a bug fix to three files with no dependency or API changes.
- Treating maintainer review as a requirement: the change was developed against
  the issue's explicit tests-and-boundaries request and merged only after
  maintainer verification.

## Evidence

- [Issue #41](https://github.com/fournarin/claymation/issues/41)
- [Pull request #69](https://github.com/fournarin/claymation/pull/69)
- [Merged commit](https://github.com/humoge7502/claymation/commit/e29f2428fdd4cfed9b548274d33c8de0d9d8eaf5)
- [Contribution tracker](../../CONTRIBUTION_TRACKER.md)
