from django.urls import path

from accounts.views import (
    github_login,
    github_callback,
    current_user,
    logout,
    csrf_cookie,
    refresh_auth_token,
)

urlpatterns = [
    path("github/login/", github_login, name="github-login"),
    path("github/callback/", github_callback, name="github-callback"),
    path("me/", current_user, name="current-user"),
    path("logout/", logout, name="logout"),
    path("csrf/", csrf_cookie, name="csrf-cookie"),
    path("refresh/", refresh_auth_token, name="refresh-auth-token"),
]