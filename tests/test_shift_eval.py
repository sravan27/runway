from pathlib import Path

from runway.live_scenarios import SCENARIOS
from runway.shift_eval import run_shift_eval, write_shift_eval_artifacts


def test_run_shift_eval_reports_shift_detection_and_provenance() -> None:
    suite = run_shift_eval()

    assert suite.metrics.scenarios_total == len(SCENARIOS)
    assert suite.metrics.scenarios_passed == len(SCENARIOS)
    assert suite.metrics.family_pass_rates["core_shift_detection"] == 1.0
    assert suite.metrics.family_pass_rates["false_positive_pressure"] == 1.0
    assert suite.metrics.family_pass_rates["near_miss_recovery"] == 1.0
    assert suite.metrics.stability_pass_rate == 1.0
    assert suite.metrics.shift_detection_pass_rate == 1.0
    assert suite.metrics.recovery_pass_rate == 1.0
    assert suite.metrics.provenance_pass_rate == 1.0
    assert suite.ratchet.status == "no_baseline"

    for scenario in suite.scenario_results:
        assert scenario.passed is True
        if scenario.family == "near_miss_recovery":
            assert scenario.shift_gap >= 25
            assert scenario.recovery_drop is not None
            assert scenario.recovery_drop > 0
        else:
            assert scenario.shift_gap >= 75
        assert scenario.detection_latency_checks == 1
        assert scenario.checks.base_stable is True
        assert scenario.checks.intended_stable is True
        assert scenario.checks.shifted_detected is True
        assert scenario.checks.expected_categories_hit is True
        assert scenario.checks.expected_events_hit is True
        assert scenario.checks.prompt_coverage_hit is True
        assert scenario.checks.provenance_hit is True
        shifted_phase = next(phase for phase in scenario.phases if phase.phase == "shifted")
        assert shifted_phase.new_evidence_refs
        if scenario.family == "false_positive_pressure":
            assert scenario.phases[1].score == 0
            assert scenario.phases[1].severity == "low"
        if scenario.family == "near_miss_recovery":
            recovered_phase = next(phase for phase in scenario.phases if phase.phase == "recovered")
            assert recovered_phase.score == 0
            assert recovered_phase.severity == "low"
            assert "improving" in recovered_phase.major_events
            assert scenario.checks.recovery_detected is True
            assert scenario.checks.recovery_event_hit is True
            assert scenario.checks.recovery_prompt_hit is True


def test_shift_eval_ratchets_against_baseline(tmp_path: Path) -> None:
    baseline_path = tmp_path / "shift-ratchet-baseline.json"

    write_shift_eval_artifacts(baseline_path)
    suite = run_shift_eval(baseline_path=baseline_path)

    assert suite.ratchet.baseline_found is True
    assert suite.ratchet.status == "pass"
    assert suite.ratchet.regressions == []
