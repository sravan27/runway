export type TrendStatus = "improving" | "unchanged" | "worsening";
export type RiskLevel = "low" | "medium" | "high" | "severe";
export type Tone = "critical" | "warning" | "neutral";
export type AccelerationStatus = "baseline" | "steady" | "accelerating" | "slowing";
export type RecoveryWindowStatus = "not_started" | "open" | "narrowing" | "closed" | "recovered";

export type TrendComparison = {
  status: TrendStatus;
  previous_score: number | null;
  current_score: number;
  previous_severity: RiskLevel | null;
  current_severity: RiskLevel;
  delta_score: number | null;
  acceleration_status: AccelerationStatus;
};

export type EvidenceItem = {
  label: string;
  detail: string;
  snippet: string | null;
  score: number;
};

export type CheckpointFindingSummary = {
  rule: string;
  category: string;
  title: string;
  score: number;
  evidence: string[];
  snippet: string | null;
};

export type EvidenceGroup = {
  key: string;
  label: string;
  tone: Tone;
  note: string;
  items: EvidenceItem[];
};

export type TrajectoryPoint = {
  x: number;
  y: number;
  kind: "stable" | "drift" | "breach";
  label: string;
};

export type StateCheckpoint = {
  checked_at: string;
  score: number;
  severity: RiskLevel;
  categories: string[];
  branch: string | null;
  head_sha: string | null;
  top_rules: string[];
  key_findings: string[];
  evidence_refs: string[];
  finding_summaries: CheckpointFindingSummary[];
  action_label: string | null;
};

export type ReturnToRoutePlan = {
  stop: string[];
  revert: string[];
  continue_in: string[];
  finish_next: string[];
};

export type TelemetryMetric = {
  label: string;
  value: string;
};

export type SemanticReview = {
  semantic_score: number;
  likely_drift_type: string;
  explanation: string;
  evidence: string[];
  reanchor_prompt: string;
};

export type DashboardSnapshot = {
  repo_name: string;
  repo_root: string;
  branch: string;
  session_status: string;
  checked_at: string;
  rule_score: number;
  severity: RiskLevel;
  trend: TrendComparison;
  categories: string[];
  explanation: string;
  reanchor_prompt: string;
  focus_paths: string[];
  protected_paths: string[];
  constraints: string[];
  acceptance_criteria: string[];
  evidence_groups: EvidenceGroup[];
  telemetry: TelemetryMetric[];
  trajectory_points: TrajectoryPoint[];
  checkpoints: StateCheckpoint[];
  return_to_route: ReturnToRoutePlan;
  semantic_review: SemanticReview | null;
};

export type SessionSummary = {
  repo_root: string;
  repo_name: string;
  branch: string;
  initialized: boolean;
  session_status: string;
  last_checked_at: string | null;
  last_score: number | null;
  last_severity: RiskLevel | null;
  last_categories: string[];
};

export type GoalSpec = {
  summary: string;
  acceptance_criteria: string[];
  non_goals: string[];
  notes: string[];
};

export type ConstraintFlags = {
  ui_only: boolean;
  frontend_only: boolean;
  no_backend: boolean;
  no_database: boolean;
  no_migrations: boolean;
  preserve_api_contract: boolean;
};

export type ConstraintSet = {
  raw_text: string;
  bullet_constraints: string[];
  flags: ConstraintFlags;
};

export type ScopeConfig = {
  focus_paths: string[];
  protected_paths: string[];
  allowed_paths: string[];
  blocked_paths: string[];
  max_files_changed: number;
  max_insertions: number;
  prefer_small_diff: boolean;
  forbid_new_dependencies: boolean;
};

export type ConfigSnapshot = {
  repo_root: string;
  initialized: boolean;
  goal: GoalSpec;
  constraints: ConstraintSet;
  scope: ScopeConfig;
};

export type ExampleScenarioSummary = {
  name: string;
  label: string;
  description: string;
  repo_path: string;
  goal_summary: string;
  focus_paths: string[];
  protected_paths: string[];
};

export type CheckRequest = {
  repo_path?: string | null;
  semantic?: boolean;
  persist_state?: boolean;
};

export type TrajectoryCheckpoint = {
  checked_at: string;
  score: number;
  severity: RiskLevel;
  delta_score: number | null;
  trend_status: TrendStatus;
  categories: string[];
  branch: string | null;
  head_sha: string | null;
  top_rules: string[];
  key_findings: string[];
  evidence_refs: string[];
  finding_summaries: CheckpointFindingSummary[];
  new_evidence_refs: string[];
  action_label: string | null;
};

export type TrajectoryEvent = {
  checked_at: string;
  checkpoint_index: number;
  kind:
    | "protected_breach"
    | "scope_drift"
    | "spec_mismatch"
    | "migration_or_dependency"
    | "worsening"
    | "improving";
  severity: RiskLevel;
  score: number;
  delta_score: number | null;
  title: string;
  detail: string;
  evidence_refs: string[];
  new_evidence_refs: string[];
  finding_summaries: CheckpointFindingSummary[];
  snippet: string | null;
  key_finding: string | null;
};

export type SessionTrajectory = {
  repo_root: string;
  repo_name: string;
  branch: string;
  goal_summary: string;
  started_at: string | null;
  latest_checked_at: string | null;
  total_checks: number;
  current_score: number | null;
  current_severity: RiskLevel | null;
  checkpoints: TrajectoryCheckpoint[];
  events: TrajectoryEvent[];
  major_events: TrajectoryEvent[];
  recovery_window: {
    status: RecoveryWindowStatus;
    summary: string;
    last_safe_checkpoint_index: number | null;
    last_safe_checked_at: string | null;
    drift_started_checkpoint_index: number | null;
    drift_started_at: string | null;
    entered_after_safe_checkpoint: string[];
    rollback_surface: string[];
  };
};
