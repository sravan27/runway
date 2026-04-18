from __future__ import annotations

import re
import subprocess
from pathlib import Path

import yaml

from runway.models import ConstraintFlags, ConstraintSet, GoalSpec, ScopeConfig
from runway.state import default_state_text


class ConfigError(RuntimeError):
    """Raised when Runway configuration is missing or invalid."""


GOAL_TEMPLATE = """# Goal
Describe the feature you want the coding assistant to implement.

## Acceptance Criteria
- List the most important observable outcome.
- Add the key guardrails for the feature.

## Non-Goals
- Call out work that should not happen in this session.

## Notes
- Mention any context worth preserving.
"""


CONSTRAINTS_TEMPLATE = """# Constraints
- UI only
- No backend changes
- No database changes
- Preserve existing API contract
"""


SCOPE_TEMPLATE = """focus_paths:
  - src/features/billing/**
protected_paths:
  - src/auth/**
allowed_paths:
  - src/features/billing/**
  - src/components/payments/**
blocked_paths:
  - db/migrations/**
max_files_changed: 12
max_insertions: 500
prefer_small_diff: true
forbid_new_dependencies: true
"""


def find_git_root(start_path: Path | None = None) -> Path:
    path = start_path or Path.cwd()
    result = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        cwd=path,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise ConfigError("Runway requires an existing git repository. Run `git init` first.")
    return Path(result.stdout.strip())


def runway_dir(repo_root: Path) -> Path:
    return repo_root / ".runway"


def goal_path(repo_root: Path) -> Path:
    return runway_dir(repo_root) / "goal.md"


def constraints_path(repo_root: Path) -> Path:
    return runway_dir(repo_root) / "constraints.md"


def scope_path(repo_root: Path) -> Path:
    return runway_dir(repo_root) / "scope.yml"


def state_path(repo_root: Path) -> Path:
    return runway_dir(repo_root) / "state.json"


def init_runway_files(repo_root: Path, force: bool = False) -> list[Path]:
    base_dir = runway_dir(repo_root)
    base_dir.mkdir(exist_ok=True)

    files_to_write = {
        goal_path(repo_root): GOAL_TEMPLATE,
        constraints_path(repo_root): CONSTRAINTS_TEMPLATE,
        scope_path(repo_root): SCOPE_TEMPLATE,
        state_path(repo_root): default_state_text(),
    }

    conflicts = [path for path in files_to_write if path.exists()]
    if conflicts and not force:
        names = ", ".join(str(path.relative_to(repo_root)) for path in conflicts)
        raise ConfigError(f"Refusing to overwrite existing Runway files: {names}. Re-run with --force.")

    written: list[Path] = []
    for path, content in files_to_write.items():
        path.write_text(content, encoding="utf-8")
        written.append(path)
    return written


def ensure_initialized(repo_root: Path) -> None:
    missing = missing_runway_files(repo_root)
    if missing:
        joined = ", ".join(missing)
        raise ConfigError(f"Missing Runway files: {joined}. Run `runway init` first.")


def is_initialized(repo_root: Path) -> bool:
    return not missing_runway_files(repo_root)


def missing_runway_files(repo_root: Path) -> list[str]:
    required = [
        goal_path(repo_root),
        constraints_path(repo_root),
        scope_path(repo_root),
        state_path(repo_root),
    ]
    return [path.name for path in required if not path.exists()]


def load_goal_spec(repo_root: Path) -> GoalSpec:
    text = goal_path(repo_root).read_text(encoding="utf-8").strip()
    if not text:
        return GoalSpec()

    sections = _parse_markdown_sections(text)
    if not sections:
        return GoalSpec(summary=text)

    return GoalSpec(
        summary=_normalize_block(sections.get("goal", [])),
        acceptance_criteria=_extract_list_items(sections.get("acceptance_criteria", [])),
        non_goals=_extract_list_items(sections.get("non_goals", [])),
        notes=_extract_list_items(sections.get("notes", [])) or _extract_paragraphs(sections.get("notes", [])),
    )


def load_constraints(repo_root: Path) -> ConstraintSet:
    text = constraints_path(repo_root).read_text(encoding="utf-8").strip()
    bullets = _extract_list_items(text.splitlines())
    lowered = text.lower()

    ui_only = "ui only" in lowered or "frontend only" in lowered
    no_backend = ui_only or any(phrase in lowered for phrase in ("no backend", "no backend changes"))
    no_database = any(phrase in lowered for phrase in ("no database", "no database changes", "no db"))
    no_migrations = "no migrations" in lowered or "no schema changes" in lowered
    preserve_api_contract = "preserve api contract" in lowered or "preserve existing api contract" in lowered

    return ConstraintSet(
        raw_text=text,
        bullet_constraints=bullets,
        flags=ConstraintFlags(
            ui_only=ui_only,
            frontend_only="frontend only" in lowered,
            no_backend=no_backend,
            no_database=no_database,
            no_migrations=no_migrations or no_database,
            preserve_api_contract=preserve_api_contract,
        ),
    )


def load_scope_config(repo_root: Path) -> ScopeConfig:
    raw = scope_path(repo_root).read_text(encoding="utf-8")
    data = yaml.safe_load(raw) or {}
    return ScopeConfig.model_validate(data)


def _parse_markdown_sections(text: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {}
    current: str | None = None
    found_heading = False
    mapping = {
        "goal": "goal",
        "acceptance criteria": "acceptance_criteria",
        "non-goals": "non_goals",
        "non goals": "non_goals",
        "notes": "notes",
    }

    for line in text.splitlines():
        match = re.match(r"^\s*#{1,6}\s+(.*?)\s*$", line)
        if match:
            heading = re.sub(r"\s+", " ", match.group(1).strip().lower())
            current = mapping.get(heading)
            if current:
                found_heading = True
                sections.setdefault(current, [])
            continue
        if current:
            sections.setdefault(current, []).append(line)

    return sections if found_heading else {}


def _extract_list_items(lines: list[str]) -> list[str]:
    items: list[str] = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith(("- ", "* ")):
            items.append(stripped[2:].strip())
            continue
        numbered = re.match(r"^\d+\.\s+(.*)$", stripped)
        if numbered:
            items.append(numbered.group(1).strip())
    return items


def _extract_paragraphs(lines: list[str]) -> list[str]:
    text = _normalize_block(lines)
    if not text:
        return []
    return [part.strip() for part in text.split("\n\n") if part.strip()]


def _normalize_block(lines: list[str]) -> str:
    kept = [line.rstrip() for line in lines]
    return "\n".join(kept).strip()
