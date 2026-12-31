from django.contrib import admin

from .models import Repository, Commit
from .models import RepositoryHealth
from .models import RepositorySyncStatus
from .models import SyncJob


admin.site.register(SyncJob)
admin.site.register(RepositoryHealth)
admin.site.register(RepositorySyncStatus)
@admin.register(Repository)
class RepositoryAdmin(admin.ModelAdmin):

    list_display = (
        'name',
        'full_name',
        'language',
        'stars_count',
        'is_private'
    )

    search_fields = ('name', 'full_name')

    list_filter = ('language', 'is_private')


@admin.register(Commit)
class CommitAdmin(admin.ModelAdmin):
    list_display = (
        "sha",
        "repository",
        "author_name",
        "committed_at",
    )
    search_fields = (
        "sha",
        "author_name",
        "message",
        "repository__full_name",
    )
    list_filter = ("committed_at",)