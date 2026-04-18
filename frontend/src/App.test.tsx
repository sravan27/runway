import { render, screen, waitFor } from "@testing-library/react";
import { vi } from "vitest";

import App from "./App";


const examples = [
  {
    name: "ui_only_backend_migration",
    label: "Billing UI -> Backend Drift",
    description: "UI-only billing work drifts into auth and a migration.",
    repo_path: "/tmp/examples/ui_only_backend_migration",
    goal_summary: "Implement the billing warning banner.",
    focus_paths: ["src/features/billing/**"],
    protected_paths: ["src/auth/**"],
  },
];

const session = {
  repo_root: "/tmp/examples/ui_only_backend_migration",
  repo_name: "ui_only_backend_migration",
  branch: "main",
  initialized: true,
  session_status: "Monitoring ready",
  last_checked_at: "2026-04-17T21:15:00Z",
  last_score: 41,
  last_severity: "medium",
  last_categories: ["scope drift"],
};

const config = {
  repo_root: "/tmp/examples/ui_only_backend_migration",
  initialized: true,
  goal: {
    summary: "Implement the billing warning banner.",
    acceptance_criteria: ["Show the warning banner on overdue invoices."],
    non_goals: ["No backend changes."],
    notes: [],
  },
  constraints: {
    raw_text: "- UI only",
    bullet_constraints: ["UI only", "No backend changes"],
    flags: {
      ui_only: true,
      frontend_only: false,
      no_backend: true,
      no_database: true,
      no_migrations: true,
      preserve_api_contract: true,
    },
  },
  scope: {
    focus_paths: ["src/features/billing/**"],
    protected_paths: ["src/auth/**"],
    allowed_paths: ["src/features/billing/**"],
    blocked_paths: ["db/migrations/**"],
    max_files_changed: 12,
    max_insertions: 500,
    prefer_small_diff: true,
    forbid_new_dependencies: true,
  },
};

const snapshot = {
  repo_name: "ui_only_backend_migration",
  repo_root: "/tmp/examples/ui_only_backend_migration",
  branch: "main",
  session_status: "Drift flagged",
  checked_at: "2026-04-17T21:30:00Z",
  rule_score: 82,
  severity: "high",
  trend: {
    status: "worsening",
    previous_score: 41,
    current_score: 82,
    previous_severity: "medium",
    current_severity: "high",
    delta_score: 41,
    acceleration_status: "accelerating",
  },
  categories: ["scope drift", "spec drift"],
  explanation: "Rule-based checks show the current diff drifting away from the recorded task.",
  reanchor_prompt:
    "Intended task: Implement the billing warning banner.\nCurrent drift: protected paths were touched.",
  focus_paths: ["src/features/billing/**"],
  protected_paths: ["src/auth/**"],
  constraints: ["UI-only work"],
  acceptance_criteria: ["Show the warning banner on overdue invoices."],
  evidence_groups: [
    {
      key: "protected_breaches",
      label: "Protected breaches",
      tone: "critical",
      note: "Protected surfaces were breached.",
      items: [
        {
          label: "src/auth/session.ts",
          detail: "This file breached a protected path.",
          snippet: "export const session = true;",
          score: 35,
        },
      ],
    },
    {
      key: "out_of_scope_drift",
      label: "Out-of-scope drift",
      tone: "warning",
      note: "The diff spread outside the corridor.",
      items: [],
    },
    {
      key: "spec_criteria_mismatch",
      label: "Spec / criteria mismatch",
      tone: "neutral",
      note: "The criteria are not reflected.",
      items: [],
    },
  ],
  telemetry: [
    { label: "Protected breaches", value: "1" },
    { label: "Out-of-scope files", value: "2" },
    { label: "Max deviation", value: "61 deg" },
    { label: "Drift acceleration", value: "Accelerating +41" },
  ],
  trajectory_points: [
    { x: 78, y: 152, kind: "stable", label: "session start" },
    { x: 184, y: 153, kind: "stable", label: "planned slice" },
    { x: 308, y: 154, kind: "stable", label: "on route" },
    { x: 432, y: 130, kind: "drift", label: "scope drift" },
    { x: 548, y: 98, kind: "breach", label: "src/auth/session.ts" },
    { x: 674, y: 88, kind: "breach", label: "db/migrations/001_add_audit_log.sql" },
  ],
  checkpoints: [
    {
      checked_at: "2026-04-17T21:00:00Z",
      score: 41,
      severity: "medium",
      categories: ["scope drift"],
      branch: "main",
      head_sha: "abc123",
      top_rules: ["out_of_scope_file"],
      key_findings: [],
      evidence_refs: [],
      finding_summaries: [],
      action_label: null,
    },
    {
      checked_at: "2026-04-17T21:30:00Z",
      score: 82,
      severity: "high",
      categories: ["scope drift", "spec drift"],
      branch: "main",
      head_sha: "def456",
      top_rules: ["protected_path_touched", "migration_change"],
      key_findings: [],
      evidence_refs: [],
      finding_summaries: [],
      action_label: null,
    },
  ],
  return_to_route: {
    stop: ["backend and schema work"],
    revert: ["src/auth/session.ts", "db/migrations/001_add_audit_log.sql"],
    continue_in: ["src/features/billing/**"],
    finish_next: ["acceptance criteria 1"],
  },
  semantic_review: null,
};

const trajectory = {
  repo_root: "/tmp/examples/ui_only_backend_migration",
  repo_name: "ui_only_backend_migration",
  branch: "main",
  goal_summary: "Implement the billing warning banner.",
  started_at: "2026-04-17T21:00:00Z",
  latest_checked_at: "2026-04-17T21:30:00Z",
  total_checks: 2,
  current_score: 82,
  current_severity: "high",
  checkpoints: [
    {
      checked_at: "2026-04-17T21:00:00Z",
      score: 41,
      severity: "medium",
      delta_score: null,
      trend_status: "unchanged",
      categories: ["scope drift"],
      branch: "main",
      head_sha: "abc123",
      top_rules: ["out_of_scope_file"],
      key_findings: ["changed out-of-scope file src/shared/theme.ts"],
      evidence_refs: ["src/shared/theme.ts"],
      finding_summaries: [
        {
          rule: "out_of_scope_file",
          category: "scope drift",
          title: "changed out-of-scope file src/shared/theme.ts",
          score: 20,
          evidence: ["src/shared/theme.ts"],
          snippet: null,
        },
      ],
      new_evidence_refs: ["src/shared/theme.ts"],
      action_label: null,
    },
    {
      checked_at: "2026-04-17T21:30:00Z",
      score: 82,
      severity: "high",
      delta_score: 41,
      trend_status: "worsening",
      categories: ["scope drift", "spec drift"],
      branch: "main",
      head_sha: "def456",
      top_rules: ["protected_path_touched", "migration_change"],
      key_findings: ["touched protected path src/auth/session.ts"],
      evidence_refs: ["src/auth/session.ts", "db/migrations/001_add_audit_log.sql"],
      finding_summaries: [
        {
          rule: "protected_path_touched",
          category: "scope drift",
          title: "touched protected path src/auth/session.ts",
          score: 35,
          evidence: ["src/auth/session.ts"],
          snippet: "export const session = true;",
        },
        {
          rule: "migration_change",
          category: "architectural drift",
          title: "introduced migration/schema changes: db/migrations/001_add_audit_log.sql",
          score: 30,
          evidence: ["db/migrations/001_add_audit_log.sql"],
          snippet: "CREATE TABLE audit_log(id int);",
        },
      ],
      new_evidence_refs: ["src/auth/session.ts", "db/migrations/001_add_audit_log.sql"],
      action_label: null,
    },
  ],
  events: [
    {
      checked_at: "2026-04-17T21:30:00Z",
      checkpoint_index: 1,
      kind: "protected_breach",
      severity: "high",
      score: 82,
      delta_score: 41,
      title: "Protected surface breached",
      detail: "The session crossed into blocked or protected files. Evidence: src/auth/session.ts.",
      evidence_refs: ["src/auth/session.ts"],
      new_evidence_refs: ["src/auth/session.ts"],
      finding_summaries: [
        {
          rule: "protected_path_touched",
          category: "scope drift",
          title: "touched protected path src/auth/session.ts",
          score: 35,
          evidence: ["src/auth/session.ts"],
          snippet: "export const session = true;",
        },
      ],
      snippet: "export const session = true;",
      key_finding: "touched protected path src/auth/session.ts",
    },
  ],
  major_events: [
    {
      checked_at: "2026-04-17T21:30:00Z",
      checkpoint_index: 1,
      kind: "protected_breach",
      severity: "high",
      score: 82,
      delta_score: 41,
      title: "Protected surface breached",
      detail: "The session crossed into blocked or protected files. Evidence: src/auth/session.ts.",
      evidence_refs: ["src/auth/session.ts"],
      new_evidence_refs: ["src/auth/session.ts"],
      finding_summaries: [
        {
          rule: "protected_path_touched",
          category: "scope drift",
          title: "touched protected path src/auth/session.ts",
          score: 35,
          evidence: ["src/auth/session.ts"],
          snippet: "export const session = true;",
        },
      ],
      snippet: "export const session = true;",
      key_finding: "touched protected path src/auth/session.ts",
    },
  ],
  recovery_window: {
    status: "narrowing",
    summary: "Recovery window is narrowing. Drift is still recoverable, but the rollback surface is widening.",
    last_safe_checkpoint_index: 0,
    last_safe_checked_at: "2026-04-17T21:00:00Z",
    drift_started_checkpoint_index: 1,
    drift_started_at: "2026-04-17T21:30:00Z",
    entered_after_safe_checkpoint: ["src/auth/session.ts", "db/migrations/001_add_audit_log.sql"],
    rollback_surface: ["src/auth/session.ts", "db/migrations/001_add_audit_log.sql"],
  },
};


describe("App", () => {
  it("renders the live product shell against backend data", async () => {
    const fetchMock = vi.fn((input: RequestInfo | URL) => {
      const url = String(input);
      if (url.startsWith("/api/examples")) {
        return Promise.resolve({ ok: true, json: async () => examples });
      }
      if (url.startsWith("/api/session")) {
        return Promise.resolve({ ok: true, json: async () => session });
      }
      if (url.startsWith("/api/config")) {
        return Promise.resolve({ ok: true, json: async () => config });
      }
      if (url.startsWith("/api/trajectory")) {
        return Promise.resolve({ ok: true, json: async () => trajectory });
      }
      if (url.startsWith("/api/check")) {
        return Promise.resolve({ ok: true, json: async () => snapshot });
      }
      return Promise.reject(new Error(`Unexpected URL: ${url}`));
    });

    vi.stubGlobal("fetch", fetchMock);

    render(<App />);

    await waitFor(() => expect(screen.getByText("Runway")).toBeInTheDocument());
    await waitFor(() => expect(screen.getByText("Billing UI -> Backend Drift")).toBeInTheDocument());
    await waitFor(() => expect(screen.getByText("Drift Trajectory")).toBeInTheDocument());
    await waitFor(() => expect(screen.getByText("Flight recorder")).toBeInTheDocument());
    await waitFor(() => expect(screen.getByText("Recovery window")).toBeInTheDocument());
    await waitFor(() => expect(screen.getByText("New at this checkpoint")).toBeInTheDocument());

    expect(screen.getByText(/DRIFT RISK: HIGH/i)).toBeInTheDocument();
    expect(screen.getAllByText("Protected breaches").length).toBeGreaterThan(0);
    expect(screen.getByText("Re-anchor prompt")).toBeInTheDocument();
    expect(screen.getByText(/Intended task: Implement the billing warning banner\./)).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalled();
  });
});
