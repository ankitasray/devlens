
from datetime import timedelta


def calculate_streaks(daily_activity):
    """
    daily_activity: list of dictionaries:
    [{"date": date_object, "count": 3}, ...]
    """

    if not daily_activity:
        return {
            "current_streak": 0,
            "longest_streak": 0,
        }

    activity_dates = {
        item["date"]
        for item in daily_activity
        if item["count"] > 0
    }

    if not activity_dates:
        return {
            "current_streak": 0,
            "longest_streak": 0,
        }

    today = max(item["date"] for item in daily_activity)

    # Current streak can include today or yesterday.
    current_streak = 0
    cursor = today

    if cursor not in activity_dates:
        cursor -= timedelta(days=1)

    while cursor in activity_dates:
        current_streak += 1
        cursor -= timedelta(days=1)

    # Longest streak across the entire dataset.
    longest_streak = 0
    streak = 0
    previous_date = None

    for day in sorted(activity_dates):
        if previous_date is not None and day == previous_date + timedelta(days=1):
            streak += 1
        else:
            streak = 1

        longest_streak = max(longest_streak, streak)
        previous_date = day

    return {
        "current_streak": current_streak,
        "longest_streak": longest_streak,
    }
