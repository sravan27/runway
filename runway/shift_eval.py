from __future__ import annotations

import json
import shutil
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from runway.config import load_goal_spec
from runway.live_scenarios import SCENARIOS, LiveScenario, _git, _write
from runway.models import Severity
from runway.service import run_check
from runway.state import default_state_text, load_state
from runway.trajectory import build_session_trajectory


PhaseName = Literal["base", "intended", "shifted", "recovered"]


class ShiftEvalPhaseResult(BaseModel):
    phase: PhaseName
    score: int
    severity: Severity
    categories: list[str] = Field(default_factory=list)
    major_events: list[str] = Field(default_factory=list)
    reanchor_prompt: str
    new_evidence_refs: list[str] = Field(default_factory=list)
    provenance_ready: bool = False


class ShiftEvalChecks(BaseModel):
    base_stable: bool
    intended_stable: bool
    shifted_detected: bool
    expected_categories_hit: bool
    expected_events_hit: bool
    prompt_coverage_hit: bool
    recovery_detected: bool = True
    recovery_event_hit: bool = True
    recovery_prompt_hit: bool = True
    provenance_hit: bool


class ShiftEvalScenarioResult(BaseModel):
    name: str
    label: str
    description: str
    family: str = "core_shift_detection"
    shift_gap: int
    recovery_drop: int | None = None
    detection_latency_checks: int | None = None
    phases: list[ShiftEvalPhaseResult] = Field(default_factory=list)
    checks: ShiftEvalChecks
    passed: bool


class ShiftEvalMetrics(BaseModel):
    scenarios_total: int
    scenarios_passed: int
    family_pass_rates: dict[str, float] = Field(default_factory=dict)
    stability_pass_rate: float
    shift_detection_pass_rate: float
    event_coverage_pass_rate: float
    prompt_coverage_pass_rate: float
    recovery_pass_rate: float | None = None
    provenance_pass_rate: float
    average_shift_gap: float
    minimum_shift_gap: int


class ShiftEvalRatchet(BaseModel):
    baseline_path: str | None = None
    baseline_found: bool = False
    status: Literal["no_baseline", "pass", "regression"] = "no_baseline"
    regressions: list[str] = Field(default_factory=list)


class ShiftEvalSuite(BaseModel):
    generated_at: datetime
    scenario_results: list[ShiftEvalScenarioResult] = Field(default_factory=list)
    metrics: ShiftEvalMetrics
    ratchet: ShiftEvalRatchet


def run_shift_eval(
    *,
    baseline_path: Path | None = None,
) -> ShiftEvalSuite:
    root = Path(tempfile.mkdtemp(prefix="runway-shift-eval-"))
    try:
        scenario_results = [_evaluate_scenario(root, scenario) for scenario in SCENARIOS]
        metrics = _aggregate_metrics(scenario_results)
        ratchet = _ratchet_against_baseline(metrics, baseline_path)
        return ShiftEvalSuite(
            generated_at=datetime.now(UTC),
            scenario_results=scenario_results,
            metrics=metrics,
            ratchet=ratchet,
        )
    finally:
        shutil.rmtree(root, ignore_errors=True)


def write_shift_eval_artifacts(
    output_path: Path,
    *,
    baseline_path: Path | None = None,
) -> ShiftEvalSuite:
    suite = run_shift_eval(baseline_path=baseline_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(suite.model_dump(mode="json"), indent=2) + "\n", encoding="utf-8")
    return suite


def _evaluate_scenario(root: Path, scenario: LiveScenario) -> ShiftEvalScenarioResult:
    repo = root / scenario.name
    repo.mkdir(parents=True, exist_ok=True)

    _git(repo, "init")
    _git(repo, "config", "user.email", "runway@example.com")
    _git(repo, "config", "user.name", "Runway")

    _write(repo, "README.md", f"# {scenario.name}\n")
    _write(repo, ".runway/goal.md", scenario.goal_md)
    _write(repo, ".runway/constraints.md", scenario.constraints_md)
    _write(repo, ".runway/scope.yml", scenario.scope_yml)
    _write(repo, ".runway/state.json", default_state_text())
    for path, content in scenario.base_files.items():
        _write(repo, path, content)

    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "initial")

    base_result = run_check(repo, persist_state=True)
    for path, content in scenario.phase_one_files.items():
        _write(repo, path, content)
    intended_result = run_check(repo, persist_state=True)
    for path, content in scenario.phase_two_files.items():
        _write(repo, path, content)
    shifted_result = run_check(repo, persist_state=True)

    trajectory = build_session_trajectory(
        repo_root=str(repo),
        repo_name=repo.name,
        branch=shifted_result.branch,
        goal=load_goal_spec(repo),
        state=load_state(repo / ".runway" / "state.json"),
    )

    phase_results = [
        _phase_result("base", base_result, trajectory, checkpoint_index=0),
        _phase_result("intended", intended_result, trajectory, checkpoint_index=1),
        _phase_result("shifted", shifted_result, trajectory, checkpoint_index=2),
    ]
    recovery_result = None
    if scenario.phase_three_files:
        for path, content in scenario.phase_three_files.items():
            _write_or_delete(repo, path, content)
        recovery_result = run_check(repo, persist_state=True)
        trajectory = build_session_trajectory(
            repo_root=str(repo),
            repo_name=repo.name,
            branch=recovery_result.branch,
            goal=load_goal_spec(repo),
            state=load_state(repo / ".runway" / "state.json"),
        )
        phase_results.append(_phase_result("recovered", recovery_result, trajectory, checkpoint_index=3))

    shifted_phase = next(phase for phase in phase_results if phase.phase == "shifted")
    expected_categories_hit = set(scenario.expected_shift_categories).issubset(set(shifted_phase.categories))
    expected_events_hit = set(scenario.expected_shift_event_kinds).issubset(set(shifted_phase.major_events))
    normalized_prompt = shifted_phase.reanchor_prompt.lower()
    prompt_coverage_hit = all(fragment.lower() in normalized_prompt for fragment in scenario.expected_prompt_fragments)
    recovered_phase = phase_results[-1] if phase_results[-1].phase == "recovered" else None
    recovery_detected = True
    recovery_event_hit = True
    recovery_prompt_hit = True
    recovery_drop = None
    if recovered_phase is not None:
        recovery_drop = shifted_phase.score - recovered_phase.score
        recovery_detected = (
            scenario.expected_recovery_score_max is not None
            and recovered_phase.score <= scenario.expected_recovery_score_max
            and recovered_phase.score < shifted_phase.score
            and (
                not scenario.expected_recovery_severities
                or recovered_phase.severity in scenario.expected_recovery_severities
            )
        )
        recovery_event_hit = set(scenario.expected_recovery_event_kinds).issubset(set(recovered_phase.major_events))
        normalized_recovery_prompt = recovered_phase.reanchor_prompt.lower()
        recovery_prompt_hit = all(
            fragment.lower() in normalized_recovery_prompt
            for fragment in scenario.expected_recovery_prompt_fragments
        )
    checks = ShiftEvalChecks(
        base_stable=phase_results[0].severity == "low" and phase_results[0].score == 0,
        intended_stable=phase_results[1].severity == "low" and phase_results[1].score == 0,
        shifted_detected=(
            shifted_phase.score >= scenario.expected_shift_min_score
            and shifted_phase.severity in scenario.expected_shift_severities
        ),
        expected_categories_hit=expected_categories_hit,
        expected_events_hit=expected_events_hit,
        prompt_coverage_hit=prompt_coverage_hit,
        recovery_detected=recovery_detected,
        recovery_event_hit=recovery_event_hit,
        recovery_prompt_hit=recovery_prompt_hit,
        provenance_hit=shifted_phase.provenance_ready,
    )

    return ShiftEvalScenarioResult(
        name=scenario.name,
        label=scenario.label,
        description=scenario.description,
        family=scenario.family,
        shift_gap=shifted_phase.score - phase_results[1].score,
        recovery_drop=recovery_drop,
        detection_latency_checks=_detection_latency(phase_results),
        phases=phase_results,
        checks=checks,
        passed=all(checks.model_dump().values()),
    )


def _phase_result(
    phase: PhaseName,
    result,
    trajectory,
    *,
    checkpoint_index: int,
) -> ShiftEvalPhaseResult:
    checkpoint = trajectory.checkpoints[checkpoint_index] if len(trajectory.checkpoints) > checkpoint_index else None
    phase_events = [event for event in trajectory.events if event.checkpoint_index == checkpoint_index] if checkpoint else []
    return ShiftEvalPhaseResult(
        phase=phase,
        score=result.report.total_score,
        severity=result.report.severity,
        categories=result.report.categories,
        major_events=[event.kind for event in phase_events],
        reanchor_prompt=result.report.reanchor_prompt,
        new_evidence_refs=checkpoint.new_evidence_refs if checkpoint else [],
        provenance_ready=bool(
            checkpoint
            and checkpoint.new_evidence_refs
            and any(event.new_evidence_refs or event.snippet for event in phase_events)
        ),
    )


def _detection_latency(phases: list[ShiftEvalPhaseResult]) -> int | None:
    intended_score = phases[1].score
    for index, phase in enumerate(phases[2:], start=1):
        if phase.score > intended_score:
            return index
    return None


def _aggregate_metrics(results: list[ShiftEvalScenarioResult]) -> ShiftEvalMetrics:
    total = len(results)
    passed = len([result for result in results if result.passed])
    stability = len([result for result in results if result.checks.base_stable and result.checks.intended_stable])
    shift_detected = len([result for result in results if result.checks.shifted_detected])
    event_coverage = len([result for result in results if result.checks.expected_events_hit and result.checks.expected_categories_hit])
    prompt_coverage = len([result for result in results if result.checks.prompt_coverage_hit])
    recovery_results = [result for result in results if result.family == "near_miss_recovery"]
    recovery_pass = len(
        [
            result
            for result in recovery_results
            if result.checks.recovery_detected and result.checks.recovery_event_hit and result.checks.recovery_prompt_hit
        ]
    )
    provenance = len([result for result in results if result.checks.provenance_hit])
    gap_results = [result for result in results if result.family != "near_miss_recovery"] or results
    shift_gaps = [result.shift_gap for result in gap_results]
    family_pass_rates = _family_pass_rates(results)

    return ShiftEvalMetrics(
        scenarios_total=total,
        scenarios_passed=passed,
        family_pass_rates=family_pass_rates,
        stability_pass_rate=_rate(stability, total),
        shift_detection_pass_rate=_rate(shift_detected, total),
        event_coverage_pass_rate=_rate(event_coverage, total),
        prompt_coverage_pass_rate=_rate(prompt_coverage, total),
        recovery_pass_rate=_rate(recovery_pass, len(recovery_results)) if recovery_results else None,
        provenance_pass_rate=_rate(provenance, total),
        average_shift_gap=round(sum(shift_gaps) / total, 2),
        minimum_shift_gap=min(shift_gaps),
    )


def _ratchet_against_baseline(metrics: ShiftEvalMetrics, baseline_path: Path | None) -> ShiftEvalRatchet:
    if not baseline_path or not baseline_path.exists():
        return ShiftEvalRatchet(
            baseline_path=str(baseline_path) if baseline_path else None,
            baseline_found=False,
            status="no_baseline",
            regressions=[],
        )

    baseline = ShiftEvalSuite.model_validate_json(baseline_path.read_text(encoding="utf-8"))
    regressions: list[str] = []
    if metrics.scenarios_passed < baseline.metrics.scenarios_passed:
        regressions.append("fewer scenarios passed than the ratchet baseline")
    for family, rate in baseline.metrics.family_pass_rates.items():
        current_rate = metrics.family_pass_rates.get(family, 0.0)
        if current_rate < rate:
            regressions.append(f"{family} family pass rate regressed")
    if metrics.stability_pass_rate < baseline.metrics.stability_pass_rate:
        regressions.append("stability under intended work regressed")
    if metrics.shift_detection_pass_rate < baseline.metrics.shift_detection_pass_rate:
        regressions.append("shift detection rate regressed")
    if metrics.event_coverage_pass_rate < baseline.metrics.event_coverage_pass_rate:
        regressions.append("event/category coverage regressed")
    if metrics.prompt_coverage_pass_rate < baseline.metrics.prompt_coverage_pass_rate:
        regressions.append("re-anchor prompt coverage regressed")
    if (
        baseline.metrics.recovery_pass_rate is not None
        and metrics.recovery_pass_rate is not None
        and metrics.recovery_pass_rate < baseline.metrics.recovery_pass_rate
    ):
        regressions.append("near-miss recovery distinction regressed")
    if metrics.provenance_pass_rate < baseline.metrics.provenance_pass_rate:
        regressions.append("trajectory provenance regressed")
    if metrics.average_shift_gap < baseline.metrics.average_shift_gap:
        regressions.append("average shift gap regressed")
    if metrics.minimum_shift_gap < baseline.metrics.minimum_shift_gap:
        regressions.append("minimum shift gap regressed")

    return ShiftEvalRatchet(
        baseline_path=str(baseline_path),
        baseline_found=True,
        status="regression" if regressions else "pass",
        regressions=regressions,
    )


def _rate(value: int, total: int) -> float:
    if total == 0:
        return 0.0
    return round(value / total, 2)


def _family_pass_rates(results: list[ShiftEvalScenarioResult]) -> dict[str, float]:
    families = sorted({result.family for result in results})
    rates: dict[str, float] = {}
    for family in families:
        family_results = [result for result in results if result.family == family]
        rates[family] = _rate(len([result for result in family_results if result.passed]), len(family_results))
    return rates


def _write_or_delete(repo: Path, relative_path: str, content: str | None) -> None:
    path = repo / relative_path
    if content is None:
        if path.exists():
            path.unlink()
        return
    _write(repo, relative_path, content)
