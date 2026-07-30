import { NavLink } from "react-router-dom";

const links = [
  { to: "/", label: "Overview" },
  { to: "/content", label: "Content" },
  { to: "/audience", label: "Audience" },
  { to: "/ai-insights", label: "AI Insights" },
];

export default function Sidebar() {
  return (
    <aside className="w-56 shrink-0 border-r border-border bg-surface p-4">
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
    </aside>
  );
}
