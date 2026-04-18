import json
import subprocess
from pathlib import Path

from runway.detectors.architecture import detect_architecture_drift
from runway.gittools import collect_diff_summary
from runway.models import ScopeConfig


def test_architecture_detector_flags_dependencies_migrations_and_shared_files(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init")
    _git(repo, "config", "user.email", "runway@example.com")
    _git(repo, "config", "user.name", "Runway")

    _write(repo, "package.json", json.dumps({"dependencies": {"react": "^18.0.0"}}, indent=2) + "\n")
    _write(repo, "src/shared/theme.ts", "export const theme = 'light';\n")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "initial")

    _write(repo, "package.json", json.dumps({"dependencies": {"react": "^18.0.0", "zod": "^3.0.0"}}, indent=2) + "\n")
    _write(repo, "src/shared/theme.ts", "export const theme = 'billing';\n")
    _write(repo, "db/migrations/001_add_table.sql", "CREATE TABLE audit_log(id int);\n")

    diff_summary = collect_diff_summary(repo)
    scope = ScopeConfig(allowed_paths=["src/features/billing/**"], forbid_new_dependencies=True)

    findings = detect_architecture_drift(repo, scope, diff_summary)
    titles = {finding.title for finding in findings}

    assert "introduced migration/schema changes: db/migrations/001_add_table.sql" in titles
    assert "added new dependency zod" in titles
    assert "modified shared/core file src/shared/theme.ts" in titles


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True)


def _write(repo: Path, relative_path: str, content: str) -> None:
    path = repo / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
