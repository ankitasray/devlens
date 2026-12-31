
import logging

import requests

from django.utils import timezone

from accounts.services.token_encryption import decrypt_token

from repositories.models import (
    Repository,
    RepositorySyncStatus,
)

from repositories.services.github import (
    sync_user_github_repositories,
)

from repositories.services.commits import (
    sync_repository_commits,
)

from repositories.services.pull_requests import (
    sync_repository_pull_requests,
)

from repositories.services.reviews import (
    sync_all_pull_request_reviews,
)

from repositories.services.repository_health import (
    sync_repository_health,
)


logger = logging.getLogger(__name__)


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


def update_job(job, **fields):
    for field, value in fields.items():
        setattr(job, field, value)

    job.save(
        update_fields=[
            *fields.keys(),
            "updated_at",
        ]
    )


def execute_sync_job(job):
    """
    Execute one user's complete GitHub synchronization job.
    This function runs inside the independent worker process.
    """

    github_account = job.user.github_account

    if not github_account.encrypted_access_token:
        raise ValueError(
            "No GitHub access token is stored. Please reconnect GitHub."
        )

    token = decrypt_token(
        github_account.encrypted_access_token
    )

    failed_items = []

    total_commits_synced = 0
    total_pull_requests_synced = 0
    total_health_updated = 0

    # ----------------------------------
    # 1. Synchronize repositories
    # ----------------------------------

    update_job(
        job,
        current_stage="repositories",
        progress=5,
        message="Fetching your GitHub repositories...",
    )

    repository_result = sync_user_github_repositories(
        github_account,
        token,
    )

    repositories = repository_result["repositories"]

    total_repositories = len(repositories)

    # ----------------------------------
    # 2. Synchronize repository data
    # ----------------------------------

    for index, repository in enumerate(repositories):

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

        # A. Commits
        update_job(
            job,
            current_stage="commits",
            progress=(
                10 + int((index / max(total_repositories, 1)) * 65)
            ),
            message=f"Synchronizing commits: {repository.full_name}",
        )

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

            repository_blocked = details["blocked"]

            failed_items.append({
                "repository": repository.full_name,
                "stage": "commits",
                "error": details["message"],
            })

            logger.exception(
                "Commit sync failed for %s",
                repository.full_name,
            )

        # B. Pull requests
        if not repository_blocked:
            update_job(
                job,
                current_stage="pull_requests",
                message=f"Synchronizing pull requests: {repository.full_name}",
            )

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

                repository_blocked = details["blocked"]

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

        # C. Repository health
        if not repository_blocked:
            update_job(
                job,
                current_stage="health",
                message=f"Updating repository health: {repository.full_name}",
            )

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

                repository_blocked = details["blocked"]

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

        # D. Save repository status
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
    # 3. Synchronize pull request reviews
    # ----------------------------------

    update_job(
        job,
        current_stage="reviews",
        progress=85,
        message="Synchronizing pull request reviews...",
    )

    review_result = sync_all_pull_request_reviews(
        github_account,
        token,
    )

    reviews_synced = review_result["synced"]

    for failure in review_result["failed_pull_requests"]:
        failed_items.append({
            "repository": failure["repository"],
            "stage": "reviews",
            "pull_request": failure["pull_request"],
            "error": failure["error"],
        })

        repository = Repository.objects.filter(
            github_account=github_account,
            full_name=failure["repository"],
        ).first()

        if repository:
            sync_record, _ = RepositorySyncStatus.objects.get_or_create(
                repository=repository
            )

            stage_results = sync_record.stage_results or {}

            review_stage = stage_results.get("reviews", {})

            failed_prs = review_stage.get(
                "failed_pull_requests",
                [],
            )

            failed_prs.append(failure["pull_request"])

            stage_results["reviews"] = {
                "status": "partial",
                "failed_pull_requests": failed_prs,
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
    # 4. Complete the job
    # ----------------------------------

    has_errors = bool(failed_items)

    result = {
        "status": (
            "completed_with_errors"
            if has_errors
            else "success"
        ),
        "repositories_synced": repository_result["synced_count"],
        "repositories_skipped": repository_result["skipped_count"],
        "commits_synced": total_commits_synced,
        "pull_requests_synced": total_pull_requests_synced,
        "reviews_synced": reviews_synced,
        "reviews_failed": review_result["failed"],
        "repository_health_updated": total_health_updated,
        "failed_items": failed_items,
    }

    update_job(
        job,
        status=(
            "completed_with_errors"
            if has_errors
            else "completed"
        ),
        current_stage="completed",
        progress=100,
        message=(
            "Synchronization completed with some errors."
            if has_errors
            else "GitHub synchronization completed successfully."
        ),
        result=result,
        completed_at=timezone.now(),
    )

    return result
