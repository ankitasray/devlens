
import { useEffect, useMemo, useState } from "react";
import "./ContributionHeatmap.css";

interface ContributionDay {
  date: string;
  count: number;
}

interface HeatmapResponse {
  start_date: string;
  end_date: string;
  total_commits: number;
  days: ContributionDay[];
}

// const API_URL = "http://127.0.0.1:8000/api/analytics/contributions/";

function getIntensity(count: number, max: number): string {
  if (count === 0) return "level-0";

  const ratio = count / max;

  if (ratio <= 0.25) return "level-1";
  if (ratio <= 0.5) return "level-2";
  if (ratio <= 0.75) return "level-3";

  return "level-4";
}

export default function ContributionHeatmap() {
  const [data, setData] = useState<HeatmapResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function fetchContributions() {
      try {
        const response = await fetch(
          "http://localhost:8000/api/analytics/contributions/",
          {
            credentials: "include",
          }
        );

        if (!response.ok) {
          throw new Error("Failed to fetch contribution data.");
        }

        const result: HeatmapResponse = await response.json();
        setData(result);
      } catch (err) {
        setError(
          err instanceof Error ? err.message : "Something went wrong."
        );
      } finally {
        setLoading(false);
      }
    }

    fetchContributions();
  }, []);

  const weeks = useMemo(() => {
    if (!data) return [];

    const firstDate = new Date(`${data.start_date}T00:00:00`);
    const lastDate = new Date(`${data.end_date}T00:00:00`);

    // Align the first day to Sunday.
    const gridStart = new Date(firstDate);
    gridStart.setDate(gridStart.getDate() - gridStart.getDay());

    const gridEnd = new Date(lastDate);
    gridEnd.setDate(gridEnd.getDate() + (6 - gridEnd.getDay()));

    const dayMap = new Map(
      data.days.map((day) => [day.date, day.count])
    );

    const result: {
      date: string;
      count: number;
      inRange: boolean;
    }[][] = [];

    const current = new Date(gridStart);

    while (current <= gridEnd) {
      const week = [];

      for (let i = 0; i < 7; i++) {
        const date = current.toISOString().slice(0, 10);
        const inRange = date >= data.start_date && date <= data.end_date;

        week.push({
          date,
          count: inRange ? dayMap.get(date) ?? 0 : 0,
          inRange,
        });

        current.setDate(current.getDate() + 1);
      }

      result.push(week);
    }

    return result;
  }, [data]);

  const maxCount = useMemo(() => {
    if (!data?.days.length) return 1;

    return Math.max(...data.days.map((day) => day.count), 1);
  }, [data]);

  const monthLabels = useMemo(() => {
    return weeks.map((week, index) => {
      const firstDay = week[0];
      const date = new Date(`${firstDay.date}T00:00:00`);

      if (date.getDate() <= 7) {
        return {
          index,
          month: date.toLocaleString("en", { month: "short" }),
        };
      }

      return { index, month: "" };
    });
  }, [weeks]);

  if (loading) {
    return <div className="heatmap-status">Loading contributions...</div>;
  }

  if (error || !data) {
    return (
      <div className="heatmap-status heatmap-error">
        {error || "No contribution data available."}
      </div>
    );
  }

  return (
    <section className="heatmap-card">
      <div className="heatmap-header">
        <div>
          <h2>Contribution Activity</h2>
          <p>
            {data.total_commits.toLocaleString()} contributions in the last year
          </p>
        </div>

        <span className="heatmap-period">Last 365 days</span>
      </div>

      <div className="heatmap-scroll">
        <div className="heatmap-months">
          {monthLabels.map((item) => (
            <span key={item.index}>{item.month}</span>
          ))}
        </div>

        <div className="heatmap-body">
          <div className="heatmap-weekdays">
            <span>Sun</span>
            <span>Mon</span>
            <span>Tue</span>
            <span>Wed</span>
            <span>Thu</span>
            <span>Fri</span>
            <span>Sat</span>
          </div>

          <div className="heatmap-grid">
            {weeks.map((week, weekIndex) => (
              <div className="heatmap-week" key={weekIndex}>
                {week.map((day) => (
                  <div
                    key={day.date}
                    className={`heatmap-cell ${
                      day.inRange
                        ? getIntensity(day.count, maxCount)
                        : "level-empty"
                    }`}
                    title={
                      day.inRange
                        ? `${day.count} commits on ${day.date}`
                        : ""
                    }
                    aria-label={
                      day.inRange
                        ? `${day.count} commits on ${day.date}`
                        : undefined
                    }
                  />
                ))}
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="heatmap-legend">
        <span>Less</span>
        {[0, 1, 2, 3, 4].map((level) => (
          <span
            key={level}
            className={`heatmap-cell level-${level}`}
          />
        ))}
        <span>More</span>
      </div>
    </section>
  );
}
