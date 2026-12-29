// TypeScript shapes of the Django API responses (see services/core/learning/serializers.py).

export type Role = "student" | "instructor";

export interface User {
  id: number;
  username: string;
  first_name: string;
  last_name: string;
  role: Role;
}

export interface LoginResponse {
  access: string;
  refresh: string;
  user: User;
}

export interface RubricCriterion {
  name: string;
  description: string;
  max_score: number;
}

export interface Assignment {
  id: number;
  title: string;
  instructions: string;
  rubric: RubricCriterion[];
  max_score: number;
  instructor: string;
  created_at: string;
}

export type NewAssignment = Pick<Assignment, "title" | "instructions" | "rubric">;

export interface CriterionFeedback {
  name: string;
  score: number;
  max_score: number;
  comment: string;
}

export interface Feedback {
  total_score: number;
  max_score: number;
  criteria: CriterionFeedback[];
  strengths: string[];
  next_steps: string[];
  summary: string;
  model_name: string;
  latency_ms: number | null;
  created_at: string;
}

export type SubmissionStatus = "PENDING" | "COMPLETED" | "FAILED";

export interface Submission {
  id: number;
  assignment: number;
  assignment_title: string;
  student: string;
  content: string;
  status: SubmissionStatus;
  attempt: number;
  error_message: string;
  feedback: Feedback | null;
  created_at: string;
  updated_at: string;
}

export interface CriterionStats {
  name: string;
  max_score: number;
  average_score: number | null;
  average_percent: number | null;
  count: number;
}

export interface AssignmentStats {
  assignment_id: number;
  title: string;
  max_score: number;
  submission_count: number;
  student_count: number;
  status_counts: Record<SubmissionStatus, number>;
  average_score: number | null;
  criteria: CriterionStats[];
}
