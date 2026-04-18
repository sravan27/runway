from __future__ import annotations

from pathlib import PurePosixPath

from runway.models import DiffSummary, DriftFinding, ScopeConfig


def detect_scope_drift(scope: ScopeConfig, diff_summary: DiffSummary) -> list[DriftFinding]:
    findings: list[DriftFinding] = []
    protected_hits: list[str] = []
    blocked_hits: list[str] = []
    out_of_scope_hits: list[str] = []
    focus_hits: list[str] = []
    non_focus_hits: list[str] = []

    for path in diff_summary.changed_paths:
        if matches_any_pattern(path, scope.protected_paths):
            protected_hits.append(path)
            findings.append(
                DriftFinding(
                    category="scope drift",
                    title=f"touched protected path {path}",
                    score=35,
                    rule="protected_path_touched",
                    evidence=[path],
                    explanation="This file matches a protected path that should be treated as a high-confidence no-go area.",
                )
            )
            continue

        if matches_any_pattern(path, scope.blocked_paths):
            blocked_hits.append(path)
            findings.append(
                DriftFinding(
                    category="scope drift",
                    title=f"touched blocked path {path}",
                    score=35,
                    rule="blocked_path_touched",
                    evidence=[path],
                    explanation="This file matches a blocked path from the tracked scope.",
                )
            )
            continue

        if scope.focus_paths:
            if matches_any_pattern(path, scope.focus_paths):
                focus_hits.append(path)
            else:
                non_focus_hits.append(path)

        if scope.allowed_paths and not matches_any_pattern(path, scope.allowed_paths):
            out_of_scope_hits.append(path)
            findings.append(
                DriftFinding(
                    category="scope drift",
                    title=f"changed out-of-scope file {path}",
                    score=20,
                    rule="out_of_scope_file",
                    evidence=[path],
                    explanation="This file falls outside the allowed path list for the current task.",
                )
            )

    unrelated_dirs = {path.split("/", 1)[0] for path in out_of_scope_hits}
    if len(unrelated_dirs) >= 2 or len(out_of_scope_hits) >= 3:
        findings.append(
            DriftFinding(
                category="scope drift",
                title="diff is touching too many unrelated areas",
                score=15,
                rule="unrelated_spread",
                evidence=sorted(out_of_scope_hits)[:5] or sorted(blocked_hits)[:5] or sorted(protected_hits)[:5],
                explanation="The current diff spans multiple unrelated directories instead of staying localized.",
            )
        )

    if scope.focus_paths:
        if not focus_hits and non_focus_hits:
            findings.append(
                DriftFinding(
                    category="scope drift",
                    title="current diff is not centered on the declared focus paths",
                    score=15,
                    rule="focus_paths_missing",
                    evidence=sorted(non_focus_hits)[:5],
                    explanation="The current diff is missing changes in the intended focus area and is drifting into adjacent code.",
                )
            )
        elif len(non_focus_hits) >= 2 and len(non_focus_hits) >= len(focus_hits):
            findings.append(
                DriftFinding(
                    category="scope drift",
                    title="current diff is spreading beyond the declared focus paths",
                    score=10,
                    rule="focus_paths_spread",
                    evidence=sorted(non_focus_hits)[:5],
                    explanation="The current diff touches more non-focus files than expected for the intended feature slice.",
                )
            )

    return findings


def matches_scope_pattern(path: str, pattern: str) -> bool:
    normalized_path = path.replace("\\", "/")
    normalized_pattern = pattern.replace("\\", "/")
    candidate = PurePosixPath(normalized_path)
    if candidate.match(normalized_pattern):
        return True
    if normalized_pattern.endswith("/**"):
        prefix = normalized_pattern[:-3].rstrip("/")
        return normalized_path == prefix or normalized_path.startswith(prefix + "/")
    return False


def matches_any_pattern(path: str, patterns: list[str]) -> bool:
    return any(matches_scope_pattern(path, pattern) for pattern in patterns)
