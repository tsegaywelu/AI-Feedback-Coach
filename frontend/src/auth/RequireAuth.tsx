import type { ReactNode } from "react";
import { Navigate, useLocation } from "react-router";

import type { Role } from "../api/types";
import { useAuth } from "./AuthContext";

/** Shows the page only to logged-in users (optionally with a given role). */
export function RequireAuth({ role, children }: { role?: Role; children: ReactNode }) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <p role="status" className="p-8 text-slate-600">
        Loading…
      </p>
    );
  }
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  if (role && user.role !== role) return <Navigate to="/" replace />;
  return <>{children}</>;
}

/** Sends each role to its own home page. */
export function HomeRedirect() {
  const { user } = useAuth();
  return <Navigate to={user?.role === "instructor" ? "/instructor" : "/assignments"} replace />;
}
