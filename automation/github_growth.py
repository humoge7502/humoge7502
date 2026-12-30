#!/usr/bin/env python3
"""Scheduled GitHub growth audits for @humoge7502.

The automation is deliberately read-only toward other repositories. It may
refresh its own trackers and state in the profile repository, but it never
opens PRs, comments, merges, sponsors, or changes repository visibility.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, quote
from urllib.request import Request, urlopen

from achievement_rules import (
    ACHIEVEMENT_RULES,
    OFFICIAL_DOCS_URL,
    AchievementRule,
)


LOGIN = "humoge7502"
API_ROOT = "https://api.github.com"
PROFILE_URL = f"https://github.com/{LOGIN}"
ACHIEVEMENTS_URL = f"{PROFILE_URL}?tab=achievements"
ROOT = Path(__file__).resolve().parents[1]
STATE_DIR = ROOT / "automation" / "state"
IST = timezone(timedelta(hours=5, minutes=30))
JSON_ACCEPT = "application/vnd.github+json"
USER_AGENT = "humoge7502-profile-automation"
FAILED_CONCLUSIONS = {"failure", "timed_out", "startup_failure"}
# Accounts whose repositories are excluded from tracked contribution counts,
# contribution audits, open-work audits, and opportunity discovery at the
# owner's request. Never target these accounts for new contributions.
EXCLUDED_ACCOUNTS = ("dev25bansal-ops",)
_EXCLUDED_ACCOUNTS_LOWER = frozenset(account.lower() for account in EXCLUDED_ACCOUNTS)
CONTRIBUTION_BREAKDOWN_FIELDS = {
    "totalCommitContributions": "commitContributionsByRepository",
    "totalIssueContributions": "issueContributionsByRepository",
    "totalPullRequestContributions": "pullRequestContributionsByRepository",
    "totalPullRequestReviewContributions": "pullRequestReviewContributionsByRepository",
}
CONTRIBUTION_REPOSITORY_COUNT_FIELDS = {
    "totalRepositoriesWithContributedCommits": "commitContributionsByRepository",
    "totalRepositoriesWithContributedIssues": "issueContributionsByRepository",
    "totalRepositoriesWithContributedPullRequests": "pullRequestContributionsByRepository",
    "totalRepositoriesWithContributedPullRequestReviews": (
        "pullRequestReviewContributionsByRepository"
    ),
}


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso_z(value: datetime) -> str:
    return value.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace(
        "+00:00", "Z"
    )


def excluded_search_qualifiers() -> str:
    """GitHub search qualifiers that omit excluded account-owned repositories."""
    return " ".join(f"-user:{account}" for account in EXCLUDED_ACCOUNTS)


def is_excluded_repository(full_name: str) -> bool:
    owner = full_name.split("/", 1)[0].strip().lower()
    return owner in _EXCLUDED_ACCOUNTS_LOWER


def short_date(value: str | None) -> str:
    if not value:
        return "—"
    try:
        return iso_z(datetime.fromisoformat(value.replace("Z", "+00:00")))[:10]
    except ValueError:
        return str(value)[:10]


def md_cell(value: Any, limit: int = 280) -> str:
    text = " ".join(str(value if value is not None else "—").split())
    text = text.replace("|", "\\|").replace("[", "\\[").replace("]", "\\]")
    if len(text) > limit:
        text = text[: limit - 1].rstrip() + "…"
    return text


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.rstrip() + "\n", encoding="utf-8")


def write_json(name: str, value: Any) -> None:
    path = STATE_DIR / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def load_json(name: str) -> dict[str, Any] | None:
    path = STATE_DIR / name
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def get_token() -> str | None:
    for variable in (
        "GROWTH_AUDIT_TOKEN",
        "GH_AUDIT_TOKEN",
        "GITHUB_TOKEN",
        "GH_TOKEN",
    ):
        value = os.getenv(variable)
        if value:
            return value
    try:
        proc = subprocess.run(
            ["gh", "auth", "token"],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        return proc.stdout.strip() or None
    except (OSError, subprocess.TimeoutExpired):
        return None


class GitHubError(RuntimeError):
    def __init__(self, status: int, path: str, detail: str):
        super().__init__(f"GitHub API {status} for {path}: {detail[:300]}")
        self.status = status
        self.path = path


class GitHubAPI:
    def __init__(self, token: str | None = None):
        self.token = token if token is not None else get_token()
        self.requests_made = 0

    def _open(
        self,
        method: str,
        url: str,
        *,
        body: bytes | None = None,
        accept: str = JSON_ACCEPT,
        allow_not_found: bool = False,
    ) -> tuple[int, dict[str, str], bytes]:
        headers = {
            "Accept": accept,
            "User-Agent": USER_AGENT,
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        if body is not None:
            headers["Content-Type"] = "application/json"

        for attempt in range(2):
            request = Request(url, data=body, headers=headers, method=method)
            try:
                with urlopen(request, timeout=40) as response:
                    self.requests_made += 1
                    return (
                        response.status,
                        dict(response.headers.items()),
                        response.read(),
                    )
            except HTTPError as exc:
                self.requests_made += 1
                raw = exc.read()
                if exc.code == 404 and allow_not_found:
                    return 404, dict(exc.headers.items()), raw
                remaining = exc.headers.get("X-RateLimit-Remaining")
                retry_after = exc.headers.get("Retry-After")
                if attempt == 0 and (exc.code == 429 or (exc.code == 403 and remaining == "0")):
                    try:
                        delay = int(retry_after or "10")
                    except ValueError:
                        delay = 10
                    time.sleep(max(1, min(delay, 60)))
                    continue
                raise GitHubError(exc.code, url, raw.decode("utf-8", "replace")) from exc
            except URLError as exc:
                if attempt == 0:
                    time.sleep(2)
                    continue
                raise RuntimeError(f"Network error for {url}: {exc.reason}") from exc
        raise RuntimeError(f"Request failed after retry: {url}")

    def request_json(
        self,
        method: str,
        path: str,
        *,
        data: dict[str, Any] | None = None,
        accept: str = JSON_ACCEPT,
        allow_not_found: bool = False,
    ) -> Any:
        url = path if path.startswith("http") else API_ROOT + path
        body = json.dumps(data).encode("utf-8") if data is not None else None
        status, _, raw = self._open(
            method,
            url,
            body=body,
            accept=accept,
            allow_not_found=allow_not_found,
        )
        if status == 404 and allow_not_found:
            return None
        return json.loads(raw.decode("utf-8")) if raw else None

    def request_text(
        self,
        path: str,
        *,
        accept: str = "application/vnd.github.raw",
        allow_not_found: bool = False,
    ) -> str | None:
        url = path if path.startswith("http") else API_ROOT + path
        status, _, raw = self._open(
            "GET",
            url,
            accept=accept,
            allow_not_found=allow_not_found,
        )
        if status == 404 and allow_not_found:
            return None
        return raw.decode("utf-8", "replace")

    def paginate(
        self,
        path: str,
        params: dict[str, Any] | None = None,
        *,
        max_pages: int = 10,
    ) -> list[Any]:
        query = {"per_page": 100, **(params or {})}
        separator = "&" if "?" in path else "?"
        items: list[Any] = []
        for page in range(1, max_pages + 1):
            page_query = urlencode({**query, "page": page})
            data = self.request_json("GET", f"{path}{separator}{page_query}")
            if not isinstance(data, list):
                raise RuntimeError(f"Expected a list from {path}, got {type(data).__name__}")
            items.extend(data)
            if len(data) < int(query["per_page"]):
                break
        return items

    def search_issues(
        self,
        query: str,
        *,
        per_page: int = 100,
        sort: str = "updated",
        order: str = "desc",
    ) -> dict[str, Any]:
        params = urlencode(
            {"q": query, "per_page": per_page, "sort": sort, "order": order}
        )
        result = self.request_json("GET", f"/search/issues?{params}")
        if not isinstance(result, dict):
            raise RuntimeError("Unexpected search response")
        return result

    def search_count(self, query: str) -> int:
        return int(self.search_issues(query, per_page=1).get("total_count", 0))

    def graphql(self, query: str, variables: dict[str, Any] | None = None) -> Any:
        result = self.request_json(
            "POST",
            "/graphql",
            data={"query": query, "variables": variables or {}},
        )
        if result.get("errors"):
            raise RuntimeError("GraphQL errors: " + json.dumps(result["errors"])[:600])
        return result.get("data", {})


def fetch_html(url: str) -> str:
    request = Request(
        url,
        headers={
            "Accept": "text/html",
            "Cache-Control": "no-cache",
            "User-Agent": USER_AGENT,
        },
    )
    with urlopen(request, timeout=40) as response:
        return response.read().decode("utf-8", "replace")


def parse_achievements(html: str) -> list[dict[str, str]]:
    """Parse the public achievement cards without relying on a CSS library."""
    found: list[dict[str, str]] = []
    pattern = re.compile(
        r'<details\b[^>]*data-achievement-slug="([^"]+)"[^>]*>(.*?)</details>',
        re.S,
    )
    for match in pattern.finditer(html):
        slug, block = match.group(1), match.group(2)
        name_match = re.search(r'alt="Achievement: ([^"]+)"', block)
        image_match = re.search(r'<img[^>]+src="([^"]+)"', block)
        tier_match = re.search(r"achievement-tier-label--([a-z0-9-]+)", block)
        label_match = re.search(
            r'<span[^>]*class="[^"]*achievement-tier-label[^"]*"[^>]*>([^<]+)</span>',
            block,
        )
        tier = tier_match.group(1) if tier_match else "default"
        found.append(
            {
                "slug": slug,
                "name": name_match.group(1) if name_match else slug.replace("-", " ").title(),
                "tier": tier,
                "label": label_match.group(1).strip() if label_match else "",
                "asset_url": image_match.group(1) if image_match else "",
            }
        )
    return found


def parse_pinned_repos(html: str, known_names: set[str] | None = None) -> list[str]:
    pinned: list[str] = []
    parts = re.split(
        r'(?=<div\s+class="Box pinned-item-list-item)',
        html,
    )
    for part in parts[1:]:
        match = re.search(
            rf'href="/{re.escape(LOGIN)}/([^"/?#]+)"',
            part[:4000],
        )
        if not match:
            continue
        name = match.group(1)
        if known_names is not None and name not in known_names:
            continue
        if name not in pinned:
            pinned.append(name)
    return pinned


def authenticated_login(api: GitHubAPI) -> str | None:
    try:
        user = api.request_json("GET", "/user")
    except GitHubError as exc:
        if exc.status in (401, 403, 404):
            return None
        raise
    return user.get("login") if isinstance(user, dict) else None


def collect_repositories(api: GitHubAPI, scope: str) -> list[dict[str, Any]]:
    if scope == "owner":
        path = "/user/repos"
        params = {"affiliation": "owner", "sort": "updated", "direction": "desc"}
    else:
        path = f"/users/{LOGIN}/repos"
        params = {"type": "owner", "sort": "updated", "direction": "desc"}
    raw_repos = api.paginate(path, params)
    repos: list[dict[str, Any]] = []
    seen: set[str] = set()
    for repo in raw_repos:
        if not isinstance(repo, dict) or repo.get("owner", {}).get("login") != LOGIN:
            continue
        full_name = repo.get("full_name")
        if not full_name or full_name in seen:
            continue
        seen.add(full_name)
        repos.append(
            {
                "full_name": full_name,
                "name": repo.get("name"),
                "private": bool(repo.get("private")),
                "fork": bool(repo.get("fork")),
                "archived": bool(repo.get("archived")),
                "disabled": bool(repo.get("disabled")),
                "description": repo.get("description") or "",
                "html_url": repo.get("html_url"),
                "homepage": repo.get("homepage") or "",
                "language": repo.get("language"),
                "topics": repo.get("topics") or [],
                "stars": int(repo.get("stargazers_count") or 0),
                "forks": int(repo.get("forks_count") or 0),
                "open_issues": int(repo.get("open_issues_count") or 0),
                "license": (repo.get("license") or {}).get("spdx_id"),
                "default_branch": repo.get("default_branch") or "main",
                "has_discussions": bool(repo.get("has_discussions")),
                "pushed_at": repo.get("pushed_at"),
                "updated_at": repo.get("updated_at"),
                "created_at": repo.get("created_at"),
                "size_kib": int(repo.get("size") or 0),
            }
        )
    return sorted(repos, key=lambda item: item.get("pushed_at") or "", reverse=True)


def contribution_search_queries() -> dict[str, str]:
    exclusion = excluded_search_qualifiers()
    queries = {
        "prs_authored_all": f"author:{LOGIN} is:pr",
        "prs_authored_open": f"author:{LOGIN} is:pr is:open",
        "prs_authored_merged": f"author:{LOGIN} is:pr is:merged",
        "prs_authored_closed_unmerged": f"author:{LOGIN} is:pr is:closed is:unmerged",
        "issues_authored_all": f"author:{LOGIN} is:issue",
        "issues_authored_open": f"author:{LOGIN} is:issue is:open",
        "prs_reviewed_by": f"reviewed-by:{LOGIN} is:pr",
        "review_requested_open": f"review-requested:{LOGIN} is:pr is:open",
        "assigned_open_issues": f"assignee:{LOGIN} is:issue is:open",
    }
    return {
        name: f"{query} {exclusion}".strip() for name, query in queries.items()
    }


def search_counts(api: GitHubAPI) -> dict[str, int]:
    return {
        name: api.search_count(query)
        for name, query in contribution_search_queries().items()
    }


def adjust_contribution_totals(collection: dict[str, Any]) -> dict[str, Any]:
    """Subtract excluded-account contributions and drop per-repository details."""
    result = dict(collection)
    removed_by_field: dict[str, int] = {}
    excluded_repos_by_field: dict[str, int] = {}
    for field in set(CONTRIBUTION_BREAKDOWN_FIELDS.values()):
        removed = 0
        repos: set[str] = set()
        for item in result.get(field) or []:
            if not isinstance(item, dict):
                continue
            repo = (item.get("repository") or {}).get("nameWithOwner") or ""
            if not is_excluded_repository(repo):
                continue
            contributions = item.get("contributions") or {}
            removed += int(contributions.get("totalCount") or 0)
            repos.add(repo.lower())
        removed_by_field[field] = removed
        excluded_repos_by_field[field] = len(repos)
    for total_field, field in CONTRIBUTION_BREAKDOWN_FIELDS.items():
        if total_field in result:
            result[total_field] = max(
                0, int(result.get(total_field) or 0) - removed_by_field[field]
            )
    for count_field, field in CONTRIBUTION_REPOSITORY_COUNT_FIELDS.items():
        if count_field in result:
            result[count_field] = max(
                0,
                int(result.get(count_field) or 0) - excluded_repos_by_field[field],
            )
    calendar = result.pop("contributionCalendar", {}) or {}
    removed_total = sum(removed_by_field.values())
    if calendar.get("totalContributions") is not None:
        result["total_contributions"] = max(
            0, int(calendar["totalContributions"]) - removed_total
        )
    result["excluded_contributions_removed"] = removed_total
    for field in set(CONTRIBUTION_BREAKDOWN_FIELDS.values()):
        result.pop(field, None)
    return result


def contribution_metrics(api: GitHubAPI, scope: str) -> dict[str, Any]:
    breakdown = """
          commitContributionsByRepository(maxRepositories: 100) {
            repository { nameWithOwner }
            contributions { totalCount }
          }
          issueContributionsByRepository(maxRepositories: 100) {
            repository { nameWithOwner }
            contributions { totalCount }
          }
          pullRequestContributionsByRepository(maxRepositories: 100) {
            repository { nameWithOwner }
            contributions { totalCount }
          }
          pullRequestReviewContributionsByRepository(maxRepositories: 100) {
            repository { nameWithOwner }
            contributions { totalCount }
          }
    """
    target = f"""
          contributionsCollection {{
            startedAt endedAt restrictedContributionsCount
            totalCommitContributions totalIssueContributions
            totalPullRequestContributions totalPullRequestReviewContributions
            totalRepositoriesWithContributedCommits
            totalRepositoriesWithContributedIssues
            totalRepositoriesWithContributedPullRequests
            totalRepositoriesWithContributedPullRequestReviews
            contributionCalendar {{ totalContributions }}
            {breakdown}
          }}
    """
    if scope == "owner":
        query = "query { viewer { " + target + " } }"
    else:
        query = f'query {{ user(login: "{LOGIN}") {{ {target} }} }}'
    try:
        data = api.graphql(query)
        node = data.get("viewer") or data.get("user") or {}
        collection = node.get("contributionsCollection") or {}
        return adjust_contribution_totals(collection)
    except (RuntimeError, GitHubError):
        return {}


def sponsorship_metrics(api: GitHubAPI, scope: str) -> dict[str, int]:
    node = "viewer" if scope == "owner" else f'user(login: "{LOGIN}")'
    query = (
        "{ "
        + node
        + " { sponsorshipsAsSponsor(first: 1) { totalCount } } }"
    )
    try:
        data = api.graphql(query)
        selected = data.get("viewer") or data.get("user") or {}
        return {
            "public_sponsorships": int(
                (selected.get("sponsorshipsAsSponsor") or {}).get("totalCount", 0)
            )
        }
    except (RuntimeError, GitHubError):
        return {"public_sponsorships": None}


def accepted_discussion_metrics(api: GitHubAPI) -> dict[str, int]:
    query = (
        '{ search(query: "answered-by:'
        + LOGIN
        + '", type: DISCUSSION, first: 1) { discussionCount } }'
    )
    try:
        data = api.graphql(query)
        return {
            "accepted_discussion_answers": int(
                (data.get("search") or {}).get("discussionCount", 0)
            )
        }
    except (RuntimeError, GitHubError):
        return {"accepted_discussion_answers": None}


def collect_achievements() -> dict[str, Any]:
    html = fetch_html(ACHIEVEMENTS_URL)
    earned = parse_achievements(html)
    return {
        "page_url": ACHIEVEMENTS_URL,
        "checked_at": iso_z(utc_now()),
        "earned": earned,
    }


def collect_core(api: GitHubAPI) -> dict[str, Any]:
    login = authenticated_login(api)
    scope = "owner" if login == LOGIN else "public"
    profile = api.request_json("GET", f"/users/{LOGIN}")
    accessible_repos = collect_repositories(api, scope)
    # This automation writes into a public profile repository. Private
    # repository metadata must stay in a local audit and never enter committed
    # state, artifacts, logs, or generated reports.
    repos = [repo for repo in accessible_repos if not repo["private"]]
    counts = search_counts(api)
    contributions = contribution_metrics(api, scope)
    sponsorships = sponsorship_metrics(api, scope)
    discussions = accepted_discussion_metrics(api)
    achievements = collect_achievements()
    stars_by_repo = [repo["stars"] for repo in repos] or [0]
    metrics = {
        **counts,
        **sponsorships,
        **discussions,
        "public_repos": len(repos),
        "total_stars": sum(repo["stars"] for repo in repos),
        "max_repo_stars": max(stars_by_repo),
        "total_forks": sum(repo["forks"] for repo in repos),
        "contributions": contributions,
    }
    return {
        "schema_version": 1,
        "account": LOGIN,
        "checked_at": iso_z(utc_now()),
        "scope": scope,
        "authenticated_as": login,
        "profile": {
            key: profile.get(key)
            for key in (
                "login",
                "name",
                "bio",
                "company",
                "location",
                "blog",
                "twitter_username",
                "hireable",
                "followers",
                "following",
                "public_repos",
                "public_gists",
                "created_at",
                "updated_at",
            )
        },
        "repositories": repos,
        "metrics": metrics,
        "achievements": achievements,
    }


def search_open_work(api: GitHubAPI) -> dict[str, Any]:
    exclusion = excluded_search_qualifiers()
    definitions = {
        "authored_open_prs": f"author:{LOGIN} is:pr is:open {exclusion}",
        "review_requested_prs": f"review-requested:{LOGIN} is:pr is:open {exclusion}",
        "assigned_open_issues": f"assignee:{LOGIN} is:issue is:open {exclusion}",
    }
    output: dict[str, Any] = {}
    for name, query in definitions.items():
        result = api.search_issues(query, per_page=100, sort="updated", order="desc")
        output[name] = {
            "total_count": result.get("total_count", 0),
            "items": [
                {
                    "number": item.get("number"),
                    "title": item.get("title"),
                    "url": item.get("html_url"),
                    "repository": item.get("repository_url", "").split("/repos/")[-1],
                    "author": (item.get("user") or {}).get("login"),
                    "updated_at": item.get("updated_at"),
                    "labels": [
                        label.get("name") for label in item.get("labels", []) if isinstance(label, dict)
                    ],
                }
                for item in result.get("items", [])
            ],
        }
    return output


def latest_failing_workflows(
    api: GitHubAPI, repositories: Iterable[dict[str, Any]]
) -> tuple[list[dict[str, Any]], list[str]]:
    failures: list[dict[str, Any]] = []
    skipped: list[str] = []
    for repo in repositories:
        if repo.get("archived") or repo.get("disabled"):
            continue
        branch = quote(str(repo.get("default_branch") or "main"), safe="")
        path = f"/repos/{repo['full_name']}/actions/runs?branch={branch}&per_page=30"
        try:
            data = api.request_json("GET", path, allow_not_found=True)
        except GitHubError as exc:
            skipped.append(f"{repo['full_name']}: {exc.status}")
            continue
        if not data:
            continue
        latest_by_workflow: dict[str, dict[str, Any]] = {}
        for run in data.get("workflow_runs", []):
            if run.get("status") != "completed":
                continue
            key = str(run.get("workflow_id") or run.get("name"))
            latest_by_workflow.setdefault(key, run)
        for run in latest_by_workflow.values():
            if run.get("conclusion") in FAILED_CONCLUSIONS:
                failures.append(
                    {
                        "repository": repo["full_name"],
                        "workflow": run.get("name"),
                        "branch": run.get("head_branch"),
                        "conclusion": run.get("conclusion"),
                        "url": run.get("html_url"),
                        "updated_at": run.get("updated_at"),
                    }
                )
    return failures, skipped


def append_log(job: str, outcome: str, summary: str) -> None:
    path = STATE_DIR / "automation-log.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    existing: list[dict[str, Any]] = []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                existing.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    now = utc_now()
    existing.append(
        {
            "timestamp": iso_z(now),
            "ist": now.astimezone(IST).strftime("%Y-%m-%d %H:%M"),
            "job": job,
            "outcome": outcome,
            "summary": summary,
        }
    )
    existing = existing[-300:]
    path.write_text(
        "\n".join(json.dumps(entry, ensure_ascii=False) for entry in existing) + "\n",
        encoding="utf-8",
    )
    render_automation_log(existing)


def render_automation_log(entries: list[dict[str, Any]]) -> None:
    lines = [
        "# Automation Log",
        "",
        "Generated by `automation/github_growth.py`. Times are UTC and IST (Asia/Kolkata).",
        "This log records scheduled read-only audits; it is not evidence that an external",
        "contribution or a GitHub award exists.",
        "",
        "| UTC | IST | Job | Outcome | Summary |",
        "| --- | --- | --- | --- | --- |",
    ]
    for entry in reversed(entries[-120:]):
        lines.append(
            "| {utc} | {ist} | {job} | {outcome} | {summary} |".format(
                utc=md_cell(entry.get("timestamp")),
                ist=md_cell(entry.get("ist")),
                job=md_cell(entry.get("job")),
                outcome=md_cell(entry.get("outcome")),
                summary=md_cell(entry.get("summary"), 800),
            )
        )
    write_text(ROOT / "AUTOMATION_LOG.md", "\n".join(lines))


def evaluate_rule(
    rule: AchievementRule,
    earned: dict[str, str] | None,
    metrics: dict[str, Any],
) -> dict[str, Any]:
    value = metrics.get(rule.metric) if rule.metric else None
    if earned:
        tier_key = earned.get("tier") or "default"
        tier_index = next(
            (index for index, tier in enumerate(rule.tiers) if tier.key == tier_key),
            0,
        )
        tier = rule.tiers[tier_index] if rule.tiers else None
        next_tier = (
            rule.tiers[tier_index + 1]
            if rule.tiers and tier_index + 1 < len(rule.tiers)
            else None
        )
        label = earned.get("label") or (tier.multiplier if tier else "")
        status = "Earned — " + (tier.label if tier else "Verified")
        if label:
            status += f" ({label})"
        target = (
            f"{next_tier.label} ({next_tier.multiplier}) at {next_tier.threshold:,}"
            if next_tier
            else ("Top visible tier reached" if rule.tiers else "Verified")
        )
        if value is not None and next_tier:
            progress = (
                f"{int(value):,} observed; "
                f"{max(0, next_tier.threshold - int(value)):,} to next checkpoint"
            )
        elif value is not None:
            progress = f"{int(value):,} observed"
        else:
            progress = "GitHub counter not exposed"
        return {
            "status": status,
            "target": target,
            "progress": progress,
            "earned": True,
            "next_tier": next_tier,
            "value": value,
        }

    first_tier = rule.tiers[0] if rule.tiers else None
    if rule.availability == "active":
        if rule.slug == "public-sponsor":
            status = "Blocked — spending authorization required"
        else:
            status = "Not earned"
        target = (
            f"{first_tier.label} ({first_tier.multiplier}) at {first_tier.threshold:,}"
            if first_tier and first_tier.multiplier
            else (f"{first_tier.label} at {first_tier.threshold:,}" if first_tier else "—")
        )
        if value is not None and first_tier:
            progress = (
                f"{int(value):,} observed; "
                f"{max(0, first_tier.threshold - int(value)):,} to base checkpoint"
            )
        else:
            progress = "GitHub counter not exposed"
    elif rule.availability == "limited":
        status = (
            "Not earned — route limited"
            if rule.slug == "galaxy-brain"
            else "External route unverified"
        )
        target = (
            f"{first_tier.label} at {first_tier.threshold:,}" if first_tier else "—"
        )
        if value is not None and first_tier:
            progress = (
                f"{int(value):,} observed; "
                f"{max(0, first_tier.threshold - int(value)):,} to base checkpoint"
            )
        else:
            progress = "No verified qualifying activity"
    elif rule.availability == "unavailable":
        status = "Not currently obtainable"
        target = "—"
        progress = "Experimental; disabled after an accidental March 2026 rollout"
    elif rule.availability == "retired":
        status = "Retired"
        target = "—"
        progress = "Legacy campaign; not awardable to new accounts"
    else:
        status = "Staff-only"
        target = "—"
        progress = "Not available to external accounts"
    return {
        "status": status,
        "target": target,
        "progress": progress,
        "earned": False,
        "next_tier": first_tier if rule.availability in ("active", "limited") else None,
        "value": value,
    }


def render_achievement_tracker(snapshot: dict[str, Any]) -> None:
    earned_list = snapshot["achievements"]["earned"]
    earned_by_slug = {item["slug"]: item for item in earned_list}
    metrics = snapshot.get("metrics", {})
    checked = snapshot.get("checked_at", "")
    scope = snapshot.get("scope", "public")
    scope_note = (
        "Owner-authenticated audit; restricted contribution totals may be included, "
        "but only public repository metadata is persisted in this public repository."
        if scope == "owner"
        else "Public-data audit through the GitHub token available to GitHub Actions; private repositories and restricted contributions may be excluded."
    )
    lines = [
        "# Achievement Tracker",
        "",
        f"> Last verified: `{checked}` · Account: [@{LOGIN}]({PROFILE_URL}) · Scope: {scope_note}",
        ">",
        "> GitHub awards achievements automatically and intentionally does not publish complete",
        f"> eligibility criteria. The live page is authoritative: [achievements]({ACHIEVEMENTS_URL}).",
        f"> See GitHub's [official profile reference]({OFFICIAL_DOCS_URL}).",
        "",
        "## Verified badges",
        "",
        "The badges below were read from the public achievements page during this audit.",
        "",
        "| Badge | Tier shown | Evidence |",
        "| --- | --- | --- |",
    ]
    if earned_list:
        for item in earned_list:
            tier = item.get("tier", "default")
            label = item.get("label", "")
            tier_text = tier.title() + (f" ({label})" if label else "")
            lines.append(
                f"| {md_cell(item.get('name'))} | {md_cell(tier_text)} | "
                f"[profile badge]({PROFILE_URL}?achievement={quote(item['slug'])}&tab=achievements) |"
            )
    else:
        lines.append("| None visible | — | Re-check after GitHub finishes propagating awards |")

    lines.extend(
        [
            "",
            "## Landscape and verified gaps",
            "",
            "Observed counts are proxies, not GitHub's internal achievement counters. Numeric",
            "tier checkpoints are community-observed unless GitHub's badge detail page states",
            "otherwise; treat them as planning checkpoints, never as a contract.",
            "Owner-excluded accounts are omitted from observed counts and discovery results.",
            "",
            "| Achievement | Availability | Status | Next target | Observed progress / gap |",
            "| --- | --- | --- | --- | --- |",
        ]
    )
    for rule in ACHIEVEMENT_RULES:
        evaluation = evaluate_rule(rule, earned_by_slug.get(rule.slug), metrics)
        availability = {
            "active": "Available",
            "limited": "Limited / unclear",
            "unavailable": "Not currently available",
            "retired": "Retired",
            "staff": "GitHub staff only",
        }[rule.availability]
        lines.append(
            "| {name} | {availability} | {status} | {target} | {progress} |".format(
                name=md_cell(rule.name),
                availability=md_cell(availability),
                status=md_cell(evaluation["status"]),
                target=md_cell(evaluation["target"]),
                progress=md_cell(evaluation["progress"]),
            )
        )

    lines.extend(
        [
            "",
            "## Next legitimate priorities",
            "",
            "1. **Pull Shark:** current Silver tier is verified. Gold is a very large checkpoint;",
            "   the only acceptable route is sustained, real external contribution. Never inflate",
            "   the count with filler, duplicate, or unreviewed pull requests.",
            "2. **Starstruck:** improve the usefulness and discoverability of q-trust. Stars must",
            "   come from people who independently find the work valuable.",
            "3. **Galaxy Brain:** find genuine unanswered repository Q&A threads and give",
            "   primary-source-verified answers. GitHub Community Discussions no longer award",
            "   this badge. Acceptance is controlled by the asker or maintainer.",
            "4. **Pair Extraordinaire:** only a real human pairing session with accurate",
            "   `Co-authored-by` attribution can advance this. AI trailers do not count.",
            "5. **Public Sponsor:** intentionally blocked. Do not spend money without explicit",
            "   owner authorization.",
            "",
            "## Rules and caveats",
            "",
        ]
    )
    for rule in ACHIEVEMENT_RULES:
        note = rule.note or rule.criterion
        lines.append(f"- **{rule.name}** — {note} _{rule.next_action}_")

    lines.extend(
        [
            "",
            "## Source boundaries",
            "",
            f"- Official documentation: [Profile reference — Earning Achievements]({OFFICIAL_DOCS_URL}).",
            "- Profile page HTML is the source of truth for earned badges; the REST and GraphQL",
            "  APIs do not expose achievement counters.",
            "- Retired badges are documented for completeness, not treated as obtainable.",
            "- This tracker never claims a badge before it appears on the live profile.",
            "",
            "_Generated by `automation/github_growth.py weekly-achievements`; edit the rules file,_",
            "_not this generated report, when GitHub changes the landscape._",
        ]
    )
    write_text(ROOT / "ACHIEVEMENT_TRACKER.md", "\n".join(lines))


def run_daily(api: GitHubAPI) -> None:
    snapshot = load_json("snapshot.json") or collect_core(api)
    if not (STATE_DIR / "snapshot.json").exists():
        write_json("snapshot.json", snapshot)
    work = search_open_work(api)
    failures, skipped = latest_failing_workflows(api, snapshot.get("repositories", []))
    daily = {
        "schema_version": 1,
        "checked_at": iso_z(utc_now()),
        "account": LOGIN,
        "scope": snapshot.get("scope", "public"),
        "open_work": work,
        "failing_workflows": failures,
        "skipped_repository_checks": skipped,
    }
    write_json("daily.json", daily)
    summary = (
        f"{work['authored_open_prs']['total_count']} open authored PRs; "
        f"{work['review_requested_prs']['total_count']} review requests; "
        f"{work['assigned_open_issues']['total_count']} assigned issues; "
        f"{len(failures)} failing latest default-branch workflow(s)."
    )
    append_log("Daily audit", "ok", summary)
    print(summary)


def run_weekly_achievements(api: GitHubAPI) -> None:
    previous = load_json("snapshot.json") or {}
    snapshot = collect_core(api)
    write_json("snapshot.json", snapshot)
    render_achievement_tracker(snapshot)
    before = {
        item.get("slug"): item.get("tier")
        for item in (previous.get("achievements") or {}).get("earned", [])
    }
    after = {item["slug"]: item.get("tier") for item in snapshot["achievements"]["earned"]}
    added = sorted(set(after) - set(before))
    changed = sorted(slug for slug in set(before) & set(after) if before[slug] != after[slug])
    if added:
        summary = f"New visible badge(s): {', '.join(added)}. Verified {len(after)} badge(s)."
    elif changed:
        summary = f"Tier change detected: {', '.join(changed)}. Verified {len(after)} badge(s)."
    else:
        summary = (
            f"Verified {len(after)} visible badges; no award change. "
            f"{snapshot['metrics'].get('prs_authored_merged', 0)} merged authored PRs observed; "
            f"best repository has {snapshot['metrics'].get('max_repo_stars', 0)} star(s)."
        )
    append_log("Weekly achievement audit", "ok", summary)
    print(summary)


DISCOVERY_QUERIES = (
    ("Python good first issue", 'language:Python label:"good first issue"'),
    ("TypeScript good first issue", 'language:TypeScript label:"good first issue"'),
    ("JavaScript good first issue", 'language:JavaScript label:"good first issue"'),
    ("Python help wanted", 'language:Python label:"help wanted"'),
    ("TypeScript help wanted", 'language:TypeScript label:"help wanted"'),
    (
        "AI / developer tooling",
        'label:"help wanted" ("LLM" OR "AI" OR "developer tooling") in:title,body',
    ),
)


def has_open_linked_pull_request(timeline: Iterable[dict[str, Any]]) -> bool:
    """Return whether the issue timeline contains an open pull request."""
    for event in timeline:
        if not isinstance(event, dict) or event.get("event") != "cross-referenced":
            continue
        source_issue = (event.get("source") or {}).get("issue") or {}
        if source_issue.get("pull_request") and source_issue.get("state") == "open":
            return True
    return False


def screen_open_issue(
    issue: dict[str, Any] | None,
    timeline: Iterable[dict[str, Any]],
) -> bool:
    """Keep only open, unassigned, untouched issues with no open linked PR."""
    if not isinstance(issue, dict) or issue.get("state") != "open":
        return False
    if issue.get("assignee") or issue.get("assignees"):
        return False
    try:
        comments = int(issue.get("comments") or 0)
    except (TypeError, ValueError):
        return False
    if comments != 0:
        return False
    return not has_open_linked_pull_request(timeline)


def build_discovery_query(qualifiers: str, cutoff: str) -> str:
    return (
        f"is:issue is:open no:assignee comments:0 updated:>={cutoff} "
        f"{qualifiers} {excluded_search_qualifiers()}"
    ).strip()


def discover_opportunities(api: GitHubAPI) -> list[dict[str, Any]]:
    today = utc_now()
    cutoff = (today - timedelta(days=45)).date().isoformat()
    candidates: dict[str, dict[str, Any]] = {}
    for label, qualifiers in DISCOVERY_QUERIES:
        query = build_discovery_query(qualifiers, cutoff)
        try:
            result = api.search_issues(query, per_page=20, sort="updated", order="desc")
        except GitHubError as exc:
            if exc.status in (403, 422, 429):
                continue
            raise
        for item in result.get("items", []):
            repo_name = item.get("repository_url", "").split("/repos/")[-1]
            if (
                not repo_name
                or repo_name.lower().startswith(LOGIN.lower() + "/")
                or is_excluded_repository(repo_name)
            ):
                continue
            url = item.get("html_url")
            if not url or url in candidates:
                continue
            candidates[url] = {
                "title": item.get("title") or "",
                "url": url,
                "repository": repo_name,
                "number": item.get("number"),
                "created_at": item.get("created_at"),
                "updated_at": item.get("updated_at"),
                "comments": int(item.get("comments") or 0),
                "labels": [
                    label.get("name") for label in item.get("labels", []) if isinstance(label, dict)
                ],
                "query_group": label,
                "body_present": bool((item.get("body") or "").strip()),
            }

    # Fetch repository metadata for the freshest leads only. The search API does
    # not include repository stars or archived state in issue results.
    ranked_input = sorted(
        candidates.values(),
        key=lambda item: item.get("updated_at") or "",
        reverse=True,
    )[:60]
    enriched: list[dict[str, Any]] = []
    for candidate in ranked_input:
        try:
            issue = api.request_json(
                "GET",
                f"/repos/{candidate['repository']}/issues/{candidate['number']}",
                allow_not_found=True,
            )
            timeline = api.paginate(
                f"/repos/{candidate['repository']}/issues/{candidate['number']}/timeline",
                max_pages=1,
            )
        except (GitHubError, RuntimeError):
            continue
        if not issue or not screen_open_issue(issue, timeline):
            continue
        try:
            repo = api.request_json(
                "GET", f"/repos/{candidate['repository']}", allow_not_found=True
            )
        except GitHubError:
            continue
        if not repo or repo.get("archived") or repo.get("disabled") or repo.get("private"):
            continue
        stars = int(repo.get("stargazers_count") or 0)
        repo_pushed_at = repo.get("pushed_at")
        if stars < 5:
            continue
        if repo_pushed_at:
            repo_age_days = (
                today - datetime.fromisoformat(repo_pushed_at.replace("Z", "+00:00"))
            ).days
            if repo_age_days > 120:
                continue
        labels = {label.lower() for label in candidate["labels"]}
        updated = datetime.fromisoformat(
            candidate["updated_at"].replace("Z", "+00:00")
        )
        age_days = (today - updated).days
        score = 0
        if "good first issue" in labels:
            score += 5
        if "help wanted" in labels:
            score += 3
        if age_days <= 7:
            score += 4
        elif age_days <= 21:
            score += 2
        elif age_days <= 45:
            score += 1
        if stars >= 100:
            score += 3
        elif stars >= 20:
            score += 2
        elif stars >= 5:
            score += 1
        score -= min(candidate["comments"], 3)
        if not candidate["body_present"]:
            score -= 4
        candidate.update(
            {
                "repository_stars": stars,
                "repository_language": repo.get("language"),
                "repository_pushed_at": repo_pushed_at,
                "contributing_guide": None,
                "score": score,
            }
        )
        enriched.append(candidate)
    enriched.sort(
        key=lambda item: (
            item["score"],
            item["repository_stars"],
            item.get("updated_at") or "",
        ),
        reverse=True,
    )
    # Avoid filling the shortlist with one repository's issue backlog. The
    # weekly screen is for discovering maintainers, not for mass-claiming one
    # project's good-first-issue queue.
    selected: list[dict[str, Any]] = []
    per_repo: dict[str, int] = {}
    for candidate in enriched:
        repo = candidate["repository"]
        if per_repo.get(repo, 0) >= 2:
            continue
        selected.append(candidate)
        per_repo[repo] = per_repo.get(repo, 0) + 1
        if len(selected) >= 12:
            break
    return selected


def replace_marker_block(text: str, name: str, replacement: str) -> str:
    start = f"<!-- AUTOMATED:{name}_START -->"
    end = f"<!-- AUTOMATED:{name}_END -->"
    if start not in text or end not in text:
        raise RuntimeError(f"Marker block {name} not found in CONTRIBUTION_TRACKER.md")
    prefix, rest = text.split(start, 1)
    _, suffix = rest.split(end, 1)
    return prefix + start + "\n" + replacement.rstrip() + "\n" + end + suffix


def run_weekly_discovery(api: GitHubAPI) -> None:
    candidates = discover_opportunities(api)
    generated = iso_z(utc_now())
    state = {
        "generated_at": generated,
        "candidate_count": len(candidates),
        "candidates": candidates,
        "note": (
            "Automated discovery only. Every lead must be manually checked against the "
            "contribution guide, open assignments, linked PRs and current maintainer intent."
        ),
    }
    write_json("discovery.json", state)
    lines = [
        f"_Last automated scan: `{generated}`. {len(candidates)} screened leads; none had comments, an assignee, or an open linked PR at scan time._",
        "",
        "These are machine-ranked discovery leads, not verified work. Before acting: read",
        "`CONTRIBUTING`, confirm the issue is still open and unassigned, check for linked or",
        "competing PRs, and reproduce the problem locally.",
        "",
        "| Issue | Repository | Labels | Comments | Stars | Updated |",
        "| --- | --- | --- | ---: | ---: | --- |",
    ]
    for candidate in candidates:
        labels = ", ".join(candidate["labels"]) or "—"
        lines.append(
            "| [{title}]({url}) | {repo} | {labels} | {comments} | {stars} | {updated} |".format(
                title=md_cell(candidate["title"], 120),
                url=candidate["url"],
                repo=md_cell(candidate["repository"]),
                labels=md_cell(labels, 100),
                comments=candidate["comments"],
                stars=candidate["repository_stars"],
                updated=short_date(candidate["updated_at"]),
            )
        )
    if not candidates:
        lines.append("| No candidates met the screen this week | — | — | — | — | — |")
    tracker = (ROOT / "CONTRIBUTION_TRACKER.md").read_text(encoding="utf-8")
    tracker = replace_marker_block(tracker, "DISCOVERY", "\n".join(lines))
    write_text(ROOT / "CONTRIBUTION_TRACKER.md", tracker)
    append_log(
        "Weekly open-source discovery",
        "ok",
        f"Generated {len(candidates)} screened external issue leads; manual verification required before any contribution.",
    )
    print(f"Generated {len(candidates)} discovery candidates.")


def inspect_repository(api: GitHubAPI, repo: dict[str, Any]) -> dict[str, Any]:
    tree = api.request_json(
        "GET",
        f"/repos/{repo['full_name']}/git/trees/{quote(repo['default_branch'], safe='')}?recursive=1",
        allow_not_found=True,
    )
    paths = [
        node.get("path", "").lower()
        for node in (tree or {}).get("tree", [])
        if node.get("type") == "blob"
    ]
    workflows = [
        path
        for path in paths
        if path.startswith(".github/workflows/") and path.endswith((".yml", ".yaml"))
    ]
    releases = api.paginate(
        f"/repos/{repo['full_name']}/releases", {"per_page": 100}, max_pages=1
    )
    failures, _ = latest_failing_workflows(api, [repo])
    has_tests = any(
        path.startswith(("tests/", "test/", "__tests__/"))
        or "/tests/" in path
        or "/test/" in path
        or path.endswith(("_test.py", ".test.ts", ".test.js", ".spec.ts", ".spec.js"))
        for path in paths
    )
    has_docs = any(path.startswith("docs/") for path in paths)
    has_readme = any(path.split("/")[0].startswith("readme") for path in paths)
    has_conventions = any(
        "contributing" in path or "security.md" in path or "code_of_conduct" in path
        for path in paths
    )
    has_templates = any(
        path.startswith(".github/issue_template")
        or path.startswith(".github/pull_request_template")
        for path in paths
    )
    pushed = repo.get("pushed_at")
    active = False
    if pushed:
        active = (
            utc_now()
            - datetime.fromisoformat(pushed.replace("Z", "+00:00"))
        ).days <= 90
    checks = {
        "README": 1 if has_readme else 0,
        "Tests": 2 if has_tests else 0,
        "CI workflows": 2 if workflows else 0,
        "License": 1 if repo.get("license") else 0,
        "Docs directory": 1 if has_docs else 0,
        "Contribution/security policy": 1 if has_conventions else 0,
        "Issue/PR templates": 1 if has_templates else 0,
        "Release history": 1 if releases else 0,
        "Recent activity (90d)": 1 if active else 0,
        "Community interest": 1 if (repo["stars"] or repo["forks"]) else 0,
    }
    score = sum(checks.values())
    if failures:
        score -= 2
    return {
        "score": max(score, 0),
        "checks": checks,
        "tests": has_tests,
        "docs": has_docs,
        "readme": has_readme,
        "workflow_count": len(workflows),
        "workflows": workflows[:20],
        "release_count": len(releases),
        "latest_ci_failure": failures[0] if failures else None,
        "active_90d": active,
        "tree_truncated": bool((tree or {}).get("truncated")),
    }


def run_monthly_profile(api: GitHubAPI) -> None:
    login = authenticated_login(api)
    scope = "owner" if login == LOGIN else "public"
    profile = api.request_json("GET", f"/users/{LOGIN}")
    public_repos = [
        repo
        for repo in collect_repositories(api, scope)
        if not repo["private"]
    ]
    all_public = [repo for repo in public_repos if not repo["fork"]]
    repos = [
        repo
        for repo in all_public
        if repo["full_name"] != f"{LOGIN}/{LOGIN}"
    ]
    pinned_html = fetch_html(PROFILE_URL)
    # Keep fork names so pinned forks are reported, even though recommendations
    # only rank source repositories.
    known = {repo["name"] for repo in public_repos}
    pinned = parse_pinned_repos(pinned_html, known)
    readme = api.request_text(
        f"/repos/{LOGIN}/{LOGIN}/readme",
        accept="application/vnd.github.raw",
        allow_not_found=True,
    ) or ""
    reviewed: list[dict[str, Any]] = []
    for repo in repos:
        evidence = inspect_repository(api, repo)
        reviewed.append({**repo, **evidence})
    ranked = sorted(
        reviewed,
        key=lambda item: (
            item["score"],
            item["stars"],
            item["forks"],
            item.get("pushed_at") or "",
        ),
        reverse=True,
    )
    recommended = [repo["name"] for repo in ranked[:6]]
    social = api.paginate(f"/users/{LOGIN}/social_accounts", {}, max_pages=1)
    review = {
        "generated_at": iso_z(utc_now()),
        "scope": scope,
        "profile": {key: profile.get(key) for key in profile},
        "pinned": pinned,
        "recommended_pins": recommended,
        "ranked_repositories": ranked,
        "readme_characters": len(readme),
        "readme_owner_markers": {
            phrase: phrase.lower() in readme.lower()
            for phrase in (
                "GTA VICE-CITY PROFILE README",
                "PINNED OPERATIONS",
                "MISSION BRIEFINGS",
                "LIVE TELEMETRY",
                "SNAKE CAM",
                "PRIMARY LOADOUT",
                "JOIN THE CREW",
            )
        },
        "social_accounts": social,
    }
    write_json("profile-review.json", review)
    render_profile_audit(review)
    gaps = sum(
        1
        for value in (
            profile.get("bio"),
            profile.get("company"),
            profile.get("location"),
            profile.get("blog"),
            profile.get("twitter_username"),
        )
        if not value
    )
    append_log(
        "Monthly profile audit",
        "ok",
        f"Audited {len(reviewed)} public source repositories; current pins: {', '.join(pinned) or 'none'}; "
        f"recommended: {', '.join(recommended) or 'none'}; {gaps} empty profile metadata field(s).",
    )
    print(f"Audited {len(reviewed)} public repositories.")


def render_profile_audit(review: dict[str, Any]) -> None:
    profile = review.get("profile", {})
    ranked = review.get("ranked_repositories", [])
    pinned = review.get("pinned", [])
    recommended = review.get("recommended_pins", [])
    lines = [
        "# Profile Audit",
        "",
        f"> Generated `{review.get('generated_at')}` from public profile data. Pins and metadata",
        "> may require the GitHub web UI; this audit reports evidence, not unverified claims.",
        "> The owner's original animated README is preserved exactly and is never rewritten by automation.",
        "",
        "## Identity and metadata",
        "",
        "| Field | Current value | Finding |",
        "| --- | --- | --- |",
    ]
    labels = {
        "login": "Login",
        "name": "Name",
        "bio": "Bio",
        "company": "Company",
        "location": "Location",
        "blog": "Website",
        "twitter_username": "X / Twitter",
        "followers": "Followers",
        "following": "Following",
        "public_repos": "Public repositories",
        "hireable": "Open to work",
    }
    for key, label in labels.items():
        value = profile.get(key)
        finding = "Empty — add if appropriate" if value in (None, "") else "Set"
        lines.append(f"| {label} | {md_cell(value) if value not in (None, '') else '—'} | {finding} |")
    lines.extend(
        [
            "",
            f"- README size: **{review.get('readme_characters', 0):,} characters**.",
            "- Owner README markers detected: "
            + ", ".join(
                f"`{name}`={'yes' if present else 'no'}"
                for name, present in review.get("readme_owner_markers", {}).items()
            )
            + ".",
            "- Social links configured on the GitHub profile: "
            + (", ".join(item.get("url", "") for item in review.get("social_accounts", [])) or "none"),
            "",
            "## Pin review",
            "",
            "Current pinned repositories (read from the public profile):",
            "",
            "- " + (", ".join(f"`{name}`" for name in pinned) if pinned else "None"),
            "",
            "Evidence-ranked recommendation (README, tests, CI, license, docs, community files,",
            "templates, releases, recent activity, and interest; failing latest CI deducts 2):",
            "",
            "- " + (", ".join(f"`{name}`" for name in recommended) if recommended else "None"),
            "",
            "A profile-README repository is intentionally excluded from the ranking: it does not",
            "use a showcase slot to demonstrate engineering work.",
            "",
            "## Repository scorecard",
            "",
            "| Repository | Score | Stars | Forks | CI | Tests | Docs | License | Last push |",
            "| --- | ---: | ---: | ---: | --- | --- | --- | --- | --- |",
        ]
    )
    for repo in ranked:
        ci = (
            "failing: " + md_cell((repo.get("latest_ci_failure") or {}).get("workflow"))
            if repo.get("latest_ci_failure")
            else (f"{repo['workflow_count']} workflow(s)" if repo.get("workflow_count") else "none")
        )
        lines.append(
            "| [{name}]({url}) | {score}/12 | {stars} | {forks} | {ci} | {tests} | {docs} | {license} | {pushed} |".format(
                name=md_cell(repo["name"]),
                url=repo["html_url"],
                score=repo["score"],
                stars=repo["stars"],
                forks=repo["forks"],
                ci=ci,
                tests="yes" if repo.get("tests") else "no",
                docs="yes" if repo.get("docs") else "no",
                license=md_cell(repo.get("license") or "—"),
                pushed=short_date(repo.get("pushed_at")),
            )
        )
    lines.extend(
        [
            "",
            "## Profile actions",
            "",
            "1. Preserve the owner's original animated README exactly as requested. Automation",
            "   records verified milestones only and must never rewrite, restyle, or replace it.",
            "2. Record factual progress in ACHIEVEMENT_TRACKER.md, CONTRIBUTION_TRACKER.md, and",
            "   AUTOMATION_LOG.md. Do not change README presentation without an owner request.",
            "3. The pin list is informational only; any pin change requires a manual web-UI edit.",
            "4. Populate empty profile metadata manually only if the owner wants it public.",
            "5. Keep repository CI green before citing a project as an engineering showcase.",
            "",
            "## Scope and limits",
            "",
            f"- Audit scope: **{review.get('scope', 'public')}** GitHub API data.",
            "- Pins, profile metadata, and README rendering are not fully exposed by the API;",
            "  this audit re-reads the public profile HTML and repository trees.",
            "- GitHub achievements are intentionally not fully documented; see",
            f"  [Achievement Tracker](ACHIEVEMENT_TRACKER.md) for the authoritative live check.",
            "",
            "_Generated by `automation/github_growth.py monthly-profile`._",
        ]
    )
    write_text(ROOT / "PROFILE_AUDIT.md", "\n".join(lines))


def bootstrap(api: GitHubAPI) -> None:
    snapshot = collect_core(api)
    write_json("snapshot.json", snapshot)
    render_achievement_tracker(snapshot)
    append_log(
        "Baseline audit",
        "ok",
        f"Collected {len(snapshot['repositories'])} owned repositories and {len(snapshot['achievements']['earned'])} visible badges.",
    )
    print("Baseline state written.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        choices=(
            "daily",
            "weekly-achievements",
            "weekly-discovery",
            "monthly-profile",
            "bootstrap",
        ),
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    api = GitHubAPI()
    commands = {
        "daily": run_daily,
        "weekly-achievements": run_weekly_achievements,
        "weekly-discovery": run_weekly_discovery,
        "monthly-profile": run_monthly_profile,
        "bootstrap": bootstrap,
    }
    try:
        commands[args.command](api)
    except (GitHubError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
