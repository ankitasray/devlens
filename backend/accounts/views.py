
import hmac
import secrets
import requests

from django.conf import settings
from django.contrib.auth import get_user_model
from django.http import HttpResponseRedirect
from django.middleware.csrf import get_token
from django.views.decorators.csrf import ensure_csrf_cookie

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from rest_framework.authentication import SessionAuthentication
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import GitHubAccount
from accounts.services.token_encryption import encrypt_token


User = get_user_model()

GITHUB_AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
GITHUB_TOKEN_URL = "https://github.com/login/oauth/access_token"
GITHUB_USER_URL = "https://api.github.com/user"


# --------------------------------------------------
# JWT AUTHENTICATION COOKIES
# --------------------------------------------------

def set_auth_cookies(response, user):
    refresh = RefreshToken.for_user(user)
    access = refresh.access_token

    secure = not settings.DEBUG
    samesite = "None" if secure else "Lax"

    response.set_cookie(
        "devlens_access",
        str(access),
        httponly=True,
        secure=secure,
        samesite=samesite,
        max_age=15 * 60,
        path="/",
    )

    response.set_cookie(
        "devlens_refresh",
        str(refresh),
        httponly=True,
        secure=secure,
        samesite=samesite,
        max_age=7 * 24 * 60 * 60,
        path="/",
    )

    return response


# --------------------------------------------------
# GITHUB OAUTH LOGIN
# --------------------------------------------------

@api_view(["GET"])
@permission_classes([AllowAny])
def github_login(request):
    state = secrets.token_urlsafe(32)

    redirect_uri = (
        f"{settings.BACKEND_URL}/api/auth/github/callback/"
    )

    authorization_url = requests.Request(
        "GET",
        GITHUB_AUTHORIZE_URL,
        params={
            "client_id": settings.GITHUB_CLIENT_ID,
            "redirect_uri": redirect_uri,
            "scope": "read:user user:email",
            "state": state,
        },
    ).prepare().url

    response = HttpResponseRedirect(authorization_url)

    response.set_cookie(
        "devlens_oauth_state",
        state,
        httponly=True,
        secure=not settings.DEBUG,
        samesite="Lax",
        max_age=600,
        path="/",
    )

    return response


# --------------------------------------------------
# GITHUB OAUTH CALLBACK
# --------------------------------------------------

@api_view(["GET"])
@permission_classes([AllowAny])
def github_callback(request):
    code = request.query_params.get("code")
    returned_state = request.query_params.get("state")
    saved_state = request.COOKIES.get("devlens_oauth_state")

    if not code or not returned_state or not saved_state:
        return Response(
            {"error": "Invalid OAuth callback."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Validate browser-bound OAuth state
    if not hmac.compare_digest(returned_state, saved_state):
        return Response(
            {"error": "OAuth state mismatch."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    redirect_uri = (
        f"{settings.BACKEND_URL}/api/auth/github/callback/"
    )

    # Exchange GitHub authorization code for access token
    try:
        token_response = requests.post(
            GITHUB_TOKEN_URL,
            headers={
                "Accept": "application/json",
                "User-Agent": "DevLens",
            },
            data={
                "client_id": settings.GITHUB_CLIENT_ID,
                "client_secret": settings.GITHUB_CLIENT_SECRET,
                "code": code,
                "redirect_uri": redirect_uri,
            },
            timeout=20,
        )

        token_response.raise_for_status()
        token_data = token_response.json()

        github_access_token = token_data.get("access_token")

        if not github_access_token:
            return Response(
                {"error": "GitHub did not return an access token."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Fetch GitHub profile
        github_response = requests.get(
            GITHUB_USER_URL,
            headers={
                "Authorization": f"Bearer {github_access_token}",
                "Accept": "application/vnd.github+json",
                "User-Agent": "DevLens",
            },
            timeout=20,
        )

        github_response.raise_for_status()
        github_user = github_response.json()

    except requests.RequestException:
        return Response(
            {"error": "Unable to communicate with GitHub."},
            status=status.HTTP_502_BAD_GATEWAY,
        )

    # Extract GitHub profile information
    github_id = github_user["id"]
    github_username = github_user["login"]

    # Find existing GitHub account
    account = (
        GitHubAccount.objects
        .filter(github_user_id=github_id)
        .select_related("user")
        .first()
    )

    if account:
        user = account.user

    else:
        username = f"github_{github_id}"

        user = User.objects.create_user(
            username=username
        )

        user.set_unusable_password()
        user.save()

        account = GitHubAccount(
            user=user,
            github_user_id=github_id,
        )

    # Update GitHub account information
    account.github_username = github_username
    account.avatar_url = github_user.get("avatar_url", "")

    account.encrypted_access_token = encrypt_token(
        github_access_token
    )

    account.save()

    # Redirect to frontend and set authentication cookies
    response = HttpResponseRedirect(settings.FRONTEND_URL)

    response.delete_cookie(
        "devlens_oauth_state",
        path="/",
        samesite="Lax",
    )

    return set_auth_cookies(response, user)


# --------------------------------------------------
# CSRF INITIALIZATION
# --------------------------------------------------

@api_view(["GET"])
@permission_classes([AllowAny])
@ensure_csrf_cookie
def csrf_cookie(request):
    return Response({
        "csrfToken": get_token(request)
    })


# --------------------------------------------------
# CURRENT AUTHENTICATED USER
# --------------------------------------------------

@api_view(["GET"])
def current_user(request):
    account = getattr(
        request.user,
        "github_account",
        None,
    )

    return Response({
        "authenticated": True,
        "username": request.user.username,
        "github": {
            "username": account.github_username,
            "avatar_url": account.avatar_url,
        } if account else None,
    })


# --------------------------------------------------
# LOGOUT
# --------------------------------------------------

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout(request):
    SessionAuthentication().enforce_csrf(request)

    response = Response({
        "status": "success",
        "message": "Logged out successfully.",
    })

    response.delete_cookie(
        "devlens_access",
        path="/",
        samesite="None" if not settings.DEBUG else "Lax",
    )

    response.delete_cookie(
        "devlens_refresh",
        path="/",
        samesite="None" if not settings.DEBUG else "Lax",
    )

    return response

@api_view(["POST"])
@permission_classes([AllowAny])
def refresh_auth_token(request):
    # Protect this cookie-based endpoint against CSRF.
    SessionAuthentication().enforce_csrf(request)

    raw_refresh = request.COOKIES.get("devlens_refresh")

    if not raw_refresh:
        return Response(
            {"detail": "Refresh token not found. Please log in again."},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    try:
        refresh = RefreshToken(raw_refresh)
        access = refresh.access_token

        response = Response({
            "authenticated": True,
            "message": "Access token refreshed.",
        })

        response.set_cookie(
            "devlens_access",
            str(access),
            httponly=True,
            secure=not settings.DEBUG,
            samesite="None" if not settings.DEBUG else "Lax",
            max_age=15 * 60,
            path="/",
        )

        return response

    except TokenError:
        return Response(
            {"detail": "Refresh token expired. Please log in again."},
            status=status.HTTP_401_UNAUTHORIZED,
        )