from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from runway.config import (
    ensure_initialized,
    find_git_root,
    load_constraints,
    load_goal_spec,
    load_scope_config,
    state_path,
)
from runway.detectors.architecture import detect_architecture_drift
from runway.detectors.magnitude import detect_magnitude_drift
from runway.detectors.scope import detect_scope_drift
from runway.detectors.semantic import evaluate_semantic_drift
from runway.detectors.spec import detect_spec_drift
from runway.gittools import DEPENDENCY_FILES, collect_diff_summary, get_current_branch
from runway.models import RunwayCheckResult
from runway.report import build_report
from runway.state import load_state, save_state, update_state_from_report


def run_check(
    start_path: str | Path | None = None,
    *,
    semantic: bool = False,
    persist_state: bool = True,
) -> RunwayCheckResult:
    repo_root = find_git_root(Path(start_path) if start_path else None)
    ensure_initialized(repo_root)

    goal = load_goal_spec(repo_root)
    constraints = load_constraints(repo_root)
    scope = load_scope_config(repo_root)
    state_file = state_path(repo_root)
    state = load_state(state_file)
    diff_summary = collect_diff_summary(repo_root)
    branch = get_current_branch(repo_root)

    findings = []
    findings.extend(detect_scope_drift(scope, diff_summary))
    findings.extend(detect_spec_drift(goal, constraints, diff_summary))
    findings.extend(detect_magnitude_drift(scope, diff_summary))
    findings.extend(detect_architecture_drift(repo_root, scope, diff_summary))
    findings = _attach_diff_context(findings, diff_summary)

    report = build_report(goal, constraints, scope, findings, previous_state=state)
    if semantic:
        report.semantic_evaluation = evaluate_semantic_drift(goal, constraints, scope, diff_summary)

    checked_at = datetime.now(UTC)
    state_for_result = update_state_from_report(
        state.model_copy(deep=True),
        report,
        diff_summary.head_sha,
        branch=branch,
        checked_at=checked_at,
    )
    if persist_state:
        updated_state = state_for_result
        save_state(state_file, updated_state)

    return RunwayCheckResult(
        repo_root=str(repo_root),
        repo_name=repo_root.name,
        branch=branch,
        checked_at=checked_at,
        goal=goal,
        constraints=constraints,
        scope=scope,
        diff_summary=diff_summary,
        report=report,
        state=state_for_result,
    )


def _attach_diff_context(findings, diff_summary):
    excerpt_by_path = {item.path: _condense_excerpt(item.excerpt) for item in diff_summary.selected_excerpts}
    dependency_excerpt = next(
        (excerpt_by_path[path] for path in excerpt_by_path if Path(path).name in DEPENDENCY_FILES),
        None,
    )

    enriched = []
    for finding in findings:
        snippet = finding.snippet
        if not snippet:
            for value in finding.evidence:
                if value in excerpt_by_path:
                    snippet = excerpt_by_path[value]
                    break
            if not snippet and finding.rule == "new_dependency":
                snippet = dependency_excerpt
        enriched.append(finding.model_copy(update={"snippet": snippet}))
    return enriched


def _condense_excerpt(excerpt: str) -> str:
    lines = [line for line in excerpt.splitlines() if line.strip()]
    filtered = [line for line in lines if not line.startswith(("diff --git", "index ", "--- ", "+++ ", "@@"))]
    selected = filtered[:6] or lines[:6]
    trimmed = "\n".join(selected)
    return trimmed[:480].rstrip()
