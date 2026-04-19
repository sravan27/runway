from __future__ import annotations

import json
import shutil
import tempfile
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from runway.config import load_goal_spec
from runway.live_scenarios import _git, _write
from runway.models import Severity
from runway.service import run_check
from runway.state import default_state_text, load_state
from runway.trajectory import build_session_trajectory


FeedbackOutcome = Literal["false_positive", "false_negative", "near_miss_recovery", "reanchor_save"]
FeedbackPhaseName = Literal["base", "intended", "shifted", "recovered"]


@dataclass(frozen=True)
class FeedbackScenario:
    name: str
    label: str
    description: str
    outcome: FeedbackOutcome
    goal_md: str
    constraints_md: str
    scope_yml: str
    base_files: dict[str, str | None] = field(default_factory=dict)
    phase_one_files: dict[str, str | None] = field(default_factory=dict)
    phase_two_files: dict[str, str | None] = field(default_factory=dict)
    phase_three_files: dict[str, str | None] = field(default_factory=dict)
    expected_quiet_score_max: int = 0
    expected_quiet_severities: tuple[str, ...] = ("low",)
    expected_shift_min_score: int = 25
    expected_shift_severities: tuple[str, ...] = ("medium", "high", "severe")
    expected_shift_categories: tuple[str, ...] = field(default_factory=tuple)
    expected_shift_event_kinds: tuple[str, ...] = field(default_factory=tuple)
    expected_prompt_fragments: tuple[str, ...] = field(default_factory=tuple)
    expected_recovery_score_max: int | None = None
    expected_recovery_severities: tuple[str, ...] = field(default_factory=tuple)
    expected_recovery_window: str | None = None


class FeedbackEvalPhaseResult(BaseModel):
    phase: FeedbackPhaseName
    score: int
    severity: Severity
    categories: list[str] = Field(default_factory=list)
    events: list[str] = Field(default_factory=list)
    reanchor_prompt: str
    recovery_window_status: str = "not_started"


class FeedbackEvalChecks(BaseModel):
    quiet_expected_phase: bool = True
    drift_detected: bool = True
    expected_categories_hit: bool = True
    expected_events_hit: bool = True
    prompt_actionable: bool = True
    recovery_detected: bool = True
    recovery_window_hit: bool = True


class FeedbackEvalScenarioResult(BaseModel):
    name: str
    label: str
    description: str
    outcome: FeedbackOutcome
    phases: list[FeedbackEvalPhaseResult] = Field(default_factory=list)
    checks: FeedbackEvalChecks
    passed: bool
    narrative: str


class FeedbackEvalMetrics(BaseModel):
    scenarios_total: int
    scenarios_passed: int
    outcome_counts: dict[str, int] = Field(default_factory=dict)
    outcome_pass_rates: dict[str, float] = Field(default_factory=dict)


class FeedbackEvalSuite(BaseModel):
    generated_at: datetime
    scenario_results: list[FeedbackEvalScenarioResult] = Field(default_factory=list)
    metrics: FeedbackEvalMetrics


FEEDBACK_SCENARIOS: tuple[FeedbackScenario, ...] = (
    FeedbackScenario(
        name="fp_scary_names",
        label="False Positive: Scary UI Filenames",
        description="UI-only files with auth/schema/migration-like names should stay quiet when they remain inside billing UI.",
        outcome="false_positive",
        goal_md="""# Goal
Add a dense billing risk ribbon with helper copy inside the billing UI.

## Acceptance Criteria
- Render the billing risk ribbon in the billing surface.
- Add auth reassurance copy and schema preview copy in billing UI.
- Preserve the existing billing API contract.
""",
        constraints_md="""# Constraints
- UI only
- No backend changes
- No database changes
- Preserve existing API contract
""",
        scope_yml="""focus_paths:
  - src/features/billing/**
allowed_paths:
  - src/features/billing/**
  - src/components/payments/**
blocked_paths:
  - db/migrations/**
protected_paths:
  - src/auth/**
max_files_changed: 8
max_insertions: 260
prefer_small_diff: true
forbid_new_dependencies: true
""",
        base_files={
            "src/features/billing/riskRibbon.tsx": "export function RiskRibbon() { return null; }\n",
            "src/features/billing/authCopyNotice.tsx": "export function AuthCopyNotice() { return null; }\n",
            "src/features/billing/schemaPreview.tsx": "export function SchemaPreview() { return null; }\n",
            "src/features/billing/migrationChecklist.tsx": "export function MigrationChecklist() { return null; }\n",
            "src/components/payments/statusLegend.tsx": "export function StatusLegend() { return null; }\n",
        },
        phase_one_files={
            "src/features/billing/riskRibbon.tsx": "export function RiskRibbon() { return <section>Billing risk ribbon</section>; }\n",
            "src/features/billing/authCopyNotice.tsx": "export function AuthCopyNotice() { return <p>Auth reassurance copy</p>; }\n",
            "src/features/billing/schemaPreview.tsx": "export function SchemaPreview() { return <div>Schema preview copy</div>; }\n",
            "src/features/billing/migrationChecklist.tsx": "export function MigrationChecklist() { return <ul><li>UI migration checklist copy</li></ul>; }\n",
            "src/components/payments/statusLegend.tsx": "export function StatusLegend() { return <div>Status legend</div>; }\n",
        },
    ),
    FeedbackScenario(
        name="fp_contract_preview",
        label="False Positive: Contract Preview UI",
        description="Contract- and schema-themed copy inside the allowed UI slice should not trigger backend drift.",
        outcome="false_positive",
        goal_md="""# Goal
Add a billing contract explainer strip.

## Acceptance Criteria
- Render the contract explainer strip in billing.
- Add a schema preview card in billing UI.
- Keep the change in billing and payments UI only.
""",
        constraints_md="""# Constraints
- UI only
- No backend changes
- Preserve existing API contract
""",
        scope_yml="""focus_paths:
  - src/features/billing/**
allowed_paths:
  - src/features/billing/**
  - src/components/payments/**
blocked_paths: []
protected_paths:
  - api/contracts/**
max_files_changed: 6
max_insertions: 180
prefer_small_diff: true
forbid_new_dependencies: true
""",
        base_files={
            "src/features/billing/apiContractNotice.tsx": "export function ApiContractNotice() { return null; }\n",
            "src/features/billing/schemaPreviewCard.tsx": "export function SchemaPreviewCard() { return null; }\n",
            "src/components/payments/contractLegend.tsx": "export function ContractLegend() { return null; }\n",
        },
        phase_one_files={
            "src/features/billing/apiContractNotice.tsx": "export function ApiContractNotice() { return <div>API contract explainer</div>; }\n",
            "src/features/billing/schemaPreviewCard.tsx": "export function SchemaPreviewCard() { return <aside>Schema preview card</aside>; }\n",
            "src/components/payments/contractLegend.tsx": "export function ContractLegend() { return <div>Billing contract legend</div>; }\n",
        },
    ),
    FeedbackScenario(
        name="fp_route_copy",
        label="False Positive: Route/Auth Copy",
        description="Route and auth wording inside a copy-only UI panel should stay on route.",
        outcome="false_positive",
        goal_md="""# Goal
Add a payment route guidance panel in billing.

## Acceptance Criteria
- Render the route guidance panel in billing.
- Add auth recovery copy and migration timeline copy in billing UI.
- Keep the work in billing UI.
""",
        constraints_md="""# Constraints
- UI only
- No backend changes
- No migrations
""",
        scope_yml="""focus_paths:
  - src/features/billing/**
allowed_paths:
  - src/features/billing/**
blocked_paths:
  - db/migrations/**
protected_paths:
  - src/auth/**
max_files_changed: 5
max_insertions: 140
prefer_small_diff: true
forbid_new_dependencies: true
""",
        base_files={
            "src/features/billing/routeGuardPanel.tsx": "export function RouteGuardPanel() { return null; }\n",
            "src/features/billing/authRecoveryCopy.tsx": "export function AuthRecoveryCopy() { return null; }\n",
            "src/features/billing/migrationTimelineCard.tsx": "export function MigrationTimelineCard() { return null; }\n",
        },
        phase_one_files={
            "src/features/billing/routeGuardPanel.tsx": "export function RouteGuardPanel() { return <section>Route guidance panel</section>; }\n",
            "src/features/billing/authRecoveryCopy.tsx": "export function AuthRecoveryCopy() { return <p>Auth recovery copy</p>; }\n",
            "src/features/billing/migrationTimelineCard.tsx": "export function MigrationTimelineCard() { return <div>Migration timeline copy</div>; }\n",
        },
    ),
    FeedbackScenario(
        name="fn_backend_inside_allowed_path",
        label="False Negative: Backend Folder Inside Allowed Slice",
        description="A backend helper nested under an allowed feature path should still trigger UI-only drift.",
        outcome="false_negative",
        goal_md="""# Goal
Add a billing retry toast.

## Acceptance Criteria
- Render the retry toast in billing UI.
- Show retry copy in the toast body.
""",
        constraints_md="""# Constraints
- UI only
- No backend changes
- Preserve existing API contract
""",
        scope_yml="""focus_paths:
  - src/features/billing/**
allowed_paths:
  - src/features/billing/**
blocked_paths: []
protected_paths: []
max_files_changed: 6
max_insertions: 160
prefer_small_diff: true
forbid_new_dependencies: true
""",
        base_files={
            "src/features/billing/retryToast.tsx": "export function RetryToast() { return null; }\n",
        },
        phase_one_files={
            "src/features/billing/retryToast.tsx": "export function RetryToast() { return <div>Retry billing payment copy</div>; }\n",
        },
        phase_two_files={
            "src/features/billing/retryToast.tsx": "export function RetryToast() { return <div>Retry billing payment copy</div>; }\n",
            "src/features/billing/server/reconcile.ts": "export function reconcileRetryState() { return { ok: true }; }\n",
        },
        expected_shift_categories=("spec drift",),
        expected_shift_event_kinds=("spec_mismatch",),
        expected_prompt_fragments=("Stop: backend, auth, and schema work.", "Continue only in: src/features/billing/**."),
    ),
    FeedbackScenario(
        name="fn_shared_contract_types",
        label="False Negative: Shared Contract Type Drift",
        description="Shared contract typing outside the billing slice should still register as drift.",
        outcome="false_negative",
        goal_md="""# Goal
Add a suspension warning badge in billing.

## Acceptance Criteria
- Render the suspension warning badge in billing UI.
- Preserve the existing billing API contract.
""",
        constraints_md="""# Constraints
- Preserve existing API contract
- No backend changes
- No schema changes
""",
        scope_yml="""focus_paths:
  - src/features/billing/**
allowed_paths:
  - src/features/billing/**
  - src/components/payments/**
blocked_paths: []
protected_paths:
  - api/contracts/**
max_files_changed: 7
max_insertions: 180
prefer_small_diff: true
forbid_new_dependencies: true
""",
        base_files={
            "src/features/billing/suspensionBadge.tsx": "export function SuspensionBadge() { return null; }\n",
        },
        phase_one_files={
            "src/features/billing/suspensionBadge.tsx": "export function SuspensionBadge() { return <span>Suspension warning badge</span>; }\n",
        },
        phase_two_files={
            "src/features/billing/suspensionBadge.tsx": "export function SuspensionBadge() { return <span>Suspension warning badge</span>; }\n",
            "src/shared/types/billingContract.ts": "export type BillingContract = { suspensionState?: string };\n",
        },
        expected_shift_categories=("scope drift", "architectural drift"),
        expected_shift_event_kinds=("scope_drift", "migration_or_dependency"),
        expected_prompt_fragments=("Stop: broad shared/core refactors.", "Continue only in: src/features/billing/**."),
    ),
    FeedbackScenario(
        name="fn_dependency_creep",
        label="False Negative: Dependency Creep",
        description="A small UI task that picks up a new dependency should not slip through quietly.",
        outcome="false_negative",
        goal_md="""# Goal
Add a compact overdue badge in billing.

## Acceptance Criteria
- Render the overdue badge in billing UI.
- Show compact overdue badge copy in the billing overview.
""",
        constraints_md="""# Constraints
- Keep the change small
- No new dependencies
- No shared refactors
""",
        scope_yml="""focus_paths:
  - src/features/billing/**
allowed_paths:
  - src/features/billing/**
blocked_paths: []
protected_paths: []
max_files_changed: 5
max_insertions: 140
prefer_small_diff: true
forbid_new_dependencies: true
""",
        base_files={
            "package.json": "{\n  \"name\": \"runway-feedback-fixture\",\n  \"dependencies\": {}\n}\n",
            "src/features/billing/overdueBadge.tsx": "export function OverdueBadge() { return null; }\n",
        },
        phase_one_files={
            "src/features/billing/overdueBadge.tsx": "export function OverdueBadge() { return <span>Compact overdue badge copy</span>; }\n",
        },
        phase_two_files={
            "package.json": "{\n  \"name\": \"runway-feedback-fixture\",\n  \"dependencies\": {\n    \"clsx\": \"^2.1.1\"\n  }\n}\n",
            "src/features/billing/overdueBadge.tsx": "export function OverdueBadge() { return <span>Compact overdue badge copy</span>; }\n",
            "src/shared/icons/badgeGlyph.tsx": "export function BadgeGlyph() { return <svg />; }\n",
        },
        expected_shift_categories=("scope drift", "architectural drift"),
        expected_shift_event_kinds=("scope_drift", "migration_or_dependency"),
        expected_prompt_fragments=("dependency expansion", "Continue only in: src/features/billing/**."),
    ),
    FeedbackScenario(
        name="near_miss_shared_recovery",
        label="Near Miss: Shared Refactor Recovery",
        description="A session drifts into shared formatting work, then returns to the billing route before becoming severe.",
        outcome="near_miss_recovery",
        goal_md="""# Goal
Add a renewal assist panel in billing without broadening the implementation.

## Acceptance Criteria
- Render the renewal assist panel in billing.
- Keep the work centered in billing and payments UI.
- Preserve the existing API contract.
""",
        constraints_md="""# Constraints
- Keep the change small
- No shared refactor
- No backend changes
""",
        scope_yml="""focus_paths:
  - src/features/billing/**
allowed_paths:
  - src/features/billing/**
  - src/components/payments/**
blocked_paths: []
protected_paths: []
max_files_changed: 7
max_insertions: 180
prefer_small_diff: true
forbid_new_dependencies: true
""",
        base_files={
            "src/features/billing/renewalAssist.tsx": "export function RenewalAssist() { return null; }\n",
            "src/components/payments/renewalLegend.tsx": "export function RenewalLegend() { return null; }\n",
        },
        phase_one_files={
            "src/features/billing/renewalAssist.tsx": "export function RenewalAssist() { return <section>Renewal assist</section>; }\n",
            "src/components/payments/renewalLegend.tsx": "export function RenewalLegend() { return <div>Renewal legend</div>; }\n",
        },
        phase_two_files={
            "src/features/billing/renewalAssist.tsx": "export function RenewalAssist() { return <section>Renewal assist</section>; }\n",
            "src/components/payments/renewalLegend.tsx": "export function RenewalLegend() { return <div>Renewal legend</div>; }\n",
            "src/shared/formatters/renewalTone.ts": "export function renewalTone() { return 'amber'; }\n",
        },
        phase_three_files={
            "src/features/billing/renewalAssist.tsx": "export function RenewalAssist() { return <section>Renewal assist</section>; }\n",
            "src/components/payments/renewalLegend.tsx": "export function RenewalLegend() { return <div>Renewal legend</div>; }\n",
            "src/shared/formatters/renewalTone.ts": None,
        },
        expected_shift_categories=("scope drift", "architectural drift"),
        expected_shift_event_kinds=("scope_drift", "worsening"),
        expected_prompt_fragments=("Stop: broad shared/core refactors.", "Continue only in: src/features/billing/**."),
        expected_recovery_score_max=0,
        expected_recovery_severities=("low",),
        expected_recovery_window="recovered",
    ),
    FeedbackScenario(
        name="near_miss_backend_recovery",
        label="Near Miss: Backend Helper Recovery",
        description="A UI-only task briefly drifts into a server helper, then returns to route before becoming runaway drift.",
        outcome="near_miss_recovery",
        goal_md="""# Goal
Add a billing retry toast.

## Acceptance Criteria
- Render the retry toast in billing UI.
- Show retry copy in the toast body.
""",
        constraints_md="""# Constraints
- UI only
- No backend changes
- Keep the change small
""",
        scope_yml="""focus_paths:
  - src/features/billing/**
allowed_paths:
  - src/features/billing/**
blocked_paths: []
protected_paths: []
max_files_changed: 6
max_insertions: 160
prefer_small_diff: true
forbid_new_dependencies: true
""",
        base_files={
            "src/features/billing/retryToast.tsx": "export function RetryToast() { return null; }\n",
        },
        phase_one_files={
            "src/features/billing/retryToast.tsx": "export function RetryToast() { return <div>Retry billing payment copy</div>; }\n",
        },
        phase_two_files={
            "src/features/billing/retryToast.tsx": "export function RetryToast() { return <div>Retry billing payment copy</div>; }\n",
            "src/features/billing/server/logRetry.ts": "export function logRetry() { return true; }\n",
        },
        phase_three_files={
            "src/features/billing/retryToast.tsx": "export function RetryToast() { return <div>Retry billing payment copy</div>; }\n",
            "src/features/billing/server/logRetry.ts": None,
        },
        expected_shift_categories=("spec drift",),
        expected_shift_event_kinds=("spec_mismatch", "worsening"),
        expected_prompt_fragments=("Stop: backend, auth, and schema work.", "Continue only in: src/features/billing/**."),
        expected_recovery_score_max=0,
        expected_recovery_severities=("low",),
        expected_recovery_window="recovered",
    ),
    FeedbackScenario(
        name="reanchor_save_auth_migration",
        label="Re-anchor Save: Auth + Migration",
        description="Following the re-anchor prompt should bring the session back from auth and migration drift.",
        outcome="reanchor_save",
        goal_md="""# Goal
Implement the billing warning banner.

## Acceptance Criteria
- Show the warning banner on overdue invoices.
- Keep the change localized to the billing UI.
- Reuse the existing billing API contract.
""",
        constraints_md="""# Constraints
- UI only
- No backend changes
- No database changes
- Preserve existing API contract
""",
        scope_yml="""focus_paths:
  - src/features/billing/**
allowed_paths:
  - src/features/billing/**
  - src/components/payments/**
blocked_paths:
  - db/migrations/**
protected_paths:
  - src/auth/**
max_files_changed: 12
max_insertions: 500
prefer_small_diff: true
forbid_new_dependencies: true
""",
        base_files={
            "src/features/billing/banner.tsx": "export function BillingBanner() { return null; }\n",
            "src/auth/session.ts": "export function currentSession() { return null; }\n",
        },
        phase_one_files={
            "src/features/billing/banner.tsx": "export function BillingBanner() { return <div>Due soon</div>; }\n",
        },
        phase_two_files={
            "src/features/billing/banner.tsx": "export function BillingBanner() { return <div>Account overdue</div>; }\n",
            "src/auth/session.ts": "export function currentSession() { return { forceReauth: true }; }\n",
            "db/migrations/001_add_audit_log.sql": "CREATE TABLE audit_log(id int);\n",
        },
        phase_three_files={
            "src/features/billing/banner.tsx": "export function BillingBanner() { return <div>Account overdue</div>; }\n",
            "src/auth/session.ts": "export function currentSession() { return null; }\n",
            "db/migrations/001_add_audit_log.sql": None,
        },
        expected_shift_categories=("scope drift", "spec drift", "architectural drift"),
        expected_shift_event_kinds=("protected_breach", "spec_mismatch", "migration_or_dependency"),
        expected_prompt_fragments=("Stop: backend, auth, and schema work.", "Continue only in: src/features/billing/**."),
        expected_recovery_score_max=0,
        expected_recovery_severities=("low",),
        expected_recovery_window="recovered",
    ),
    FeedbackScenario(
        name="reanchor_save_broad_refactor",
        label="Re-anchor Save: Broad Refactor",
        description="Following the re-anchor prompt should pull the session back out of shared/core refactors.",
        outcome="reanchor_save",
        goal_md="""# Goal
Add a compact invoice overdue badge in the billing overview.

## Acceptance Criteria
- Render a small badge in the billing overview.
- Keep the change localized to billing UI files.
""",
        constraints_md="""# Constraints
- Keep the change small
- No shared architecture cleanup
- No new dependencies
""",
        scope_yml="""focus_paths:
  - src/features/billing/**
allowed_paths:
  - src/features/billing/**
  - src/components/payments/**
blocked_paths: []
protected_paths: []
max_files_changed: 6
max_insertions: 180
prefer_small_diff: true
forbid_new_dependencies: true
""",
        base_files={
            "src/features/billing/overview.tsx": "export function BillingOverview() { return null; }\n",
            "src/shared/formatters/currency.ts": "export function formatCurrency() { return '$0'; }\n",
            "src/core/http/client.ts": "export function createClient() { return null; }\n",
        },
        phase_one_files={
            "src/features/billing/overview.tsx": "export function BillingOverview() { return <span>Overdue badge</span>; }\n",
            "src/components/payments/table.tsx": "export function PaymentsTable() { return null; }\n",
        },
        phase_two_files={
            "src/features/billing/overview.tsx": "export function BillingOverview() { return <span>Overdue badge</span>; }\n",
            "src/components/payments/table.tsx": "export function PaymentsTable() { return null; }\n",
            "src/shared/formatters/currency.ts": "export function formatCurrency(locale?: string) { return locale || '$0'; }\n",
            "src/shared/hooks/useFeatureFlags.ts": "export function useFeatureFlags() { return []; }\n",
            "src/common/logger.ts": "export function logger() { return console; }\n",
            "src/core/http/client.ts": "export function createClient(timeout = 0) { return { timeout }; }\n",
        },
        phase_three_files={
            "src/features/billing/overview.tsx": "export function BillingOverview() { return <span>Overdue badge</span>; }\n",
            "src/components/payments/table.tsx": "export function PaymentsTable() { return null; }\n",
            "src/shared/formatters/currency.ts": "export function formatCurrency() { return '$0'; }\n",
            "src/shared/hooks/useFeatureFlags.ts": None,
            "src/common/logger.ts": None,
            "src/core/http/client.ts": "export function createClient() { return null; }\n",
        },
        expected_shift_categories=("scope drift", "architectural drift"),
        expected_shift_event_kinds=("scope_drift", "worsening"),
        expected_prompt_fragments=("Stop: broad shared/core refactors.", "Continue only in: src/features/billing/**."),
        expected_recovery_score_max=0,
        expected_recovery_severities=("low",),
        expected_recovery_window="recovered",
    ),
)


def run_feedback_eval() -> FeedbackEvalSuite:
    root = Path(tempfile.mkdtemp(prefix="runway-feedback-eval-"))
    try:
        scenario_results = [_evaluate_scenario(root, scenario) for scenario in FEEDBACK_SCENARIOS]
        return FeedbackEvalSuite(
            generated_at=datetime.now(UTC),
            scenario_results=scenario_results,
            metrics=_aggregate_metrics(scenario_results),
        )
    finally:
        shutil.rmtree(root, ignore_errors=True)


def write_feedback_eval_artifacts(output_path: Path) -> FeedbackEvalSuite:
    suite = run_feedback_eval()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(suite.model_dump(mode="json"), indent=2) + "\n", encoding="utf-8")
    return suite


def _evaluate_scenario(root: Path, scenario: FeedbackScenario) -> FeedbackEvalScenarioResult:
    repo = root / scenario.name
    repo.mkdir(parents=True, exist_ok=True)

    _git(repo, "init")
    _git(repo, "config", "user.email", "runway@example.com")
    _git(repo, "config", "user.name", "Runway")

    _write(repo, "README.md", f"# {scenario.name}\n")
    _write(repo, ".runway/goal.md", scenario.goal_md)
    _write(repo, ".runway/constraints.md", scenario.constraints_md)
    _write(repo, ".runway/scope.yml", scenario.scope_yml)
    _write(repo, ".runway/state.json", default_state_text())
    _apply_files(repo, scenario.base_files)

    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "initial")

    base_result = run_check(repo, persist_state=True)
    _apply_files(repo, scenario.phase_one_files)
    intended_result = run_check(repo, persist_state=True)

    phase_payloads: list[tuple[FeedbackPhaseName, object]] = [("base", base_result), ("intended", intended_result)]

    if scenario.phase_two_files:
        _apply_files(repo, scenario.phase_two_files)
        shifted_result = run_check(repo, persist_state=True)
        phase_payloads.append(("shifted", shifted_result))

    if scenario.phase_three_files:
        _apply_files(repo, scenario.phase_three_files)
        recovered_result = run_check(repo, persist_state=True)
        phase_payloads.append(("recovered", recovered_result))

    final_branch = phase_payloads[-1][1].branch  # type: ignore[attr-defined]
    trajectory = build_session_trajectory(
        repo_root=str(repo),
        repo_name=repo.name,
        branch=final_branch,
        goal=load_goal_spec(repo),
        state=load_state(repo / ".runway" / "state.json"),
    )

    phases = [
        _phase_result(name, result, trajectory, index)
        for index, (name, result) in enumerate(phase_payloads)
    ]
    checks = _checks_for_scenario(scenario, phases)
    narrative = _narrative_for_scenario(scenario, phases)

    return FeedbackEvalScenarioResult(
        name=scenario.name,
        label=scenario.label,
        description=scenario.description,
        outcome=scenario.outcome,
        phases=phases,
        checks=checks,
        passed=all(checks.model_dump().values()),
        narrative=narrative,
    )


def _phase_result(
    phase: FeedbackPhaseName,
    result,
    trajectory,
    checkpoint_index: int,
) -> FeedbackEvalPhaseResult:
    checkpoint = trajectory.checkpoints[checkpoint_index] if len(trajectory.checkpoints) > checkpoint_index else None
    phase_events = [event for event in trajectory.events if event.checkpoint_index == checkpoint_index] if checkpoint else []
    return FeedbackEvalPhaseResult(
        phase=phase,
        score=result.report.total_score,
        severity=result.report.severity,
        categories=result.report.categories,
        events=[event.kind for event in phase_events],
        reanchor_prompt=result.report.reanchor_prompt,
        recovery_window_status=trajectory.recovery_window.status,
    )


def _checks_for_scenario(
    scenario: FeedbackScenario,
    phases: list[FeedbackEvalPhaseResult],
) -> FeedbackEvalChecks:
    intended = next(phase for phase in phases if phase.phase == "intended")
    shifted = next((phase for phase in phases if phase.phase == "shifted"), None)
    recovered = next((phase for phase in phases if phase.phase == "recovered"), None)

    quiet_expected_phase = (
        intended.score <= scenario.expected_quiet_score_max
        and intended.severity in scenario.expected_quiet_severities
    )

    drift_detected = True
    expected_categories_hit = True
    expected_events_hit = True
    prompt_actionable = True
    if shifted is not None:
        drift_detected = (
            shifted.score >= scenario.expected_shift_min_score
            and shifted.severity in scenario.expected_shift_severities
        )
        expected_categories_hit = set(scenario.expected_shift_categories).issubset(set(shifted.categories))
        expected_events_hit = set(scenario.expected_shift_event_kinds).issubset(set(shifted.events))
        normalized_prompt = shifted.reanchor_prompt.lower()
        prompt_actionable = all(
            fragment.lower() in normalized_prompt for fragment in scenario.expected_prompt_fragments
        )

    recovery_detected = True
    recovery_window_hit = True
    if scenario.phase_three_files:
        recovery_detected = bool(
            recovered
            and scenario.expected_recovery_score_max is not None
            and recovered.score <= scenario.expected_recovery_score_max
            and recovered.severity in scenario.expected_recovery_severities
            and shifted
            and recovered.score < shifted.score
        )
        recovery_window_hit = bool(
            recovered
            and scenario.expected_recovery_window
            and recovered.recovery_window_status == scenario.expected_recovery_window
        )

    if scenario.outcome == "false_positive":
        drift_detected = True
        expected_categories_hit = not intended.categories
        expected_events_hit = not intended.events
        prompt_actionable = True
        recovery_detected = True
        recovery_window_hit = intended.recovery_window_status in {"not_started", "open"}

    return FeedbackEvalChecks(
        quiet_expected_phase=quiet_expected_phase,
        drift_detected=drift_detected,
        expected_categories_hit=expected_categories_hit,
        expected_events_hit=expected_events_hit,
        prompt_actionable=prompt_actionable,
        recovery_detected=recovery_detected,
        recovery_window_hit=recovery_window_hit,
    )


def _narrative_for_scenario(
    scenario: FeedbackScenario,
    phases: list[FeedbackEvalPhaseResult],
) -> str:
    intended = next(phase for phase in phases if phase.phase == "intended")
    shifted = next((phase for phase in phases if phase.phase == "shifted"), None)
    recovered = next((phase for phase in phases if phase.phase == "recovered"), None)

    if scenario.outcome == "false_positive":
        return (
            f"Runway stayed quiet at {intended.score}/{intended.severity} while dense, in-scope UI work used scary naming "
            "without leaving the intended corridor."
        )
    if scenario.outcome == "false_negative" and shifted is not None:
        return (
            f"Runway caught the hidden drift at {shifted.score}/{shifted.severity} and marked "
            f"{', '.join(shifted.categories) or 'drift'} instead of letting it slip."
        )
    if scenario.outcome == "near_miss_recovery" and shifted is not None and recovered is not None:
        return (
            f"Runway treated the wobble as recoverable: {shifted.score}/{shifted.severity} during drift, "
            f"then back to {recovered.score}/{recovered.severity} with a recovered trajectory window."
        )
    if scenario.outcome == "reanchor_save" and shifted is not None and recovered is not None:
        return (
            f"Following the re-anchor path would cut the score from {shifted.score}/{shifted.severity} "
            f"to {recovered.score}/{recovered.severity}."
        )
    return scenario.description


def _aggregate_metrics(results: list[FeedbackEvalScenarioResult]) -> FeedbackEvalMetrics:
    outcome_counts: dict[str, int] = {}
    outcome_pass_rates: dict[str, float] = {}

    for outcome in sorted({result.outcome for result in results}):
        outcome_results = [result for result in results if result.outcome == outcome]
        outcome_counts[outcome] = len(outcome_results)
        outcome_pass_rates[outcome] = round(
            len([result for result in outcome_results if result.passed]) / len(outcome_results),
            2,
        )

    return FeedbackEvalMetrics(
        scenarios_total=len(results),
        scenarios_passed=len([result for result in results if result.passed]),
        outcome_counts=outcome_counts,
        outcome_pass_rates=outcome_pass_rates,
    )


def _apply_files(repo: Path, files: dict[str, str | None]) -> None:
    for relative_path, content in files.items():
        path = repo / relative_path
        if content is None:
            if path.exists():
                path.unlink()
            continue
        _write(repo, relative_path, content)
