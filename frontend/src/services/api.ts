const API_BASE_URL =
  `${import.meta.env.VITE_API_BASE_URL || "http://localhost:8000"}/api`;
export interface DailyActivity {
  date: string;
  total: number;
}

export interface ActiveRepository {
  repository__full_name: string;
  total: number;
}

export interface ActiveAuthor {
  author_name: string;
  total: number;
}

export interface RecentCommit {
  repository: string;
  message: string;
  author: string;
  committed_at: string;
  github_url: string;
}

export interface AnalyticsResponse {
  total_commits: number;
  total_repositories: number;
  total_contributors: number;
  daily_activity: DailyActivity[];
  active_repositories: ActiveRepository[];
  active_authors: ActiveAuthor[];
  recent_commits: RecentCommit[];
}

export async function getDeveloperAnalytics(): Promise<AnalyticsResponse> {
  const response = await fetch(`${API_BASE_URL}/analytics/`, {
    method: "GET",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
    },
  });

  if (!response.ok) {
    throw new Error("Unable to fetch developer analytics");
  }

  return response.json();
}
