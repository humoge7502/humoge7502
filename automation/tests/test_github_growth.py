"""Tests for deterministic parsing and rendering helpers."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import yaml


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from achievement_rules import RULE_BY_SLUG  # noqa: E402
from github_growth import (  # noqa: E402
    EXCLUDED_ACCOUNTS,
    adjust_contribution_totals,
    build_discovery_query,
    contribution_search_queries,
    evaluate_rule,
    has_open_linked_pull_request,
    is_excluded_repository,
    md_cell,
    parse_achievements,
    parse_pinned_repos,
    replace_marker_block,
    screen_open_issue,
)


ACHIEVEMENT_HTML = """
<div class="d-flex flex-wrap width-full gap-2">
  <details class="details-reset" data-achievement-slug="pull-shark">
    <summary>
      <img src="https://example.test/pull-shark-silver.png" alt="Achievement: Pull Shark" />
      <h3>Pull Shark</h3>
      <span class="Label achievement-tier-label achievement-tier-label--silver">x3</span>
    </summary>
    <details-dialog src="/users/example/achievements/pull-shark/detail"></details-dialog>
  </details>
  <details class="details-reset" data-achievement-slug="yolo">
    <summary>
      <img src="https://example.test/yolo-default.png" alt="Achievement: YOLO" />
      <h3>YOLO</h3>
    </summary>
  </details>
</div>
"""


PINNED_HTML = """
<ol>
  <li><div class="Box pinned-item-list-item d-flex">
    <a href="/humoge7502/q-trust">q-trust</a>
  </div></li>
  <li><div class="Box pinned-item-list-item d-flex">
    <a href="/humoge7502/VoltHub-CSMS">VoltHub-CSMS</a>
  </div></li>
  <li><div class="Box pinned-item-list-item d-flex">
    <a href="/humoge7502/humoge7502">humoge7502</a>
  </div></li>
</ol>
"""


class AchievementParserTests(unittest.TestCase):
    def test_parses_tiered_and_default_cards(self) -> None:
        result = parse_achievements(ACHIEVEMENT_HTML)
        self.assertEqual([item["slug"] for item in result], ["pull-shark", "yolo"])
        self.assertEqual(result[0]["tier"], "silver")
        self.assertEqual(result[0]["label"], "x3")
        self.assertEqual(result[0]["name"], "Pull Shark")
        self.assertEqual(result[1]["tier"], "default")
        self.assertEqual(result[1]["label"], "")

    def test_ignores_non_card_markup(self) -> None:
        self.assertEqual(parse_achievements("<main><h1>Achievements</h1></main>"), [])


class RuleEvaluationTests(unittest.TestCase):
    def test_pull_shark_gold_gap_uses_live_tier_not_max_threshold(self) -> None:
        evaluation = evaluate_rule(
            RULE_BY_SLUG["pull-shark"],
            {"slug": "pull-shark", "tier": "silver", "label": "x3"},
            {"prs_authored_merged": 138},
        )
        self.assertTrue(evaluation["earned"])
        self.assertEqual(evaluation["target"], "Gold (x4) at 1,024")
        self.assertIn("886 to next checkpoint", evaluation["progress"])

    def test_default_badge_with_more_tiers_targets_bronze(self) -> None:
        evaluation = evaluate_rule(
            RULE_BY_SLUG["pair-extraordinaire"],
            {"slug": "pair-extraordinaire", "tier": "default", "label": ""},
            {},
        )
        self.assertIn("Bronze (x2) at 10", evaluation["target"])
        self.assertEqual(evaluation["progress"], "GitHub counter not exposed")

    def test_single_tier_badge_reports_top_tier(self) -> None:
        evaluation = evaluate_rule(
            RULE_BY_SLUG["yolo"],
            {"slug": "yolo", "tier": "default", "label": ""},
            {},
        )
        self.assertIn("Top visible tier", evaluation["target"])

    def test_unavailable_rule_has_no_target(self) -> None:
        evaluation = evaluate_rule(RULE_BY_SLUG["open-sourcerer"], None, {})
        self.assertEqual(evaluation["status"], "Not currently obtainable")
        self.assertEqual(evaluation["target"], "—")

    def test_sponsor_is_blocked_not_silently_targeted(self) -> None:
        evaluation = evaluate_rule(
            RULE_BY_SLUG["public-sponsor"],
            None,
            {"public_sponsorships": 0},
        )
        self.assertIn("Blocked", evaluation["status"])
        self.assertIn("1 to base checkpoint", evaluation["progress"])

    def test_galaxy_brain_reports_accepted_answer_gap(self) -> None:
        evaluation = evaluate_rule(
            RULE_BY_SLUG["galaxy-brain"],
            None,
            {"accepted_discussion_answers": 0},
        )
        self.assertEqual(evaluation["status"], "Not earned — route limited")
        self.assertEqual(evaluation["target"], "Default at 2")
        self.assertEqual(evaluation["progress"], "0 observed; 2 to base checkpoint")


class ParsingAndRenderingTests(unittest.TestCase):
    def test_pinned_repositories_preserve_order(self) -> None:
        self.assertEqual(
            parse_pinned_repos(PINNED_HTML),
            ["q-trust", "VoltHub-CSMS", "humoge7502"],
        )

    def test_pinned_repositories_include_known_forks(self) -> None:
        html = (
            '<div class="Box pinned-item-list-item d-flex width-full public fork">'
            '<a href="/humoge7502/stigmer">stigmer</a></div>'
        )
        self.assertEqual(parse_pinned_repos(html, {"stigmer", "q-trust"}), ["stigmer"])

    def test_pinned_repositories_drop_unknown_names(self) -> None:
        self.assertEqual(parse_pinned_repos(PINNED_HTML, {"q-trust"}), ["q-trust"])

    def test_markdown_cell_neutralizes_tables_and_links(self) -> None:
        rendered = md_cell("bug | [click](javascript:alert(1))\nsecond line")
        self.assertIn("\\|", rendered)
        self.assertIn("\\[click\\]", rendered)
        self.assertNotIn("\n", rendered)

    def test_marker_replacement_preserves_manual_sections(self) -> None:
        text = (
            "# Tracker\n\nManual notes.\n"
            "<!-- AUTOMATED:DISCOVERY_START -->\nold\n<!-- AUTOMATED:DISCOVERY_END -->\n"
            "Tail notes.\n"
        )
        rendered = replace_marker_block(text, "DISCOVERY", "new")
        self.assertIn("Manual notes.", rendered)
        self.assertIn("Tail notes.", rendered)
        self.assertIn("new", rendered)
        self.assertNotIn("old", rendered)

    def test_marker_replacement_fails_closed(self) -> None:
        with self.assertRaises(RuntimeError):
            replace_marker_block("no markers", "DISCOVERY", "new")


class DiscoveryScreeningTests(unittest.TestCase):
    OPEN_UNCLAIMED_ISSUE = {
        "state": "open",
        "assignee": None,
        "assignees": [],
        "comments": 0,
    }

    def test_accepts_untouched_open_issue_without_linked_pull_request(self) -> None:
        self.assertTrue(screen_open_issue(self.OPEN_UNCLAIMED_ISSUE, []))

    def test_rejects_issue_with_claim_or_maintainer_comment(self) -> None:
        issue = {**self.OPEN_UNCLAIMED_ISSUE, "comments": 1}
        self.assertFalse(screen_open_issue(issue, []))

    def test_rejects_assigned_or_closed_issue(self) -> None:
        assigned = {
            **self.OPEN_UNCLAIMED_ISSUE,
            "assignees": [{"login": "contributor"}],
        }
        closed = {**self.OPEN_UNCLAIMED_ISSUE, "state": "closed"}
        self.assertFalse(screen_open_issue(assigned, []))
        self.assertFalse(screen_open_issue(closed, []))

    def test_rejects_issue_with_open_linked_pull_request(self) -> None:
        timeline = [
            {
                "event": "cross-referenced",
                "source": {
                    "issue": {
                        "state": "open",
                        "pull_request": {"url": "https://api.github.com/repos/x/y/pulls/1"},
                    }
                },
            }
        ]
        self.assertTrue(has_open_linked_pull_request(timeline))
        self.assertFalse(screen_open_issue(self.OPEN_UNCLAIMED_ISSUE, timeline))

    def test_ignores_closed_pull_request_and_unrelated_reference(self) -> None:
        timeline = [
            {
                "event": "cross-referenced",
                "source": {
                    "issue": {
                        "state": "closed",
                        "pull_request": {"url": "https://api.github.com/repos/x/y/pulls/1"},
                    }
                },
            },
            {
                "event": "cross-referenced",
                "source": {"issue": {"state": "open"}},
            },
        ]
        self.assertFalse(has_open_linked_pull_request(timeline))
        self.assertTrue(screen_open_issue(self.OPEN_UNCLAIMED_ISSUE, timeline))


class ExclusionPolicyTests(unittest.TestCase):
    def test_search_queries_exclude_configured_accounts(self) -> None:
        for query in contribution_search_queries().values():
            for account in EXCLUDED_ACCOUNTS:
                self.assertIn(f"-user:{account}", query)

    def test_excluded_owner_is_recognized_case_insensitively(self) -> None:
        self.assertTrue(is_excluded_repository("dev25bansal-ops/OrbitDeck"))
        self.assertTrue(is_excluded_repository("DEV25BANSAL-OPS/another-repo"))
        self.assertFalse(is_excluded_repository("devbansal25ops/OrbitDeck"))
        self.assertFalse(is_excluded_repository("humoge7502/q-trust"))
        self.assertFalse(is_excluded_repository(""))

    def test_discovery_query_excludes_configured_accounts(self) -> None:
        query = build_discovery_query(
            'language:Python label:"good first issue"', "2026-11-13"
        )
        for account in EXCLUDED_ACCOUNTS:
            self.assertIn(f"-user:{account}", query)

    def test_contribution_totals_remove_excluded_accounts_and_breakdowns(self) -> None:
        collection = {
            "restrictedContributionsCount": 2,
            "totalCommitContributions": 10,
            "totalIssueContributions": 4,
            "totalPullRequestContributions": 5,
            "totalPullRequestReviewContributions": 3,
            "totalRepositoriesWithContributedCommits": 3,
            "totalRepositoriesWithContributedIssues": 2,
            "totalRepositoriesWithContributedPullRequests": 3,
            "totalRepositoriesWithContributedPullRequestReviews": 1,
            "contributionCalendar": {"totalContributions": 22},
            "commitContributionsByRepository": [
                {
                    "repository": {"nameWithOwner": "dev25bansal-ops/OrbitDeck"},
                    "contributions": {"totalCount": 4},
                },
                {
                    "repository": {"nameWithOwner": "humoge7502/q-trust"},
                    "contributions": {"totalCount": 6},
                },
            ],
            "issueContributionsByRepository": [
                {
                    "repository": {"nameWithOwner": "dev25bansal-ops/OrbitDeck"},
                    "contributions": {"totalCount": 2},
                },
                {
                    "repository": {"nameWithOwner": "humoge7502/q-trust"},
                    "contributions": {"totalCount": 2},
                },
            ],
            "pullRequestContributionsByRepository": [
                {
                    "repository": {"nameWithOwner": "dev25bansal-ops/OrbitDeck"},
                    "contributions": {"totalCount": 5},
                },
            ],
            "pullRequestReviewContributionsByRepository": [],
        }
        adjusted = adjust_contribution_totals(collection)
        self.assertEqual(adjusted["totalCommitContributions"], 6)
        self.assertEqual(adjusted["totalIssueContributions"], 2)
        self.assertEqual(adjusted["totalPullRequestContributions"], 0)
        self.assertEqual(adjusted["totalPullRequestReviewContributions"], 3)
        self.assertEqual(adjusted["totalRepositoriesWithContributedCommits"], 2)
        self.assertEqual(adjusted["totalRepositoriesWithContributedIssues"], 1)
        self.assertEqual(adjusted["totalRepositoriesWithContributedPullRequests"], 2)
        self.assertEqual(
            adjusted["totalRepositoriesWithContributedPullRequestReviews"], 1
        )
        self.assertEqual(adjusted["total_contributions"], 11)
        self.assertEqual(adjusted["excluded_contributions_removed"], 11)
        for field in (
            "commitContributionsByRepository",
            "issueContributionsByRepository",
            "pullRequestContributionsByRepository",
            "pullRequestReviewContributionsByRepository",
        ):
            self.assertNotIn(field, adjusted)
        self.assertNotIn("OrbitDeck", str(adjusted))


class WorkflowIntegrityTests(unittest.TestCase):
    WORKFLOWS = (
        "daily-github-audit.yml",
        "weekly-achievement-audit.yml",
        "weekly-opensource-discovery.yml",
        "monthly-profile-review.yml",
    )

    def test_scheduled_workflows_share_lock_and_resync_before_audit(self) -> None:
        root = Path(__file__).resolve().parents[2]
        for name in self.WORKFLOWS:
            with self.subTest(workflow=name):
                text = (root / ".github" / "workflows" / name).read_text(
                    encoding="utf-8"
                )
                data = yaml.safe_load(text)
                self.assertEqual(
                    data["concurrency"]["group"],
                    "github-growth-agent",
                    "all write-capable audits must share one lock",
                )
                self.assertFalse(data["concurrency"]["cancel-in-progress"])
                self.assertIn(
                    "git pull --rebase --autostash origin main",
                    text,
                )
                # It must happen before the generated state is committed.
                self.assertLess(
                    text.index("git pull --rebase --autostash origin main"),
                    text.index("python3 automation/github_growth.py"),
                )

    def test_owner_animated_readme_is_preserved(self) -> None:
        root = Path(__file__).resolve().parents[2]
        readme = (root / "README.md").read_text(encoding="utf-8")
        for marker in (
            "KRISHNA PURI · GTA VICE-CITY PROFILE README",
            "assets/banner.svg",
            "SNAKE CAM",
            "output/github-contribution-grid-snake-dark.svg",
            "JOIN THE CREW",
            "assets/footer-mission.svg",
        ):
            self.assertIn(marker, readme)
        for name in self.WORKFLOWS:
            workflow = (root / ".github" / "workflows" / name).read_text(
                encoding="utf-8"
            )
            self.assertNotIn("git add README.md", workflow)


if __name__ == "__main__":
    unittest.main()
