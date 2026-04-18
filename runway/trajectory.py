from __future__ import annotations

from runway.models import (
    CheckpointFindingSummary,
    GoalSpec,
    RecoveryWindow,
    RunwayState,
    SessionTrajectory,
    StateCheckpoint,
    TrajectoryCheckpoint,
    TrajectoryEvent,
)


SEVERITY_ORDER = ("low", "medium", "high", "severe")
PROTECTED_RULES = {"protected_path_touched", "blocked_path_touched"}
SCOPE_RULES = {"out_of_scope_file", "focus_paths_missing", "focus_paths_spread", "unrelated_spread"}
SPEC_RULES = {"criterion_not_reflected", "goal_keyword_mismatch", "ui_only_backend_drift"}
ARCH_RULES = {"migration_change", "new_dependency", "shared_core_change"}


def build_session_trajectory(
    *,
    repo_root: str,
    repo_name: str,
    branch: str,
    goal: GoalSpec | None,
    state: RunwayState,
) -> SessionTrajectory:
    checkpoints: list[TrajectoryCheckpoint] = []
    events: list[TrajectoryEvent] = []

    for index, checkpoint in enumerate(state.checkpoints):
        previous = state.checkpoints[index - 1] if index > 0 else None
        delta_score = checkpoint.score - previous.score if previous else None
        trend_status = _checkpoint_trend(checkpoint, previous)
        new_findings = _new_findings(checkpoint.finding_summaries, previous.finding_summaries if previous else [])

        trajectory_checkpoint = TrajectoryCheckpoint(
            checked_at=checkpoint.checked_at,
            score=checkpoint.score,
            severity=checkpoint.severity,
            delta_score=delta_score,
            trend_status=trend_status,
            categories=checkpoint.categories,
            branch=checkpoint.branch or branch,
            head_sha=checkpoint.head_sha,
            top_rules=checkpoint.top_rules,
            key_findings=checkpoint.key_findings,
            evidence_refs=checkpoint.evidence_refs,
            finding_summaries=checkpoint.finding_summaries,
            new_evidence_refs=_finding_evidence_refs(new_findings),
            action_label=checkpoint.action_label,
        )
        checkpoints.append(trajectory_checkpoint)
        events.extend(
            _events_for_checkpoint(
                index,
                trajectory_checkpoint,
                new_findings=new_findings,
            )
        )

    major_events = [event for event in events if event.kind not in {"improving"}][:10]
    latest = checkpoints[-1] if checkpoints else None

    return SessionTrajectory(
        repo_root=repo_root,
        repo_name=repo_name,
        branch=branch,
        goal_summary=goal.summary.strip() if goal else "",
        started_at=checkpoints[0].checked_at if checkpoints else state.created_at,
        latest_checked_at=latest.checked_at if latest else state.last_checked_at,
        total_checks=len(checkpoints),
        current_score=latest.score if latest else state.last_score,
        current_severity=latest.severity if latest else state.last_severity,
        checkpoints=checkpoints,
        events=events,
        major_events=major_events,
        recovery_window=_build_recovery_window(checkpoints, events),
    )


def _build_recovery_window(
    checkpoints: list[TrajectoryCheckpoint],
    events: list[TrajectoryEvent],
) -> RecoveryWindow:
    if not checkpoints:
        return RecoveryWindow(
            status="not_started",
            summary="Runway needs a few checks before it can mark the last safe checkpoint.",
        )

    drift_indices = [index for index, checkpoint in enumerate(checkpoints) if checkpoint.score > 0]
    latest = checkpoints[-1]
    latest_index = len(checkpoints) - 1

    if not drift_indices:
        return RecoveryWindow(
            status="open" if len(checkpoints) > 1 else "not_started",
            summary="No drift episode has been recorded yet. The session is still inside the intended corridor.",
            last_safe_checkpoint_index=latest_index,
            last_safe_checked_at=latest.checked_at,
        )

    if latest.score == 0:
        episode_end = drift_indices[-1]
        episode_start = episode_end
        while episode_start > 0 and checkpoints[episode_start - 1].score > 0:
            episode_start -= 1
        safe_index = episode_start - 1 if episode_start > 0 else None
        entered_refs = _episode_refs(checkpoints, events, episode_start, episode_end)
        return RecoveryWindow(
            status="recovered",
            summary=(
                "The session returned to route before becoming severe. "
                f"Runway recorded {len(entered_refs)} drift references during the near miss."
            ),
            last_safe_checkpoint_index=safe_index,
            last_safe_checked_at=checkpoints[safe_index].checked_at if safe_index is not None else None,
            drift_started_checkpoint_index=episode_start,
            drift_started_at=checkpoints[episode_start].checked_at,
            entered_after_safe_checkpoint=entered_refs,
            rollback_surface=_rollback_surface(entered_refs),
        )

    episode_start = latest_index
    while episode_start > 0 and checkpoints[episode_start - 1].score > 0:
        episode_start -= 1
    safe_index = episode_start - 1 if episode_start > 0 else None
    entered_refs = _episode_refs(checkpoints, events, episode_start, latest_index)
    event_kinds = {event.kind for event in events if episode_start <= event.checkpoint_index <= latest_index}
    status = _recovery_window_status(latest, event_kinds)

    if status == "closed":
        summary = (
            "Recovery window is closing. Protected or architectural drift entered after the last safe checkpoint."
        )
    elif status == "narrowing":
        summary = "Recovery window is narrowing. Drift is still recoverable, but the rollback surface is widening."
    else:
        summary = "Recovery window is open. The session has drifted, but the rollback surface is still compact."

    return RecoveryWindow(
        status=status,
        summary=summary,
        last_safe_checkpoint_index=safe_index,
        last_safe_checked_at=checkpoints[safe_index].checked_at if safe_index is not None else None,
        drift_started_checkpoint_index=episode_start,
        drift_started_at=checkpoints[episode_start].checked_at,
        entered_after_safe_checkpoint=entered_refs,
        rollback_surface=_rollback_surface(entered_refs),
    )


def _checkpoint_trend(current: StateCheckpoint, previous: StateCheckpoint | None) -> str:
    if not previous:
        return "unchanged"

    previous_rank = SEVERITY_ORDER.index(previous.severity)
    current_rank = SEVERITY_ORDER.index(current.severity)
    if current_rank > previous_rank or (current_rank == previous_rank and current.score > previous.score):
        return "worsening"
    if current_rank < previous_rank or (current_rank == previous_rank and current.score < previous.score):
        return "improving"
    return "unchanged"


def _recovery_window_status(checkpoint: TrajectoryCheckpoint, event_kinds: set[str]) -> str:
    if checkpoint.severity == "severe":
        return "closed"
    if checkpoint.severity == "high" or event_kinds & {"protected_breach", "migration_or_dependency"}:
        return "narrowing"
    return "open"


def _events_for_checkpoint(
    index: int,
    checkpoint: TrajectoryCheckpoint,
    *,
    new_findings: list[CheckpointFindingSummary],
) -> list[TrajectoryEvent]:
    events: list[TrajectoryEvent] = []
    rules = set(checkpoint.top_rules)
    finding_summaries = checkpoint.finding_summaries
    new_rules = {finding.rule for finding in new_findings}

    if rules & PROTECTED_RULES:
        relevant = _relevant_findings(finding_summaries, PROTECTED_RULES)
        events.append(
            _event(
                checkpoint=checkpoint,
                checkpoint_index=index,
                kind="protected_breach",
                title="Protected surface breached",
                detail=_event_detail(
                    "The session crossed into blocked or protected files.",
                    relevant,
                    [finding for finding in new_findings if finding.rule in PROTECTED_RULES],
                ),
                finding_summaries=relevant,
                new_evidence_refs=_finding_evidence_refs(
                    [finding for finding in new_findings if finding.rule in PROTECTED_RULES]
                ),
            )
        )

    if rules & SCOPE_RULES:
        relevant = _relevant_findings(finding_summaries, SCOPE_RULES)
        events.append(
            _event(
                checkpoint=checkpoint,
                checkpoint_index=index,
                kind="scope_drift",
                title="Scope drift widened",
                detail=_event_detail(
                    "The diff spread outside the intended implementation corridor.",
                    relevant,
                    [finding for finding in new_findings if finding.rule in SCOPE_RULES],
                ),
                finding_summaries=relevant,
                new_evidence_refs=_finding_evidence_refs(
                    [finding for finding in new_findings if finding.rule in SCOPE_RULES]
                ),
            )
        )

    if rules & SPEC_RULES:
        relevant = _relevant_findings(finding_summaries, SPEC_RULES)
        events.append(
            _event(
                checkpoint=checkpoint,
                checkpoint_index=index,
                kind="spec_mismatch",
                title="Spec mismatch detected",
                detail=_event_detail(
                    "The diff no longer clearly reflects the recorded outcome or acceptance criteria.",
                    relevant,
                    [finding for finding in new_findings if finding.rule in SPEC_RULES],
                ),
                finding_summaries=relevant,
                new_evidence_refs=_finding_evidence_refs(
                    [finding for finding in new_findings if finding.rule in SPEC_RULES]
                ),
            )
        )

    if rules & ARCH_RULES:
        relevant = _relevant_findings(finding_summaries, ARCH_RULES)
        events.append(
            _event(
                checkpoint=checkpoint,
                checkpoint_index=index,
                kind="migration_or_dependency",
                title="Architecture blast radius expanded",
                detail=_event_detail(
                    "Schema, dependency, or shared-core changes increased the cost of drift.",
                    relevant,
                    [finding for finding in new_findings if finding.rule in ARCH_RULES],
                ),
                finding_summaries=relevant,
                new_evidence_refs=_finding_evidence_refs(
                    [finding for finding in new_findings if finding.rule in ARCH_RULES]
                ),
            )
        )

    if checkpoint.delta_score and checkpoint.delta_score > 0:
        events.append(
            _event(
                checkpoint=checkpoint,
                checkpoint_index=index,
                kind="worsening",
                title="Drift worsened",
                detail=_worsening_detail(checkpoint.delta_score, new_findings, new_rules),
                finding_summaries=new_findings[:3] or finding_summaries[:3],
                new_evidence_refs=_finding_evidence_refs(new_findings),
            )
        )
    elif checkpoint.delta_score and checkpoint.delta_score < 0:
        events.append(
            _event(
                checkpoint=checkpoint,
                checkpoint_index=index,
                kind="improving",
                title="Drift improved",
                detail=f"Rule score decreased by {abs(checkpoint.delta_score)} versus the prior check.",
                finding_summaries=finding_summaries[:2],
            )
        )

    return events


def _event(
    *,
    checkpoint: TrajectoryCheckpoint,
    checkpoint_index: int,
    kind: str,
    title: str,
    detail: str,
    finding_summaries: list[CheckpointFindingSummary] | None = None,
    new_evidence_refs: list[str] | None = None,
) -> TrajectoryEvent:
    summaries = finding_summaries or []
    evidence_refs = _finding_evidence_refs(summaries) or checkpoint.evidence_refs[:4]
    key_finding = summaries[0].title if summaries else (checkpoint.key_findings[0] if checkpoint.key_findings else None)
    return TrajectoryEvent(
        checked_at=checkpoint.checked_at,
        checkpoint_index=checkpoint_index,
        kind=kind,
        severity=checkpoint.severity,
        score=checkpoint.score,
        delta_score=checkpoint.delta_score,
        title=title,
        detail=detail,
        evidence_refs=evidence_refs,
        new_evidence_refs=(new_evidence_refs or [])[:4],
        finding_summaries=summaries[:3],
        snippet=_event_snippet(summaries),
        key_finding=key_finding,
    )


def _new_findings(
    current: list[CheckpointFindingSummary],
    previous: list[CheckpointFindingSummary],
) -> list[CheckpointFindingSummary]:
    previous_signatures = {_finding_signature(finding) for finding in previous}
    return [finding for finding in current if _finding_signature(finding) not in previous_signatures]


def _episode_refs(
    checkpoints: list[TrajectoryCheckpoint],
    events: list[TrajectoryEvent],
    start_index: int,
    end_index: int,
) -> list[str]:
    refs: list[str] = []
    seen: set[str] = set()

    for checkpoint in checkpoints[start_index : end_index + 1]:
        for ref in checkpoint.new_evidence_refs:
            if ref not in seen:
                seen.add(ref)
                refs.append(ref)

    if refs:
        return refs[:8]

    for event in events:
        if not (start_index <= event.checkpoint_index <= end_index):
            continue
        for ref in event.new_evidence_refs or event.evidence_refs:
            if ref not in seen:
                seen.add(ref)
                refs.append(ref)

    return refs[:8]


def _rollback_surface(refs: list[str]) -> list[str]:
    file_like = [ref for ref in refs if "/" in ref]
    if file_like:
        return file_like[:6]
    return refs[:4]


def _finding_signature(finding: CheckpointFindingSummary) -> tuple[str, str, tuple[str, ...]]:
    return (finding.rule, finding.title, tuple(finding.evidence[:2]))


def _relevant_findings(
    finding_summaries: list[CheckpointFindingSummary],
    rules: set[str],
) -> list[CheckpointFindingSummary]:
    return [finding for finding in finding_summaries if finding.rule in rules][:3]


def _finding_evidence_refs(finding_summaries: list[CheckpointFindingSummary]) -> list[str]:
    refs: list[str] = []
    seen: set[str] = set()
    for finding in finding_summaries:
        values = finding.evidence or [finding.title]
        for value in values:
            normalized = value.strip()
            if not normalized or normalized in seen:
                continue
            seen.add(normalized)
            refs.append(normalized)
            if len(refs) >= 4:
                return refs
    return refs


def _event_detail(
    base: str,
    relevant: list[CheckpointFindingSummary],
    new_relevant: list[CheckpointFindingSummary],
) -> str:
    evidence = _finding_evidence_refs(new_relevant) or _finding_evidence_refs(relevant)
    if not evidence:
        return base
    return f"{base} Evidence: {', '.join(evidence[:2])}."


def _worsening_detail(
    delta_score: int,
    new_findings: list[CheckpointFindingSummary],
    new_rules: set[str],
) -> str:
    base = f"Rule score increased by {delta_score} versus the prior check."
    if new_findings:
        refs = _finding_evidence_refs(new_findings)
        if refs:
            return f"{base} New drift entered at this checkpoint: {', '.join(refs[:2])}."
    if new_rules:
        return f"{base} New rule signals were introduced."
    return base


def _event_snippet(finding_summaries: list[CheckpointFindingSummary]) -> str | None:
    for finding in finding_summaries:
        if finding.snippet:
            return finding.snippet
    return None
