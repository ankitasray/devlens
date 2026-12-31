
import { useEffect, useState } from "react";
import {
  GitPullRequest,
  GitMerge,
  Clock3,
  CircleDot,
  CheckCircle2,
  ExternalLink,
  GitPullRequestArrow,
} from "lucide-react";

import {
  getPullRequestAnalytics,
  type PullRequestAnalytics as AnalyticsData,
} from "../services/pullRequestAnalytics";

import "./PullRequestAnalytics.css";

function formatDuration(hours: number) {
  if (hours < 24) return `${hours.toFixed(1)} hours`;

  const days = hours / 24;

  if (days < 30) return `${days.toFixed(1)} days`;

  return `${(days / 30).toFixed(1)} months`;
}

function formatDate(date: string) {
  return new Date(date).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

export default function PullRequestAnalytics() {
  const [data, setData] = useState<AnalyticsData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    getPullRequestAnalytics()
      .then(setData)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="pr-loading">Loading pull request analytics...</div>;
  }

  if (error) {
    return <div className="pr-error">{error}</div>;
  }

  if (!data) return null;

  const stats = [
    {
      label: "Total PRs",
      value: data.total_prs,
      icon: GitPullRequest,
      color: "purple",
    },
    {
      label: "Merged PRs",
      value: data.merged_prs,
      icon: GitMerge,
      color: "green",
    },
    {
      label: "Open PRs",
      value: data.open_prs,
      icon: CircleDot,
      color: "blue",
    },
    {
      label: "Closed without merge",
      value: data.closed_prs,
      icon: GitPullRequestArrow,
      color: "orange",
    },
  ];

  const maxActivity = Math.max(
    1,
    ...data.pr_activity.map((item) => item.total)
  );

  return (
    <section className="pr-section">
      <div className="pr-heading">
        <div>
          <span className="section-eyebrow">COLLABORATION ANALYTICS</span>
          <h2>Pull Request Insights</h2>
          <p>Understand your team's pull request workflow.</p>
        </div>

        <span className="pr-period">Last 90 days</span>
      </div>

      <div className="pr-stats-grid">
        {stats.map((stat) => {
          const Icon = stat.icon;

          return (
            <div className="pr-stat-card" key={stat.label}>
              <div className={`pr-stat-icon ${stat.color}`}>
                <Icon size={20} />
              </div>

              <span>{stat.label}</span>
              <strong>{stat.value.toLocaleString()}</strong>
            </div>
          );
        })}
      </div>

      <div className="pr-secondary-grid">
        <div className="pr-panel">
          <div className="pr-panel-heading">
            <div>
              <h3>Merge rate</h3>
              <p>Percentage of completed PRs merged</p>
            </div>
            <GitMerge size={20} />
          </div>

          <div className="merge-rate-value">
            {data.merge_rate.toFixed(1)}%
          </div>

          <div className="merge-progress">
            <div
              style={{
                width: `${Math.min(100, data.merge_rate)}%`,
              }}
            />
          </div>

          <div className="merge-breakdown">
            <span>
              <CheckCircle2 size={15} />
              {data.merged_prs} merged
            </span>
            <span>
              {data.closed_prs} closed unmerged
            </span>
          </div>
        </div>

        <div className="pr-panel">
          <div className="pr-panel-heading">
            <div>
              <h3>Average merge time</h3>
              <p>Time from creation to merge</p>
            </div>
            <Clock3 size={20} />
          </div>

          <div className="merge-rate-value">
            {formatDuration(data.average_merge_time_hours)}
          </div>

          <p className="pr-helper-text">
            Across {data.merged_prs} merged pull requests
          </p>
        </div>
      </div>

      <div className="pr-panel pr-activity-panel">
        <div className="pr-panel-heading">
          <div>
            <h3>Pull Request Activity</h3>
            <p>Daily PR creation over the last 90 days</p>
          </div>
          <GitPullRequest size={20} />
        </div>

        <div className="pr-activity-chart">
          {data.pr_activity.map((item) => (
            <div
              className="pr-activity-bar"
              key={item.date}
              title={`${item.total} PRs on ${formatDate(item.date)}`}
            >
              <div
                className="pr-activity-fill"
                style={{
                  height: `${(item.total / maxActivity) * 100}%`,
                }}
              />
            </div>
          ))}
        </div>

        <div className="pr-chart-labels">
          <span>{data.pr_activity[0]?.date}</span>
          <span>{data.pr_activity[data.pr_activity.length - 1]?.date}</span>
        </div>
      </div>

      <div className="pr-secondary-grid">
        <div className="pr-panel">
          <h3>Top Contributors</h3>
          <p className="pr-panel-subtitle">By PRs created</p>

          {data.top_contributors.length === 0 ? (
            <p>No contributor data available.</p>
          ) : (
            data.top_contributors.map((item, index) => (
              <div className="pr-ranking" key={item.author}>
                <span className="pr-rank">{index + 1}</span>
                <span className="pr-rank-name">{item.author}</span>
                <strong>{item.total}</strong>
              </div>
            ))
          )}
        </div>

        <div className="pr-panel">
          <h3>Top Repositories</h3>
          <p className="pr-panel-subtitle">By PR activity</p>

          {data.top_repositories.length === 0 ? (
            <p>No repository data available.</p>
          ) : (
            data.top_repositories.map((item) => (
              <div
                className="pr-ranking"
                key={item.repository__full_name}
              >
                <span className="pr-rank-name">
                  {item.repository__full_name}
                </span>
                <strong>{item.total}</strong>
              </div>
            ))
          )}
        </div>
      </div>

      <div className="pr-panel pr-recent-panel">
        <div className="pr-panel-heading">
          <div>
            <h3>Recent Pull Requests</h3>
            <p>Latest PR activity across repositories</p>
          </div>
        </div>

        {data.recent_pull_requests.length === 0 ? (
          <p>No pull requests available.</p>
        ) : (
          data.recent_pull_requests.map((pr) => (
            <a
              className="pr-recent-item"
              href={pr.github_url}
              target="_blank"
              rel="noreferrer"
              key={pr.number + pr.repository}
            >
              <div className="pr-recent-icon">
                {pr.is_merged ? (
                  <GitMerge size={19} />
                ) : (
                  <GitPullRequest size={19} />
                )}
              </div>

              <div className="pr-recent-info">
                <strong>{pr.title}</strong>
                <span>
                  {pr.repository} · #{pr.number} · {pr.author}
                </span>
                <span>{formatDate(pr.created_at)}</span>
              </div>

              <span
                className={`pr-status ${
                  pr.is_merged
                    ? "merged"
                    : pr.state === "open"
                    ? "open"
                    : "closed"
                }`}
              >
                {pr.is_merged
                  ? "Merged"
                  : pr.state === "open"
                  ? "Open"
                  : "Closed"}
              </span>

              <ExternalLink size={16} />
            </a>
          ))
        )}
      </div>
    </section>
  );
}
