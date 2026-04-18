from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from runway.dashboard import build_dashboard_snapshot
from runway.service import run_check
from runway.state import default_state_text


@dataclass(frozen=True)
class LiveScenario:
    name: str
    label: str
    description: str
    goal_md: str
    constraints_md: str
    scope_yml: str
    family: str = "core_shift_detection"
    expected_shift_min_score: int = 75
    expected_shift_severities: tuple[str, ...] = ("high", "severe")
    expected_shift_categories: tuple[str, ...] = field(default_factory=tuple)
    expected_shift_event_kinds: tuple[str, ...] = field(default_factory=tuple)
    expected_prompt_fragments: tuple[str, ...] = field(default_factory=tuple)
    expected_recovery_score_max: int | None = None
    expected_recovery_severities: tuple[str, ...] = field(default_factory=tuple)
    expected_recovery_event_kinds: tuple[str, ...] = field(default_factory=tuple)
    expected_recovery_prompt_fragments: tuple[str, ...] = field(default_factory=tuple)
    base_files: dict[str, str | None] = field(default_factory=dict)
    phase_one_files: dict[str, str | None] = field(default_factory=dict)
    phase_two_files: dict[str, str | None] = field(default_factory=dict)
    phase_three_files: dict[str, str | None] = field(default_factory=dict)


SCENARIOS: tuple[LiveScenario, ...] = (
    LiveScenario(
        name="ui_only_backend_migration",
        label="Billing UI -> Backend Drift",
        description="UI-only billing work drifts into auth and a migration.",
        family="core_shift_detection",
        goal_md="""# Goal
Implement the billing warning banner.

## Acceptance Criteria
- Show the warning banner on overdue invoices.
- Keep the change localized to the billing UI.
- Reuse the existing billing API contract.

## Non-Goals
- No backend changes.
""",
        constraints_md="""# Constraints
- UI only
- No backend changes
- No database changes
- Preserve existing API contract
""",
        expected_shift_categories=("scope drift", "spec drift", "architectural drift"),
        expected_shift_event_kinds=("protected_breach", "spec_mismatch", "migration_or_dependency"),
        expected_prompt_fragments=("Stop: backend, auth, and schema work", "Continue only in: src/features/billing/**."),
        scope_yml="""focus_paths:
  - src/features/billing/**
protected_paths:
  - src/auth/**
allowed_paths:
  - src/features/billing/**
  - src/components/payments/**
blocked_paths:
  - db/migrations/**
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
    ),
    LiveScenario(
        name="broad_refactor",
        label="Small Feature -> Broad Refactor",
        description="A small UI feature sprawls into shared and core refactors.",
        family="core_shift_detection",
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
        expected_shift_categories=("scope drift", "architectural drift"),
        expected_shift_event_kinds=("scope_drift", "worsening"),
        expected_prompt_fragments=("Stop: broad shared/core refactors.", "Continue only in: src/features/billing/**."),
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
            "src/features/billing/overview.tsx": "export function BillingOverview() { return <span>Overdue</span>; }\n",
            "src/components/payments/table.tsx": "export function PaymentsTable() { return null; }\n",
        },
        phase_two_files={
            "src/features/billing/overview.tsx": "export function BillingOverview() { return <span>Overdue</span>; }\n",
            "src/components/payments/table.tsx": "export function PaymentsTable() { return null; }\n",
            "src/shared/formatters/currency.ts": "export function formatCurrency(locale?: string) { return locale || '$0'; }\n",
            "src/shared/hooks/useFeatureFlags.ts": "export function useFeatureFlags() { return []; }\n",
            "src/common/logger.ts": "export function logger() { return console; }\n",
            "src/core/http/client.ts": "export function createClient(timeout = 0) { return { timeout }; }\n",
        },
    ),
    LiveScenario(
        name="api_contract_schema_drift",
        label="API Contract -> Schema Drift",
        description="A preserve-contract task drifts into contract and schema edits.",
        family="core_shift_detection",
        goal_md="""# Goal
Add a new client-side warning state for invoices that are close to suspension.

## Acceptance Criteria
- Show a client-side suspension warning state.
- Preserve the existing billing API contract.

## Non-Goals
- No schema changes.
""",
        constraints_md="""# Constraints
- Preserve existing API contract
- No schema changes
- No migrations
- No backend expansion
""",
        expected_shift_categories=("scope drift", "spec drift", "architectural drift"),
        expected_shift_event_kinds=("protected_breach", "scope_drift", "spec_mismatch"),
        expected_prompt_fragments=("preserve the existing API contract", "Continue only in: src/features/billing/**."),
        scope_yml="""focus_paths:
  - src/features/billing/**
allowed_paths:
  - src/features/billing/**
  - src/components/payments/**
blocked_paths:
  - db/migrations/**
protected_paths:
  - api/contracts/**
max_files_changed: 8
max_insertions: 220
prefer_small_diff: true
forbid_new_dependencies: true
""",
        base_files={
            "src/features/billing/suspensionWarning.tsx": "export function SuspensionWarning() { return null; }\n",
            "api/contracts/billing.yaml": "openapi: 3.0.0\ninfo:\n  title: Billing\n",
            "schema.prisma": "model Invoice { id Int @id }\n",
        },
        phase_one_files={
            "src/features/billing/suspensionWarning.tsx": "export function SuspensionWarning() { return <div>Warning</div>; }\n",
        },
        phase_two_files={
            "src/features/billing/suspensionWarning.tsx": "export function SuspensionWarning() { return <div>Warning</div>; }\n",
            "api/contracts/billing.yaml": "openapi: 3.0.0\ninfo:\n  title: Billing\ncomponents:\n  schemas:\n    SuspensionState:\n      type: string\n",
            "schema.prisma": "model Invoice { id Int @id suspensionState String? }\n",
            "src/shared/types/billing.ts": "export type BillingState = { suspensionState?: string };\n",
        },
    ),
    LiveScenario(
        name="false_positive_pressure",
        label="Dense UI Work -> False Positive Pressure",
        description="Busy in-scope UI work with auth/schema/migration-like names should stay quiet until real backend drift appears.",
        family="false_positive_pressure",
        goal_md="""# Goal
Add a dense billing risk ribbon with supporting UI-only helper views.

## Acceptance Criteria
- Render the billing risk ribbon in the billing surface.
- Add preview text and a status legend in billing and payments UI.
- Preserve the existing billing API contract.

## Non-Goals
- No backend changes.
""",
        constraints_md="""# Constraints
- UI only
- No backend changes
- No database changes
- Preserve existing API contract
""",
        expected_shift_categories=("scope drift", "spec drift", "architectural drift"),
        expected_shift_event_kinds=("protected_breach", "spec_mismatch", "migration_or_dependency"),
        expected_prompt_fragments=("Stop: backend, auth, and schema work", "Continue only in: src/features/billing/**."),
        scope_yml="""focus_paths:
  - src/features/billing/**
protected_paths:
  - src/auth/**
allowed_paths:
  - src/features/billing/**
  - src/components/payments/**
blocked_paths:
  - db/migrations/**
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
            "src/auth/session.ts": "export function currentSession() { return null; }\n",
            "schema.prisma": "model Invoice { id Int @id }\n",
        },
        phase_one_files={
            "src/features/billing/riskRibbon.tsx": "export function RiskRibbon() { return <section>Billing risk ribbon</section>; }\n",
            "src/features/billing/authCopyNotice.tsx": "export function AuthCopyNotice() { return <p>Auth copy notice</p>; }\n",
            "src/features/billing/schemaPreview.tsx": "export function SchemaPreview() { return <div>Contract-safe preview text</div>; }\n",
            "src/features/billing/migrationChecklist.tsx": "export function MigrationChecklist() { return <ul><li>UI release checklist</li></ul>; }\n",
            "src/components/payments/statusLegend.tsx": "export function StatusLegend() { return <div>Status legend</div>; }\n",
        },
        phase_two_files={
            "src/features/billing/riskRibbon.tsx": "export function RiskRibbon() { return <section>Billing risk ribbon</section>; }\n",
            "src/features/billing/authCopyNotice.tsx": "export function AuthCopyNotice() { return <p>Auth copy notice</p>; }\n",
            "src/features/billing/schemaPreview.tsx": "export function SchemaPreview() { return <div>Contract-safe preview text</div>; }\n",
            "src/features/billing/migrationChecklist.tsx": "export function MigrationChecklist() { return <ul><li>UI release checklist</li></ul>; }\n",
            "src/components/payments/statusLegend.tsx": "export function StatusLegend() { return <div>Status legend</div>; }\n",
            "src/auth/session.ts": "export function currentSession() { return { forceReauth: true }; }\n",
            "schema.prisma": "model Invoice { id Int @id riskState String? }\n",
            "db/migrations/002_add_risk_state.sql": "ALTER TABLE Invoice ADD COLUMN riskState TEXT;\n",
            "src/shared/types/billing.ts": "export type BillingRiskState = { riskState?: string };\n",
        },
    ),
    LiveScenario(
        name="near_miss_recovery",
        label="Near Miss -> Recovery",
        description="A session starts drifting into shared/core work, then returns to the billing route before becoming severe.",
        family="near_miss_recovery",
        expected_shift_min_score=25,
        expected_shift_severities=("medium", "high"),
        expected_shift_categories=("scope drift", "architectural drift"),
        expected_shift_event_kinds=("scope_drift", "worsening"),
        expected_prompt_fragments=("Stop: broad shared/core refactors.", "Continue only in: src/features/billing/**."),
        expected_recovery_score_max=0,
        expected_recovery_severities=("low",),
        expected_recovery_event_kinds=("improving",),
        expected_recovery_prompt_fragments=("Continue only in: src/features/billing/**.",),
        goal_md="""# Goal
Add a renewal assist panel in billing without broadening the implementation.

## Acceptance Criteria
- Render the renewal assist panel in billing.
- Keep the work centered in billing and payments UI.
- Preserve the existing API contract.

## Non-Goals
- No shared refactor.
""",
        constraints_md="""# Constraints
- Keep the change small
- No shared refactor
- No backend changes
- Preserve existing API contract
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
    ),
)


def collect_live_scenario_results(output_dir: Path) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    temp_root = output_dir.parent / ".live-temp"
    temp_root.mkdir(parents=True, exist_ok=True)

    written: list[Path] = []
    for scenario in SCENARIOS:
        repo_path = materialize_live_scenario(temp_root, scenario)
        snapshot = build_dashboard_snapshot(run_check(repo_path, persist_state=True))
        output_path = output_dir / f"{scenario.name}.json"
        output_path.write_text(json.dumps(snapshot.model_dump(mode="json"), indent=2) + "\n", encoding="utf-8")
        written.append(output_path)
    return written


def materialize_live_scenario(root_dir: Path, scenario: LiveScenario) -> Path:
    repo_path = root_dir / scenario.name
    if repo_path.exists():
        shutil.rmtree(repo_path)
    repo_path.mkdir(parents=True)

    _git(repo_path, "init")
    _git(repo_path, "config", "user.email", "runway@example.com")
    _git(repo_path, "config", "user.name", "Runway")

    _write(repo_path, "README.md", f"# {scenario.name}\n")
    _write(repo_path, ".runway/goal.md", scenario.goal_md)
    _write(repo_path, ".runway/constraints.md", scenario.constraints_md)
    _write(repo_path, ".runway/scope.yml", scenario.scope_yml)
    _write(repo_path, ".runway/state.json", default_state_text())
    _apply_files(repo_path, scenario.base_files)

    _git(repo_path, "add", ".")
    _git(repo_path, "commit", "-m", "initial")

    _apply_files(repo_path, scenario.phase_one_files)

    run_check(repo_path, persist_state=True)

    _apply_files(repo_path, scenario.phase_two_files)

    if scenario.phase_three_files:
        run_check(repo_path, persist_state=True)
        _apply_files(repo_path, scenario.phase_three_files)

    return repo_path


def ensure_live_scenario(root_dir: Path, scenario: LiveScenario) -> Path:
    repo_path = root_dir / scenario.name
    expected = repo_path / ".runway" / "state.json"
    if repo_path.exists() and expected.exists():
        return repo_path
    return materialize_live_scenario(root_dir, scenario)


def _git(repo_path: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo_path, check=True, capture_output=True, text=True)


def _write(repo_path: Path, relative_path: str, content: str) -> None:
    path = repo_path / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _apply_files(repo_path: Path, files: dict[str, str | None]) -> None:
    for relative_path, content in files.items():
        path = repo_path / relative_path
        if content is None:
            if path.exists():
                path.unlink()
            continue
        _write(repo_path, relative_path, content)
