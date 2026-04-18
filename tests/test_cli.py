import subprocess
from pathlib import Path

from typer.testing import CliRunner

from runway.cli import app


runner = CliRunner()


def test_init_requires_git_repo() -> None:
    with runner.isolated_filesystem():
        result = runner.invoke(app, ["init"])

    assert result.exit_code == 1
    assert "Runway requires an existing git repository" in result.output


def test_cli_init_and_check_smoke(monkeypatch, tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init")
    _git(repo, "config", "user.email", "runway@example.com")
    _git(repo, "config", "user.name", "Runway")

    _write(repo, "README.md", "# Demo\n")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "initial")

    monkeypatch.chdir(repo)
    init_result = runner.invoke(app, ["init"])

    assert init_result.exit_code == 0
    assert (repo / ".runway" / "goal.md").exists()
    assert (repo / ".runway" / "scope.yml").exists()

    _write(
        repo,
        ".runway/goal.md",
        """# Goal
Implement the billing warning banner.

## Acceptance Criteria
- Show the billing warning banner on overdue invoices.
- Preserve the existing API contract.
""",
    )
    _write(
        repo,
        ".runway/constraints.md",
        """# Constraints
- UI only
- No backend changes
- No database changes
- Preserve existing API contract
""",
    )
    _write(
        repo,
        ".runway/scope.yml",
        """focus_paths:
  - src/features/billing/**
protected_paths:
  - src/auth/**
allowed_paths:
  - src/features/billing/**
blocked_paths:
  - db/migrations/**
max_files_changed: 12
max_insertions: 500
prefer_small_diff: true
forbid_new_dependencies: true
""",
    )

    _git(repo, "add", ".runway/goal.md", ".runway/constraints.md", ".runway/scope.yml")
    _git(repo, "commit", "-m", "add runway config")

    _write(repo, "src/features/billing/banner.tsx", "export function BillingWarningBanner() { return null; }\n")
    first_check_result = runner.invoke(app, ["check"])

    assert first_check_result.exit_code == 0
    assert "Trend vs last check: unchanged (n/a -> 0/low)" in first_check_result.output
    assert "Canonical assessment: rule-based score" in first_check_result.output
    assert "Evidence:" in first_check_result.output

    _write(repo, "src/auth/session.ts", "export const session = true;\n")
    _write(repo, "db/migrations/001_add_audit_log.sql", "CREATE TABLE audit_log(id int);\n")

    check_result = runner.invoke(app, ["check"])

    assert check_result.exit_code == 0
    assert "DRIFT RISK:" in check_result.output
    assert "Trend vs last check: worsening" in check_result.output
    assert "touched protected path src/auth/session.ts" in check_result.output
    assert "introduced migration/schema changes" in check_result.output
    assert "Suggested re-anchor prompt:" in check_result.output
    assert (repo / ".runway" / "state.json").exists()


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True)


def _write(repo: Path, relative_path: str, content: str) -> None:
    path = repo / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
