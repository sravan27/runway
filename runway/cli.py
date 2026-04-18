from __future__ import annotations

import typer

from runway.config import (
    ConfigError,
    find_git_root,
    init_runway_files,
)
from runway.detectors.semantic import SemanticEvaluatorError, evaluate_semantic_drift
from runway.gittools import GitError
from runway.report import build_report, render_report
from runway.service import run_check


app = typer.Typer(add_completion=False, help="Monitor AI coding drift inside a git repo.")


@app.command()
def init(force: bool = typer.Option(False, "--force", help="Overwrite existing .runway files.")) -> None:
    """Create the local Runway control-plane files."""
    try:
        repo_root = find_git_root()
        written = init_runway_files(repo_root, force=force)
    except ConfigError as exc:
        typer.secho(str(exc), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    typer.secho("Initialized Runway in .runway/", fg=typer.colors.GREEN)
    for path in written:
        typer.echo(f"- {path.relative_to(repo_root)}")


@app.command()
def check(semantic: bool = typer.Option(False, "--semantic", help="Run the optional semantic evaluator.")) -> None:
    """Inspect the current git diff and report drift risk."""
    try:
        result = run_check(find_git_root(), semantic=False, persist_state=True)
    except (ConfigError, GitError) as exc:
        typer.secho(str(exc), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    report = result.report
    if semantic:
        try:
            report.semantic_evaluation = evaluate_semantic_drift(
                result.goal,
                result.constraints,
                result.scope,
                result.diff_summary,
            )
        except SemanticEvaluatorError as exc:
            typer.secho(f"Semantic review unavailable: {exc}", fg=typer.colors.YELLOW, err=True)

    typer.echo(render_report(report))


def main() -> None:
    app()


if __name__ == "__main__":
    main()
