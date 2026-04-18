from datetime import UTC, datetime

from runway.models import ConstraintFlags, ConstraintSet, DriftFinding, GoalSpec, RunwayState, ScopeConfig
from runway.report import build_report, render_report


def test_report_builds_score_severity_and_prompt() -> None:
    goal = GoalSpec(
        summary="the billing warning banner",
        acceptance_criteria=["Show the banner on overdue accounts", "Preserve the existing API contract"],
        non_goals=["No backend changes"],
    )
    constraints = ConstraintSet(flags=ConstraintFlags(ui_only=True, preserve_api_contract=True))
    scope = ScopeConfig(
        focus_paths=["src/features/billing/**"],
        protected_paths=["src/auth/**"],
        forbid_new_dependencies=True,
    )
    findings = [
        DriftFinding(
            category="scope drift",
            title="touched protected path src/auth/session.ts",
            score=35,
            rule="protected_path_touched",
            evidence=["src/auth/session.ts"],
            explanation="blocked",
        ),
        DriftFinding(
            category="architectural drift",
            title="added new dependency zod",
            score=20,
            rule="new_dependency",
            evidence=["zod"],
            explanation="dependency",
        ),
    ]
    previous_state = RunwayState(
        created_at=datetime.now(UTC),
        last_score=15,
        last_severity="low",
        last_categories=["scope drift"],
    )

    report = build_report(goal, constraints, scope, findings, previous_state=previous_state)
    rendered = render_report(report)

    assert report.total_score == 55
    assert report.severity == "high"
    assert report.categories == ["scope drift", "architectural drift"]
    assert report.trend.status == "worsening"
    assert "Intended task: the billing warning banner." in report.reanchor_prompt
    assert "Non-negotiable constraints: No backend changes, UI-only work" in report.reanchor_prompt
    assert "do not edit protected paths like src/auth/**" in report.reanchor_prompt
    assert "Revert/remove: src/auth/session.ts and new dependency additions." in report.reanchor_prompt
    assert report.return_to_route.continue_in == ["src/features/billing/**"]
    assert "DRIFT RISK: HIGH (55)" in rendered
    assert "Canonical assessment: rule-based score" in rendered
    assert "Trend vs last check: worsening (15/low -> 55/high)" in rendered
    assert "Evidence:" in rendered
    assert "Return-to-route plan:" in rendered
