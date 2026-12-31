
import {
  Activity,
  GitPullRequest,
  BarChart3,
} from "lucide-react";

import { useAuth } from "../context/AuthContext";
import "./Login.css";

export default function Login() {
  const { login } = useAuth();

  return (
    <main className="login-page">
      <section className="login-card">
        <div className="login-brand">
          <div className="login-logo">
            <Activity size={28} />
          </div>

          <h1>DevLens</h1>
          <p>Understand your developer journey.</p>
        </div>

        <div className="login-illustration">
          <div className="login-feature">
            <BarChart3 size={22} />
            <span>Developer analytics</span>
          </div>

          <div className="login-feature">
            <GitPullRequest size={22} />
            <span>Pull request insights</span>
          </div>

          <div className="login-feature">
            <Activity size={22} />
            <span>Contribution patterns</span>
          </div>
        </div>

        <button
          className="github-login-button"
          onClick={login}
        >
          <span className="github-icon">GH</span>
          Continue with GitHub
        </button>

        <p className="login-footer">
          Your code stays on GitHub. DevLens analyses your development
          activity.
        </p>
      </section>
    </main>
  );
}
