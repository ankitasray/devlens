
import logging
import threading

from django.db import close_old_connections

from repositories.models import SyncJob
from repositories.services.sync_jobs import execute_sync_job


logger = logging.getLogger(__name__)


def process_sync_job(job_id):
    """
    Execute a sync job in a background thread.
    """

    close_old_connections()

    try:
        job = SyncJob.objects.select_related("user").get(
            id=job_id
        )

        # Prevent duplicate execution.
        if job.status != "queued":
            return

        job.status = "running"
        job.current_stage = "repositories"
        job.progress = 2
        job.message = "Starting GitHub synchronization."
        from django.utils import timezone
        job.started_at = timezone.now()
        job.save()

        execute_sync_job(job)

    except Exception as error:
        logger.exception(
            "Background sync job failed: %s",
            job_id,
        )

        try:
            job = SyncJob.objects.get(id=job_id)

            job.status = "failed"
            job.current_stage = "completed"
            job.message = "Synchronization failed."
            job.error_message = str(error)
            from django.utils import timezone
            job.completed_at = timezone.now()
            job.save()

        except SyncJob.DoesNotExist:
            logger.error("Sync job not found: %s", job_id)

    finally:
        close_old_connections()


def start_sync_job(job_id):
    """
    Start the synchronization job without blocking the API response.
    """

    thread = threading.Thread(
        target=process_sync_job,
        args=(str(job_id),),
        daemon=True,
    )

    thread.start()
