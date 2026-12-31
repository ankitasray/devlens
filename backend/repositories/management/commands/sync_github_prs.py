from django.core.management.base import BaseCommand

from repositories.models import Repository
from repositories.services.pull_requests import (
    sync_repository_pull_requests,
)


class Command(BaseCommand):
    help = "Sync GitHub pull requests for public repositories"

    def handle(self, *args, **options):
        repositories = Repository.objects.filter(is_private=False)

        successful = 0
        failed = 0
        total_prs = 0

        for repository in repositories.iterator():
            try:
                count = sync_repository_pull_requests(repository)

                successful += 1
                total_prs += count

                self.stdout.write(
                    self.style.SUCCESS(
                        f"{repository.full_name}: {count} PRs synced"
                    )
                )

            except Exception as error:
                failed += 1

                self.stdout.write(
                    self.style.ERROR(
                        f"{repository.full_name}: {error}"
                    )
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"Finished! Repositories: {successful} successful, "
                f"{failed} failed. Total PRs synced: {total_prs}"
            )
        )