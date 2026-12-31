from django.conf import settings
from django.db import models


class GitHubAccount(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="github_account"
    )

    github_user_id = models.BigIntegerField(unique=True)

    github_username = models.CharField(max_length=255)

    avatar_url = models.URLField(blank=True, null=True)
    
    # Encrypted using Fernet before saving.
    encrypted_access_token = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.github_username