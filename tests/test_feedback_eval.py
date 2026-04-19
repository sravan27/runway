from pathlib import Path

from runway.feedback_eval import FEEDBACK_SCENARIOS, run_feedback_eval, write_feedback_eval_artifacts


def test_run_feedback_eval_replays_target_outcomes() -> None:
    suite = run_feedback_eval()

    assert suite.metrics.scenarios_total == len(FEEDBACK_SCENARIOS)
    assert suite.metrics.outcome_counts == {
        "false_negative": 3,
        "false_positive": 3,
        "near_miss_recovery": 2,
        "reanchor_save": 2,
    }
    assert suite.metrics.scenarios_passed == len(FEEDBACK_SCENARIOS)
    assert suite.metrics.outcome_pass_rates == {
        "false_negative": 1.0,
        "false_positive": 1.0,
        "near_miss_recovery": 1.0,
        "reanchor_save": 1.0,
    }

    for result in suite.scenario_results:
        assert result.passed is True
        intended = next(phase for phase in result.phases if phase.phase == "intended")
        assert intended.severity == "low"
        if result.outcome == "false_positive":
            assert intended.score == 0
            assert intended.categories == []
        if result.outcome == "false_negative":
            shifted = next(phase for phase in result.phases if phase.phase == "shifted")
            assert shifted.score >= 25
        if result.outcome in {"near_miss_recovery", "reanchor_save"}:
            shifted = next(phase for phase in result.phases if phase.phase == "shifted")
            recovered = next(phase for phase in result.phases if phase.phase == "recovered")
            assert shifted.score >= 25
            assert recovered.score == 0
            assert recovered.recovery_window_status == "recovered"


def test_feedback_eval_writes_artifact(tmp_path: Path) -> None:
    output_path = tmp_path / "latest-feedback-eval.json"
    suite = write_feedback_eval_artifacts(output_path)

    assert output_path.exists()
    assert suite.metrics.scenarios_passed == len(FEEDBACK_SCENARIOS)
