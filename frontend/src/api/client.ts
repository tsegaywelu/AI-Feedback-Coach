import type {
  Assignment,
  AssignmentStats,
  LoginResponse,
  NewAssignment,
  Submission,
  User,
} from "./types";

const API_URL = (import.meta.env.VITE_API_URL ?? "http://localhost:8000/api").replace(/\/$/, "");

const ACCESS_KEY = "afc.access";
const REFRESH_KEY = "afc.refresh";

// Note: tokens live in localStorage to keep the demo simple. A production app would
// rather use httpOnly cookies, which JavaScript (and so an XSS attack) cannot read.
export const tokens = {
  access: () => localStorage.getItem(ACCESS_KEY),
  refresh: () => localStorage.getItem(REFRESH_KEY),
  save(access: string, refresh?: string) {
    localStorage.setItem(ACCESS_KEY, access);
    if (refresh) localStorage.setItem(REFRESH_KEY, refresh);
  },
  clear() {
    localStorage.removeItem(ACCESS_KEY);
    localStorage.removeItem(REFRESH_KEY);
  },
};

export class ApiError extends Error {
  readonly status: number;
  readonly data: unknown;

  constructor(status: number, data: unknown) {
    super(`API error ${status}`);
    this.status = status;
    this.data = data;
  }
}

/** Called when the session can't be refreshed, so the app can show the login page. */
let onSessionExpired = () => {};
export function setSessionExpiredHandler(handler: () => void) {
  onSessionExpired = handler;
}

// If several requests get a 401 at once, they share one refresh call.
let refreshing: Promise<boolean> | null = null;

function refreshAccessToken(): Promise<boolean> {
  const refresh = tokens.refresh();
  if (!refresh) return Promise.resolve(false);
  refreshing ??= fetch(`${API_URL}/auth/token/refresh/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh }),
  })
    .then(async (response) => {
      if (!response.ok) return false;
      const data = (await response.json()) as { access: string };
      tokens.save(data.access);
      return true;
    })
    .catch(() => false)
    .finally(() => {
      refreshing = null;
    });
  return refreshing;
}

interface RequestOptions {
  method?: "GET" | "POST";
  body?: unknown;
  auth?: boolean;
}

async function request<T>(path: string, options: RequestOptions = {}, retried = false): Promise<T> {
  const { method = "GET", body, auth = true } = options;
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  const access = tokens.access();
  if (auth && access) headers.Authorization = `Bearer ${access}`;

  const response = await fetch(`${API_URL}${path}`, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  });

  // Access token expired: get a new one with the refresh token and try once more.
  if (response.status === 401 && auth && !retried) {
    if (await refreshAccessToken()) return request<T>(path, options, true);
    tokens.clear();
    onSessionExpired();
  }

  const data: unknown = await response.json().catch(() => null);
  if (!response.ok) throw new ApiError(response.status, data);
  return data as T;
}

/** Turns any error into one sentence that can be shown to the user. */
export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 429) return "You're submitting too quickly. Please wait a minute and try again.";
    if (error.data && typeof error.data === "object") {
      const data = error.data as Record<string, unknown>;
      if (typeof data.detail === "string") return data.detail;
      const first = Object.values(data)[0];
      if (Array.isArray(first) && typeof first[0] === "string") return first[0];
    }
    return `The request failed (error ${error.status}).`;
  }
  if (error instanceof TypeError) return "Can't reach the server. Is the API running?";
  return "Something went wrong. Please try again.";
}

export const api = {
  login: (username: string, password: string) =>
    request<LoginResponse>("/auth/token/", { method: "POST", body: { username, password }, auth: false }),
  me: () => request<User>("/auth/me/"),

  listAssignments: () => request<Assignment[]>("/assignments/"),
  getAssignment: (id: number) => request<Assignment>(`/assignments/${id}/`),
  createAssignment: (assignment: NewAssignment) =>
    request<Assignment>("/assignments/", { method: "POST", body: assignment }),
  getStats: (id: number) => request<AssignmentStats>(`/assignments/${id}/stats/`),

  listSubmissions: (assignmentId?: number) =>
    request<Submission[]>(assignmentId ? `/submissions/?assignment=${assignmentId}` : "/submissions/"),
  getSubmission: (id: number) => request<Submission>(`/submissions/${id}/`),
  createSubmission: (assignment: number, content: string) =>
    request<Submission>("/submissions/", { method: "POST", body: { assignment, content } }),
  retrySubmission: (id: number) => request<Submission>(`/submissions/${id}/retry/`, { method: "POST" }),
};
