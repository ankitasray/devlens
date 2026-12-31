
from datetime import timedelta

from django.db.models import Count, Min
from django.db.models.functions import TruncDate
from django.utils import timezone

from repositories.models import PullRequestReview, PullRequest


def get_review_analytics(user):
    reviews = PullRequestReview.objects.filter(
        pull_request__repository__github_account__user=user
    )

    total_reviews = reviews.count()

    approved = reviews.filter(state="APPROVED").count()

    changes_requested = reviews.filter(
        state="CHANGES_REQUESTED"
    ).count()

    commented = reviews.filter(state="COMMENTED").count()

    total_reviewers = (
        reviews.exclude(reviewer="")
        .values("reviewer")
        .distinct()
        .count()
    )

    first_reviews = (
        reviews.exclude(submitted_at__isnull=True)
        .values("pull_request_id")
        .annotate(first_review=Min("submitted_at"))
    )

    pr_ids = [item["pull_request_id"] for item in first_reviews]

    pr_dates = {
        pr.id: pr.created_at
        for pr in PullRequest.objects.filter(
            id__in=pr_ids,
            repository__github_account__user=user,
        )
    }

    review_durations = []

    for item in first_reviews:
        created_at = pr_dates.get(item["pull_request_id"])
        first_review = item["first_review"]

        if created_at and first_review >= created_at:
            review_durations.append(
                (first_review - created_at).total_seconds() / 3600
            )

    average_first_review_hours = (
        round(sum(review_durations) / len(review_durations), 2)
        if review_durations else 0
    )

    top_reviewers = list(
        reviews.exclude(reviewer="")
        .values("reviewer")
        .annotate(total=Count("id"))
        .order_by("-total")[:5]
    )

    today = timezone.localdate()
    start_date = today - timedelta(days=89)

    activity = (
        reviews.filter(
            submitted_at__date__gte=start_date,
            submitted_at__date__lte=today,
        )
        .annotate(date=TruncDate("submitted_at"))
        .values("date")
        .annotate(total=Count("id"))
        .order_by("date")
    )

    activity_map = {
        item["date"]: item["total"]
        for item in activity
    }

    daily_activity = []
    current_date = start_date

    while current_date <= today:
        daily_activity.append({
            "date": current_date.isoformat(),
            "total": activity_map.get(current_date, 0),
        })
        current_date += timedelta(days=1)

    return {
        "total_reviews": total_reviews,
        "approved_reviews": approved,
        "changes_requested": changes_requested,
        "commented_reviews": commented,
        "total_reviewers": total_reviewers,
        "average_first_review_hours": average_first_review_hours,
        "top_reviewers": top_reviewers,
        "daily_activity": daily_activity,
    }
