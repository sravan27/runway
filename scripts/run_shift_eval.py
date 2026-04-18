from __future__ import annotations

import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from runway.shift_eval import write_shift_eval_artifacts


def main() -> None:
    output_path = REPO_ROOT / "examples" / "evals" / "latest-shift-eval.json"
    baseline_path = REPO_ROOT / "examples" / "evals" / "shift-ratchet-baseline.json"
    suite = write_shift_eval_artifacts(output_path, baseline_path=baseline_path)

    print(f"Wrote {output_path.relative_to(REPO_ROOT)}")
    print(
        "Shift eval:"
        f" {suite.metrics.scenarios_passed}/{suite.metrics.scenarios_total} scenarios passed,"
        f" stability={suite.metrics.stability_pass_rate},"
        f" detection={suite.metrics.shift_detection_pass_rate},"
        f" provenance={suite.metrics.provenance_pass_rate},"
        f" avg_shift_gap={suite.metrics.average_shift_gap}"
    )
    if suite.ratchet.status == "regression":
        print("Ratchet: regression")
        for regression in suite.ratchet.regressions:
            print(f"- {regression}")
    else:
        print(f"Ratchet: {suite.ratchet.status}")


if __name__ == "__main__":
    main()
