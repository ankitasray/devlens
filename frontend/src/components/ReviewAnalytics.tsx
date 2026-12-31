import { useEffect, useState } from "react";
import {
  CheckCircle2,
  MessageSquare,
  Users,
  Clock3,
  GitPullRequest,
  AlertCircle,
} from "lucide-react";

import {
  getReviewAnalytics,
  type ReviewAnalytics as ReviewData,
} from "../services/reviewAnalytics";

import "./ReviewAnalytics.css";

export default function ReviewAnalytics() {
  const [data, setData] = useState<ReviewData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    getReviewAnalytics()
      .then(setData)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <p>Loading review analytics...</p>;
  if (error) return <p className="review-error">{error}</p>;
  if (!data) return null;

  const metrics = [
    {
      label: "Total Reviews",
      value: data.total_reviews,
      icon: MessageSquare,
      color: "purple",
    },
    {
      label: "Approved",
      value: data.approved_reviews,
      icon: CheckCircle2,
      color: "green",
    },
    {
      label: "Changes Requested",
      value: data.changes_requested,
      icon: AlertCircle,
      color: "orange",
    },
    {
      label: "Active Reviewers",
      value: data.total_reviewers,
      icon: Users,
      color: "blue",
    },
  ];

  const maxActivity = Math.max(
    1,
    ...data.daily_activity.map((day) => day.total)
  );

  const averageHours = data.average_first_review_hours;

  const averageReviewTime =
    averageHours < 24
      ? `${averageHours.toFixed(1)} hours`
      : `${(averageHours / 24).toFixed(1)} days`;

  return (
    <section className="review-section">
      <div className="review-heading">
        <div>
          <span className="section-eyebrow">CODE COLLABORATION</span>
          <h2>Code Review Insights</h2>
          <p>Understand how code reviews happen across repositories.</p>
        </div>

        <span className="review-period">Last 90 days</span>
      </div>

      <div className="review-metrics">
        {metrics.map((metric) => {
          const Icon = metric.icon;

          return (
            <div className="review-card" key={metric.label}>
              <div className={`review-icon ${metric.color}`}>
                <Icon size={20} />
              </div>

              <span>{metric.label}</span>
              <strong>{metric.value.toLocaleString()}</strong>
            </div>
          );
        })}
      </div>

      <div className="review-panels">
        <div className="review-panel">
          <div className="review-panel-heading">
            <div>
              <h3>Average Time to First Review</h3>
              <p>Time between PR creation and its first review</p>
            </div>
            <Clock3 size={20} />
          </div>

          <strong className="review-big-number">
            {averageReviewTime}
          </strong>

          <p className="review-helper">
            Calculated across pull requests that have received reviews.
          </p>
        </div>

        <div className="review-panel">
          <h3>Review Breakdown</h3>
          <p className="review-helper">Review submission outcomes</p>

          <div className="review-breakdown-row">
            <span>Approved</span>
            <strong>{data.approved_reviews}</strong>
          </div>

          <div className="review-breakdown-row">
            <span>Changes requested</span>
            <strong>{data.changes_requested}</strong>
          </div>

          <div className="review-breakdown-row">
            <span>Commented</span>
            <strong>{data.commented_reviews}</strong>
          </div>
        </div>
      </div>

      <div className="review-panel">
        <div className="review-panel-heading">
          <div>
            <h3>Review Activity</h3>
            <p>Daily review submissions over the last 90 days</p>
          </div>
          <GitPullRequest size={20} />
        </div>

        <div className="review-chart">
          {data.daily_activity.map((day) => (
            <div
              className="review-chart-bar"
              key={day.date}
              title={`${day.total} reviews on ${day.date}`}
            >
              <div
                style={{
                  height: `${(day.total / maxActivity) * 100}%`,
                }}
              />
            </div>
          ))}
        </div>
      </div>

      <div className="review-panel">
        <h3>Top Reviewers</h3>
        <p className="review-helper">Ranked by submitted reviews</p>

        {data.top_reviewers.length === 0 ? (
          <p>No reviewer data available yet.</p>
        ) : (
          data.top_reviewers.map((reviewer, index) => (
            <div className="review-ranking" key={reviewer.reviewer}>
              <span className="review-rank">{index + 1}</span>
              <span className="reviewer-name">{reviewer.reviewer}</span>
              <strong>{reviewer.total} reviews</strong>
            </div>
          ))
        )}
      </div>
    </section>
  );
}