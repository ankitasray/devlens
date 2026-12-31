import uuid

from django.conf import settings
from django.db import models
from accounts.models import GitHubAccount


class Repository(models.Model):
    github_account = models.ForeignKey(
        GitHubAccount,
        on_delete=models.CASCADE,
        related_name="repositories",
        null=True,
        blank=True
    )
    github_repo_id = models.BigIntegerField(unique=True)
    name = models.CharField(max_length=255)
    full_name = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    language = models.CharField(max_length=100, blank=True, null=True)
    stars_count = models.PositiveIntegerField(default=0)
    is_private = models.BooleanField(default=False)
    github_url = models.URLField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.full_name


class Commit(models.Model):
    repository = models.ForeignKey(
        Repository,
        on_delete=models.CASCADE,
        related_name="commits"
    )
    sha = models.CharField(max_length=40, unique=True)
    author_name = models.CharField(max_length=255, blank=True)
    author_email = models.EmailField(blank=True)
    message = models.TextField()
    committed_at = models.DateTimeField()
    github_url = models.URLField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.repository.full_name} - {self.sha[:7]}"
    



class RepositoryHealth(models.Model):
    repository = models.OneToOneField(
        Repository,
        on_delete=models.CASCADE,
        related_name="health",
    )

    open_issues_count = models.PositiveIntegerField(default=0)
    open_prs_count = models.PositiveIntegerField(default=0)
    forks_count = models.PositiveIntegerField(default=0)
    watchers_count = models.PositiveIntegerField(default=0)

    last_pushed_at = models.DateTimeField(null=True, blank=True)

    health_score = models.PositiveSmallIntegerField(default=0)
    health_status = models.CharField(max_length=30, default="Unknown")

    checked_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.repository.full_name} - {self.health_score}/100"


class PullRequest(models.Model):
    repository = models.ForeignKey(
        Repository,
        on_delete=models.CASCADE,
        related_name="pull_requests"
    )

    github_pr_id = models.BigIntegerField(unique=True)
    number = models.PositiveIntegerField()
    title = models.CharField(max_length=500)

    state = models.CharField(max_length=20)
    is_merged = models.BooleanField(default=False)
    is_draft = models.BooleanField(default=False)

    author = models.CharField(max_length=255, blank=True)

    created_at = models.DateTimeField()
    updated_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    merged_at = models.DateTimeField(null=True, blank=True)

    github_url = models.URLField()

    synced_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.repository.full_name} - #{self.number}"

class PullRequestReview(models.Model):
    pull_request = models.ForeignKey(
        PullRequest,
        on_delete=models.CASCADE,
        related_name="reviews",
    )

    github_review_id = models.BigIntegerField(unique=True)
    reviewer = models.CharField(max_length=255)
    state = models.CharField(max_length=30)
    submitted_at = models.DateTimeField(null=True, blank=True)
    github_url = models.URLField(blank=True)

    synced_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return (
            f"{self.reviewer} - "
            f"{self.pull_request.repository.full_name} "
            f"#{self.pull_request.number}"
        )


class RepositorySyncStatus(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("success", "Success"),
        ("partial", "Partially Successful"),
        ("failed", "Failed"),
        ("blocked", "Access Blocked"),
    ]

    repository = models.OneToOneField(
        Repository,
        on_delete=models.CASCADE,
        related_name="sync_status",
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending",
    )

    last_attempted_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    last_successful_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    is_access_blocked = models.BooleanField(default=False)

    failure_reason = models.TextField(blank=True)

    error_code = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
    )

    # Records the outcome of commits, PRs and health synchronization.
    stage_results = models.JSONField(default=dict, blank=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.repository.full_name} - {self.status}"

class SyncJob(models.Model):

    STATUS_CHOICES = [
        ("queued", "Queued"),
        ("running", "Running"),
        ("completed", "Completed"),
        ("completed_with_errors", "Completed with Errors"),
        ("failed", "Failed"),
    ]

    STAGE_CHOICES = [
        ("queued", "Queued"),
        ("repositories", "Synchronizing Repositories"),
        ("commits", "Synchronizing Commits"),
        ("pull_requests", "Synchronizing Pull Requests"),
        ("reviews", "Synchronizing Reviews"),
        ("health", "Updating Repository Health"),
        ("completed", "Completed"),
    ]

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sync_jobs",
    )

    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default="queued",
        db_index=True,
    )

    current_stage = models.CharField(
        max_length=30,
        choices=STAGE_CHOICES,
        default="queued",
    )

    progress = models.PositiveSmallIntegerField(default=0)

    message = models.CharField(
        max_length=255,
        default="Waiting for synchronization worker",
    )

    result = models.JSONField(default=dict, blank=True)

    error_message = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    started_at = models.DateTimeField(null=True, blank=True)

    completed_at = models.DateTimeField(null=True, blank=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "created_at"]),
            models.Index(fields=["user", "created_at"]),
        ]

    def __str__(self):
        return f"Sync {self.id} - {self.status}"
