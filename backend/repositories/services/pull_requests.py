
import time
from django.db import transaction
from django.utils.dateparse import parse_datetime

from repositories.models import PullRequest
from repositories.services.github import get_authenticated_github_session

GITHUB_API_URL = "https://api.github.com"


def fetch_repository_pull_requests(full_name, session):
    url = f"{GITHUB_API_URL}/repos/{full_name}/pulls"

    page = 1
    all_pull_requests = []

    while True:
        response = session.get(
            url,
            params={
                "state": "all",
                "per_page": 100,
                "page": page,
                "sort": "created",
                "direction": "desc",
            },
            timeout=(10, 30),
        )

        if response.status_code == 403:
            if response.headers.get("X-RateLimit-Remaining") == "0":
                reset_at = int(
                    response.headers.get("X-RateLimit-Reset", 0)
                )
                wait_seconds = max(
                    0, reset_at - int(time.time())
                )
                raise RuntimeError(
                    "GitHub API rate limit reached. "
                    f"Try again in approximately {wait_seconds} seconds."
                )

        response.raise_for_status()

        data = response.json()

        if not data:
            break

        all_pull_requests.extend(data)

        if len(data) < 100:
            break

        page += 1

    return all_pull_requests


def sync_repository_pull_requests(repository, token):
    session = get_authenticated_github_session(token)

    github_pull_requests = fetch_repository_pull_requests(
        repository.full_name,
        session,
    )

    synced_count = 0

    with transaction.atomic():
        for item in github_pull_requests:
            user_data = item.get("user") or {}

            merged_at = parse_datetime(item.get("merged_at") or "")
            created_at = parse_datetime(item.get("created_at") or "")

            if not created_at:
                continue

            PullRequest.objects.update_or_create(
                github_pr_id=item["id"],
                defaults={
                    "repository": repository,
                    "number": item["number"],
                    "title": item["title"],
                    "state": item["state"],
                    "is_merged": merged_at is not None,
                    "is_draft": item.get("draft", False),
                    "author": user_data.get("login", ""),
                    "created_at": created_at,
                    "updated_at": parse_datetime(
                        item.get("updated_at") or ""
                    ),
                    "closed_at": parse_datetime(
                        item.get("closed_at") or ""
                    ),
                    "merged_at": merged_at,
                    "github_url": item["html_url"],
                },
            )

            synced_count += 1

    return synced_count
