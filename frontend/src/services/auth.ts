const API_BASE_URL =
  `${import.meta.env.VITE_API_BASE_URL || "http://localhost:8000"}/api`;
export interface GitHubProfile {
  username: string;
  avatar_url: string;
}

export interface AuthUser {
  authenticated: boolean;
  username: string;
  github: GitHubProfile | null;
}

export async function getCsrfToken(): Promise<string> {
  const response = await fetch(`${API_BASE_URL}/auth/csrf/`, {
    credentials: "include",
  });

  if (!response.ok) {
    throw new Error("Unable to initialize CSRF protection");
  }

  const data = await response.json();
  return data.csrfToken;
}

export function startGitHubLogin(): void {
  window.location.assign(`${API_BASE_URL}/auth/github/login/`);
}

export async function getCurrentUser(): Promise<AuthUser | null> {
  const response = await fetch(`${API_BASE_URL}/auth/me/`, {
    credentials: "include",
  });

  if (response.status === 401) {
    return null;
  }

  if (!response.ok) {
    throw new Error("Unable to fetch current user");
  }

  return response.json();
}

export async function logoutUser(): Promise<void> {
  const csrfToken = await getCsrfToken();

  const response = await fetch(`${API_BASE_URL}/auth/logout/`, {
    method: "POST",
    credentials: "include",
    headers: {
      "X-CSRFToken": csrfToken,
    },
  });

  if (!response.ok) {
    throw new Error("Logout failed");
  }
}