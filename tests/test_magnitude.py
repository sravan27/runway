from runway.detectors.magnitude import detect_magnitude_drift
from runway.models import ChangedFile, DiffSummary, ScopeConfig


def test_magnitude_detector_uses_configured_limits() -> None:
    diff_summary = DiffSummary(
        changed_files=[
            ChangedFile(path="a.py", additions=40, deletions=10),
            ChangedFile(path="b.py", additions=50, deletions=10),
            ChangedFile(path="c.py", additions=30, deletions=20),
        ],
        total_insertions=120,
        total_deletions=40,
    )
    scope = ScopeConfig(max_files_changed=2, max_insertions=100, prefer_small_diff=True)

    findings = detect_magnitude_drift(scope, diff_summary)
    titles = {finding.title for finding in findings}

    assert "changed 3 files (limit 2)" in titles
    assert "added 120 lines (limit 100)" in titles
    assert any("small-diff threshold" in title for title in titles)
