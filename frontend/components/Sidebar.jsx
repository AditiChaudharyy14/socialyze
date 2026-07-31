import { NavLink } from "react-router-dom";
import { useAuth } from "../src/AuthContext.jsx";

const links = [
  { to: "/", label: "Overview" },
  { to: "/content", label: "Content" },
  { to: "/audience", label: "Audience" },
  { to: "/ai-insights", label: "AI Insights" },
  { to: "/best-time", label: "Best Time to Post" },
  { to: "/forecast", label: "Growth Forecast" },
  { to: "/predictions", label: "Predictions" },
  { to: "/settings", label: "Settings" },
];

export default function Sidebar() {
  const { logout } = useAuth();

  return (
    <aside className="flex w-56 shrink-0 flex-col border-r border-border bg-surface p-4">
      <h1 className="mb-8 font-serif text-xl font-medium tracking-wide text-text">
        Socialyze
      </h1>
      <nav className="flex flex-col gap-1">
        {links.map((link) => (
          <NavLink
            key={link.to}
            to={link.to}
            end={link.to === "/"}
            className={({ isActive }) =>
              `rounded-lg px-3 py-2 text-sm font-medium transition-colors duration-[180ms] ${
                isActive
                  ? "bg-accent text-bg"
                  : "text-muted hover:bg-white/5 hover:text-text"
              }`
            }
          >
            {link.label}
          </NavLink>
        ))}
      </nav>
      <button
        type="button"
        onClick={logout}
        className="mt-auto rounded-lg px-3 py-2 text-left text-sm font-medium text-muted transition-colors duration-[180ms] hover:bg-white/5 hover:text-text"
      >
        Log out
      </button>
    </aside>
  );
}
