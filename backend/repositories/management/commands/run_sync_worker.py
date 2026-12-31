
import logging
import time

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from repositories.models import SyncJob
from repositories.services.sync_jobs import execute_sync_job


logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Run the DevLens database-backed synchronization worker"

    def add_arguments(self, parser):
        parser.add_argument(
            "--poll-interval",
            type=float,
            default=3,
            help="Seconds to wait between checking for jobs",
        )

        parser.add_argument(
            "--once",
            action="store_true",
            help="Process one queued job and exit",
        )

    def claim_next_job(self):
        """
        Claim the oldest queued job.

        Run only one worker process with the current SQLite setup.
        """

        with transaction.atomic():
            job = (
                SyncJob.objects
                .select_for_update()
                .filter(status="queued")
                .order_by("created_at")
                .first()
            )

            if job is None:
                return None

            job.status = "running"
            job.current_stage = "repositories"
            job.progress = 0
            job.message = "Worker started synchronization."
            job.started_at = timezone.now()

            job.save(
                update_fields=[
                    "status",
                    "current_stage",
                    "progress",
                    "message",
                    "started_at",
                    "updated_at",
                ]
            )

            return job.id

    def process_job(self, job_id):
        job = SyncJob.objects.get(id=job_id)

        self.stdout.write(
            self.style.SUCCESS(
                f"Starting synchronization job {job.id}"
            )
        )

        try:
            result = execute_sync_job(job)

            self.stdout.write(
                self.style.SUCCESS(
                    f"Job {job.id} finished: {result['status']}"
                )
            )

        except Exception as error:
            logger.exception(
                "Synchronization job %s failed",
                job.id,
            )

            job.status = "failed"
            job.current_stage = "completed"
            job.progress = 100
            job.message = "Synchronization failed."
            job.error_message = str(error)
            job.completed_at = timezone.now()

            job.save(
                update_fields=[
                    "status",
                    "current_stage",
                    "progress",
                    "message",
                    "error_message",
                    "completed_at",
                    "updated_at",
                ]
            )

            self.stderr.write(
                self.style.ERROR(
                    f"Job {job.id} failed: {error}"
                )
            )

    def handle(self, *args, **options):
        poll_interval = options["poll_interval"]
        once = options["once"]

        self.stdout.write(
            self.style.SUCCESS(
                "DevLens synchronization worker started."
            )
        )

        while True:
            job_id = self.claim_next_job()

            if job_id is None:
                if once:
                    self.stdout.write(
                        "No queued jobs found."
                    )
                    break

                time.sleep(poll_interval)
                continue

            self.process_job(job_id)

            if once:
                break
