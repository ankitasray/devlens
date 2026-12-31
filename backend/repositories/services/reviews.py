
from django.db import transaction
from django.utils.dateparse import parse_datetime

from repositories.models import PullRequest, PullRequestReview
from repositories.services.github import get_authenticated_github_session


def fetch_pull_request_reviews(pull_request, session):
    url = (
        "https://api.github.com/repos/"
        f"{pull_request.repository.full_name}/"
        f"pulls/{pull_request.number}/reviews"
    )

    page = 1
    all_reviews = []

    while True:
        response = session.get(
            url,
            params={"per_page": 100, "page": page},
            timeout=(10, 30),
        )

        response.raise_for_status()

        reviews = response.json()

        if not reviews:
            break

        all_reviews.extend(reviews)

        if len(reviews) < 100:
            break

        page += 1

    return all_reviews


def sync_pull_request_reviews(pull_request, session):
    reviews = fetch_pull_request_reviews(
        pull_request,
        session,
    )

    synced_count = 0

    with transaction.atomic():
        for item in reviews:
            user = item.get("user") or {}

            submitted_at = parse_datetime(
                item.get("submitted_at") or ""
            )

            PullRequestReview.objects.update_or_create(
                github_review_id=item["id"],
                defaults={
                    "pull_request": pull_request,
                    "reviewer": user.get("login", ""),
                    "state": item.get("state", "PENDING").upper(),
                    "submitted_at": submitted_at,
                    "github_url": item.get("html_url", ""),
                },
            )

            synced_count += 1

    return synced_count


def sync_all_pull_request_reviews(github_account, token):
    session = get_authenticated_github_session(token)

    total_synced = 0
    failed = 0
    failed_pull_requests = []

    pull_requests = PullRequest.objects.filter(
        repository__github_account=github_account
    ).exclude(
        repository__sync_status__is_access_blocked=True
    ).select_related(
        "repository"
    ).iterator()

    for pull_request in pull_requests:
        try:
            total_synced += sync_pull_request_reviews(
                pull_request,
                session,
            )
        except Exception as error:
            failed += 1
            failed_pull_requests.append({
                "repository": pull_request.repository.full_name,
                "pull_request": pull_request.number,
                "error": str(error),
            })

    return {
        "synced": total_synced,
        "failed": failed,
        "failed_pull_requests": failed_pull_requests,
    }
