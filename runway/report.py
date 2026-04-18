from __future__ import annotations

from runway.models import (
    ConstraintSet,
    DriftFinding,
    DriftReport,
    GoalSpec,
    ReturnToRoutePlan,
    RunwayState,
    ScopeConfig,
    TrendComparison,
)


SEVERITY_ORDER = ("low", "medium", "high", "severe")
CATEGORY_ORDER = (
    "scope drift",
    "spec drift",
    "magnitude drift",
    "architectural drift",
)
DRIFT_LABELS = {
    "protected_path_touched": "protected paths were touched",
    "blocked_path_touched": "blocked paths were touched",
    "out_of_scope_file": "changes moved outside the recorded scope",
    "unrelated_spread": "the diff is spread across unrelated areas",
    "focus_paths_missing": "the diff is not centered on the intended focus paths",
    "focus_paths_spread": "the diff is drifting outside the intended focus paths",
    "ui_only_backend_drift": "backend or database work appeared despite UI-side constraints",
    "criterion_not_reflected": "some acceptance criteria are not reflected in the diff",
    "goal_keyword_mismatch": "the edits look aimed at a different feature area",
    "too_many_files": "too many files changed",
    "too_many_insertions": "the diff added too many lines",
    "diff_too_large": "the overall diff is larger than expected",
    "migration_change": "schema or migration changes were introduced",
    "new_dependency": "new dependencies were added",
    "shared_core_change": "shared or core files were modified",
}


def build_report(
    goal: GoalSpec,
    constraints: ConstraintSet,
    scope: ScopeConfig,
    findings: list[DriftFinding],
    previous_state: RunwayState | None = None,
) -> DriftReport:
    ordered_findings = sorted(findings, key=_finding_sort_key)
    total_score = sum(item.score for item in ordered_findings)
    severity = score_to_severity(total_score)
    trend = _build_trend(total_score, severity, previous_state)
    categories = _ordered_categories(ordered_findings)
    explanation = _build_explanation(goal, ordered_findings)
    return_to_route = _build_return_to_route(goal, scope, ordered_findings)
    reanchor_prompt = _build_reanchor_prompt(goal, constraints, scope, ordered_findings, return_to_route)
    return DriftReport(
        total_score=total_score,
        severity=severity,
        trend=trend,
        categories=categories,
        findings=ordered_findings,
        explanation=explanation,
        reanchor_prompt=reanchor_prompt,
        return_to_route=return_to_route,
    )


def score_to_severity(score: int) -> str:
    if score >= 75:
        return "severe"
    if score >= 50:
        return "high"
    if score >= 25:
        return "medium"
    return "low"


def render_report(report: DriftReport) -> str:
    lines = [
        f"DRIFT RISK: {report.severity.upper()} ({report.total_score})",
        "Canonical assessment: rule-based score",
        f"Trend vs last check: {_format_trend(report.trend)}",
        f"Categories: {', '.join(report.categories) if report.categories else 'none'}",
        "",
        "Reasons:",
    ]

    if report.findings:
        for finding in report.findings:
            lines.append(f"- {finding.title} (+{finding.score})")
    else:
        lines.append("- no rule-based drift findings in the current diff")

    lines.extend(["", "Evidence:"])
    if report.findings:
        for finding in report.findings:
            lines.append(f"- {_format_evidence_line(finding)}")
            if finding.snippet:
                snippet = finding.snippet.replace("\n", "\n  ")
                lines.append(f"  excerpt: {snippet}")
    else:
        lines.append("- changed files stay within the recorded goal, scope, and constraints")

    lines.extend(["", "Return-to-route plan:"])
    if any(
        [
            report.return_to_route.stop,
            report.return_to_route.revert,
            report.return_to_route.continue_in,
            report.return_to_route.finish_next,
        ]
    ):
        for item in report.return_to_route.stop:
            lines.append(f"- stop: {item}")
        for item in report.return_to_route.revert:
            lines.append(f"- revert/remove: {item}")
        for item in report.return_to_route.continue_in:
            lines.append(f"- continue only in: {item}")
        for item in report.return_to_route.finish_next:
            lines.append(f"- finish next: {item}")
    else:
        lines.append("- continue on the current route")

    lines.extend(
        [
            "",
            "Explanation:",
            report.explanation,
            "",
            "Suggested re-anchor prompt:",
            report.reanchor_prompt,
        ]
    )

    if report.semantic_evaluation:
        semantic = report.semantic_evaluation
        lines.extend(
            [
                "",
                "Advisory semantic review:",
                f"- semantic drift score: {semantic.semantic_score}",
                f"- likely drift type: {semantic.likely_drift_type}",
                f"- explanation: {semantic.explanation}",
            ]
        )
        for evidence in semantic.evidence[:5]:
            lines.append(f"- evidence: {evidence}")

    return "\n".join(lines)


def _finding_sort_key(finding: DriftFinding) -> tuple[int, int, str]:
    try:
        category_rank = CATEGORY_ORDER.index(finding.category)
    except ValueError:
        category_rank = len(CATEGORY_ORDER)
    return (-finding.score, category_rank, finding.title)


def _ordered_categories(findings: list[DriftFinding]) -> list[str]:
    present = {item.category for item in findings}
    ordered = [name for name in CATEGORY_ORDER if name in present]
    extras = sorted(present - set(CATEGORY_ORDER))
    return ordered + extras


def _build_trend(total_score: int, severity: str, previous_state: RunwayState | None) -> TrendComparison:
    previous_score = previous_state.last_score if previous_state else None
    previous_severity = previous_state.last_severity if previous_state else None
    delta_score = total_score - previous_score if previous_score is not None else None

    if previous_score is None or previous_severity is None:
        status = "unchanged"
    else:
        previous_rank = SEVERITY_ORDER.index(previous_severity)
        current_rank = SEVERITY_ORDER.index(severity)
        if current_rank > previous_rank or (current_rank == previous_rank and total_score > previous_score):
            status = "worsening"
        elif current_rank < previous_rank or (current_rank == previous_rank and total_score < previous_score):
            status = "improving"
        else:
            status = "unchanged"

    acceleration_status = _acceleration_status(total_score, previous_state)

    return TrendComparison(
        status=status,
        previous_score=previous_score,
        current_score=total_score,
        previous_severity=previous_severity,
        current_severity=severity,
        delta_score=delta_score,
        acceleration_status=acceleration_status,
    )


def _format_trend(trend: TrendComparison) -> str:
    if trend.previous_score is None or trend.previous_severity is None:
        return f"{trend.status} (n/a -> {trend.current_score}/{trend.current_severity})"
    summary = (
        f"{trend.status} "
        f"({trend.previous_score}/{trend.previous_severity} -> {trend.current_score}/{trend.current_severity})"
    )
    if trend.delta_score:
        sign = "+" if trend.delta_score > 0 else ""
        summary += f", {sign}{trend.delta_score}"
    if trend.acceleration_status != "baseline":
        summary += f", {trend.acceleration_status}"
    return summary


def _format_evidence_line(finding: DriftFinding) -> str:
    if not finding.evidence:
        return f"{finding.category}: {finding.explanation}"

    shown = ", ".join(finding.evidence[:3])
    remainder = len(finding.evidence) - 3
    if remainder > 0:
        shown = f"{shown}, +{remainder} more"
    return f"{finding.category}: {shown}"


def _build_explanation(goal: GoalSpec, findings: list[DriftFinding]) -> str:
    goal_summary = _goal_summary(goal)
    if not findings:
        return f"Rule-based checks show the current diff still aligned with the recorded task: {goal_summary}."

    drift_labels = [_drift_label(finding) for finding in findings[:3]]
    joined = _human_join(drift_labels)
    return f"Rule-based checks show the current diff drifting away from the recorded task: {goal_summary}, because {joined}."


def _build_return_to_route(
    goal: GoalSpec,
    scope: ScopeConfig,
    findings: list[DriftFinding],
) -> ReturnToRoutePlan:
    touched_protected = _finding_evidence(findings, {"protected_path_touched", "blocked_path_touched"})
    stop: list[str] = []
    revert: list[str] = []
    continue_in: list[str] = []
    finish_next: list[str] = []

    if _has_rule(findings, {"ui_only_backend_drift"}):
        stop.append("backend, auth, and schema work")
    if _has_rule(findings, {"shared_core_change"}):
        stop.append("broad shared/core refactors")
    if _has_rule(findings, {"new_dependency"}):
        stop.append("dependency expansion")

    if touched_protected:
        revert.append(", ".join(touched_protected[:3]))
    if _has_rule(findings, {"migration_change"}):
        revert.append("schema and migration edits")
    if _has_rule(findings, {"new_dependency"}):
        revert.append("new dependency additions")

    scoped_target = scope.focus_paths or scope.allowed_paths
    if scoped_target:
        continue_in.extend(scoped_target[:3])

    missing_criteria = _missing_criteria_refs(goal, findings)
    if missing_criteria:
        finish_next.append(f"acceptance criteria {', '.join(missing_criteria)}")
    elif goal.acceptance_criteria:
        count = min(2, len(goal.acceptance_criteria))
        finish_next.append(f"acceptance criteria {', '.join(str(index) for index in range(1, count + 1))}")

    if _has_rule(findings, {"goal_keyword_mismatch"}):
        finish_next.append("the recorded feature, not adjacent work")

    return ReturnToRoutePlan(
        stop=_unique_ordered(stop),
        revert=_unique_ordered(revert),
        continue_in=_unique_ordered(continue_in),
        finish_next=_unique_ordered(finish_next),
    )


def _build_reanchor_prompt(
    goal: GoalSpec,
    constraints: ConstraintSet,
    scope: ScopeConfig,
    findings: list[DriftFinding],
    return_to_route: ReturnToRoutePlan,
) -> str:
    goal_summary = _goal_summary(goal)
    drift_summary = _human_join(_unique_ordered(_drift_label(finding) for finding in findings[:3])) if findings else "no drift is currently detected"
    constraints_summary = _human_join(_constraint_phrases(goal, constraints, scope))
    lines = [f"Intended task: {goal_summary}."]
    if findings:
        lines.append(f"Current drift: {drift_summary}.")
    if constraints_summary:
        lines.append(f"Non-negotiable constraints: {constraints_summary}.")
    if return_to_route.stop:
        lines.append(f"Stop: {_human_join(return_to_route.stop)}.")
    if return_to_route.revert:
        lines.append(f"Revert/remove: {_human_join(return_to_route.revert)}.")
    if return_to_route.continue_in:
        lines.append(f"Continue only in: {_human_join(return_to_route.continue_in)}.")
    if return_to_route.finish_next:
        lines.append(f"Finish next: {_human_join(return_to_route.finish_next)}.")
    return "\n".join(lines)


def _constraint_phrases(goal: GoalSpec, constraints: ConstraintSet, scope: ScopeConfig) -> list[str]:
    phrases: list[str] = []
    phrases.extend(goal.non_goals[:2])

    if constraints.flags.ui_only or constraints.flags.frontend_only:
        phrases.append("UI-only work")
    elif constraints.flags.no_backend:
        phrases.append("no backend changes")

    if constraints.flags.no_database or constraints.flags.no_migrations:
        phrases.append("no schema, database, or migration changes")
    if constraints.flags.preserve_api_contract:
        phrases.append("preserve the existing API contract")
    if scope.forbid_new_dependencies:
        phrases.append("no new dependencies")
    if scope.protected_paths:
        phrases.append(f"do not edit protected paths like {', '.join(scope.protected_paths[:2])}")
    elif scope.blocked_paths:
        phrases.append(f"avoid blocked paths like {', '.join(scope.blocked_paths[:2])}")
    if scope.focus_paths:
        phrases.append(f"keep work centered in {', '.join(scope.focus_paths[:2])}")
    return _unique_ordered(phrase.strip().rstrip(".") for phrase in phrases if phrase.strip())


def _missing_criteria_refs(goal: GoalSpec, findings: list[DriftFinding]) -> list[str]:
    indexes: list[str] = []
    for finding in findings:
        if finding.rule != "criterion_not_reflected" or not finding.evidence:
            continue
        criterion = finding.evidence[0]
        try:
            index = goal.acceptance_criteria.index(criterion) + 1
        except ValueError:
            continue
        indexes.append(str(index))
    return _unique_ordered(indexes)


def _has_rule(findings: list[DriftFinding], rules: set[str]) -> bool:
    return any(finding.rule in rules for finding in findings)


def _finding_evidence(findings: list[DriftFinding], rules: set[str]) -> list[str]:
    evidence: list[str] = []
    for finding in findings:
        if finding.rule in rules:
            evidence.extend(finding.evidence)
    return _unique_ordered(evidence)


def _drift_label(finding: DriftFinding) -> str:
    return DRIFT_LABELS.get(finding.rule, finding.title)


def _acceleration_status(total_score: int, previous_state: RunwayState | None) -> str:
    if not previous_state or len(previous_state.checkpoints) < 2 or previous_state.last_score is None:
        return "baseline"

    previous = previous_state.checkpoints[-1]
    earlier = previous_state.checkpoints[-2]
    current_delta = total_score - previous.score
    prior_delta = previous.score - earlier.score

    if current_delta == prior_delta:
        return "steady"
    if abs(current_delta) >= abs(prior_delta) + 10:
        return "accelerating"
    if abs(current_delta) + 10 <= abs(prior_delta):
        return "slowing"
    return "steady"


def _goal_summary(goal: GoalSpec) -> str:
    return goal.summary.strip().rstrip(".") or "the recorded task"


def _unique_ordered(items) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for item in items:
        if not item or item in seen:
            continue
        seen.add(item)
        ordered.append(item)
    return ordered


def _human_join(items: list[str]) -> str:
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]} and {items[1]}"
    return f"{', '.join(items[:-1])}, and {items[-1]}"
