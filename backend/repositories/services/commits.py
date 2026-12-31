
import requests

from django.db import transaction
from django.utils.dateparse import parse_datetime

from repositories.models import Commit


GITHUB_API_URL = "https://api.github.com"


def fetch_repository_commits(full_name, limit=100, token=None):
    """
    Fetch commits from a GitHub repository.
    Supports authenticated and unauthenticated requests.
    """
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "DevLens",
    }

    if token:
        headers["Authorization"] = f"Bearer {token}"

    url = f"{GITHUB_API_URL}/repos/{full_name}/commits"

    response = requests.get(
        url,
        params={"per_page": min(limit, 100)},
        headers=headers,
        timeout=20,
    )

    response.raise_for_status()
    return response.json()


def sync_repository_commits(repository, limit=100, token=None):
    github_commits = fetch_repository_commits(
        repository.full_name,
        limit=limit,
        token=token,
    )

    synced_count = 0

    with transaction.atomic():
        for item in github_commits:
            commit_data = item["commit"]
            author_data = commit_data.get("author") or {}

            committed_at = parse_datetime(
                author_data.get("date", "")
            )

            if committed_at is None:
                continue

            Commit.objects.update_or_create(
                sha=item["sha"],
                defaults={
                    "repository": repository,
                    "author_name": author_data.get("name", ""),
                    "author_email": author_data.get("email", ""),
                    "message": commit_data.get("message", ""),
                    "committed_at": committed_at,
                    "github_url": item["html_url"],
                },
            )

            synced_count += 1

    return synced_count
