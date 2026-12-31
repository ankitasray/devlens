const API_BASE_URL =
  `${import.meta.env.VITE_API_BASE_URL || "http://localhost:8000"}/api`;
export interface RepositoryHealth {
  repository_name: string;
  repository_url: string;
  stars_count: number;
  open_issues_count: number;
  open_prs_count: number;
  forks_count: number;
  watchers_count: number;
  last_pushed_at: string | null;
  health_score: number;
  health_status: string;
  checked_at: string;
}

export async function getRepositoryHealth(): Promise<RepositoryHealth[]> {
  const response = await fetch(
    `${API_BASE_URL}/repositories/health/`,
    {
    credentials: "include",
  }
  );

  if (!response.ok) {
    throw new Error("Unable to fetch repository health");
  }

  return response.json();
}
