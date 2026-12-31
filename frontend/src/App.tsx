import { useEffect, useState } from "react";
import { useAuth } from "./context/AuthContext";

import Login from "./components/Login";
import UserProfile from "./components/UserProfile";

import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  BarChart,
  Bar,
} from "recharts";

import {
  RefreshCw,
  LayoutDashboard,
  FolderGit2,
  Activity,
  Menu,
  X,
} from "lucide-react";

import {
  getDeveloperAnalytics,
  type AnalyticsResponse,
} from "./services/api";

import {
  syncGitHubData,
  type SyncResult,
  type SyncProgress,
} from "./services/sync";

import ContributionHeatmap from "./components/ContributionHeatmap";
import DeveloperInsights from "./components/DeveloperInsights";
import RepositoryHealth from "./components/RepositoryHealth";
import PullRequestAnalytics from "./components/PullRequestAnalytics";
import ReviewAnalytics from "./components/ReviewAnalytics";

import "./App.css";

type Page = "overview" | "repositories" | "activity";

function App() {
  const { user, loading: authLoading } = useAuth();

  const [activePage, setActivePage] = useState<Page>("overview");

  const [menuOpen, setMenuOpen] = useState(false);

  const [data, setData] = useState<AnalyticsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [syncing, setSyncing] = useState(false);
  const [syncResult, setSyncResult] = useState<SyncResult | null>(null);
  const [syncError, setSyncError] = useState("");
  const [syncProgress, setSyncProgress] = useState<SyncProgress | null>(null);

  // Close mobile menu using Escape key
  useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setMenuOpen(false);
      }
    }

    window.addEventListener("keydown", handleKeyDown);

    return () => {
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, []);

  // Load developer analytics
  useEffect(() => {
    if (authLoading) return;

    if (!user) {
      setData(null);
      setLoading(false);
      return;
    }

    let cancelled = false;

    async function loadAnalytics() {
      setLoading(true);
      setError("");

      try {
        const result = await getDeveloperAnalytics();

        if (!cancelled) {
          setData(result);
        }
      } catch (err) {
        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : "Something went wrong"
          );
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    loadAnalytics();

    return () => {
      cancelled = true;
    };
  }, [user, authLoading]);

  // GitHub synchronization
  async function handleSync() {
    try {
      setSyncing(true);
      setSyncError("");
      setSyncResult(null);
      setSyncProgress(null);

      const result = await syncGitHubData((progress) => {
        setSyncProgress(progress);
      });

      setSyncResult(result);

      try {
        const updatedAnalytics = await getDeveloperAnalytics();
        setData(updatedAnalytics);
      } catch {
        setSyncError(
          "Synchronization completed, but analytics could not be refreshed. Please reload the page."
        );
      }
    } catch (err) {
      setSyncError(
        err instanceof Error
          ? err.message
          : "Something went wrong during synchronization."
      );
    } finally {
      setSyncing(false);
    }
  }

  // Navigation
  function navigateTo(page: Page) {
    setActivePage(page);
    setMenuOpen(false);
  }

  if (authLoading) {
    return (
      <div className="status-screen">
        Loading DevLens...
      </div>
    );
  }

  if (!user) {
    return <Login />;
  }

  if (loading) {
    return (
      <div className="status-screen">
        Loading your developer analytics...
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="status-screen error">
        {error || "No analytics data available"}
      </div>
    );
  }

  const pageDetails: Record<
    Page,
    {
      title: string;
      breadcrumb: string;
      subtitle: string;
    }
  > = {
    overview: {
      title: "Developer Overview",
      breadcrumb: "Workspace / Overview",
      subtitle:
        "Here's what's happening across your GitHub activity.",
    },
    repositories: {
      title: "Repositories",
      breadcrumb: "Workspace / Repositories",
      subtitle:
        "Explore repository health, maintenance and collaboration.",
    },
    activity: {
      title: "Activity",
      breadcrumb: "Workspace / Activity",
      subtitle:
        "Track your contributions and development activity.",
    },
  };

  const currentPage = pageDetails[activePage];

  // Chart data
  const chartData = data.daily_activity.map((item) => ({
    date: new Date(item.date).toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
    }),
    commits: item.total,
  }));

  const repositoryChartData = data.active_repositories.map((repo) => ({
    name: repo.repository__full_name.split("/")[1],
    commits: repo.total,
  }));

  return (
    <div className="app">

      {/* Mobile overlay */}

      {menuOpen && (
        <button
          className="sidebar-overlay"
          onClick={() => setMenuOpen(false)}
          aria-label="Close navigation menu"
          tabIndex={-1}
        />
      )}

      {/* Sidebar */}

      <aside
        id="devlens-sidebar"
        className={`sidebar ${menuOpen ? "sidebar-open" : ""}`}
      >
        <div className="brand">
          <div className="brand-icon">D</div>
          <span>DevLens</span>
        </div>

        <div className="sidebar-label">
          WORKSPACE
        </div>

        <nav
          className="sidebar-navigation"
          aria-label="Main navigation"
        >
          <button
            type="button"
            className={`nav-item ${
              activePage === "overview" ? "active" : ""
            }`}
            onClick={() => navigateTo("overview")}
            aria-current={
              activePage === "overview" ? "page" : undefined
            }
          >
            <LayoutDashboard size={18} />
            <span>Overview</span>
          </button>

          <button
            type="button"
            className={`nav-item ${
              activePage === "repositories" ? "active" : ""
            }`}
            onClick={() => navigateTo("repositories")}
            aria-current={
              activePage === "repositories" ? "page" : undefined
            }
          >
            <FolderGit2 size={18} />
            <span>Repositories</span>
          </button>

          <button
            type="button"
            className={`nav-item ${
              activePage === "activity" ? "active" : ""
            }`}
            onClick={() => navigateTo("activity")}
            aria-current={
              activePage === "activity" ? "page" : undefined
            }
          >
            <Activity size={18} />
            <span>Activity</span>
          </button>
        </nav>

        <div className="sidebar-bottom">
          <UserProfile />
        </div>
      </aside>

      {/* Main content */}

      <main className="main-content">

        {/* Header */}

        <header className="topbar">

          {/* Mobile hamburger button */}

          <button
            type="button"
            className="mobile-menu-button"
            onClick={() =>
              setMenuOpen((previous) => !previous)
            }
            aria-label={
              menuOpen
                ? "Close navigation menu"
                : "Open navigation menu"
            }
            aria-expanded={menuOpen}
            aria-controls="devlens-sidebar"
          >
            {menuOpen ? (
              <X size={22} />
            ) : (
              <Menu size={22} />
            )}
          </button>

          <div className="topbar-title">
            <div className="breadcrumb">
              {currentPage.breadcrumb}
            </div>

            <h1>{currentPage.title}</h1>

            <p className="subtitle">
              {currentPage.subtitle}
            </p>
          </div>

          <div className="topbar-actions">
            <div className="live-indicator">
              <span />
              Connected to GitHub
            </div>

            <button
              className="sync-button"
              onClick={handleSync}
              disabled={syncing}
            >
              <RefreshCw
                size={16}
                className={syncing ? "spinning" : ""}
              />

              {syncing
                ? "Syncing..."
                : "Sync GitHub Data"}
            </button>
          </div>
        </header>

        {/* Sync error */}

        {syncError && (
          <div className="sync-message sync-error">
            {syncError}
          </div>
        )}


      {/* Sync progress */}

      {syncing && syncProgress && (
        <section className="panel sync-progress">
          <div className="panel-heading">
            <div>
              <h2>Synchronizing GitHub data</h2>
              <p>{syncProgress.message}</p>
            </div>

            <span className="panel-tag">
              {syncProgress.progress}%
            </span>
          </div>

          <div
            className="sync-progress-track"
            role="progressbar"
            aria-valuenow={syncProgress.progress}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-label="GitHub synchronization progress"
          >
            <div
              className="sync-progress-fill"
              style={{ width: `${syncProgress.progress}%` }}
            />
          </div>

          <div className="sync-progress-details">
            <span>
              Stage: {syncProgress.stage.replaceAll("_", " ")}
            </span>
            <span>{syncProgress.progress}% complete</span>
          </div>
        </section>
      )}

        {/* Sync result */}

        {syncResult && (
          <section className="panel sync-result">
            <div className="panel-heading">
              <div>
                <h2>
  {syncResult.status === "completed"
    ? "Synchronization completed"
    : "Synchronization completed with errors"}
</h2>

<p>
  Your GitHub data synchronization has finished.
</p>
              </div>

              <span className="panel-tag">
                {syncResult.status === "completed"
  ? "All successful"
  : "Completed with errors"}
              </span>
            </div>

            <div className="sync-stats">
              <div>
                <strong>
                  {syncResult.repositories_synced}
                </strong>
                <span>Repositories synced</span>
              </div>

              <div>
                <strong>
                  {syncResult.commits_synced}
                </strong>
                <span>Commits synced</span>
              </div>

              <div>
                <strong>
                  {syncResult.pull_requests_synced}
                </strong>
                <span>Pull requests</span>
              </div>

              <div>
                <strong>
                  {syncResult.reviews_synced}
                </strong>
                <span>Reviews synced</span>
              </div>

              <div>
                <strong>
                  {syncResult.repository_health_updated}
                </strong>
                <span>Health updated</span>
              </div>
            </div>

            {syncResult.failed_items?.length > 0 && (
              <div className="sync-failures">
                <h3>Repositories requiring attention</h3>

                {syncResult.failed_items.map((item, index) => (
                  <div
                    key={`${item.repository}-${item.stage}-${index}`}
                  >
                    <strong>{item.repository}</strong>

                    <span>
                      {item.stage}: {item.error}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </section>
        )}

        {/* OVERVIEW PAGE */}

        {activePage === "overview" && (
          <>
            <section className="stats-grid">
              <StatCard
                label="Total commits"
                value={data.total_commits}
                icon="↗"
                description="Synced commit records"
              />

              <StatCard
                label="Repositories"
                value={data.total_repositories}
                icon="⌘"
                description="Public repositories"
              />

              <StatCard
                label="Contributors"
                value={data.total_contributors}
                icon="♙"
                description="Unique commit authors"
              />
            </section>

            <DeveloperInsights />
          </>
        )}

        {/* REPOSITORIES PAGE */}

        {activePage === "repositories" && (
          <>
            <RepositoryHealth />

            <PullRequestAnalytics />

            <ReviewAnalytics />
          </>
        )}

        {/* ACTIVITY PAGE */}

        {activePage === "activity" && (
          <>
            <ContributionHeatmap />

            <section className="content-grid">

              {/* Commit activity chart */}

              <div className="panel activity-panel">
                <div className="panel-heading">
                  <div>
                    <h2>Commit activity</h2>
                    <p>Daily contribution history</p>
                  </div>

                  <span className="panel-tag">
                    All time
                  </span>
                </div>

                <div className="chart-container">
                  {chartData.length > 0 ? (
                    <ResponsiveContainer
                      width="100%"
                      height="100%"
                    >
                      <AreaChart data={chartData}>
                        <defs>
                          <linearGradient
                            id="commitGradient"
                            x1="0"
                            y1="0"
                            x2="0"
                            y2="1"
                          >
                            <stop
                              offset="0%"
                              stopColor="#7772f5"
                              stopOpacity={0.3}
                            />

                            <stop
                              offset="95%"
                              stopColor="#7772f5"
                              stopOpacity={0}
                            />
                          </linearGradient>
                        </defs>

                        <CartesianGrid
                          strokeDasharray="3 3"
                          vertical={false}
                          stroke="#eeeeF4"
                        />

                        <XAxis
                          dataKey="date"
                          axisLine={false}
                          tickLine={false}
                          tick={{
                            fill: "#88889a",
                            fontSize: 11,
                          }}
                        />

                        <YAxis
                          allowDecimals={false}
                          axisLine={false}
                          tickLine={false}
                          tick={{
                            fill: "#88889a",
                            fontSize: 11,
                          }}
                        />

                        <Tooltip />

                        <Area
                          type="monotone"
                          dataKey="commits"
                          stroke="#7772f5"
                          strokeWidth={3}
                          fill="url(#commitGradient)"
                        />
                      </AreaChart>
                    </ResponsiveContainer>
                  ) : (
                    <div className="empty-state">
                      No activity data yet.
                    </div>
                  )}
                </div>
              </div>

              {/* Top repositories chart */}

              <div className="panel repositories-panel">
                <div className="panel-heading">
                  <div>
                    <h2>Top repositories</h2>
                    <p>Ranked by commit count</p>
                  </div>
                </div>

                <div className="repo-chart">
                  {repositoryChartData.length > 0 ? (
                    <ResponsiveContainer
                      width="100%"
                      height="100%"
                    >
                      <BarChart
                        data={repositoryChartData}
                        layout="vertical"
                        margin={{ left: 5, right: 20 }}
                      >
                        <XAxis type="number" hide />

                        <YAxis
                          type="category"
                          dataKey="name"
                          width={100}
                          axisLine={false}
                          tickLine={false}
                          tick={{
                            fill: "#666678",
                            fontSize: 11,
                          }}
                        />

                        <Tooltip />

                        <Bar
                          dataKey="commits"
                          fill="#7772f5"
                          radius={[0, 6, 6, 0]}
                          barSize={18}
                        />
                      </BarChart>
                    </ResponsiveContainer>
                  ) : (
                    <div className="empty-state">
                      No repositories yet.
                    </div>
                  )}
                </div>
              </div>
            </section>

            {/* Recent commits */}

            <section className="panel commits-panel">
              <div className="panel-heading">
                <div>
                  <h2>Recent commits</h2>
                  <p>Your latest synced contributions</p>
                </div>

                <span className="panel-tag">
                  {data.recent_commits.length} records
                </span>
              </div>

              <div className="commit-list">
                {data.recent_commits.map((commit, index) => (
                  <div
                    className="commit-row"
                    key={`${commit.github_url}-${index}`}
                  >
                    <div className="commit-icon">
                      ↗
                    </div>

                    <div className="commit-info">
                      <strong>
                        {commit.message.split("\n")[0]}
                      </strong>

                      <span>
                        {commit.repository} · {commit.author}
                      </span>
                    </div>

                    <time>
                      {new Date(
                        commit.committed_at
                      ).toLocaleDateString()}
                    </time>

                    <a
                      href={commit.github_url}
                      target="_blank"
                      rel="noreferrer"
                      className="commit-link"
                    >
                      View ↗
                    </a>
                  </div>
                ))}

                {data.recent_commits.length === 0 && (
                  <div className="empty-state">
                    No commits found.
                  </div>
                )}
              </div>
            </section>
          </>
        )}

        <footer>
          DevLens · Developer analytics platform
        </footer>
      </main>
    </div>
  );
}

// Statistics card

function StatCard({
  label,
  value,
  icon,
  description,
}: {
  label: string;
  value: number;
  icon: string;
  description: string;
}) {
  return (
    <div className="stat-card">
      <div className="stat-top">
        <span>{label}</span>

        <div className="stat-icon">
          {icon}
        </div>
      </div>

      <div className="stat-value">
        {value.toLocaleString()}
      </div>

      <div className="stat-description">
        {description}
      </div>
    </div>
  );
}

export default App;
