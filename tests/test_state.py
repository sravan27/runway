from datetime import UTC, datetime, timedelta

from runway.models import ConstraintSet, DriftFinding, GoalSpec, RunwayState, ScopeConfig
from runway.report import build_report
from runway.state import update_state_from_report
from runway.trajectory import build_session_trajectory


def test_update_state_appends_and_trims_checkpoints() -> None:
    state = RunwayState(created_at=datetime(2026, 4, 17, tzinfo=UTC))

    for index in range(12):
        report = build_report(
            goal=GoalSpec(summary="billing banner"),
            constraints=ConstraintSet(),
            scope=ScopeConfig(),
            findings=[
                DriftFinding(
                    category="scope drift",
                    title=f"finding {index}",
                    score=10 + index,
                    rule="out_of_scope_file",
                    evidence=[f"src/file_{index}.ts"],
                    explanation="scope drift",
                )
            ],
            previous_state=state,
        )
        state = update_state_from_report(
            state,
            report,
            head_sha=f"sha-{index}",
            branch="main",
            checked_at=datetime(2026, 4, 17, tzinfo=UTC) + timedelta(minutes=index),
        )

    assert state.last_score == 21
    assert len(state.checkpoints) == 10
    assert state.checkpoints[0].head_sha == "sha-2"
    assert state.checkpoints[-1].head_sha == "sha-11"
    assert state.checkpoints[-1].branch == "main"
    assert state.checkpoints[-1].key_findings
    assert state.checkpoints[-1].evidence_refs
    assert state.checkpoints[-1].finding_summaries


def test_build_session_trajectory_exposes_events_and_deltas() -> None:
    state = RunwayState(created_at=datetime(2026, 4, 17, tzinfo=UTC))

    first_report = build_report(
        goal=GoalSpec(summary="billing banner"),
        constraints=ConstraintSet(),
        scope=ScopeConfig(),
        findings=[
            DriftFinding(
                category="scope drift",
                title="changed out-of-scope file src/shared/theme.ts",
                score=20,
                rule="out_of_scope_file",
                evidence=["src/shared/theme.ts"],
                explanation="scope drift",
            )
        ],
        previous_state=state,
    )
    state = update_state_from_report(
        state,
        first_report,
        head_sha="sha-1",
        branch="main",
        checked_at=datetime(2026, 4, 17, tzinfo=UTC),
    )

    second_report = build_report(
        goal=GoalSpec(summary="billing banner"),
        constraints=ConstraintSet(),
        scope=ScopeConfig(),
        findings=[
            DriftFinding(
                category="scope drift",
                title="touched protected path src/auth/session.ts",
                score=35,
                rule="protected_path_touched",
                evidence=["src/auth/session.ts"],
                explanation="protected drift",
            ),
            DriftFinding(
                category="spec drift",
                title="criterion not reflected",
                score=15,
                rule="criterion_not_reflected",
                evidence=["Show banner"],
                explanation="criterion drift",
                snippet="- Show banner on overdue invoices",
            ),
        ],
        previous_state=state,
    )
    state = update_state_from_report(
        state,
        second_report,
        head_sha="sha-2",
        branch="main",
        checked_at=datetime(2026, 4, 17, tzinfo=UTC) + timedelta(minutes=5),
    )

    trajectory = build_session_trajectory(
        repo_root="/tmp/repo",
        repo_name="repo",
        branch="main",
        goal=GoalSpec(summary="billing banner"),
        state=state,
    )

    assert trajectory.total_checks == 2
    assert trajectory.checkpoints[-1].delta_score == second_report.total_score - first_report.total_score
    assert "src/auth/session.ts" in trajectory.checkpoints[-1].new_evidence_refs
    assert any(event.kind == "protected_breach" for event in trajectory.major_events)
    assert any(event.kind == "spec_mismatch" for event in trajectory.events)
    assert any(event.new_evidence_refs for event in trajectory.events if event.kind == "protected_breach")
    assert any(event.snippet for event in trajectory.events if event.kind == "spec_mismatch")
    assert trajectory.recovery_window.status == "narrowing"
    assert trajectory.recovery_window.drift_started_checkpoint_index == 0
    assert trajectory.recovery_window.entered_after_safe_checkpoint


def test_build_session_trajectory_marks_recovered_near_miss_window() -> None:
    state = RunwayState(created_at=datetime(2026, 4, 17, tzinfo=UTC))

    stable_report = build_report(
        goal=GoalSpec(summary="renewal assist"),
        constraints=ConstraintSet(),
        scope=ScopeConfig(),
        findings=[],
        previous_state=state,
    )
    state = update_state_from_report(
        state,
        stable_report,
        head_sha="safe-sha",
        branch="main",
        checked_at=datetime(2026, 4, 17, tzinfo=UTC),
    )

    drift_report = build_report(
        goal=GoalSpec(summary="renewal assist"),
        constraints=ConstraintSet(),
        scope=ScopeConfig(),
        findings=[
            DriftFinding(
                category="scope drift",
                title="changed out-of-scope file src/shared/formatters/renewalTone.ts",
                score=20,
                rule="out_of_scope_file",
                evidence=["src/shared/formatters/renewalTone.ts"],
                explanation="scope drift",
            ),
            DriftFinding(
                category="architectural drift",
                title="shared/core file modified src/shared/formatters/renewalTone.ts",
                score=15,
                rule="shared_core_change",
                evidence=["src/shared/formatters/renewalTone.ts"],
                explanation="shared core drift",
            ),
        ],
        previous_state=state,
    )
    state = update_state_from_report(
        state,
        drift_report,
        head_sha="drift-sha",
        branch="main",
        checked_at=datetime(2026, 4, 17, tzinfo=UTC) + timedelta(minutes=4),
    )

    recovered_report = build_report(
        goal=GoalSpec(summary="renewal assist"),
        constraints=ConstraintSet(),
        scope=ScopeConfig(),
        findings=[],
        previous_state=state,
    )
    state = update_state_from_report(
        state,
        recovered_report,
        head_sha="recovered-sha",
        branch="main",
        checked_at=datetime(2026, 4, 17, tzinfo=UTC) + timedelta(minutes=8),
    )

    trajectory = build_session_trajectory(
        repo_root="/tmp/repo",
        repo_name="repo",
        branch="main",
        goal=GoalSpec(summary="renewal assist"),
        state=state,
    )

    assert trajectory.recovery_window.status == "recovered"
    assert trajectory.recovery_window.last_safe_checkpoint_index == 0
    assert trajectory.recovery_window.drift_started_checkpoint_index == 1
    assert trajectory.recovery_window.entered_after_safe_checkpoint == ["src/shared/formatters/renewalTone.ts"]
    assert trajectory.recovery_window.rollback_surface == ["src/shared/formatters/renewalTone.ts"]
