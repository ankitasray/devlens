
import { LogOut } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import "./UserProfile.css";

export default function UserProfile() {
  const { user, logout } = useAuth();

  if (!user?.github) return null;

  return (
    <div className="user-profile">
      <img
        src={user.github.avatar_url}
        alt={user.github.username}
        className="user-avatar"
      />

      <div className="user-details">
        <strong>{user.github.username}</strong>
        <span>Connected with GitHub</span>
      </div>

      <button
        className="logout-button"
        onClick={() => void logout().catch(console.error)}
        title="Logout"
        aria-label="Logout"
      >
        <LogOut size={18} />
      </button>
    </div>
  );
}
