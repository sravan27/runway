from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

from runway.models import CheckpointFindingSummary, DriftReport, RunwayState, StateCheckpoint


def default_state() -> RunwayState:
    return RunwayState(created_at=datetime.now(UTC))


def default_state_text() -> str:
    return json.dumps(default_state().model_dump(mode="json"), indent=2) + "\n"


def load_state(path: Path) -> RunwayState:
    if not path.exists():
        return default_state()
    return RunwayState.model_validate_json(path.read_text(encoding="utf-8"))


def save_state(path: Path, state: RunwayState) -> None:
    path.write_text(json.dumps(state.model_dump(mode="json"), indent=2) + "\n", encoding="utf-8")


def update_state_from_report(
    state: RunwayState,
    report: DriftReport,
    head_sha: str | None,
    branch: str | None = None,
    action_label: str | None = None,
    checked_at: datetime | None = None,
) -> RunwayState:
    timestamp = checked_at or datetime.now(UTC)
    state.last_checked_at = timestamp
    state.last_head_sha = head_sha
    state.last_score = report.total_score
    state.last_severity = report.severity
    state.last_categories = report.categories
    checkpoint = StateCheckpoint(
        checked_at=timestamp,
        score=report.total_score,
        severity=report.severity,
        categories=report.categories,
        branch=branch,
        head_sha=head_sha,
        top_rules=[finding.rule for finding in report.findings[:4] if finding.rule],
        key_findings=[finding.title for finding in report.findings[:4]],
        evidence_refs=_evidence_refs(report),
        finding_summaries=_finding_summaries(report),
        action_label=action_label,
    )
    state.checkpoints = [*state.checkpoints, checkpoint][-10:]
    return state


def _evidence_refs(report: DriftReport) -> list[str]:
    refs: list[str] = []
    seen: set[str] = set()
    for finding in report.findings[:6]:
        values = finding.evidence or [finding.title]
        for value in values:
            normalized = value.strip()
            if not normalized or normalized in seen:
                continue
            seen.add(normalized)
            refs.append(normalized)
            if len(refs) >= 6:
                return refs
    return refs


def _finding_summaries(report: DriftReport) -> list[CheckpointFindingSummary]:
    summaries: list[CheckpointFindingSummary] = []
    for finding in report.findings[:6]:
        summaries.append(
            CheckpointFindingSummary(
                rule=finding.rule,
                category=finding.category,
                title=finding.title,
                score=finding.score,
                evidence=finding.evidence[:4],
                snippet=finding.snippet,
            )
        )
    return summaries
