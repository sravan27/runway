from __future__ import annotations

from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from runway.config import (
    ConfigError,
    find_git_root,
    is_initialized,
    load_constraints,
    load_goal_spec,
    load_scope_config,
    state_path,
)
from runway.dashboard import build_dashboard_snapshot
from runway.detectors.semantic import SemanticEvaluatorError
from runway.gittools import GitError, get_current_branch
from runway.live_scenarios import SCENARIOS, ensure_live_scenario
from runway.models import (
    CheckRequest,
    ConfigSnapshot,
    DashboardSnapshot,
    ExampleScenarioSummary,
    SessionTrajectory,
    SessionSummary,
)
from runway.service import run_check
from runway.state import load_state
from runway.trajectory import build_session_trajectory


app = FastAPI(title="Runway API", version="0.1.0")
PROJECT_ROOT = Path(__file__).resolve().parents[1]
EXAMPLES_ROOT = PROJECT_ROOT / "examples" / ".live-temp"

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/session", response_model=SessionSummary)
def session(
    repo_path: str | None = Query(default=None, description="Path inside the target git repo."),
) -> SessionSummary:
    try:
        repo_root = _resolve_repo_root(repo_path)
        return _build_session_summary(repo_root)
    except (ConfigError, GitError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/config", response_model=ConfigSnapshot)
def config(
    repo_path: str | None = Query(default=None, description="Path inside the target git repo."),
) -> ConfigSnapshot:
    try:
        repo_root = _resolve_repo_root(repo_path)
        initialized = is_initialized(repo_root)
        return ConfigSnapshot(
            repo_root=str(repo_root),
            initialized=initialized,
            goal=load_goal_spec(repo_root) if initialized else {},
            constraints=load_constraints(repo_root) if initialized else {},
            scope=load_scope_config(repo_root) if initialized else {},
        )
    except (ConfigError, GitError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/examples", response_model=list[ExampleScenarioSummary])
def examples() -> list[ExampleScenarioSummary]:
    EXAMPLES_ROOT.mkdir(parents=True, exist_ok=True)

    summaries: list[ExampleScenarioSummary] = []
    for scenario in SCENARIOS:
        repo_path = ensure_live_scenario(EXAMPLES_ROOT, scenario)
        scope = load_scope_config(repo_path)
        goal = load_goal_spec(repo_path)
        summaries.append(
            ExampleScenarioSummary(
                name=scenario.name,
                label=scenario.label,
                description=scenario.description,
                repo_path=str(repo_path),
                goal_summary=goal.summary or scenario.label,
                focus_paths=scope.focus_paths or scope.allowed_paths,
                protected_paths=scope.protected_paths or scope.blocked_paths,
            )
        )
    return summaries


@app.get("/api/trajectory", response_model=SessionTrajectory)
def trajectory(
    repo_path: str | None = Query(default=None, description="Path inside the target git repo."),
) -> SessionTrajectory:
    try:
        repo_root = _resolve_repo_root(repo_path)
        initialized = is_initialized(repo_root)
        state = load_state(state_path(repo_root))
        branch = get_current_branch(repo_root)
        goal = load_goal_spec(repo_root) if initialized else None
        return build_session_trajectory(
            repo_root=str(repo_root),
            repo_name=repo_root.name,
            branch=branch,
            goal=goal,
            state=state,
        )
    except (ConfigError, GitError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/check", response_model=DashboardSnapshot)
def check(payload: CheckRequest) -> DashboardSnapshot:
    try:
        result = run_check(payload.repo_path, semantic=payload.semantic, persist_state=payload.persist_state)
    except (ConfigError, GitError, SemanticEvaluatorError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return build_dashboard_snapshot(result)


@app.get("/api/check", response_model=DashboardSnapshot)
def check_get(
    repo_path: str | None = Query(default=None, description="Path inside the target git repo."),
    semantic: bool = Query(default=False, description="Run the optional semantic evaluator."),
    persist_state: bool = Query(default=True, description="Record this check in .runway/state.json."),
) -> DashboardSnapshot:
    return check(CheckRequest(repo_path=repo_path, semantic=semantic, persist_state=persist_state))


def _mount_frontend_if_present() -> None:
    frontend_dist = PROJECT_ROOT / "frontend" / "dist"
    assets_dir = frontend_dist / "assets"
    index_file = frontend_dist / "index.html"
    if not frontend_dist.exists() or not index_file.exists():
        return

    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/", include_in_schema=False)
    async def serve_index() -> FileResponse:
        return FileResponse(index_file)

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(full_path: str) -> FileResponse:
        candidate = frontend_dist / full_path
        if candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(index_file)


_mount_frontend_if_present()


def _resolve_repo_root(repo_path: str | None) -> Path:
    return find_git_root(Path(repo_path) if repo_path else None)


def _build_session_summary(repo_root: Path) -> SessionSummary:
    initialized = is_initialized(repo_root)
    state = load_state(state_path(repo_root)) if state_path(repo_root).exists() else None

    if not initialized:
        status = "Runway not initialized"
    elif state and state.last_checked_at:
        status = "Monitoring ready"
    else:
        status = "Ready for first check"

    return SessionSummary(
        repo_root=str(repo_root),
        repo_name=repo_root.name,
        branch=get_current_branch(repo_root),
        initialized=initialized,
        session_status=status,
        last_checked_at=state.last_checked_at if state else None,
        last_score=state.last_score if state else None,
        last_severity=state.last_severity if state else None,
        last_categories=state.last_categories if state else [],
    )


def main() -> None:
    uvicorn.run("runway.api:app", host="127.0.0.1", port=8000, reload=False)


if __name__ == "__main__":
    main()
