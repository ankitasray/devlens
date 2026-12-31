from django.contrib import admin
from .models import GitHubAccount


@admin.register(GitHubAccount)
class GitHubAccountAdmin(admin.ModelAdmin):

    list_display = (
        "github_username",
        "github_user_id",
        "user",
        "created_at"
    )

    search_fields = ("github_username", "user__username")