import json
from pathlib import Path

from runway.live_scenarios import SCENARIOS, collect_live_scenario_results


def test_collect_live_scenario_results(tmp_path: Path) -> None:
    output_dir = tmp_path / "live-results"

    written = collect_live_scenario_results(output_dir)

    assert len(written) == len(SCENARIOS)

    payloads = {path.stem: json.loads(path.read_text(encoding="utf-8")) for path in written}

    assert payloads["ui_only_backend_migration"]["severity"] == "severe"
    assert payloads["broad_refactor"]["severity"] in {"high", "severe"}
    assert payloads["api_contract_schema_drift"]["severity"] in {"high", "severe"}
    assert payloads["near_miss_recovery"]["severity"] == "low"
    assert payloads["ui_only_backend_migration"]["trend"]["status"] in {"worsening", "unchanged"}
    assert payloads["broad_refactor"]["trajectory_points"][-1]["kind"] == "breach"
    assert payloads["near_miss_recovery"]["trend"]["status"] == "improving"
    assert payloads["ui_only_backend_migration"]["checkpoints"]
    assert payloads["ui_only_backend_migration"]["evidence_groups"][0]["items"][0]["label"]
