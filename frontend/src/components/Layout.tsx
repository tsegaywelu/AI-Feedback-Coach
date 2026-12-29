import { Link, NavLink, Outlet } from "react-router";

import { useAuth } from "../auth/AuthContext";

export default function Layout() {
  const { user, logout } = useAuth();
  const home = user?.role === "instructor" ? "/instructor" : "/assignments";

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      {/* Keyboard users can jump past the header straight to the content. */}
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-10 focus:rounded focus:bg-white focus:px-4 focus:py-2 focus:shadow"
      >
        Skip to main content
      </a>

      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-4 px-4 py-3">
          <Link to={home} className="link text-lg font-semibold no-underline">
            AI Feedback Coach
          </Link>

          <nav aria-label="Main">
            <NavLink
              to={home}
              className={({ isActive }) => `link ${isActive ? "underline" : "no-underline"}`}
            >
              {user?.role === "instructor" ? "Dashboard" : "Assignments"}
            </NavLink>
          </nav>

          <div className="flex items-center gap-3">
            <span className="text-sm text-slate-700">
              {user?.username} <span className="text-slate-500">({user?.role})</span>
            </span>
            <button type="button" onClick={logout} className="btn btn-secondary">
              Log out
            </button>
          </div>
        </div>
      </header>

      <main id="main" tabIndex={-1} className="mx-auto max-w-5xl px-4 py-8 focus:outline-none">
        <Outlet />
      </main>
    </div>
  );
}
