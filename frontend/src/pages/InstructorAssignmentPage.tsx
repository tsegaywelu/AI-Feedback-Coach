import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router";

import { api, errorMessage } from "../api/client";
import type { AssignmentStats, Submission } from "../api/types";
import ScoreBar, { formatScore } from "../components/ScoreBar";
import StatusBadge from "../components/StatusBadge";
import { usePageTitle } from "../components/usePageTitle";

const REFRESH_MS = 5000;

export default function InstructorAssignmentPage() {
  const assignmentId = Number(useParams().id);
  const [stats, setStats] = useState<AssignmentStats | null>(null);
  const [submissions, setSubmissions] = useState<Submission[]>([]);
  const [error, setError] = useState<string | null>(null);
  usePageTitle(stats ? `Results: ${stats.title}` : "Results");

  const load = useCallback(async () => {
    try {
      const [s, subs] = await Promise.all([api.getStats(assignmentId), api.listSubmissions(assignmentId)]);
      setStats(s);
      setSubmissions(subs);
      setError(null);
    } catch (err) {
      setError(errorMessage(err));
    }
  }, [assignmentId]);

  useEffect(() => {
    void load();
  }, [load]);

  // While some feedback is still being generated, refresh the numbers automatically.
  const hasPending = (stats?.status_counts.PENDING ?? 0) > 0;
  useEffect(() => {
    if (!hasPending) return;
    const timer = setInterval(() => void load(), REFRESH_MS);
    return () => clearInterval(timer);
  }, [hasPending, load]);

  if (!stats) return error ? <p role="alert" className="text-red-800">{error}</p> : <p role="status">Loading…</p>;

  return (
    <div className="space-y-8">
      <Link to="/instructor" className="link text-sm">← Dashboard</Link>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-bold">{stats.title}</h1>
        <button type="button" className="btn btn-secondary" onClick={() => void load()}>
          Refresh
        </button>
      </div>
      {error && <p role="alert" className="text-red-800">{error}</p>}

      <section aria-label="Summary" className="grid gap-4 sm:grid-cols-4">
        <Stat label="Submissions" value={String(stats.submission_count)} />
        <Stat label="Students" value={String(stats.student_count)} />
        <Stat
          label="Average score"
          value={stats.average_score === null ? "–" : `${formatScore(stats.average_score)} / ${stats.max_score}`}
        />
        <Stat
          label="Feedback ready"
          value={`${stats.status_counts.COMPLETED} (${stats.status_counts.PENDING} pending, ${stats.status_counts.FAILED} failed)`}
        />
      </section>

      <section className="card" aria-labelledby="criteria-heading">
        <h2 id="criteria-heading" className="text-lg font-semibold">Rubric criteria, weakest first</h2>
        <p className="mb-4 text-sm text-slate-600">Where the class needs the most help.</p>
        <ul className="space-y-4">
          {stats.criteria.map((c) => (
            <li key={c.name}>
              <div className="mb-1 flex justify-between gap-4">
                <span className="font-medium">{c.name}</span>
                <span className="text-sm">
                  {c.average_score === null
                    ? "No scores yet"
                    : `${formatScore(c.average_score)} / ${c.max_score} (${c.average_percent}%)`}
                </span>
              </div>
              <ScoreBar value={c.average_score ?? 0} max={c.max_score} />
            </li>
          ))}
        </ul>
      </section>

      <section aria-labelledby="submissions-heading">
        <h2 id="submissions-heading" className="mb-3 text-lg font-semibold">Submissions</h2>
        {submissions.length === 0 ? (
          <p>No submissions yet.</p>
        ) : (
          <div className="card overflow-x-auto p-0">
            <table className="w-full text-left text-sm">
              <caption className="sr-only">Student submissions for {stats.title}</caption>
              <thead className="border-b border-slate-200 bg-slate-50">
                <tr>
                  <th scope="col" className="px-4 py-3">Student</th>
                  <th scope="col" className="px-4 py-3">Status</th>
                  <th scope="col" className="px-4 py-3">Score</th>
                  <th scope="col" className="px-4 py-3">Submitted</th>
                  <th scope="col" className="px-4 py-3"><span className="sr-only">Actions</span></th>
                </tr>
              </thead>
              <tbody>
                {submissions.map((s) => (
                  <tr key={s.id} className="border-b border-slate-100 last:border-0">
                    <th scope="row" className="px-4 py-3 font-medium">{s.student}</th>
                    <td className="px-4 py-3"><StatusBadge status={s.status} /></td>
                    <td className="px-4 py-3">
                      {s.feedback ? `${formatScore(s.feedback.total_score)} / ${s.feedback.max_score}` : "–"}
                    </td>
                    <td className="px-4 py-3">{new Date(s.created_at).toLocaleString()}</td>
                    <td className="px-4 py-3">
                      <Link to={`/submissions/${s.id}`} className="link">
                        Review<span className="sr-only"> submission by {s.student}</span>
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="card p-4">
      <p className="text-sm text-slate-600">{label}</p>
      <p className="mt-1 text-lg font-semibold">{value}</p>
    </div>
  );
}
