import { useState } from "react";
import { Link, useParams } from "react-router";

import { api, errorMessage } from "../api/client";
import { useSubmission } from "../api/useSubmission";
import { useAuth } from "../auth/AuthContext";
import FeedbackView from "../components/FeedbackView";
import StatusBadge from "../components/StatusBadge";
import { usePageTitle } from "../components/usePageTitle";

export default function SubmissionPage() {
  const submissionId = Number(useParams().id);
  const { user } = useAuth();
  const { submission, setSubmission, error } = useSubmission(submissionId);
  const [retryError, setRetryError] = useState<string | null>(null);
  const [retrying, setRetrying] = useState(false);
  usePageTitle(submission ? `Feedback: ${submission.assignment_title}` : "Submission");

  async function retry() {
    setRetrying(true);
    setRetryError(null);
    try {
      setSubmission(await api.retrySubmission(submissionId)); // back to PENDING, so polling restarts
    } catch (err) {
      setRetryError(errorMessage(err));
    } finally {
      setRetrying(false);
    }
  }

  if (!submission) {
    return error ? <p role="alert" className="text-red-800">{error}</p> : <p role="status">Loading…</p>;
  }

  const isInstructor = user?.role === "instructor";
  const backLink = isInstructor
    ? `/instructor/assignments/${submission.assignment}`
    : `/assignments/${submission.assignment}`;

  return (
    <div className="space-y-6">
      <Link to={backLink} className="link text-sm">← Back to assignment</Link>
      <div>
        <h1 className="text-2xl font-bold">{submission.assignment_title}</h1>
        <p className="text-sm text-slate-600">
          {isInstructor && <>By {submission.student} · </>}
          Submitted {new Date(submission.created_at).toLocaleString()}
          {submission.attempt > 1 && <> · attempt {submission.attempt}</>}
        </p>
      </div>

      {/* Screen readers announce changes here, e.g. when the feedback becomes ready. */}
      <div role="status" aria-live="polite" className="space-y-2">
        <StatusBadge status={submission.status} />
        {submission.status === "PENDING" && (
          <p className="text-slate-700">
            The AI tutor is reading your response. This usually takes a few seconds. You can leave this page and
            come back later.
          </p>
        )}
      </div>

      {submission.status === "FAILED" && (
        <div className="card space-y-3 border-red-200 bg-red-50">
          <p className="text-red-900">{submission.error_message || "Feedback could not be generated."}</p>
          {!isInstructor && (
            <button type="button" className="btn btn-primary" onClick={retry} disabled={retrying}>
              {retrying ? "Retrying…" : "Try again"}
            </button>
          )}
          {retryError && <p role="alert" className="text-sm text-red-800">{retryError}</p>}
        </div>
      )}

      {submission.status === "COMPLETED" && submission.feedback && <FeedbackView feedback={submission.feedback} />}

      <details className="card" open={submission.status !== "COMPLETED"}>
        <summary className="cursor-pointer font-semibold">{isInstructor ? "Student response" : "Your response"}</summary>
        <p className="mt-3 whitespace-pre-line text-slate-800">{submission.content}</p>
      </details>
    </div>
  );
}
