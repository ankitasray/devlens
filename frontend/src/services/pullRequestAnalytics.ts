const API_BASE_URL =
  `${import.meta.env.VITE_API_BASE_URL || "http://localhost:8000"}/api`;
export interface PullRequestAnalytics {
  total_prs: number;
  open_prs: number;
  merged_prs: number;
  closed_prs: number;
  merge_rate: number;
  average_merge_time_hours: number;
  pr_activity: {
    date: string;
    total: number;
  }[];
  top_contributors: {
    author: string;
    total: number;
  }[];
  top_repositories: {
    repository__full_name: string;
    total: number;
  }[];
  recent_pull_requests: {
    number: number;
    title: string;
    repository: string;
    author: string;
    state: string;
    is_merged: boolean;
    is_draft: boolean;
    created_at: string;
    merged_at: string | null;
    github_url: string;
  }[];
}

export async function getPullRequestAnalytics(): Promise<PullRequestAnalytics> {
  const response = await fetch(
    `${API_BASE_URL}/analytics/pull-requests/`,
    {
    credentials: "include",
  }
  );

  if (!response.ok) {
    throw new Error("Unable to fetch pull request analytics");
  }

  return response.json();
}
