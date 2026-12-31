
import { useEffect, useState } from "react";
import {
  Flame,
  Trophy,
  CalendarCheck,
  TrendingUp,
  CalendarDays,
  Clock,
} from "lucide-react";

import {
  getDeveloperInsights,
  type DeveloperInsights as InsightsData,
} from "../services/insights";

import "./DeveloperInsights.css";

export default function DeveloperInsights() {
  const [data, setData] = useState<InsightsData | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    getDeveloperInsights()
      .then(setData)
      .catch((err) => setError(err.message));
  }, []);

  if (error) {
    return <p className="insights-error">{error}</p>;
  }

  if (!data) {
    return <p className="insights-loading">Loading developer insights...</p>;
  }

  const cards = [
    {
      title: "Current streak",
      value: `${data.current_streak} days`,
      description: "Consecutive active days",
      icon: <Flame />,
      color: "orange",
    },
    {
      title: "Longest streak",
      value: `${data.longest_streak} days`,
      description: "Your personal record",
      icon: <Trophy />,
      color: "purple",
    },
    {
      title: "Active days",
      value: data.active_days.toLocaleString(),
      description: "Days with contributions",
      icon: <CalendarCheck />,
      color: "green",
    },
    {
      title: "Daily average",
      value: data.average_commits_per_active_day.toFixed(2),
      description: "Commits per active day",
      icon: <TrendingUp />,
      color: "blue",
    },
  ];

  return (
    <section className="developer-insights">
      <div className="insights-heading">
        <div>
          <h2>Developer Insights</h2>
          <p>Your coding consistency at a glance</p>
        </div>
      </div>

      <div className="insights-grid">
        {cards.map((card) => (
          <article className="insight-card" key={card.title}>
            <div className={`insight-icon ${card.color}`}>
              {card.icon}
            </div>

            <p className="insight-title">{card.title}</p>
            <h3>{card.value}</h3>
            <span>{card.description}</span>
          </article>
        ))}
      </div>

      <div className="insights-details">
        <article className="insight-detail">
          <CalendarDays />
          <div>
            <span>Most productive day</span>
            <strong>
              {data.most_productive_day.commits} commits
            </strong>
            <small>
              {data.most_productive_day.date}
            </small>
          </div>
        </article>

        <article className="insight-detail">
          <Clock />
          <div>
            <span>Weekday activity</span>
            <strong>{data.weekday_commits} commits</strong>
            <small>Monday – Friday</small>
          </div>
        </article>

        <article className="insight-detail">
          <CalendarCheck />
          <div>
            <span>Weekend activity</span>
            <strong>{data.weekend_commits} commits</strong>
            <small>Saturday – Sunday</small>
          </div>
        </article>
      </div>
    </section>
  );
}
