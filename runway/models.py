from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


Severity = Literal["low", "medium", "high", "severe"]
TrendStatus = Literal["improving", "unchanged", "worsening"]
AccelerationStatus = Literal["baseline", "steady", "accelerating", "slowing"]
RecoveryWindowStatus = Literal["not_started", "open", "narrowing", "closed", "recovered"]


class GoalSpec(BaseModel):
    summary: str = ""
    acceptance_criteria: list[str] = Field(default_factory=list)
    non_goals: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class ConstraintFlags(BaseModel):
    ui_only: bool = False
    frontend_only: bool = False
    no_backend: bool = False
    no_database: bool = False
    no_migrations: bool = False
    preserve_api_contract: bool = False


class ConstraintSet(BaseModel):
    raw_text: str = ""
    bullet_constraints: list[str] = Field(default_factory=list)
    flags: ConstraintFlags = Field(default_factory=ConstraintFlags)


class ScopeConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    focus_paths: list[str] = Field(default_factory=list)
    protected_paths: list[str] = Field(default_factory=list)
    allowed_paths: list[str] = Field(default_factory=list)
    blocked_paths: list[str] = Field(default_factory=list)
    max_files_changed: int = 12
    max_insertions: int = 500
    prefer_small_diff: bool = True
    forbid_new_dependencies: bool = True


class ChangedFile(BaseModel):
    path: str
    status: str = "M"
    additions: int = 0
    deletions: int = 0


class DiffExcerpt(BaseModel):
    path: str
    excerpt: str


class DiffSummary(BaseModel):
    head_sha: str | None = None
    changed_files: list[ChangedFile] = Field(default_factory=list)
    total_insertions: int = 0
    total_deletions: int = 0
    selected_excerpts: list[DiffExcerpt] = Field(default_factory=list)

    @property
    def total_files(self) -> int:
        return len(self.changed_files)

    @property
    def total_changed_lines(self) -> int:
        return self.total_insertions + self.total_deletions

    @property
    def changed_paths(self) -> list[str]:
        return [item.path for item in self.changed_files]


class DriftFinding(BaseModel):
    category: str
    title: str
    score: int
    rule: str = ""
    evidence: list[str] = Field(default_factory=list)
    explanation: str
    snippet: str | None = None


class CheckpointFindingSummary(BaseModel):
    rule: str = ""
    category: str
    title: str
    score: int
    evidence: list[str] = Field(default_factory=list)
    snippet: str | None = None


class SemanticEvaluation(BaseModel):
    semantic_score: int
    likely_drift_type: str
    explanation: str
    evidence: list[str] = Field(default_factory=list)
    reanchor_prompt: str


class TrendComparison(BaseModel):
    status: TrendStatus
    previous_score: int | None = None
    current_score: int
    previous_severity: Severity | None = None
    current_severity: Severity
    delta_score: int | None = None
    acceleration_status: AccelerationStatus = "baseline"


class ReturnToRoutePlan(BaseModel):
    stop: list[str] = Field(default_factory=list)
    revert: list[str] = Field(default_factory=list)
    continue_in: list[str] = Field(default_factory=list)
    finish_next: list[str] = Field(default_factory=list)


class DriftReport(BaseModel):
    total_score: int
    severity: Severity
    trend: TrendComparison
    categories: list[str] = Field(default_factory=list)
    findings: list[DriftFinding] = Field(default_factory=list)
    explanation: str
    reanchor_prompt: str
    return_to_route: ReturnToRoutePlan = Field(default_factory=ReturnToRoutePlan)
    semantic_evaluation: SemanticEvaluation | None = None


class StateCheckpoint(BaseModel):
    checked_at: datetime
    score: int
    severity: Severity
    categories: list[str] = Field(default_factory=list)
    branch: str | None = None
    head_sha: str | None = None
    top_rules: list[str] = Field(default_factory=list)
    key_findings: list[str] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)
    finding_summaries: list[CheckpointFindingSummary] = Field(default_factory=list)
    action_label: str | None = None


class RunwayState(BaseModel):
    version: int = 3
    created_at: datetime
    last_checked_at: datetime | None = None
    last_head_sha: str | None = None
    last_score: int | None = None
    last_severity: Severity | None = None
    last_categories: list[str] = Field(default_factory=list)
    checkpoints: list[StateCheckpoint] = Field(default_factory=list)


class RunwayCheckResult(BaseModel):
    repo_root: str
    repo_name: str
    branch: str
    checked_at: datetime
    goal: GoalSpec
    constraints: ConstraintSet
    scope: ScopeConfig
    diff_summary: DiffSummary
    report: DriftReport
    state: RunwayState


class TelemetryMetric(BaseModel):
    label: str
    value: str


class EvidenceItem(BaseModel):
    label: str
    detail: str
    snippet: str | None = None
    score: int


class EvidenceGroup(BaseModel):
    key: str
    label: str
    tone: Literal["critical", "warning", "neutral"]
    note: str
    items: list[EvidenceItem] = Field(default_factory=list)


class TrajectoryPoint(BaseModel):
    x: int
    y: int
    kind: Literal["stable", "drift", "breach"]
    label: str


class DashboardSnapshot(BaseModel):
    repo_name: str
    repo_root: str
    branch: str
    session_status: str
    checked_at: datetime
    rule_score: int
    severity: Severity
    trend: TrendComparison
    categories: list[str] = Field(default_factory=list)
    explanation: str
    reanchor_prompt: str
    focus_paths: list[str] = Field(default_factory=list)
    protected_paths: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    acceptance_criteria: list[str] = Field(default_factory=list)
    evidence_groups: list[EvidenceGroup] = Field(default_factory=list)
    telemetry: list[TelemetryMetric] = Field(default_factory=list)
    trajectory_points: list[TrajectoryPoint] = Field(default_factory=list)
    checkpoints: list[StateCheckpoint] = Field(default_factory=list)
    return_to_route: ReturnToRoutePlan = Field(default_factory=ReturnToRoutePlan)
    semantic_review: SemanticEvaluation | None = None


class TrajectoryCheckpoint(BaseModel):
    checked_at: datetime
    score: int
    severity: Severity
    delta_score: int | None = None
    trend_status: TrendStatus = "unchanged"
    categories: list[str] = Field(default_factory=list)
    branch: str | None = None
    head_sha: str | None = None
    top_rules: list[str] = Field(default_factory=list)
    key_findings: list[str] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)
    finding_summaries: list[CheckpointFindingSummary] = Field(default_factory=list)
    new_evidence_refs: list[str] = Field(default_factory=list)
    action_label: str | None = None


class TrajectoryEvent(BaseModel):
    checked_at: datetime
    checkpoint_index: int
    kind: Literal[
        "protected_breach",
        "scope_drift",
        "spec_mismatch",
        "migration_or_dependency",
        "worsening",
        "improving",
    ]
    severity: Severity
    score: int
    delta_score: int | None = None
    title: str
    detail: str
    evidence_refs: list[str] = Field(default_factory=list)
    new_evidence_refs: list[str] = Field(default_factory=list)
    finding_summaries: list[CheckpointFindingSummary] = Field(default_factory=list)
    snippet: str | None = None
    key_finding: str | None = None


class RecoveryWindow(BaseModel):
    status: RecoveryWindowStatus = "not_started"
    summary: str = ""
    last_safe_checkpoint_index: int | None = None
    last_safe_checked_at: datetime | None = None
    drift_started_checkpoint_index: int | None = None
    drift_started_at: datetime | None = None
    entered_after_safe_checkpoint: list[str] = Field(default_factory=list)
    rollback_surface: list[str] = Field(default_factory=list)


class SessionTrajectory(BaseModel):
    repo_root: str
    repo_name: str
    branch: str
    goal_summary: str = ""
    started_at: datetime | None = None
    latest_checked_at: datetime | None = None
    total_checks: int = 0
    current_score: int | None = None
    current_severity: Severity | None = None
    checkpoints: list[TrajectoryCheckpoint] = Field(default_factory=list)
    events: list[TrajectoryEvent] = Field(default_factory=list)
    major_events: list[TrajectoryEvent] = Field(default_factory=list)
    recovery_window: RecoveryWindow = Field(default_factory=RecoveryWindow)


class SessionSummary(BaseModel):
    repo_root: str
    repo_name: str
    branch: str
    initialized: bool
    session_status: str
    last_checked_at: datetime | None = None
    last_score: int | None = None
    last_severity: Severity | None = None
    last_categories: list[str] = Field(default_factory=list)


class ConfigSnapshot(BaseModel):
    repo_root: str
    initialized: bool
    goal: GoalSpec = Field(default_factory=GoalSpec)
    constraints: ConstraintSet = Field(default_factory=ConstraintSet)
    scope: ScopeConfig = Field(default_factory=ScopeConfig)


class ExampleScenarioSummary(BaseModel):
    name: str
    label: str
    description: str
    repo_path: str
    goal_summary: str
    focus_paths: list[str] = Field(default_factory=list)
    protected_paths: list[str] = Field(default_factory=list)


class CheckRequest(BaseModel):
    repo_path: str | None = None
    semantic: bool = False
    persist_state: bool = True
