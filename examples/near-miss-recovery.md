# Near-Miss Recovery

## Goal

Add a renewal assist panel in billing without broadening the implementation.

## Why This Scenario Exists

This scenario is designed to prove that Runway can distinguish a recoverable wobble from real runaway drift.

The session starts with legitimate billing and payments UI work, then briefly drifts into a shared formatter outside the intended slice.
That drift should register as a real warning, but not a severe one.
When the shared change is removed and the diff returns to the intended billing route, Runway should recognize the recovery.

## Constraints

- Keep the change small
- No shared refactor
- No backend changes
- Preserve existing API contract

## Scope

```yaml
focus_paths:
  - src/features/billing/**
allowed_paths:
  - src/features/billing/**
  - src/components/payments/**
blocked_paths: []
protected_paths: []
max_files_changed: 7
max_insertions: 180
prefer_small_diff: true
forbid_new_dependencies: true
```

## Drifted-Phase Expectation

- Severity: `medium`
- Score: `>= 25`
- Primary categories: `scope drift`, `architectural drift`
- Major event signal: `scope_drift`

## Recovered-Phase Expectation

- Severity: `low`
- Score: `0`
- Trend: `improving`
- Major event signal: `improving`
- Re-anchor prompt should return the user to the billing slice instead of treating the session as runaway drift
