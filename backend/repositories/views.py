
import logging
import requests
from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import api_view, permission_classes

from accounts.services.token_encryption import decrypt_token

from .services.github import sync_user_github_repositories
from .services.commits import sync_repository_commits
from .services.pull_requests import sync_repository_pull_requests
from .services.reviews import sync_all_pull_request_reviews
from .services.repository_health import sync_repository_health
from .services.background_worker import start_sync_job
from .models import (
    Repository,
    RepositoryHealth,
    PullRequest,
    RepositorySyncStatus,
    SyncJob,
)
from .serializers import (
    RepositorySerializer,
    RepositoryHealthSerializer,
    PullRequestSerializer,
)


logger = logging.getLogger(__name__)


class RepositoryViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = RepositorySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            Repository.objects
            .filter(
                github_account__user=self.request.user,
                is_private=False,
            )
            .order_by("-created_at")
        )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def repository_health_list(request):
    health_records = (
        RepositoryHealth.objects
        .filter(repository__github_account__user=request.user)
        .select_related("repository")
        .order_by("-health_score")
    )

    serializer = RepositoryHealthSerializer(
        health_records,
        many=True,
    )

    return Response(serializer.data)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def pull_request_list(request):
    pull_requests = (
        PullRequest.objects
        .filter(repository__github_account__user=request.user)
        .select_related("repository")
        .order_by("-created_at")
    )

    serializer = PullRequestSerializer(
        pull_requests,
        many=True,
    )

    return Response(serializer.data)


def get_github_error_details(error):
    response = getattr(error, "response", None)

    if response is None:
        return {
            "status_code": None,
            "message": str(error),
            "blocked": False,
        }

    try:
        data = response.json()
    except ValueError:
        data = {}

    message = data.get("message", response.text)

    block_info = data.get("block") or {}

    return {
        "status_code": response.status_code,
        "message": message,
        "blocked": (
            message == "Repository access blocked"
            or bool(block_info)
        ),
    }


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def sync_my_github_data(request):
    try:
        # 1. Get the connected GitHub account
        github_account = request.user.github_account

        if not github_account.encrypted_access_token:
            return Response(
                {
                    "error": "No GitHub access token is stored. Please reconnect GitHub."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        token = decrypt_token(
            github_account.encrypted_access_token
        )

        # 2. Synchronize repositories
        repository_result = sync_user_github_repositories(
            github_account,
            token,
        )

        repositories = repository_result["repositories"]

        total_commits_synced = 0
        total_pull_requests_synced = 0
        total_health_updated = 0

        failed_items = []

        # 3. Synchronize each repository independently
        for repository in repositories:

            sync_record, _ = RepositorySyncStatus.objects.get_or_create(
                repository=repository
            )

            sync_record.last_attempted_at = timezone.now()
            sync_record.is_access_blocked = False
            sync_record.failure_reason = ""
            sync_record.error_code = None

            stage_results = {}
            successful_stages = 0
            failed_stages = 0
            repository_blocked = False
            latest_error_code = None

            # ----------------------------------
            # A. Commit synchronization
            # ----------------------------------
            try:
                count = sync_repository_commits(
                    repository,
                    limit=100,
                    token=token,
                )

                total_commits_synced += count
                successful_stages += 1

                stage_results["commits"] = {
                    "status": "success",
                    "synced": count,
                }

            except Exception as error:
                details = get_github_error_details(error)

                failed_stages += 1
                latest_error_code = details["status_code"]

                stage_results["commits"] = {
                    "status": "failed",
                    "message": details["message"],
                }

                if details["blocked"]:
                    repository_blocked = True

                failed_items.append({
                    "repository": repository.full_name,
                    "stage": "commits",
                    "error": details["message"],
                })

                logger.exception(
                    "Commit sync failed for %s",
                    repository.full_name,
                )

            # ----------------------------------
            # B. Pull request synchronization
            # ----------------------------------
            if not repository_blocked:
                try:
                    count = sync_repository_pull_requests(
                        repository,
                        token,
                    )

                    total_pull_requests_synced += count
                    successful_stages += 1

                    stage_results["pull_requests"] = {
                        "status": "success",
                        "synced": count,
                    }

                except Exception as error:
                    details = get_github_error_details(error)

                    failed_stages += 1
                    latest_error_code = details["status_code"]

                    stage_results["pull_requests"] = {
                        "status": "failed",
                        "message": details["message"],
                    }

                    if details["blocked"]:
                        repository_blocked = True

                    failed_items.append({
                        "repository": repository.full_name,
                        "stage": "pull_requests",
                        "error": details["message"],
                    })

                    logger.exception(
                        "Pull request sync failed for %s",
                        repository.full_name,
                    )
            else:
                stage_results["pull_requests"] = {
                    "status": "skipped",
                    "reason": "Repository access is blocked.",
                }

            # ----------------------------------
            # C. Repository health synchronization
            # ----------------------------------
            if not repository_blocked:
                try:
                    score, health_status = sync_repository_health(
                        repository,
                        token,
                    )

                    total_health_updated += 1
                    successful_stages += 1

                    stage_results["repository_health"] = {
                        "status": "success",
                        "score": score,
                        "health_status": health_status,
                    }

                except Exception as error:
                    details = get_github_error_details(error)

                    failed_stages += 1
                    latest_error_code = details["status_code"]

                    stage_results["repository_health"] = {
                        "status": "failed",
                        "message": details["message"],
                    }

                    if details["blocked"]:
                        repository_blocked = True

                    failed_items.append({
                        "repository": repository.full_name,
                        "stage": "repository_health",
                        "error": details["message"],
                    })

                    logger.exception(
                        "Repository health sync failed for %s",
                        repository.full_name,
                    )
            else:
                stage_results["repository_health"] = {
                    "status": "skipped",
                    "reason": "Repository access is blocked.",
                }

            # ----------------------------------
            # D. Save repository sync status
            # ----------------------------------
            sync_record.stage_results = stage_results
            sync_record.is_access_blocked = repository_blocked

            if repository_blocked:
                sync_record.status = "blocked"

            elif failed_stages == 0:
                sync_record.status = "success"
                sync_record.last_successful_at = timezone.now()

            elif successful_stages > 0:
                sync_record.status = "partial"

            else:
                sync_record.status = "failed"

            repository_failures = [
                item["error"]
                for item in failed_items
                if item["repository"] == repository.full_name
            ]

            sync_record.failure_reason = "; ".join(
                repository_failures
            )

            sync_record.error_code = latest_error_code

            sync_record.save()

        # ----------------------------------
        # 4. Synchronize pull request reviews
        # ----------------------------------
        review_result = sync_all_pull_request_reviews(
            github_account,
            token,
        )

        reviews_synced = review_result["synced"]

        review_failures = review_result["failed_pull_requests"]

        # Add review failures to the overall error report.
        for failure in review_failures:
            failed_items.append({
                "repository": failure["repository"],
                "stage": "reviews",
                "pull_request": failure["pull_request"],
                "error": failure["error"],
            })

            # Update the affected repository's sync status.
            repository = Repository.objects.filter(
                github_account=github_account,
                full_name=failure["repository"],
            ).first()

            if repository:
                sync_record, _ = RepositorySyncStatus.objects.get_or_create(
                    repository=repository
                )

                stage_results = sync_record.stage_results or {}

                stage_results["reviews"] = {
                    "status": "partial",
                    "failed_pull_requests": (
                        stage_results.get(
                            "reviews", {}
                        ).get("failed_pull_requests", [])
                        + [failure["pull_request"]]
                    ),
                }

                sync_record.stage_results = stage_results

                if "Repository access blocked" in failure["error"]:
                    sync_record.status = "blocked"
                    sync_record.is_access_blocked = True
                elif sync_record.status != "blocked":
                    sync_record.status = "partial"

                sync_record.failure_reason = (
                    f"{sync_record.failure_reason}; "
                    f"Review #{failure['pull_request']}: "
                    f"{failure['error']}"
                ).strip("; ")

                sync_record.save()

        # ----------------------------------
        # 5. Final API response
        # ----------------------------------
        has_errors = bool(failed_items)

        return Response(
            {
                "status": (
                    "completed_with_errors"
                    if has_errors
                    else "success"
                ),
                "message": (
                    "GitHub synchronization completed with some errors."
                    if has_errors
                    else "GitHub synchronization completed successfully."
                ),

                "repositories_synced": repository_result["synced_count"],
                "repositories_skipped": repository_result["skipped_count"],

                "commits_synced": total_commits_synced,
                "pull_requests_synced": total_pull_requests_synced,
                "reviews_synced": reviews_synced,
                "repository_health_updated": total_health_updated,

                "reviews_failed": review_result["failed"],

                "failed_items": failed_items,
            },
            status=status.HTTP_200_OK,
        )

    except AttributeError:
        return Response(
            {
                "error": "No GitHub account is connected to this user."
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    except requests.RequestException:
        logger.exception("GitHub API communication failed.")

        return Response(
            {
                "error": "Unable to communicate with GitHub. Please try again."
            },
            status=status.HTTP_502_BAD_GATEWAY,
        )

    except Exception:
        logger.exception("GitHub synchronization failed.")

        return Response(
            {
                "error": "GitHub synchronization failed. Check the backend logs."
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def repository_sync_status_list(request):
    sync_records = (
        RepositorySyncStatus.objects
        .filter(repository__github_account__user=request.user)
        .select_related("repository")
        .order_by("-last_attempted_at")
    )

    results = []

    for record in sync_records:
        results.append({
            "id": record.id,
            "repository": {
                "id": record.repository.id,
                "name": record.repository.name,
                "full_name": record.repository.full_name,
                "github_url": record.repository.github_url,
            },
            "status": record.status,
            "is_access_blocked": record.is_access_blocked,
            "last_attempted_at": record.last_attempted_at,
            "last_successful_at": record.last_successful_at,
            "failure_reason": record.failure_reason,
            "error_code": record.error_code,
            "stage_results": record.stage_results,
            "updated_at": record.updated_at,
        })

    total = len(results)

    return Response({
        "total_repositories": total,
        "successful": sum(
            1 for item in results if item["status"] == "success"
        ),
        "partial": sum(
            1 for item in results if item["status"] == "partial"
        ),
        "failed": sum(
            1 for item in results if item["status"] == "failed"
        ),
        "blocked": sum(
            1 for item in results if item["status"] == "blocked"
        ),
        "pending": sum(
            1 for item in results if item["status"] == "pending"
        ),
        "repositories": results,
    })



@api_view(["POST"])
@permission_classes([IsAuthenticated])
def create_sync_job(request):
    """
    Create and automatically start a GitHub synchronization job.
    """

    if not hasattr(request.user, "github_account"):
        return Response(
            {"error": "Connect your GitHub account first."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Avoid creating multiple simultaneous jobs.
    active_job = SyncJob.objects.filter(
        user=request.user,
        status__in=["queued", "running"],
    ).first()

    if active_job:
        return Response(
            {
                "job_id": str(active_job.id),
                "status": active_job.status,
                "message": "A synchronization job is already in progress.",
            },
            status=status.HTTP_202_ACCEPTED,
        )

    job = SyncJob.objects.create(
        user=request.user,
        status="queued",
        current_stage="queued",
        progress=0,
        message="Synchronization job created.",
    )

    # Start processing in the background.
    try:
        start_sync_job(job.id)
    except Exception as error:
        logger.exception("Unable to start sync job.")

        job.status = "failed"
        job.error_message = str(error)
        job.message = "Unable to start synchronization."
        job.completed_at = timezone.now()
        job.save()

        return Response(
            {"error": "Unable to start synchronization."},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return Response(
        {
            "job_id": str(job.id),
            "status": "queued",
            "message": "Synchronization started.",
        },
        status=status.HTTP_202_ACCEPTED,
    )

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def sync_job_status(request, job_id):
    """
    Return synchronization progress for the authenticated user.
    """
    try:
        job = SyncJob.objects.get(
            id=job_id,
            user=request.user,
        )
    except SyncJob.DoesNotExist:
        return Response(
            {"error": "Synchronization job not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    return Response(
        {
            "job_id": str(job.id),
            "status": job.status,
            "current_stage": job.current_stage,
            "progress": job.progress,
            "message": job.message,
            "result": job.result,
            "error_message": job.error_message,
            "created_at": job.created_at,
            "started_at": job.started_at,
            "completed_at": job.completed_at,
        },
        status=status.HTTP_200_OK,
    )