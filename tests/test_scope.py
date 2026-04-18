from runway.detectors.scope import detect_scope_drift
from runway.models import ChangedFile, DiffSummary, ScopeConfig


def _diff(paths: list[str]) -> DiffSummary:
    return DiffSummary(
        changed_files=[ChangedFile(path=path, status="M", additions=10, deletions=0) for path in paths],
        total_insertions=10 * len(paths),
        total_deletions=0,
    )


def test_scope_detector_flags_blocked_and_out_of_scope_paths() -> None:
    scope = ScopeConfig(
        focus_paths=["src/features/billing/**"],
        protected_paths=["src/auth/**"],
        allowed_paths=["src/features/billing/**", "src/components/payments/**"],
        blocked_paths=["db/migrations/**"],
    )
    diff_summary = _diff(
        [
            "src/auth/session.ts",
            "src/features/billing/banner.tsx",
            "src/shared/theme.ts",
        ]
    )

    findings = detect_scope_drift(scope, diff_summary)
    titles = {finding.title for finding in findings}

    assert "touched protected path src/auth/session.ts" in titles
    assert "changed out-of-scope file src/shared/theme.ts" in titles


def test_scope_detector_flags_unrelated_spread() -> None:
    scope = ScopeConfig(allowed_paths=["src/features/billing/**"])
    diff_summary = _diff(
        [
            "src/auth/session.ts",
            "db/migrations/001_add_table.sql",
            "docs/architecture.md",
        ]
    )

    findings = detect_scope_drift(scope, diff_summary)

    assert any(finding.title == "diff is touching too many unrelated areas" for finding in findings)


def test_scope_detector_uses_focus_paths_to_flag_misalignment() -> None:
    scope = ScopeConfig(
        focus_paths=["src/features/billing/**"],
        allowed_paths=["src/features/billing/**", "src/components/payments/**", "src/lib/**"],
    )
    diff_summary = _diff(
        [
            "src/components/payments/card.tsx",
            "src/lib/formatCurrency.ts",
        ]
    )

    findings = detect_scope_drift(scope, diff_summary)
    titles = {finding.title for finding in findings}

    assert "current diff is not centered on the declared focus paths" in titles
