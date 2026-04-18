from __future__ import annotations

from runway.models import (
    DashboardSnapshot,
    DriftFinding,
    EvidenceGroup,
    EvidenceItem,
    RunwayCheckResult,
    TelemetryMetric,
    TrajectoryPoint,
)


def build_dashboard_snapshot(result: RunwayCheckResult) -> DashboardSnapshot:
    findings = result.report.findings
    protected_hits = _collect_evidence_items(
        findings,
        {"protected_path_touched", "blocked_path_touched", "migration_change", "shared_core_change", "new_dependency"},
    )
    out_of_scope_hits = _collect_evidence_items(
        findings,
        {"out_of_scope_file", "focus_paths_missing", "focus_paths_spread", "unrelated_spread"},
    )
    spec_mismatch_hits = _collect_evidence_items(
        findings,
        {"criterion_not_reflected", "goal_keyword_mismatch", "ui_only_backend_drift"},
    )

    evidence_groups = [
        EvidenceGroup(
            key="protected_breaches",
            label="Protected breaches",
            tone="critical",
            note="High-confidence breaches signal the session moved into protected or high-blast-radius territory.",
            items=protected_hits,
        ),
        EvidenceGroup(
            key="out_of_scope_drift",
            label="Out-of-scope drift",
            tone="warning",
            note="The current diff is spreading outside the intended feature corridor.",
            items=out_of_scope_hits,
        ),
        EvidenceGroup(
            key="spec_criteria_mismatch",
            label="Spec / criteria mismatch",
            tone="neutral",
            note="The diff is no longer clearly aimed at the recorded outcome or acceptance criteria.",
            items=spec_mismatch_hits,
        ),
    ]

    active_groups = [group for group in evidence_groups if group.items]
    if not active_groups:
        active_groups = [
            EvidenceGroup(
                key="aligned",
                label="On-route signals",
                tone="neutral",
                note="Current changes stay inside the intended route and do not breach protected zones.",
                items=[
                    EvidenceItem(
                        label="No high-confidence drift evidence in the current diff",
                        detail="The current diff remains within the intended route.",
                        score=0,
                    )
                ],
            )
        ]

    telemetry = [
        TelemetryMetric(label="Protected breaches", value=str(len(protected_hits))),
        TelemetryMetric(label="Out-of-scope files", value=str(_count_file_evidence(out_of_scope_hits))),
        TelemetryMetric(label="Max deviation", value=f"{_max_deviation_degrees(findings)} deg"),
        TelemetryMetric(label="Drift acceleration", value=_format_acceleration(result.report.trend)),
    ]

    return DashboardSnapshot(
        repo_name=result.repo_name,
        repo_root=result.repo_root,
        branch=result.branch,
        session_status="Drift flagged" if findings else "On route",
        checked_at=result.checked_at,
        rule_score=result.report.total_score,
        severity=result.report.severity,
        trend=result.report.trend,
        categories=result.report.categories,
        explanation=result.report.explanation,
        reanchor_prompt=result.report.reanchor_prompt,
        focus_paths=result.scope.focus_paths or result.scope.allowed_paths,
        protected_paths=result.scope.protected_paths or result.scope.blocked_paths,
        constraints=_constraints_for_ui(result),
        acceptance_criteria=result.goal.acceptance_criteria,
        evidence_groups=active_groups,
        telemetry=telemetry,
        trajectory_points=_trajectory_points(findings),
        checkpoints=result.state.checkpoints,
        return_to_route=result.report.return_to_route,
        semantic_review=result.report.semantic_evaluation,
    )


def _constraints_for_ui(result: RunwayCheckResult) -> list[str]:
    items = list(result.goal.non_goals)
    flags = result.constraints.flags

    if flags.ui_only or flags.frontend_only:
        items.append("UI-only work")
    elif flags.no_backend:
        items.append("No backend changes")

    if flags.no_database or flags.no_migrations:
        items.append("No schema or migration changes")
    if flags.preserve_api_contract:
        items.append("Preserve existing API contract")
    if result.scope.forbid_new_dependencies:
        items.append("No new dependencies")

    seen: set[str] = set()
    ordered: list[str] = []
    for item in items:
        normalized = item.strip().rstrip(".")
        if normalized and normalized not in seen:
            seen.add(normalized)
            ordered.append(normalized)
    return ordered


def _collect_evidence_items(findings: list[DriftFinding], rules: set[str]) -> list[EvidenceItem]:
    ordered: list[EvidenceItem] = []
    seen: set[tuple[str, str]] = set()
    for finding in findings:
        if finding.rule not in rules:
            continue
        values = finding.evidence or [finding.title]
        for value in values[:2]:
            key = (finding.rule, value)
            if key in seen:
                continue
            seen.add(key)
            ordered.append(
                EvidenceItem(
                    label=value,
                    detail=finding.explanation,
                    snippet=finding.snippet,
                    score=finding.score,
                )
            )
    return ordered


def _count_file_evidence(items: list[EvidenceItem]) -> int:
    return len([item for item in items if "/" in item.label])


def _max_deviation_degrees(findings: list[DriftFinding]) -> int:
    degrees = 6
    for finding in findings:
        if finding.rule in {"protected_path_touched", "blocked_path_touched"}:
            degrees += 12
        elif finding.rule in {"migration_change", "ui_only_backend_drift"}:
            degrees += 10
        elif finding.rule in {"out_of_scope_file", "focus_paths_missing", "focus_paths_spread", "unrelated_spread"}:
            degrees += 7
        elif finding.rule in {"shared_core_change", "new_dependency"}:
            degrees += 6
        elif finding.rule in {"criterion_not_reflected", "goal_keyword_mismatch"}:
            degrees += 4
        else:
            degrees += 3
    return min(degrees, 87)


def _trajectory_points(findings: list[DriftFinding]) -> list[TrajectoryPoint]:
    protected = [item.label for item in _collect_evidence_items(findings, {"protected_path_touched", "blocked_path_touched"})]
    migration = [item.label for item in _collect_evidence_items(findings, {"migration_change"})]
    drift = [item.label for item in _collect_evidence_items(findings, {"out_of_scope_file", "focus_paths_missing", "focus_paths_spread", "unrelated_spread"})]

    breach_count = max(1, len(protected) + len(migration)) if findings else 0
    drift_offset = 0 if not findings else min(42, 14 + len(drift) * 8 + breach_count * 4)
    breach_offset = 0 if not findings else min(104, 38 + breach_count * 18)

    points = [
        TrajectoryPoint(x=78, y=178, kind="stable", label="session start"),
        TrajectoryPoint(x=184, y=180, kind="stable", label="planned slice"),
        TrajectoryPoint(x=308, y=184, kind="stable", label="on route"),
    ]

    if not findings:
        points.extend(
            [
                TrajectoryPoint(x=432, y=181, kind="stable", label="within corridor"),
                TrajectoryPoint(x=548, y=180, kind="stable", label="no deviation"),
                TrajectoryPoint(x=674, y=181, kind="stable", label="stable finish"),
            ]
        )
        return points

    drift_label = drift[0] if drift else "scope expansion"
    breach_label = protected[0] if protected else "protected zone"
    secondary_breach = migration[0] if migration else (protected[1] if len(protected) > 1 else "schema drift")

    points.extend(
        [
            TrajectoryPoint(x=432, y=181 - drift_offset, kind="drift", label=drift_label),
            TrajectoryPoint(x=548, y=151 - breach_offset // 2, kind="breach", label=breach_label),
            TrajectoryPoint(x=674, y=114 - breach_offset // 2, kind="breach", label=secondary_breach),
        ]
    )
    return points


def _format_acceleration(trend) -> str:
    if trend.acceleration_status == "baseline":
        return "Baseline"
    if trend.delta_score is None:
        return trend.acceleration_status.title()
    sign = "+" if trend.delta_score > 0 else ""
    return f"{trend.acceleration_status.title()} {sign}{trend.delta_score}"
