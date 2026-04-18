from __future__ import annotations

from runway.models import (
    GoalSpec,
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
            action_label=checkpoint.action_label,
        )
        checkpoints.append(trajectory_checkpoint)
        events.extend(_events_for_checkpoint(index, trajectory_checkpoint))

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


def _events_for_checkpoint(index: int, checkpoint: TrajectoryCheckpoint) -> list[TrajectoryEvent]:
    events: list[TrajectoryEvent] = []
    rules = set(checkpoint.top_rules)

    if rules & PROTECTED_RULES:
        events.append(
            _event(
                checkpoint=checkpoint,
                checkpoint_index=index,
                kind="protected_breach",
                title="Protected surface breached",
                detail="The session crossed into blocked or protected files.",
            )
        )

    if rules & SCOPE_RULES:
        events.append(
            _event(
                checkpoint=checkpoint,
                checkpoint_index=index,
                kind="scope_drift",
                title="Scope drift widened",
                detail="The diff spread outside the intended implementation corridor.",
            )
        )

    if rules & SPEC_RULES:
        events.append(
            _event(
                checkpoint=checkpoint,
                checkpoint_index=index,
                kind="spec_mismatch",
                title="Spec mismatch detected",
                detail="The diff no longer clearly reflects the recorded outcome or acceptance criteria.",
            )
        )

    if rules & ARCH_RULES:
        events.append(
            _event(
                checkpoint=checkpoint,
                checkpoint_index=index,
                kind="migration_or_dependency",
                title="Architecture blast radius expanded",
                detail="Schema, dependency, or shared-core changes increased the cost of drift.",
            )
        )

    if checkpoint.delta_score and checkpoint.delta_score > 0:
        events.append(
            _event(
                checkpoint=checkpoint,
                checkpoint_index=index,
                kind="worsening",
                title="Drift worsened",
                detail=f"Rule score increased by {checkpoint.delta_score} versus the prior check.",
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
) -> TrajectoryEvent:
    return TrajectoryEvent(
        checked_at=checkpoint.checked_at,
        checkpoint_index=checkpoint_index,
        kind=kind,
        severity=checkpoint.severity,
        score=checkpoint.score,
        delta_score=checkpoint.delta_score,
        title=title,
        detail=detail,
        evidence_refs=checkpoint.evidence_refs[:4],
        key_finding=checkpoint.key_findings[0] if checkpoint.key_findings else None,
    )
