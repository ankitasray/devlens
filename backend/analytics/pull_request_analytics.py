
from datetime import timedelta

from django.db.models import Count
from django.db.models.functions import TruncDate
from django.utils import timezone

from repositories.models import PullRequest


def get_pull_request_analytics(user):
    pull_requests = PullRequest.objects.filter(
        repository__github_account__user=user
    )

    total_prs = pull_requests.count()

    open_prs = pull_requests.filter(state="open").count()

    merged_prs = pull_requests.filter(is_merged=True).count()

    closed_prs = pull_requests.filter(
        state="closed",
        is_merged=False,
    ).count()

    completed_prs = merged_prs + closed_prs

    merge_rate = (
        round((merged_prs / completed_prs) * 100, 2)
        if completed_prs else 0
    )

    merged_records = pull_requests.filter(
        is_merged=True,
        merged_at__isnull=False,
    ).only("created_at", "merged_at")

    merge_durations = [
        (pr.merged_at - pr.created_at).total_seconds() / 3600
        for pr in merged_records
        if pr.merged_at >= pr.created_at
    ]

    average_merge_time_hours = (
        round(sum(merge_durations) / len(merge_durations), 2)
        if merge_durations else 0
    )

    today = timezone.localdate()
    start_date = today - timedelta(days=89)

    daily_activity = (
        pull_requests
        .filter(
            created_at__date__gte=start_date,
            created_at__date__lte=today,
        )
        .annotate(date=TruncDate("created_at"))
        .values("date")
        .annotate(total=Count("id"))
        .order_by("date")
    )

    activity_map = {
        item["date"]: item["total"]
        for item in daily_activity
    }

    pr_activity = []
    current_date = start_date

    while current_date <= today:
        pr_activity.append({
            "date": current_date.isoformat(),
            "total": activity_map.get(current_date, 0),
        })
        current_date += timedelta(days=1)

    top_contributors = list(
        pull_requests
        .exclude(author="")
        .values("author")
        .annotate(total=Count("id"))
        .order_by("-total")[:5]
    )

    top_repositories = list(
        pull_requests
        .values("repository__full_name")
        .annotate(total=Count("id"))
        .order_by("-total")[:5]
    )

    recent_prs = (
        pull_requests
        .select_related("repository")
        .order_by("-created_at")[:10]
    )

    recent_pull_requests = [
        {
            "number": pr.number,
            "title": pr.title,
            "repository": pr.repository.full_name,
            "author": pr.author,
            "state": pr.state,
            "is_merged": pr.is_merged,
            "is_draft": pr.is_draft,
            "created_at": pr.created_at.isoformat(),
            "merged_at": (
                pr.merged_at.isoformat()
                if pr.merged_at else None
            ),
            "github_url": pr.github_url,
        }
        for pr in recent_prs
    ]

    return {
        "total_prs": total_prs,
        "open_prs": open_prs,
        "merged_prs": merged_prs,
        "closed_prs": closed_prs,
        "merge_rate": merge_rate,
        "average_merge_time_hours": average_merge_time_hours,
        "pr_activity": pr_activity,
        "top_contributors": top_contributors,
        "top_repositories": top_repositories,
        "recent_pull_requests": recent_pull_requests,
    }
