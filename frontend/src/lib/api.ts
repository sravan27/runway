import type {
  CheckRequest,
  ConfigSnapshot,
  DashboardSnapshot,
  ExampleScenarioSummary,
  SessionTrajectory,
  SessionSummary,
} from "./types";


async function request<T>(input: string, init?: RequestInit): Promise<T> {
  const response = await fetch(input, init);
  if (!response.ok) {
    const payload = (await response.json().catch(() => null)) as { detail?: string } | null;
    throw new Error(payload?.detail || `Request failed: ${response.status}`);
  }
  return (await response.json()) as T;
}


function withQuery(path: string, repoPath?: string | null): string {
  if (!repoPath) {
    return path;
  }

  const query = new URLSearchParams({ repo_path: repoPath });
  return `${path}?${query.toString()}`;
}


export function fetchExamples() {
  return request<ExampleScenarioSummary[]>("/api/examples");
}


export function fetchSession(repoPath?: string | null) {
  return request<SessionSummary>(withQuery("/api/session", repoPath));
}


export function fetchConfig(repoPath?: string | null) {
  return request<ConfigSnapshot>(withQuery("/api/config", repoPath));
}


export function fetchTrajectory(repoPath?: string | null) {
  return request<SessionTrajectory>(withQuery("/api/trajectory", repoPath));
}


export function runCheck(payload: CheckRequest) {
  return request<DashboardSnapshot>("/api/check", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}
