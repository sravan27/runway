from __future__ import annotations

import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from runway.feedback_eval import write_feedback_eval_artifacts


def main() -> None:
    output_path = REPO_ROOT / "examples" / "evals" / "latest-feedback-eval.json"
    suite = write_feedback_eval_artifacts(output_path)

    print(f"Wrote {output_path.relative_to(REPO_ROOT)}")
    print(
        "Feedback eval:"
        f" {suite.metrics.scenarios_passed}/{suite.metrics.scenarios_total} scenarios passed,"
        f" false_positive={suite.metrics.outcome_pass_rates.get('false_positive', 0.0)},"
        f" false_negative={suite.metrics.outcome_pass_rates.get('false_negative', 0.0)},"
        f" near_miss_recovery={suite.metrics.outcome_pass_rates.get('near_miss_recovery', 0.0)},"
        f" reanchor_save={suite.metrics.outcome_pass_rates.get('reanchor_save', 0.0)}"
    )
    for result in suite.scenario_results:
        status = "pass" if result.passed else "fail"
        print(f"- [{status}] {result.name}: {result.narrative}")


if __name__ == "__main__":
    main()
