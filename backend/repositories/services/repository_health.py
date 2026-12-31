
import re

from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from repositories.models import RepositoryHealth
from repositories.services.github import get_authenticated_github_session

GITHUB_API_URL = "https://api.github.com"


def get_github_data(session, url, params=None):
    response = session.get(
        url,
        params=params,
        timeout=(10, 30),
    )
    if not response.ok:
        print("GitHub API Error")
        print("URL:", response.url)
        print("Status:", response.status_code)
        print("Message:", response.text)
        print("Rate limit remaining:", response.headers.get("X-RateLimit-Remaining"))
        print("Rate limit reset:", response.headers.get("X-RateLimit-Reset"))
        print("Accepted permissions:", response.headers.get("X-Accepted-GitHub-Permissions"))

    response.raise_for_status()
    return response


def get_paginated_count(session, url):
    response = get_github_data(
        session,
        url,
        params={"state": "open", "per_page": 1},
    )

    link_header = response.headers.get("Link", "")

    match = re.search(
        r'page=(\d+)>;\s*rel="last"',
        link_header,
    )

    if match:
        return int(match.group(1))

    return len(response.json())


def calculate_repository_health(
    last_pushed_at,
    open_issues_count,
    open_prs_count,
    stars_count,
    forks_count,
):
    now = timezone.now()

    if last_pushed_at:
        days_since_push = (now - last_pushed_at).days
    else:
        days_since_push = 9999

    # Maintenance activity: maximum 40 points.
    if days_since_push <= 7:
        activity_score = 40
    elif days_since_push <= 30:
        activity_score = 32
    elif days_since_push <= 90:
        activity_score = 24
    elif days_since_push <= 180:
        activity_score = 12
    else:
        activity_score = 0

    # Issue backlog: maximum 25 points.
    issue_score = max(
        0,
        25 - min(open_issues_count, 25),
    )

    # PR backlog: maximum 20 points.
    pr_score = max(
        0,
        20 - min(open_prs_count * 2, 20),
    )

    # Community engagement: maximum 15 points.
    engagement_score = 0

    if stars_count > 0:
        engagement_score += 8

    if forks_count > 0:
        engagement_score += 7

    score = (
        activity_score
        + issue_score
        + pr_score
        + engagement_score
    )

    if score >= 80:
        status = "Healthy"
    elif score >= 55:
        status = "Moderate"
    elif score >= 30:
        status = "Needs Attention"
    else:
        status = "Inactive"

    return score, status


def sync_repository_health(repository, token):
    session = get_authenticated_github_session(token)

    url = f"{GITHUB_API_URL}/repos/{repository.full_name}"

    repo_response = get_github_data(session, url)
    repo_data = repo_response.json()

    pulls_count = get_paginated_count(
        session,
        f"{url}/pulls",
    )

    last_pushed_at = parse_datetime(
        repo_data.get("pushed_at") or ""
    )

    # GitHub's open_issues_count includes open pull requests.
    open_issues_count = max(
        0,
        repo_data.get("open_issues_count", 0) - pulls_count,
    )

    forks_count = repo_data.get("forks_count", 0)
    watchers_count = repo_data.get("subscribers_count", 0)

    score, health_status = calculate_repository_health(
        last_pushed_at=last_pushed_at,
        open_issues_count=open_issues_count,
        open_prs_count=pulls_count,
        stars_count=repo_data.get("stargazers_count", 0),
        forks_count=forks_count,
    )

    with transaction.atomic():
        RepositoryHealth.objects.update_or_create(
            repository=repository,
            defaults={
                "open_issues_count": open_issues_count,
                "open_prs_count": pulls_count,
                "forks_count": forks_count,
                "watchers_count": watchers_count,
                "last_pushed_at": last_pushed_at,
                "health_score": score,
                "health_status": health_status,
            },
        )

    return score, health_status
