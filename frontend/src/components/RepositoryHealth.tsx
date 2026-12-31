import { useEffect, useMemo, useState } from "react";
import {
  GitFork,
  Star,
  CircleAlert,
  GitPullRequest,
  Clock,
  ExternalLink,
  ChevronDown,
  ChevronUp,
  Search,
} from "lucide-react";

import {
  getRepositoryHealth,
  type RepositoryHealth as RepositoryHealthData,
} from "../services/repositoryHealth";

import "./RepositoryHealth.css";

type HealthFilter =
  | "all"
  | "healthy"
  | "moderate"
  | "needs-attention"
  | "inactive";

const INITIAL_VISIBLE_COUNT = 3;

const FILTERS: { label: string; value: HealthFilter }[] = [
  { label: "All", value: "all" },
  { label: "Healthy", value: "healthy" },
  { label: "Moderate", value: "moderate" },
  { label: "Needs attention", value: "needs-attention" },
  { label: "Inactive", value: "inactive" },
];

function normalizeStatus(status: string) {
  return status.toLowerCase().trim().replace(/\s+/g, "-");
}

function formatLastPush(value: string | null) {
  if (!value) return "No push date available";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return "Unknown";

  return `Last push: ${date.toLocaleDateString()}`;
}

function formatCheckedDate(value: string) {
  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return "Unknown";

  return date.toLocaleDateString();
}

export default function RepositoryHealth() {
  const [repositories, setRepositories] = useState<
    RepositoryHealthData[]
  >([]);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [expanded, setExpanded] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [activeFilter, setActiveFilter] =
    useState<HealthFilter>("all");

  useEffect(() => {
    let cancelled = false;

    getRepositoryHealth()
      .then((result) => {
        if (!cancelled) {
          setRepositories(result);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : "Unable to load repository health."
          );
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, []);

  const summary = useMemo(() => {
    return {
      total: repositories.length,
      healthy: repositories.filter(
        (repo) => normalizeStatus(repo.health_status) === "healthy"
      ).length,
      moderate: repositories.filter(
        (repo) => normalizeStatus(repo.health_status) === "moderate"
      ).length,
      needsAttention: repositories.filter(
        (repo) =>
          normalizeStatus(repo.health_status) === "needs-attention"
      ).length,
      inactive: repositories.filter(
        (repo) => normalizeStatus(repo.health_status) === "inactive"
      ).length,
    };
  }, [repositories]);

  const filteredRepositories = useMemo(() => {
    const query = searchQuery.trim().toLowerCase();

    return repositories.filter((repo) => {
      const matchesSearch = repo.repository_name
        .toLowerCase()
        .includes(query);

      const matchesFilter =
        activeFilter === "all" ||
        normalizeStatus(repo.health_status) === activeFilter;

      return matchesSearch && matchesFilter;
    });
  }, [repositories, searchQuery, activeFilter]);

  const visibleRepositories = expanded
    ? filteredRepositories
    : filteredRepositories.slice(0, INITIAL_VISIBLE_COUNT);

  if (loading) {
    return (
      <section className="repository-health-section">
        <p className="repo-health-message">
          Loading repository health...
        </p>
      </section>
    );
  }

  if (error) {
    return (
      <section className="repository-health-section">
        <p className="repo-health-error">{error}</p>
      </section>
    );
  }

  if (repositories.length === 0) {
    return (
      <section className="repository-health-section">
        <p className="repo-health-message">
          No repository health data yet. Run the GitHub sync first.
        </p>
      </section>
    );
  }

  return (
    <section className="repository-health-section">
      <div className="repository-health-heading">
        <div>
          <h2>Repository Health</h2>
          <p>
            Monitor the maintenance status of your repositories.
          </p>
        </div>

        <span className="repository-count">
          {summary.total} repositories
        </span>
      </div>

      {/* Health summary */}

      <div className="repo-health-summary">
        <button
          className={`health-summary-card all ${
            activeFilter === "all" ? "selected" : ""
          }`}
          onClick={() => {
            setActiveFilter("all");
            setExpanded(true);
          }}
        >
          <strong>{summary.total}</strong>
          <span>All repositories</span>
        </button>

        <button
          className={`health-summary-card healthy ${
            activeFilter === "healthy" ? "selected" : ""
          }`}
          onClick={() => {
            setActiveFilter("healthy");
            setExpanded(true);
          }}
        >
          <strong>{summary.healthy}</strong>
          <span>Healthy</span>
        </button>

        <button
          className={`health-summary-card moderate ${
            activeFilter === "moderate" ? "selected" : ""
          }`}
          onClick={() => {
            setActiveFilter("moderate");
            setExpanded(true);
          }}
        >
          <strong>{summary.moderate}</strong>
          <span>Moderate</span>
        </button>

        <button
          className={`health-summary-card attention ${
            activeFilter === "needs-attention" ? "selected" : ""
          }`}
          onClick={() => {
            setActiveFilter("needs-attention");
            setExpanded(true);
          }}
        >
          <strong>{summary.needsAttention}</strong>
          <span>Needs attention</span>
        </button>

        <button
          className={`health-summary-card inactive ${
            activeFilter === "inactive" ? "selected" : ""
          }`}
          onClick={() => {
            setActiveFilter("inactive");
            setExpanded(true);
          }}
        >
          <strong>{summary.inactive}</strong>
          <span>Inactive</span>
        </button>
      </div>

      {/* Search and filters */}

      <div className="repo-health-toolbar">
        <div className="repo-health-search">
          <Search size={16} />

          <input
            type="text"
            placeholder="Search repositories..."
            value={searchQuery}
            onChange={(event) => {
              setSearchQuery(event.target.value);
              setExpanded(true);
            }}
            aria-label="Search repositories"
          />
        </div>

        <div className="repo-health-filters">
          {FILTERS.map((filter) => (
            <button
              key={filter.value}
              className={`repo-filter-button ${
                activeFilter === filter.value ? "active" : ""
              }`}
              onClick={() => {
                setActiveFilter(filter.value);
                setExpanded(true);
              }}
            >
              {filter.label}
            </button>
          ))}
        </div>
      </div>

      {/* Repository cards */}

      <div className="repository-health-list">
        {visibleRepositories.map((repo) => {
          const statusClass = normalizeStatus(repo.health_status);

          return (
            <article
              className="repository-health-card"
              key={repo.repository_name}
            >
              <div className="repo-health-top">
                <div className="repo-health-name">
                  <h3>{repo.repository_name}</h3>

                  <span
                    className={`repo-health-status ${statusClass}`}
                  >
                    {repo.health_status}
                  </span>
                </div>

                <a
                  href={repo.repository_url}
                  target="_blank"
                  rel="noreferrer"
                  aria-label={`Open ${repo.repository_name} on GitHub`}
                >
                  <ExternalLink size={17} />
                </a>
              </div>

              <div className="repo-health-score-row">
                <div className="repo-health-score">
                  <strong>{repo.health_score}</strong>
                  <span>/100 health score</span>
                </div>

                <div
                  className="repo-health-progress"
                  role="progressbar"
                  aria-valuenow={repo.health_score}
                  aria-valuemin={0}
                  aria-valuemax={100}
                  aria-label={`${repo.repository_name} health score`}
                >
                  <div
                    style={{
                      width: `${Math.min(
                        100,
                        Math.max(0, repo.health_score)
                      )}%`,
                    }}
                  />
                </div>
              </div>

              <div className="repo-health-metrics">
                <span>
                  <Star size={14} />
                  {repo.stars_count} stars
                </span>

                <span>
                  <GitFork size={14} />
                  {repo.forks_count} forks
                </span>

                <span>
                  <CircleAlert size={14} />
                  {repo.open_issues_count} issues
                </span>

                <span>
                  <GitPullRequest size={14} />
                  {repo.open_prs_count} PRs
                </span>
              </div>

              <div className="repo-health-footer">
                <span>
                  <Clock size={13} />
                  {formatLastPush(repo.last_pushed_at)}
                </span>

                <small>
                  Checked {formatCheckedDate(repo.checked_at)}
                </small>
              </div>
            </article>
          );
        })}
      </div>

      {filteredRepositories.length === 0 && (
        <div className="repo-health-empty">
          <Search size={22} />
          <strong>No repositories found</strong>
          <span>
            Try another search term or change the selected filter.
          </span>

          <button
            onClick={() => {
              setSearchQuery("");
              setActiveFilter("all");
              setExpanded(true);
            }}
          >
            Clear filters
          </button>
        </div>
      )}

      {/* Expand / collapse */}

      {filteredRepositories.length > INITIAL_VISIBLE_COUNT && (
        <button
          className="repo-health-toggle"
          onClick={() => setExpanded((previous) => !previous)}
        >
          {expanded ? (
            <>
              Show less <ChevronUp size={17} />
            </>
          ) : (
            <>
              Show all {filteredRepositories.length} repositories
              <ChevronDown size={17} />
            </>
          )}
        </button>
      )}
    </section>
  );
}
