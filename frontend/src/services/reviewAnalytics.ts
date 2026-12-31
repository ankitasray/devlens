const API_BASE_URL =
  `${import.meta.env.VITE_API_BASE_URL || "http://localhost:8000"}/api`;
export interface ReviewAnalytics {
  total_reviews: number;
  approved_reviews: number;
  changes_requested: number;
  commented_reviews: number;
  total_reviewers: number;
  average_first_review_hours: number;
  top_reviewers: {
    reviewer: string;
    total: number;
  }[];
  daily_activity: {
    date: string;
    total: number;
  }[];
}

export async function getReviewAnalytics(): Promise<ReviewAnalytics> {
  const response = await fetch(`${API_BASE_URL}/analytics/reviews/`,
    {
    credentials: "include",
  }
  );

  if (!response.ok) {
    throw new Error("Unable to fetch review analytics");
  }

  return response.json();
}