import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router";

import { api, errorMessage } from "../api/client";
import type { Assignment, Submission } from "../api/types";
import RubricTable from "../components/RubricTable";
import StatusBadge from "../components/StatusBadge";
import { usePageTitle } from "../components/usePageTitle";

const MIN_CHARS = 50;
const MAX_CHARS = 10000;

export default function StudentAssignmentPage() {
  const assignmentId = Number(useParams().id);
  const navigate = useNavigate();
  const [assignment, setAssignment] = useState<Assignment | null>(null);
  const [submissions, setSubmissions] = useState<Submission[]>([]);
  const [content, setContent] = useState("");
  const [loadError, setLoadError] = useState<string | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  usePageTitle(assignment?.title ?? "Assignment");

  useEffect(() => {
    Promise.all([api.getAssignment(assignmentId), api.listSubmissions(assignmentId)])
      .then(([a, s]) => {
        setAssignment(a);
        setSubmissions(s);
      })
      .catch((err) => setLoadError(errorMessage(err)));
  }, [assignmentId]);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (content.trim().length < MIN_CHARS) {
      setSubmitError(`Please write at least ${MIN_CHARS} characters.`);
      return;
    }
    setBusy(true);
    setSubmitError(null);
    try {
      const submission = await api.createSubmission(assignmentId, content);
      navigate(`/submissions/${submission.id}`);
    } catch (err) {
      setSubmitError(errorMessage(err));
      setBusy(false);
    }
  }

  if (loadError) return <p role="alert" className="text-red-800">{loadError}</p>;
  if (!assignment) return <p role="status">Loading…</p>;

  const length = content.trim().length;

  return (
    <div className="space-y-6">
      <Link to="/assignments" className="link text-sm">← All assignments</Link>
      <h1 className="text-2xl font-bold">{assignment.title}</h1>

      <section className="card space-y-4" aria-labelledby="instructions-heading">
        <h2 id="instructions-heading" className="text-lg font-semibold">Instructions</h2>
        <p className="whitespace-pre-line text-slate-800">{assignment.instructions}</p>
        <h3 className="font-semibold">Rubric ({assignment.max_score} points)</h3>
        <RubricTable rubric={assignment.rubric} />
      </section>

      <form onSubmit={onSubmit} className="card space-y-3">
        <label htmlFor="content" className="text-lg font-semibold">Your response</label>
        <textarea
          id="content"
          className="input min-h-64"
          value={content}
          maxLength={MAX_CHARS}
          onChange={(e) => setContent(e.target.value)}
          aria-describedby="content-help"
          aria-invalid={submitError ? true : undefined}
        />
        <p id="content-help" className="text-sm text-slate-600">
          {length.toLocaleString()} / {MAX_CHARS.toLocaleString()} characters (at least {MIN_CHARS}). Don't include
          personal information.
        </p>
        {submitError && (
          <p role="alert" className="rounded-md bg-red-50 p-3 text-sm text-red-800">{submitError}</p>
        )}
        <button type="submit" className="btn btn-primary" disabled={busy}>
          {busy ? "Submitting…" : "Get feedback"}
        </button>
      </form>

      {submissions.length > 0 && (
        <section aria-labelledby="history-heading">
          <h2 id="history-heading" className="mb-3 text-lg font-semibold">Your earlier submissions</h2>
          <ul className="space-y-2">
            {submissions.map((s) => (
              <li key={s.id} className="card flex flex-wrap items-center justify-between gap-3 p-4">
                <span className="text-sm text-slate-700">{new Date(s.created_at).toLocaleString()}</span>
                <StatusBadge status={s.status} />
                {s.feedback && (
                  <span className="text-sm font-medium">
                    {s.feedback.total_score} / {s.feedback.max_score}
                  </span>
                )}
                <Link to={`/submissions/${s.id}`} className="link text-sm">
                  View<span className="sr-only"> submission from {new Date(s.created_at).toLocaleString()}</span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
