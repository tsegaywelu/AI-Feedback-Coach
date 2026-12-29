import { useEffect, useState } from "react";
import { Link } from "react-router";

import { api, errorMessage } from "../api/client";
import type { Assignment } from "../api/types";
import { usePageTitle } from "../components/usePageTitle";

export default function StudentAssignmentsPage() {
  usePageTitle("Assignments");
  const [assignments, setAssignments] = useState<Assignment[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.listAssignments().then(setAssignments).catch((err) => setError(errorMessage(err)));
  }, []);

  return (
    <>
      <h1 className="mb-6 text-2xl font-bold">Assignments</h1>
      {error && <p role="alert" className="text-red-800">{error}</p>}
      {!assignments && !error && <p role="status">Loading assignments…</p>}
      {assignments?.length === 0 && <p>No assignments yet.</p>}

      <ul className="grid gap-4 sm:grid-cols-2">
        {assignments?.map((assignment) => (
          <li key={assignment.id} className="card flex flex-col gap-3">
            <h2 className="text-lg font-semibold">{assignment.title}</h2>
            <p className="line-clamp-3 text-slate-700">{assignment.instructions}</p>
            <p className="text-sm text-slate-600">
              {assignment.rubric.length} criteria · {assignment.max_score} points · by {assignment.instructor}
            </p>
            <Link to={`/assignments/${assignment.id}`} className="btn btn-primary mt-auto self-start">
              Open<span className="sr-only">: {assignment.title}</span>
            </Link>
          </li>
        ))}
      </ul>
    </>
  );
}
