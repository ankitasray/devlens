
from django.core.management.base import BaseCommand

from repositories.models import Repository
from repositories.services.repository_health import sync_repository_health


class Command(BaseCommand):
    help = "Sync GitHub repository health metrics"

    def handle(self, *args, **options):
        repositories = Repository.objects.filter(
            is_private=False
        )

        total = repositories.count()

        self.stdout.write(
            f"Checking health for {total} repositories..."
        )

        successful = 0
        failed = 0

        for repository in repositories.iterator():
            try:
                score, status = sync_repository_health(repository)

                successful += 1

                self.stdout.write(
                    self.style.SUCCESS(
                        f"{repository.full_name}: {score}/100 ({status})"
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
                f"Finished! Successful: {successful}, Failed: {failed}"
            )
        )
