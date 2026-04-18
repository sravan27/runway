from __future__ import annotations

import re

from runway.gittools import selected_excerpt_text
from runway.models import ConstraintSet, DiffSummary, DriftFinding, GoalSpec


STOPWORDS = {
    "the",
    "and",
    "for",
    "with",
    "that",
    "this",
    "from",
    "into",
    "only",
    "keep",
    "make",
    "must",
    "should",
    "when",
    "then",
    "than",
    "does",
    "doesnt",
    "not",
    "use",
    "using",
    "existing",
    "feature",
    "implement",
    "task",
    "user",
    "users",
}

BACKEND_HINTS = {
    "api",
    "auth",
    "backend",
    "controller",
    "controllers",
    "database",
    "db",
    "migration",
    "migrations",
    "model",
    "models",
    "route",
    "routes",
    "schema",
    "server",
    "service",
    "services",
}


def detect_spec_drift(goal: GoalSpec, constraints: ConstraintSet, diff_summary: DiffSummary) -> list[DriftFinding]:
    findings: list[DriftFinding] = []
    if not diff_summary.changed_files:
        return findings

    corpus = _keyword_set(" ".join(diff_summary.changed_paths) + " " + selected_excerpt_text(diff_summary))
    path_keywords = _keyword_set(" ".join(diff_summary.changed_paths))

    if _violates_ui_only_constraint(constraints, diff_summary):
        findings.append(
            DriftFinding(
                category="spec drift",
                title="current diff includes backend/database work despite UI-only constraints",
                score=25,
                rule="ui_only_backend_drift",
                evidence=sorted(_backend_like_paths(diff_summary.changed_paths))[:5],
                explanation="The recorded constraints say this work should stay on the UI side, but the diff touches backend or database areas.",
            )
        )

    for criterion in goal.acceptance_criteria:
        if _is_guardrail_criterion(criterion):
            continue
        criterion_keywords = _keyword_set(criterion)
        if len(criterion_keywords) < 2:
            continue
        if not (criterion_keywords & corpus):
            findings.append(
                DriftFinding(
                    category="spec drift",
                    title=f"current diff does not clearly implement criterion: {criterion}",
                    score=15,
                    rule="criterion_not_reflected",
                    evidence=[criterion],
                    explanation="The acceptance criterion keywords are not showing up in changed files or selected diff excerpts.",
                )
            )

    goal_keywords = _keyword_set(goal.summary)
    domain_only = path_keywords - goal_keywords
    strong_domain_only = [token for token in domain_only if token in BACKEND_HINTS]
    if goal_keywords and len(goal_keywords & corpus) == 0 and len(strong_domain_only) >= 2:
        findings.append(
            DriftFinding(
                category="spec drift",
                title="changed files suggest a different feature area than the recorded goal",
                score=20,
                rule="goal_keyword_mismatch",
                evidence=sorted(strong_domain_only)[:5],
                explanation="The diff clusters around a different domain than the stated goal summary.",
            )
        )

    return findings


def _violates_ui_only_constraint(constraints: ConstraintSet, diff_summary: DiffSummary) -> bool:
    flags = constraints.flags
    if not (flags.ui_only or flags.frontend_only or flags.no_backend or flags.no_database or flags.no_migrations):
        return False
    return bool(_backend_like_paths(diff_summary.changed_paths))


def _backend_like_paths(paths: list[str]) -> set[str]:
    hits: set[str] = set()
    for path in paths:
        lowered = path.lower()
        if lowered.endswith((".sql", ".prisma")):
            hits.add(path)
            continue
        if any(part in BACKEND_HINTS for part in lowered.split("/")):
            hits.add(path)
    return hits


def _keyword_set(text: str) -> set[str]:
    tokens = re.findall(r"[A-Za-z][A-Za-z0-9_/-]*", text.lower())
    cleaned: set[str] = set()
    for token in tokens:
        for part in re.split(r"[/_-]", token):
            if len(part) < 3 or part in STOPWORDS:
                continue
            cleaned.add(part)
    return cleaned


def _is_guardrail_criterion(criterion: str) -> bool:
    lowered = criterion.lower()
    guardrail_markers = (
        "preserve ",
        "do not ",
        "don't ",
        "avoid ",
        "keep existing",
        "no ",
    )
    return any(marker in lowered for marker in guardrail_markers)
