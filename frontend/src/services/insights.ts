const API_BASE_URL =
  `${import.meta.env.VITE_API_BASE_URL || "http://localhost:8000"}/api`;
export interface DeveloperInsights {
  current_streak: number;
  longest_streak: number;
  total_commits: number;
  active_days: number;
  average_commits_per_active_day: number;
  most_productive_day: {
    date: string;
    commits: number;
  };
  weekday_commits: number;
  weekend_commits: number;
}

export async function getDeveloperInsights(): Promise<DeveloperInsights> {
  const response = await fetch(
    `${API_BASE_URL}/analytics/insights/`,
    {
    credentials: "include",
  }
  );

  if (!response.ok) {
    throw new Error("Unable to fetch developer insights");
  }

  return response.json();
}
