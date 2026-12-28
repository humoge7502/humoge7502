"""Achievement catalogue used by the profile automation.

GitHub's official position is that achievements are awarded automatically and
the company intentionally does not publish complete eligibility criteria.
Thresholds marked below are therefore community-observed checkpoints, not an
API contract. The live achievements page is always the source of truth for
whether a badge is earned:
https://docs.github.com/en/account-and-profile/reference/profile-reference#earning-achievements
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Tier:
    key: str
    label: str
    threshold: int
    multiplier: str


@dataclass(frozen=True)
class AchievementRule:
    slug: str
    name: str
    availability: str
    criterion: str
    tiers: tuple[Tier, ...]
    metric: str | None
    next_action: str
    note: str = ""


def _tier(key: str, threshold: int, multiplier: str = "") -> Tier:
    labels = {
        "default": "Default",
        "bronze": "Bronze",
        "silver": "Silver",
        "gold": "Gold",
    }
    if not multiplier:
        multiplier = {
            "default": "",
            "bronze": "x2",
            "silver": "x3",
            "gold": "x4",
        }.get(key, "")
    return Tier(key=key, label=labels[key], threshold=threshold, multiplier=multiplier)


OFFICIAL_DOCS_URL = (
    "https://docs.github.com/en/account-and-profile/reference/"
    "profile-reference#earning-achievements"
)
COMMUNITY_DISCUSSION_DISABLED_URL = (
    "https://github.com/orgs/community/discussions/106536"
)
EXPERIMENTAL_BADGES_INCIDENT_URL = (
    "https://github.com/orgs/community/discussions/190885"
)


# Order follows the mission checklist, then includes the known unavailable,
# experimental, and staff-only badges so the tracker does not hide them.
ACHIEVEMENT_RULES: tuple[AchievementRule, ...] = (
    AchievementRule(
        slug="pull-shark",
        name="Pull Shark",
        availability="active",
        criterion="Authored pull requests that get merged.",
        tiers=(
            _tier("default", 2),
            _tier("bronze", 16, "x2"),
            _tier("silver", 128, "x3"),
            _tier("gold", 1024, "x4"),
        ),
        metric="prs_authored_merged",
        next_action=(
            "Continue with focused, tested pull requests in actively maintained "
            "external repositories. Never create filler PRs or merge unsafe changes."
        ),
        note=(
            "Thresholds 2 / 16 / 128 / 1,024 are community-observed from badge "
            "detail fragments and profiles; GitHub does not publish a complete "
            "tier table."
        ),
    ),
    AchievementRule(
        slug="pair-extraordinaire",
        name="Pair Extraordinaire",
        availability="active",
        criterion=(
            "Co-authored commits on merged pull requests using accurate Git "
            "Co-authored-by attribution."
        ),
        tiers=(
            _tier("default", 1),
            _tier("bronze", 10, "x2"),
            _tier("silver", 24, "x3"),
            _tier("gold", 48, "x4"),
        ),
        metric=None,
        next_action=(
            "Pair with a real human contributor on a scoped issue, use their "
            "confirmed GitHub-linked email only when both people contributed, "
            "and verify attribution after merge."
        ),
        note=(
            "GitHub does not expose this counter through a public API. AI-tool "
            "trailers are not evidence of human pairing and must not be counted "
            "as progress here."
        ),
    ),
    AchievementRule(
        slug="yolo",
        name="YOLO",
        availability="active",
        criterion="Merged an own pull request without a code review.",
        tiers=(_tier("default", 1),),
        metric=None,
        next_action="Already verified. Do not bypass review or security checks for badges.",
        note="Single visible tier. Never merge unreviewed changes merely to chase a badge.",
    ),
    AchievementRule(
        slug="quickdraw",
        name="Quickdraw",
        availability="active",
        criterion="Closed an issue or pull request within five minutes of opening it.",
        tiers=(_tier("default", 1),),
        metric=None,
        next_action="Already verified. Resolve real issues promptly and correctly.",
        note="Single visible tier; artificial issues or self-closing spam are out of bounds.",
    ),
    AchievementRule(
        slug="starstruck",
        name="Starstruck",
        availability="active",
        criterion="Created a repository that other people star.",
        tiers=(
            _tier("default", 16),
            _tier("bronze", 128, "x2"),
            _tier("silver", 512, "x3"),
            _tier("gold", 4096, "x4"),
        ),
        metric="max_repo_stars",
        next_action=(
            "Improve q-trust's quickstart, demos, release notes and discoverability; "
            "share it through relevant developer communities. Stars must be organic."
        ),
        note=(
            "Thresholds 16 / 128 / 512 / 4,096 are community-observed. Purchased, "
            "exchanged or automated stars are prohibited."
        ),
    ),
    AchievementRule(
        slug="galaxy-brain",
        name="Galaxy Brain",
        availability="limited",
        criterion="Have answers accepted in eligible GitHub Discussions Q&A categories.",
        tiers=(
            _tier("default", 2),
            _tier("bronze", 8, "x2"),
            _tier("silver", 16, "x3"),
            _tier("gold", 32, "x4"),
        ),
        metric="accepted_discussion_answers",
        next_action=(
            "Answer real, unanswered Q&A threads in maintained repositories with "
            "primary-source-verified solutions. Acceptance belongs to the asker or "
            "maintainer; never manufacture questions or self-accept."
        ),
        note=(
            "Earning was disabled in GitHub Community Discussions on 2024-02-06; "
            "repository Q&A remains the legitimate target. "
            f"See {COMMUNITY_DISCUSSION_DISABLED_URL}."
        ),
    ),
    AchievementRule(
        slug="public-sponsor",
        name="Public Sponsor",
        availability="active",
        criterion="Publicly sponsored an open-source contributor through GitHub Sponsors.",
        tiers=(_tier("default", 1),),
        metric="public_sponsorships",
        next_action=(
            "Do not initiate payment. Spending requires the account owner's explicit "
            "authorization, which the current agent policy does not provide."
        ),
        note=(
            "Eligible in principle, but blocked here by the no-spending boundary. "
            "No sponsorship, subscription or payment was created."
        ),
    ),
    AchievementRule(
        slug="open-sourcerer",
        name="Open Sourcerer",
        availability="unavailable",
        criterion="Experimental merged-PR milestone; no generally available trigger is published.",
        tiers=(),
        metric=None,
        next_action="Do not target until GitHub publicly announces general availability.",
        note=(
            "Experimental. Briefly appeared in error during the March 2026 incident "
            "and was removed again; not currently obtainable through normal use. "
            f"See {EXPERIMENTAL_BADGES_INCIDENT_URL}."
        ),
    ),
    AchievementRule(
        slug="heart-on-your-sleeve",
        name="Heart On Your Sleeve",
        availability="unavailable",
        criterion="Experimental reaction milestone; no generally available trigger is published.",
        tiers=(),
        metric=None,
        next_action="Do not target until GitHub publicly announces general availability.",
        note=(
            "Experimental and removed from broad rollout after a temporary accidental "
            "re-enable in March 2026; not currently obtainable in normal use. "
            f"See {EXPERIMENTAL_BADGES_INCIDENT_URL}."
        ),
    ),
    AchievementRule(
        slug="finishing-touch",
        name="Finishing Touch",
        availability="limited",
        criterion="Authored merged pull requests that improve GitHub's own UI quality.",
        tiers=(
            _tier("default", 1),
            _tier("bronze", 4, "x2"),
            _tier("silver", 16, "x3"),
            _tier("gold", 32, "x4"),
        ),
        metric=None,
        next_action=(
            "Treat as research-only unless GitHub publishes an accessible external "
            "qualification route. UI work in unrelated projects does not qualify."
        ),
        note=(
            "The badge exists, but external eligibility is unverified. Tier counts "
            "are community-observed only."
        ),
    ),
    AchievementRule(
        slug="arctic-code-vault-contributor",
        name="Arctic Code Vault Contributor",
        availability="retired",
        criterion="Historical: code contributed to repositories archived in the 2020 GitHub Archive Program.",
        tiers=(),
        metric=None,
        next_action="Not obtainable for new accounts; preserve any existing legacy badge only.",
        note="Legacy program from 2020. This account was created in 2026.",
    ),
    AchievementRule(
        slug="mars-2020-helicopter-contributor",
        name="Mars 2020 Helicopter Contributor",
        availability="retired",
        criterion="Historical: contributor to a repository used by the Mars 2020 Helicopter mission.",
        tiers=(),
        metric=None,
        next_action="Not obtainable for new accounts; preserve any existing legacy badge only.",
        note="Legacy program from 2021. This account was created in 2026.",
    ),
    AchievementRule(
        slug="proxima-staff-badges",
        name="Proxima staff badges (Pioneer / Staffshipper / Staffuser)",
        availability="staff",
        criterion="Internal GitHub staff recognition; not an external contributor programme.",
        tiers=(),
        metric=None,
        next_action="Out of scope and unavailable to external accounts.",
        note="Grouped because these are internal catalogue entries, not normal profile achievements.",
    ),
)


RULE_BY_SLUG = {rule.slug: rule for rule in ACHIEVEMENT_RULES}
