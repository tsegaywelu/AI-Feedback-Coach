import { useCallback, useEffect, useState } from "react";

import { api, errorMessage } from "./client";
import type { Submission } from "./types";

const POLL_MS = 2000;

/** Loads a submission and re-checks it every 2 seconds while the AI is still working. */
export function useSubmission(id: number) {
  const [submission, setSubmission] = useState<Submission | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setSubmission(await api.getSubmission(id));
      setError(null);
    } catch (err) {
      setError(errorMessage(err));
    }
  }, [id]);

  useEffect(() => {
    void load();
  }, [load]);

  const isPending = submission?.status === "PENDING";
  useEffect(() => {
    if (!isPending) return;
    const timer = setInterval(() => void load(), POLL_MS);
    return () => clearInterval(timer); // stop polling when done or when leaving the page
  }, [isPending, load]);

  return { submission, setSubmission, error };
}
