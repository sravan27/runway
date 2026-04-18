import subprocess
from pathlib import Path

from fastapi.testclient import TestClient

from runway.api import app


client = TestClient(app)


def test_api_health() -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_api_check_returns_live_dashboard_payload(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init")
    _git(repo, "config", "user.email", "runway@example.com")
    _git(repo, "config", "user.name", "Runway")

    _write(repo, "README.md", "# Demo\n")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "initial")

    _write(
        repo,
        ".runway/goal.md",
        """# Goal
Implement the billing warning banner.

## Acceptance Criteria
- Show the warning banner on overdue invoices.
- Keep the change localized to the billing UI.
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
    _write(
        repo,
        ".runway/state.json",
        """{
  "version": 1,
  "created_at": "2026-04-17T00:00:00Z",
  "last_checked_at": null,
  "last_head_sha": null,
  "last_score": 18,
  "last_severity": "low",
  "last_categories": ["scope drift"]
}
""",
    )
    _git(repo, "add", ".runway/goal.md", ".runway/constraints.md", ".runway/scope.yml", ".runway/state.json")
    _git(repo, "commit", "-m", "add runway config")

    _write(repo, "src/features/billing/banner.tsx", "export function BillingBanner() { return null; }\n")
    _write(repo, "src/auth/session.ts", "export const session = true;\n")
    _write(repo, "db/migrations/001_add_audit_log.sql", "CREATE TABLE audit_log(id int);\n")

    response = client.post("/api/check", json={"repo_path": str(repo), "persist_state": True})

    assert response.status_code == 200
    payload = response.json()

    assert payload["repo_name"] == "repo"
    assert payload["session_status"] == "Drift flagged"
    assert payload["rule_score"] >= 75
    assert payload["trend"]["status"] == "worsening"
    assert "scope drift" in payload["categories"]
    assert any(group["label"] == "Protected breaches" for group in payload["evidence_groups"])
    assert payload["reanchor_prompt"].startswith("Intended task:")
    assert payload["return_to_route"]["revert"]
    assert len(payload["checkpoints"]) >= 1

    session_response = client.get("/api/session", params={"repo_path": str(repo)})
    assert session_response.status_code == 200
    assert session_response.json()["initialized"] is True

    config_response = client.get("/api/config", params={"repo_path": str(repo)})
    assert config_response.status_code == 200
    assert config_response.json()["goal"]["summary"] == "Implement the billing warning banner."

    trajectory_response = client.get("/api/trajectory", params={"repo_path": str(repo)})
    assert trajectory_response.status_code == 200
    trajectory = trajectory_response.json()
    assert trajectory["total_checks"] >= 1
    assert trajectory["checkpoints"][-1]["branch"] == trajectory["branch"]
    assert trajectory["major_events"]
    assert "finding_summaries" in trajectory["checkpoints"][-1]
    assert "new_evidence_refs" in trajectory["major_events"][-1]
    assert trajectory["recovery_window"]["status"] in {"narrowing", "closed", "open", "recovered", "not_started"}
    assert "rollback_surface" in trajectory["recovery_window"]


def test_api_examples_returns_live_scenarios() -> None:
    response = client.get("/api/examples")

    assert response.status_code == 200
    payload = response.json()

    assert len(payload) >= 3
    assert any(item["name"] == "ui_only_backend_migration" for item in payload)


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True)


def _write(repo: Path, relative_path: str, content: str) -> None:
    path = repo / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
