from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request

from runway.gittools import selected_excerpt_text
from runway.models import ConstraintSet, DiffSummary, GoalSpec, ScopeConfig, SemanticEvaluation


class SemanticEvaluatorError(RuntimeError):
    """Raised when the optional semantic evaluator cannot run."""


def evaluate_semantic_drift(
    goal: GoalSpec,
    constraints: ConstraintSet,
    scope: ScopeConfig,
    diff_summary: DiffSummary,
) -> SemanticEvaluation:
    api_key = os.getenv("RUNWAY_LLM_API_KEY") or os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise SemanticEvaluatorError("Missing RUNWAY_LLM_API_KEY or OPENAI_API_KEY for semantic evaluation.")

    model = os.getenv("RUNWAY_LLM_MODEL", "gpt-4o-mini")
    base_url = os.getenv("RUNWAY_LLM_BASE_URL") or os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1"
    endpoint = _chat_endpoint(base_url)

    prompt = _semantic_prompt(goal, constraints, scope, diff_summary)
    payload = {
        "model": model,
        "temperature": 0,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are evaluating drift in an AI coding session. "
                    "Return JSON with keys semantic_score, likely_drift_type, explanation, evidence, reanchor_prompt. "
                    "Base every claim on the provided repo context."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        "response_format": {"type": "json_object"},
    }

    request = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")
        raise SemanticEvaluatorError(f"Semantic evaluator request failed: {exc.code} {details}") from exc
    except urllib.error.URLError as exc:
        raise SemanticEvaluatorError(f"Semantic evaluator request failed: {exc.reason}") from exc

    data = json.loads(body)
    content = data["choices"][0]["message"]["content"]
    parsed = _coerce_json(content)
    return SemanticEvaluation.model_validate(parsed)


def _chat_endpoint(base_url: str) -> str:
    normalized = base_url.rstrip("/")
    if normalized.endswith("/chat/completions"):
        return normalized
    if normalized.endswith("/v1"):
        return normalized + "/chat/completions"
    return normalized + "/v1/chat/completions"


def _semantic_prompt(goal: GoalSpec, constraints: ConstraintSet, scope: ScopeConfig, diff_summary: DiffSummary) -> str:
    return json.dumps(
        {
            "goal": {
                "summary": goal.summary,
                "acceptance_criteria": goal.acceptance_criteria,
                "non_goals": goal.non_goals,
                "notes": goal.notes,
            },
            "constraints": {
                "raw_text": constraints.raw_text,
                "bullet_constraints": constraints.bullet_constraints,
                "flags": constraints.flags.model_dump(),
            },
            "scope": scope.model_dump(),
            "git_diff_summary": {
                "head_sha": diff_summary.head_sha,
                "total_files": diff_summary.total_files,
                "total_insertions": diff_summary.total_insertions,
                "total_deletions": diff_summary.total_deletions,
                "changed_files": [item.model_dump() for item in diff_summary.changed_files],
                "selected_diff_excerpts": selected_excerpt_text(diff_summary),
            },
        },
        indent=2,
    )


def _coerce_json(content: str) -> dict:
    stripped = content.strip()
    if stripped.startswith("```"):
        stripped = stripped.strip("`")
        stripped = stripped.replace("json\n", "", 1).strip()
    return json.loads(stripped)
