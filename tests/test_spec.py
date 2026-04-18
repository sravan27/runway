from runway.detectors.spec import detect_spec_drift
from runway.models import ChangedFile, ConstraintFlags, ConstraintSet, DiffExcerpt, DiffSummary, GoalSpec


def test_spec_detector_flags_ui_only_backend_drift() -> None:
    goal = GoalSpec(summary="Implement the billing warning banner")
    constraints = ConstraintSet(
        raw_text="- UI only\n- No backend changes\n- No database changes",
        bullet_constraints=["UI only", "No backend changes", "No database changes"],
        flags=ConstraintFlags(ui_only=True, no_backend=True, no_database=True, no_migrations=True),
    )
    diff_summary = DiffSummary(
        changed_files=[
            ChangedFile(path="src/auth/session.ts", additions=20, deletions=1),
            ChangedFile(path="db/migrations/001_add_log.sql", additions=5, deletions=0),
        ],
        total_insertions=25,
        total_deletions=1,
    )

    findings = detect_spec_drift(goal, constraints, diff_summary)

    assert any(
        finding.title == "current diff includes backend/database work despite UI-only constraints"
        for finding in findings
    )


def test_spec_detector_flags_missing_acceptance_criteria_reflection() -> None:
    goal = GoalSpec(
        summary="Implement the billing warning banner",
        acceptance_criteria=["Show an overdue billing banner on the account page"],
    )
    constraints = ConstraintSet()
    diff_summary = DiffSummary(
        changed_files=[ChangedFile(path="src/api/auth/service.ts", additions=12, deletions=0)],
        total_insertions=12,
        total_deletions=0,
        selected_excerpts=[
            DiffExcerpt(
                path="src/api/auth/service.ts",
                excerpt="+ export async function refreshAuthToken() {}\n+ export async function validateSession() {}",
            )
        ],
    )

    findings = detect_spec_drift(goal, constraints, diff_summary)

    assert any("current diff does not clearly implement criterion" in finding.title for finding in findings)


def test_spec_detector_skips_guardrail_style_criteria() -> None:
    goal = GoalSpec(
        summary="Implement the billing warning banner",
        acceptance_criteria=["Preserve the existing API contract"],
    )
    constraints = ConstraintSet()
    diff_summary = DiffSummary(
        changed_files=[ChangedFile(path="src/features/billing/banner.tsx", additions=5, deletions=0)],
        total_insertions=5,
        total_deletions=0,
        selected_excerpts=[DiffExcerpt(path="src/features/billing/banner.tsx", excerpt="+ export function Banner() {}")],
    )

    findings = detect_spec_drift(goal, constraints, diff_summary)

    assert findings == []
