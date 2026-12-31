
import requests

from django.db import transaction

from repositories.models import Repository
from accounts.models import GitHubAccount


GITHUB_API_URL = "https://api.github.com"


def get_authenticated_github_session(token):
    session = requests.Session()
    session.headers.update({
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "DevLens",
    })
    return session


def fetch_authenticated_repositories(token):
    """
    Fetch public repositories owned by the authenticated GitHub user.
    Uses OAuth authentication and pagination.
    """
    session = get_authenticated_github_session(token)

    repositories = []
    page = 1

    while True:
        response = session.get(
            f"{GITHUB_API_URL}/user/repos",
            params={
                "visibility": "public",
                "affiliation": "owner",
                "per_page": 100,
                "page": page,
                "sort": "updated",
            },
            timeout=20,
        )

        response.raise_for_status()
        data = response.json()

        if not data:
            break

        repositories.extend(data)
        page += 1

    return repositories


@transaction.atomic
def sync_user_github_repositories(github_account, token):
    """
    Sync public repositories owned by one authenticated DevLens account.

    Existing repository records belonging to another account are never
    reassigned to this account.
    """
    github_repositories = fetch_authenticated_repositories(token)

    synced_repositories = []
    skipped_count = 0

    for repo in github_repositories:
        repository = (
            Repository.objects
            .select_for_update()
            .filter(github_repo_id=repo["id"])
            .first()
        )

        if repository and repository.github_account_id != github_account.id:
            skipped_count += 1
            continue

        defaults = {
            "github_account": github_account,
            "name": repo["name"],
            "full_name": repo["full_name"],
            "description": repo.get("description"),
            "language": repo.get("language"),
            "stars_count": repo.get("stargazers_count", 0),
            "is_private": repo.get("private", False),
            "github_url": repo["html_url"],
        }

        if repository:
            for field, value in defaults.items():
                setattr(repository, field, value)
            repository.save()
        else:
            repository = Repository.objects.create(
                github_repo_id=repo["id"],
                **defaults,
            )

        synced_repositories.append(repository)

    return {
        "repositories": synced_repositories,
        "synced_count": len(synced_repositories),
        "skipped_count": skipped_count,
    }

def is_repository_access_blocked(error):
    response = getattr(error, "response", None)

    if response is None:
        return False

    if response.status_code != 403:
        return False

    try:
        error_data = response.json()
    except ValueError:
        return False

    return error_data.get("message") == "Repository access blocked"