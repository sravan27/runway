from __future__ import annotations

from runway.gittools import new_dependency_names
from runway.models import DiffSummary, DriftFinding, ScopeConfig
from runway.detectors.scope import matches_any_pattern


MIGRATION_PATTERNS = (
    "db/migrations/**",
    "migrations/**",
    "alembic/**",
    "prisma/**",
    "**/schema.sql",
    "**/schema.prisma",
)


def detect_architecture_drift(repo_root, scope: ScopeConfig, diff_summary: DiffSummary) -> list[DriftFinding]:
    findings: list[DriftFinding] = []

    migration_hits = [path for path in diff_summary.changed_paths if _matches_any(path, MIGRATION_PATTERNS)]
    if migration_hits:
        findings.append(
            DriftFinding(
                category="architectural drift",
                title=f"introduced migration/schema changes: {migration_hits[0]}",
                score=30,
                rule="migration_change",
                evidence=migration_hits[:5],
                explanation="Schema or migration changes broaden the blast radius of what should be a smaller feature edit.",
            )
        )

    if scope.forbid_new_dependencies:
        added_dependencies = new_dependency_names(repo_root, diff_summary)
        if added_dependencies:
            findings.append(
                DriftFinding(
                    category="architectural drift",
                    title=f"added new dependency {added_dependencies[0]}",
                    score=20,
                    rule="new_dependency",
                    evidence=added_dependencies[:5],
                    explanation="Adding dependencies changes the architecture surface area and should be intentional.",
                )
            )

    for path in diff_summary.changed_paths:
        if _is_shared_or_core_path(path) and not _is_explicitly_allowed(path, scope.allowed_paths):
            findings.append(
                DriftFinding(
                    category="architectural drift",
                    title=f"modified shared/core file {path}",
                    score=15,
                    rule="shared_core_change",
                    evidence=[path],
                    explanation="This change reaches into shared or core code for a local feature-sized task.",
                )
            )

    return findings


def _matches_any(path: str, patterns: tuple[str, ...]) -> bool:
    return matches_any_pattern(path, list(patterns))


def _is_shared_or_core_path(path: str) -> bool:
    parts = [part.lower() for part in path.split("/")]
    return any(part in {"shared", "core", "common"} for part in parts)


def _is_explicitly_allowed(path: str, allowed_paths: list[str]) -> bool:
    if not allowed_paths:
        return False
    return matches_any_pattern(path, allowed_paths)
