from __future__ import annotations

from runway.models import DiffSummary, DriftFinding, ScopeConfig


def detect_magnitude_drift(scope: ScopeConfig, diff_summary: DiffSummary) -> list[DriftFinding]:
    findings: list[DriftFinding] = []

    if diff_summary.total_files > scope.max_files_changed:
        findings.append(
            DriftFinding(
                category="magnitude drift",
                title=f"changed {diff_summary.total_files} files (limit {scope.max_files_changed})",
                score=10,
                rule="too_many_files",
                evidence=[f"{diff_summary.total_files} files changed"],
                explanation="The diff touches more files than the configured scope budget allows.",
            )
        )

    if diff_summary.total_insertions > scope.max_insertions:
        findings.append(
            DriftFinding(
                category="magnitude drift",
                title=f"added {diff_summary.total_insertions} lines (limit {scope.max_insertions})",
                score=10,
                rule="too_many_insertions",
                evidence=[f"{diff_summary.total_insertions} insertions"],
                explanation="The diff exceeds the expected insertion budget for this task.",
            )
        )

    threshold = int(scope.max_insertions * 1.5)
    if scope.prefer_small_diff and diff_summary.total_changed_lines > threshold:
        findings.append(
            DriftFinding(
                category="magnitude drift",
                title=f"diff size is {diff_summary.total_changed_lines} changed lines, above the small-diff threshold",
                score=10,
                rule="diff_too_large",
                evidence=[f"{diff_summary.total_changed_lines} changed lines", f"threshold {threshold}"],
                explanation="The overall change set is much larger than expected for a tightly scoped session.",
            )
        )

    return findings
