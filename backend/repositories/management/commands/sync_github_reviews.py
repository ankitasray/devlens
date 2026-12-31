from django.core.management.base import BaseCommand

from repositories.services.reviews import (
    sync_all_pull_request_reviews,
)


class Command(BaseCommand):
    help = "Sync GitHub pull request reviews"

    def handle(self, *args, **options):
        self.stdout.write("Starting review synchronization...")

        result = sync_all_pull_request_reviews()

        self.stdout.write(
            self.style.SUCCESS(
                f"Reviews synced: {result['synced']}"
            )
        )

        self.stdout.write(
            f"Pull requests with sync failures: {result['failed']}"
        )