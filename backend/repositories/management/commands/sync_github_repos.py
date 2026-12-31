from django.core.management.base import BaseCommand, CommandError

from accounts.models import GitHubAccount
from repositories.services.commits import sync_repository_commits


class Command(BaseCommand):
    help = "Synchronise recent commits for a GitHub user"

    def add_arguments(self, parser):
        parser.add_argument(
            "--username",
            type=str,
            required=True
        )

    def handle(self, *args, **options):
        username = options["username"]

        try:
            account = GitHubAccount.objects.get(
                github_username__iexact=username
            )
        except GitHubAccount.DoesNotExist:
            raise CommandError(
                f"GitHub account '{username}' does not exist."
            )

        repositories = account.repositories.filter(
            is_private=False
        )

        total_commits = 0

        for repository in repositories:
            try:
                count = sync_repository_commits(repository)

                total_commits += count

                self.stdout.write(
                    f"{repository.full_name}: {count} commits synced"
                )

            except Exception as error:
                self.stderr.write(
                    self.style.WARNING(
                        f"Failed: {repository.full_name} - {error}"
                    )
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"Finished! Total commits synced: {total_commits}"
            )
        )