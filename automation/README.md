# GitHub Growth Automation

This directory contains the scheduled, read-only audit system for
[`@humoge7502`](https://github.com/humoge7502). It produces:

- [`ACHIEVEMENT_TRACKER.md`](../ACHIEVEMENT_TRACKER.md) — live badges, known
  achievement landscape, verified gaps, and safe next actions.
- [`CONTRIBUTION_TRACKER.md`](../CONTRIBUTION_TRACKER.md) — contribution baseline,
  active pipeline, and automated external-issue discovery.
- [`PROFILE_AUDIT.md`](../PROFILE_AUDIT.md) — profile metadata, pinned projects,
  and repository evidence scorecards.
- [`AUTOMATION_LOG.md`](../AUTOMATION_LOG.md) — a rolling record of scheduled runs.
- `automation/state/` — machine-readable snapshots used to detect change.

## Safety boundary

The automation is intentionally **read-only toward other repositories**. It does
not open pull requests, post comments, create issues, merge changes, install
applications, sponsor anyone, spend money, alter repository visibility, or
modify account security settings.

External contribution leads are discovery-only. A human or an explicit
follow-up agent workflow must verify the current issue, contribution guide,
assignment state, competing pull requests, tests, and security implications
before making a contribution.

## Owner exclusions

`EXCLUDED_ACCOUNTS` in `automation/github_growth.py` lists accounts whose
repositories are excluded from all tracked contribution counts, the adjusted
contribution-calendar total, open-work audits, and opportunity discovery. This
is an owner-imposed exclusion: those projects are not counted as contribution
evidence and must not receive new contributions. The per-repository GraphQL
breakdown used to subtract them is discarded before state is written, so only
adjusted totals are persisted.

The exclusion identifies the GitHub account named in the owner's instruction.
Do not infer that a similarly spelled login is the same account.

## Owner README policy

The original animated Vice-City profile README is owner-controlled. Automation
must never rewrite, restyle, or replace `README.md`. It records verified
milestones in the tracker files and may check that the owner's README markers
remain present, but it does not score or redesign the profile presentation.

## Runtime

The scripts use only the Python standard library. They do not install packages
at runtime.

```bash
python3 automation/github_growth.py bootstrap
python3 automation/github_growth.py daily
python3 automation/github_growth.py weekly-achievements
python3 automation/github_growth.py weekly-discovery
python3 automation/github_growth.py monthly-profile
python3 -m unittest discover -s automation/tests -v
```

`gh` is used only as a local credential fallback. In GitHub Actions the script
reads `GITHUB_TOKEN`.

## Authentication and audit scope

With the default Actions `GITHUB_TOKEN`, the workflow audits public data:
17 public repositories, public search results, and the public achievements
page. This is enough for the recurring public profile checks.

For owner-authenticated aggregate metrics (for example, contribution totals
that include eligible private work), add a separate read-only fine-grained token
as the repository secret `GROWTH_AUDIT_TOKEN`. The token needs only read access
to metadata, contents, and actions for the owned repositories. Do not put a
token in a file or workflow expression. If the secret is absent, the workflow
falls back to public scope and states that limitation in the generated tracker.

**Privacy boundary:** because this repository is public, private repository
names, descriptions, and per-repository metrics are filtered out before state,
artifacts, logs, or reports are written. A local `gh` run can inspect private
repositories, but only public repository metadata is persisted by this
automation. Do not commit private audit output to this repository.

## Scheduled workflows

| Workflow | UTC cron | IST | Purpose |
| --- | --- | --- | --- |
| `daily-github-audit.yml` | `15 1 * * *` | 06:45 daily | Open PRs, review requests, assigned issues, failing default-branch workflows |
| `weekly-achievement-audit.yml` | `0 2 * * 1` | 07:30 Monday | Badge/tier verification, contribution counts, achievement tracker |
| `weekly-opensource-discovery.yml` | `30 2 * * 1` | 08:00 Monday | Screened external issue leads for manual evaluation |
| `monthly-profile-review.yml` | `0 3 1 * *` | 08:30 on the 1st | Profile/repository/pin evidence audit |

GitHub Actions schedules use UTC; the IST times above are fixed because India
does not observe daylight saving time. Each workflow also supports manual
`workflow_dispatch`.

All four jobs share one repository-wide concurrency group. They sync from
`origin/main` after acquiring the lock, so a scheduled run cannot commit stale
state over another audit's log. When testing manually, dispatch one workflow
and wait for it to finish before dispatching the next; GitHub keeps only one
pending run per concurrency group.

## State and idempotence

`automation/state/automation-log.jsonl` is intentionally retained so scheduled
state survives a laptop being off. The generate step writes the Markdown files
and JSON state, then the workflow commits only if those tracked files changed.
State is bounded to the most recent 300 log entries.

The achievements page remains the only authoritative claim that a badge was
awarded. GitHub says it awards achievements automatically and intentionally
does not publish full eligibility criteria:
<https://docs.github.com/en/account-and-profile/reference/profile-reference#earning-achievements>.

## Adding or changing achievement rules

Edit `automation/achievement_rules.py`, not the generated
`ACHIEVEMENT_TRACKER.md`. Keep observed thresholds labelled as
community-observed unless GitHub's own badge detail text states them. Do not add
a rule that treats a retired, experimental, staff-only, or financially gated
badge as freely obtainable.

## Review notes

- Profile HTML is parsed with the standard library so the workflow has no
  runtime dependency on BeautifulSoup or lxml.
- The workflow uses official pinned actions (`actions/checkout` and
  `actions/upload-artifact`) at immutable commit SHAs.
- The discovery search requires zero comments, then refreshes each candidate
  issue and timeline to drop assignments, closures, and open linked pull
  requests. A maintainer or author can still state intent inside the issue body,
  so read the full issue before claiming it.
