from django.urls import path
from .views import developer_analytics, developer_insights, health_check,contribution_heatmap, pull_request_analytics, review_analytics

urlpatterns = [
    path('health/', health_check, name='health-check'),
    path(
        "analytics/",
        developer_analytics,
        name="developer-analytics"
    ),
    path(
        "analytics/contributions/",
        contribution_heatmap,
        name="contribution-heatmap",
    ),
    path(
        "analytics/insights/",
        developer_insights,
        name="developer-insights",
    ),
    path(
    "analytics/pull-requests/",
    pull_request_analytics,
    name="pull-request-analytics",
),
path(
    "analytics/reviews/",
    review_analytics,
    name="review-analytics",
),
]