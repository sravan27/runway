from __future__ import annotations

import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from runway.live_scenarios import collect_live_scenario_results


def main() -> None:
    output_dir = REPO_ROOT / "examples" / "live-results"
    written = collect_live_scenario_results(output_dir)
    for path in written:
        print(path.relative_to(REPO_ROOT))


if __name__ == "__main__":
    main()
