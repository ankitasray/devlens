
from datetime import timedelta

from django.db.models import Count
from django.db.models.functions import TruncDate
from django.utils import timezone

from repositories.models import Commit, Repository
from .insights import calculate_streaks


def get_developer_analytics(user):
    # Only include repositories belonging to the authenticated user.
    user_repositories = Repository.objects.filter(
        github_account__user=user
    )

    user_commits = Commit.objects.filter(
        repository__github_account__user=user
    )

    total_commits = user_commits.count()

    total_repositories = user_repositories.filter(
        is_private=False
    ).count()

    daily_activity = (
        user_commits
        .annotate(date=TruncDate("committed_at"))
        .values("date")
        .annotate(total=Count("id"))
        .order_by("date")
    )

    active_repositories = (
        user_commits
        .values("repository__full_name")
        .annotate(total=Count("id"))
        .order_by("-total")[:5]
    )

    active_authors = (
        user_commits
        .values("author_name")
        .annotate(total=Count("id"))
        .order_by("-total")[:5]
    )

    recent_commits = (
        user_commits
        .select_related("repository")
        .order_by("-committed_at")[:10]
    )

    total_contributors = (
        user_commits
        .exclude(author_email="")
        .values("author_email")
        .distinct()
        .count()
    )

    return {
        "total_commits": total_commits,
        "total_repositories": total_repositories,
        "total_contributors": total_contributors,

        "daily_activity": [
            {
                "date": item["date"].isoformat(),
                "total": item["total"],
            }
            for item in daily_activity
        ],

        "active_repositories": list(active_repositories),
        "active_authors": list(active_authors),

        "recent_commits": [
            {
                "repository": commit.repository.full_name,
                "message": commit.message,
                "author": commit.author_name,
                "committed_at": commit.committed_at,
                "github_url": commit.github_url,
            }
            for commit in recent_commits
        ],
    }


def get_contribution_heatmap(user):
    today = timezone.localdate()
    start_date = today - timedelta(days=364)

    activity = (
        Commit.objects
        .filter(
            repository__github_account__user=user,
            committed_at__date__gte=start_date,
            committed_at__date__lte=today,
        )
        .annotate(date=TruncDate("committed_at"))
        .values("date")
        .annotate(count=Count("id"))
        .order_by("date")
    )

    activity_map = {
        item["date"]: item["count"]
        for item in activity
    }

    days = []
    current_date = start_date

    while current_date <= today:
        days.append({
            "date": current_date.isoformat(),
            "count": activity_map.get(current_date, 0),
        })
        current_date += timedelta(days=1)

    return {
        "start_date": start_date.isoformat(),
        "end_date": today.isoformat(),
        "total_commits": sum(day["count"] for day in days),
        "days": days,
    }


def get_developer_insights(user):
    today = timezone.localdate()
    start_date = today - timedelta(days=364)

    daily_activity = list(
        Commit.objects
        .filter(
            repository__github_account__user=user,
            committed_at__date__gte=start_date,
            committed_at__date__lte=today,
        )
        .annotate(date=TruncDate("committed_at"))
        .values("date")
        .annotate(count=Count("id"))
        .order_by("date")
    )

    activity_map = {
        item["date"]: item["count"]
        for item in daily_activity
    }

    complete_activity = []
    current_date = start_date

    while current_date <= today:
        complete_activity.append({
            "date": current_date,
            "count": activity_map.get(current_date, 0),
        })
        current_date += timedelta(days=1)

    streaks = calculate_streaks(complete_activity)

    active_days = [
        item for item in complete_activity
        if item["count"] > 0
    ]

    total_commits = sum(
        item["count"] for item in complete_activity
    )

    most_productive_day = max(
        complete_activity,
        key=lambda item: item["count"],
        default=None,
    )

    weekday_commits = 0
    weekend_commits = 0

    for item in complete_activity:
        if item["date"].weekday() < 5:
            weekday_commits += item["count"]
        else:
            weekend_commits += item["count"]

    return {
        **streaks,
        "total_commits": total_commits,
        "active_days": len(active_days),
        "average_commits_per_active_day": (
            round(total_commits / len(active_days), 2)
            if active_days else 0
        ),
        "most_productive_day": {
            "date": most_productive_day["date"].isoformat(),
            "commits": most_productive_day["count"],
        },
        "weekday_commits": weekday_commits,
        "weekend_commits": weekend_commits,
    }
