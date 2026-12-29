import type { SubmissionStatus } from "../api/types";

const STYLES: Record<SubmissionStatus, { label: string; className: string }> = {
  PENDING: { label: "Generating feedback…", className: "bg-amber-100 text-amber-900" },
  COMPLETED: { label: "Feedback ready", className: "bg-emerald-100 text-emerald-900" },
  FAILED: { label: "Failed", className: "bg-red-100 text-red-900" },
};

export default function StatusBadge({ status }: { status: SubmissionStatus }) {
  const { label, className } = STYLES[status];
  return (
    <span className={`inline-flex items-center gap-2 rounded-full px-3 py-1 text-sm font-medium ${className}`}>
      {status === "PENDING" && (
        <span
          aria-hidden="true"
          className="h-3 w-3 rounded-full border-2 border-current border-t-transparent motion-safe:animate-spin"
        />
      )}
      {label}
    </span>
  );
}
