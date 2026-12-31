from rest_framework import serializers
from .models import Repository
from .models import RepositoryHealth
from .models import PullRequest



class RepositoryHealthSerializer(serializers.ModelSerializer):
    repository_name = serializers.CharField(
        source="repository.full_name",
        read_only=True,
    )

    repository_url = serializers.URLField(
        source="repository.github_url",
        read_only=True,
    )

    stars_count = serializers.IntegerField(
        source="repository.stars_count",
        read_only=True,
    )

    class Meta:
        model = RepositoryHealth
        fields = [
            "repository_name",
            "repository_url",
            "stars_count",
            "open_issues_count",
            "open_prs_count",
            "forks_count",
            "watchers_count",
            "last_pushed_at",
            "health_score",
            "health_status",
            "checked_at",
        ]
class RepositorySerializer(serializers.ModelSerializer):

    class Meta:
        model = Repository

        fields = [
            "id",
            "github_repo_id",
            "name",
            "full_name",
            "description",
            "language",
            "stars_count",
            "is_private",
            "github_url",
            "created_at",
        ]

class PullRequestSerializer(serializers.ModelSerializer):
    repository_name = serializers.CharField(
        source="repository.full_name",
        read_only=True,
    )

    class Meta:
        model = PullRequest
        fields = [
            "github_pr_id",
            "number",
            "title",
            "repository_name",
            "state",
            "is_merged",
            "is_draft",
            "author",
            "created_at",
            "closed_at",
            "merged_at",
            "github_url",
        ]