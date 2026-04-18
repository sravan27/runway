from __future__ import annotations

import json
import re
import subprocess
import tomllib
from pathlib import Path

from runway.models import ChangedFile, DiffExcerpt, DiffSummary


EMPTY_TREE_SHA = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
DEPENDENCY_FILES = {
    "package.json",
    "pyproject.toml",
    "Pipfile",
    "requirements.txt",
    "requirements-dev.txt",
    "requirements.in",
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "poetry.lock",
}


class GitError(RuntimeError):
    """Raised when git inspection fails."""


def collect_diff_summary(repo_root: Path) -> DiffSummary:
    head_sha = get_head_sha(repo_root)
    base_ref = head_sha or EMPTY_TREE_SHA

    changed_files = _collect_changed_files(repo_root, base_ref)
    excerpts = _build_selected_excerpts(repo_root, head_sha, changed_files)

    total_insertions = sum(item.additions for item in changed_files)
    total_deletions = sum(item.deletions for item in changed_files)

    return DiffSummary(
        head_sha=head_sha,
        changed_files=changed_files,
        total_insertions=total_insertions,
        total_deletions=total_deletions,
        selected_excerpts=excerpts,
    )


def get_head_sha(repo_root: Path) -> str | None:
    result = _git(repo_root, ["rev-parse", "HEAD"], check=False)
    return result.stdout.strip() or None if result.returncode == 0 else None


def get_current_branch(repo_root: Path) -> str:
    result = _git(repo_root, ["branch", "--show-current"], check=False)
    branch = result.stdout.strip()
    return branch or "detached"


def new_dependency_names(repo_root: Path, diff_summary: DiffSummary) -> list[str]:
    manifest_paths = [path for path in diff_summary.changed_paths if Path(path).name in DEPENDENCY_FILES]
    discovered: set[str] = set()

    for path in manifest_paths:
        current_content = _read_working_tree(repo_root, path)
        base_content = read_file_from_head(repo_root, diff_summary.head_sha, path)
        discovered.update(_dependency_diff_for_path(path, base_content, current_content))

    return sorted(discovered)


def read_file_from_head(repo_root: Path, head_sha: str | None, path: str) -> str | None:
    if not head_sha:
        return None
    result = _git(repo_root, ["show", f"{head_sha}:{path}"], check=False)
    if result.returncode != 0:
        return None
    return result.stdout


def selected_excerpt_text(diff_summary: DiffSummary) -> str:
    return "\n\n".join(f"FILE: {item.path}\n{item.excerpt}" for item in diff_summary.selected_excerpts)


def _collect_changed_files(repo_root: Path, base_ref: str) -> list[ChangedFile]:
    status_result = _git(
        repo_root,
        ["status", "--porcelain=v1", "--untracked-files=all"],
        check=True,
    )
    numstat_result = _git(repo_root, ["diff", "--numstat", base_ref, "--"], check=True)

    changed_by_path: dict[str, ChangedFile] = {}
    for line in numstat_result.stdout.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        additions_raw, deletions_raw = parts[0], parts[1]
        path = parts[-1]
        if _should_ignore_path(path):
            continue
        additions = int(additions_raw) if additions_raw.isdigit() else 0
        deletions = int(deletions_raw) if deletions_raw.isdigit() else 0
        changed_by_path[path] = ChangedFile(path=path, status="M", additions=additions, deletions=deletions)

    for line in status_result.stdout.splitlines():
        if not line.strip():
            continue
        status_code = line[:2]
        raw_path = line[3:]
        path = raw_path.split(" -> ")[-1]
        if _should_ignore_path(path):
            continue
        if status_code == "??":
            changed_by_path[path] = _untracked_changed_file(repo_root, path)
            continue
        status = _normalize_status(status_code)
        existing = changed_by_path.get(path)
        if existing:
            existing.status = status
        else:
            changed_by_path[path] = ChangedFile(path=path, status=status)

    return sorted(changed_by_path.values(), key=lambda item: item.path)


def _untracked_changed_file(repo_root: Path, path: str) -> ChangedFile:
    file_path = repo_root / path
    additions = 0
    if file_path.exists() and file_path.is_file():
        try:
            additions = len(file_path.read_text(encoding="utf-8").splitlines()) or 1
        except UnicodeDecodeError:
            additions = 0
    return ChangedFile(path=path, status="A", additions=additions, deletions=0)


def _build_selected_excerpts(repo_root: Path, head_sha: str | None, changed_files: list[ChangedFile]) -> list[DiffExcerpt]:
    prioritized = sorted(changed_files, key=lambda item: (item.additions + item.deletions, item.path), reverse=True)[:5]
    excerpts: list[DiffExcerpt] = []
    for item in prioritized:
        excerpt = _build_excerpt(repo_root, head_sha, item)
        if excerpt:
            excerpts.append(DiffExcerpt(path=item.path, excerpt=excerpt))
    return excerpts


def _build_excerpt(repo_root: Path, head_sha: str | None, changed_file: ChangedFile) -> str:
    if head_sha and changed_file.status != "A":
        result = _git(
            repo_root,
            ["diff", "--unified=0", head_sha, "--", changed_file.path],
            check=False,
        )
        text = result.stdout.strip()
        if text:
            return _trim_excerpt(text)

    file_path = repo_root / changed_file.path
    if file_path.exists() and file_path.is_file():
        try:
            lines = file_path.read_text(encoding="utf-8").splitlines()
        except UnicodeDecodeError:
            return ""
        preview = "\n".join(f"+ {line}" for line in lines[:40])
        return _trim_excerpt(preview)
    return ""


def _trim_excerpt(text: str, max_lines: int = 40, max_chars: int = 2400) -> str:
    lines = text.splitlines()[:max_lines]
    trimmed = "\n".join(lines)
    if len(trimmed) > max_chars:
        trimmed = trimmed[: max_chars - 3].rstrip() + "..."
    return trimmed


def _normalize_status(status_code: str) -> str:
    primary = status_code.strip()[:1] or "M"
    if primary in {"A", "M", "D", "R"}:
        return primary
    return "M"


def _dependency_diff_for_path(path: str, before: str | None, after: str | None) -> set[str]:
    if after is None:
        return set()

    name = Path(path).name
    if name == "package.json":
        return _json_dependency_diff(before, after)
    if name == "pyproject.toml":
        return _pyproject_dependency_diff(before, after)
    if name == "Pipfile":
        return _pipfile_dependency_diff(before, after)
    if name.startswith("requirements"):
        return _requirements_diff(before, after)
    return set()


def _json_dependency_diff(before: str | None, after: str) -> set[str]:
    before_data = json.loads(before) if before else {}
    after_data = json.loads(after)
    sections = ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies")
    before_names = {
        dep
        for section in sections
        for dep in (before_data.get(section, {}) or {}).keys()
    }
    after_names = {
        dep
        for section in sections
        for dep in (after_data.get(section, {}) or {}).keys()
    }
    return after_names - before_names


def _pyproject_dependency_diff(before: str | None, after: str) -> set[str]:
    before_data = tomllib.loads(before) if before else {}
    after_data = tomllib.loads(after)

    before_names = _pyproject_dependency_names(before_data)
    after_names = _pyproject_dependency_names(after_data)
    return after_names - before_names


def _pyproject_dependency_names(data: dict) -> set[str]:
    names: set[str] = set()
    project = data.get("project", {})
    for dep in project.get("dependencies", []) or []:
        parsed = _normalize_requirement_name(dep)
        if parsed:
            names.add(parsed)
    for optional_group in (project.get("optional-dependencies", {}) or {}).values():
        for dep in optional_group or []:
            parsed = _normalize_requirement_name(dep)
            if parsed:
                names.add(parsed)

    poetry = data.get("tool", {}).get("poetry", {})
    for dep_name in (poetry.get("dependencies", {}) or {}).keys():
        if dep_name != "python":
            names.add(dep_name.lower())
    return names


def _pipfile_dependency_diff(before: str | None, after: str) -> set[str]:
    before_data = tomllib.loads(before) if before else {}
    after_data = tomllib.loads(after)
    before_names = set((before_data.get("packages", {}) or {}).keys()) | set((before_data.get("dev-packages", {}) or {}).keys())
    after_names = set((after_data.get("packages", {}) or {}).keys()) | set((after_data.get("dev-packages", {}) or {}).keys())
    return {name.lower() for name in after_names - before_names}


def _requirements_diff(before: str | None, after: str) -> set[str]:
    before_names = {_normalize_requirement_name(line) for line in (before or "").splitlines()}
    after_names = {_normalize_requirement_name(line) for line in after.splitlines()}
    before_clean = {name for name in before_names if name}
    after_clean = {name for name in after_names if name}
    return after_clean - before_clean


def _normalize_requirement_name(line: str) -> str | None:
    stripped = line.strip()
    if not stripped or stripped.startswith("#") or stripped.startswith("-"):
        return None
    name = re.split(r"[<>=!~\[\]\s;]", stripped, maxsplit=1)[0]
    return name.lower() if name else None


def _read_working_tree(repo_root: Path, path: str) -> str | None:
    file_path = repo_root / path
    if not file_path.exists() or not file_path.is_file():
        return None
    try:
        return file_path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return None


def _git(repo_root: Path, args: list[str], check: bool) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["git", *args],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    if check and result.returncode != 0:
        stderr = result.stderr.strip() or result.stdout.strip() or "unknown git error"
        raise GitError(stderr)
    return result


def _should_ignore_path(path: str) -> bool:
    normalized = path.replace("\\", "/")
    return normalized == ".runway" or normalized.startswith(".runway/")
