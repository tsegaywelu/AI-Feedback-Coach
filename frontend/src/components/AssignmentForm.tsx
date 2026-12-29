import { useState, type FormEvent } from "react";

import { api, errorMessage } from "../api/client";
import type { Assignment, RubricCriterion } from "../api/types";

const emptyCriterion = (): RubricCriterion => ({ name: "", description: "", max_score: 5 });

export default function AssignmentForm({ onCreated }: { onCreated: (assignment: Assignment) => void }) {
  const [title, setTitle] = useState("");
  const [instructions, setInstructions] = useState("");
  const [rubric, setRubric] = useState<RubricCriterion[]>([emptyCriterion()]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  function updateCriterion(index: number, change: Partial<RubricCriterion>) {
    setRubric((rows) => rows.map((row, i) => (i === index ? { ...row, ...change } : row)));
  }

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const created = await api.createAssignment({ title, instructions, rubric });
      onCreated(created);
      setTitle("");
      setInstructions("");
      setRubric([emptyCriterion()]);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={onSubmit} className="card space-y-4" aria-labelledby="new-assignment-heading">
      <h2 id="new-assignment-heading" className="text-lg font-semibold">
        Create an assignment
      </h2>

      <div>
        <label htmlFor="title" className="label">Title</label>
        <input id="title" className="input" required maxLength={200} value={title} onChange={(e) => setTitle(e.target.value)} />
      </div>

      <div>
        <label htmlFor="instructions" className="label">Instructions for students</label>
        <textarea
          id="instructions"
          className="input min-h-24"
          required
          value={instructions}
          onChange={(e) => setInstructions(e.target.value)}
        />
      </div>

      <fieldset className="space-y-3">
        <legend className="label">Rubric</legend>
        {rubric.map((criterion, index) => (
          <div key={index} className="grid gap-2 rounded-md border border-slate-200 p-3 sm:grid-cols-[1fr_2fr_6rem_auto] sm:items-end">
            <div>
              <label htmlFor={`criterion-name-${index}`} className="label">Criterion {index + 1}</label>
              <input
                id={`criterion-name-${index}`}
                className="input"
                required
                maxLength={100}
                value={criterion.name}
                onChange={(e) => updateCriterion(index, { name: e.target.value })}
              />
            </div>
            <div>
              <label htmlFor={`criterion-desc-${index}`} className="label">Description</label>
              <input
                id={`criterion-desc-${index}`}
                className="input"
                maxLength={500}
                value={criterion.description}
                onChange={(e) => updateCriterion(index, { description: e.target.value })}
              />
            </div>
            <div>
              <label htmlFor={`criterion-max-${index}`} className="label">Points</label>
              <input
                id={`criterion-max-${index}`}
                className="input"
                type="number"
                min={1}
                max={100}
                required
                value={criterion.max_score}
                onChange={(e) => updateCriterion(index, { max_score: Number(e.target.value) })}
              />
            </div>
            <button
              type="button"
              className="btn btn-secondary"
              disabled={rubric.length === 1}
              onClick={() => setRubric((rows) => rows.filter((_, i) => i !== index))}
              aria-label={`Remove criterion ${index + 1}`}
            >
              Remove
            </button>
          </div>
        ))}
        <button
          type="button"
          className="btn btn-secondary"
          disabled={rubric.length >= 10}
          onClick={() => setRubric((rows) => [...rows, emptyCriterion()])}
        >
          Add criterion
        </button>
      </fieldset>

      {error && (
        <p role="alert" className="rounded-md bg-red-50 p-3 text-sm text-red-800">
          {error}
        </p>
      )}

      <button type="submit" className="btn btn-primary" disabled={busy}>
        {busy ? "Creating…" : "Create assignment"}
      </button>
    </form>
  );
}
