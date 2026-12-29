import { useEffect, useState } from "react";
import { Link } from "react-router";

import { api, errorMessage } from "../api/client";
import type { Assignment } from "../api/types";
import AssignmentForm from "../components/AssignmentForm";
import { usePageTitle } from "../components/usePageTitle";

export default function InstructorHomePage() {
  usePageTitle("Instructor dashboard");
  const [assignments, setAssignments] = useState<Assignment[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.listAssignments().then(setAssignments).catch((err) => setError(errorMessage(err)));
  }, []);

  return (
    <div className="space-y-8">
      <h1 className="text-2xl font-bold">Instructor dashboard</h1>

      <section aria-labelledby="assignments-heading">
        <h2 id="assignments-heading" className="mb-3 text-lg font-semibold">Your assignments</h2>
        {error && <p role="alert" className="text-red-800">{error}</p>}
        {!assignments && !error && <p role="status">Loading…</p>}
        {assignments?.length === 0 && <p>You have no assignments yet. Create one below.</p>}
        <ul className="space-y-3">
          {assignments?.map((a) => (
            <li key={a.id} className="card flex flex-wrap items-center justify-between gap-3 p-4">
              <div>
                <p className="font-semibold">{a.title}</p>
                <p className="text-sm text-slate-600">
                  {a.rubric.length} criteria · {a.max_score} points
                </p>
              </div>
              <Link to={`/instructor/assignments/${a.id}`} className="btn btn-secondary">
                View results<span className="sr-only"> for {a.title}</span>
              </Link>
            </li>
          ))}
        </ul>
      </section>

      <AssignmentForm onCreated={(created) => setAssignments((list) => [created, ...(list ?? [])])} />
    </div>
  );
}
