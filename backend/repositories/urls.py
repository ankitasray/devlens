from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    RepositoryViewSet,
    repository_health_list,
    pull_request_list,
    sync_my_github_data,
    repository_sync_status_list,
)
from .views import create_sync_job, sync_job_status
router = DefaultRouter()

router.register(
    r"",
    RepositoryViewSet,
    basename="repository"
)



urlpatterns = [
    path("health/", repository_health_list, name="repository-health"),
    path("pull-requests/", pull_request_list, name="pull-request-list"),

    # Background synchronization
    path("sync/", create_sync_job, name="create-sync-job"),
    path(
        "sync-jobs/<uuid:job_id>/",
        sync_job_status,
        name="sync-job-status",
    ),

    path("sync-status/", repository_sync_status_list, name="repository-sync-status"),
    path("", include(router.urls)),
]


