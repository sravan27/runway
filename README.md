# Runway

Runway keeps AI coding sessions on-spec by detecting implementation drift from your goal, constraints, and scope.

It is intentionally narrow:

- not a generic spec-driven development framework
- not agent orchestration
- not an IDE integration layer

It watches the current git diff, scores drift with transparent rules, marks the last safe checkpoint in the session trajectory, and gives you a paste-ready course-correction prompt before the session runs away from you.

## Why It Feels Useful

```text
DRIFT RISK: SEVERE (125)
Canonical assessment: rule-based score
Trend vs last check: worsening (18/low -> 125/severe)
Categories: scope drift, spec drift, architectural drift

Reasons:
- touched blocked path db/migrations/001_add_audit_log.sql (+35)
- touched protected path src/auth/session.ts (+35)
- introduced migration/schema changes: db/migrations/001_add_audit_log.sql (+30)
- current diff includes backend/database work despite UI-only constraints (+25)

Evidence:
- scope drift: db/migrations/001_add_audit_log.sql
- scope drift: src/auth/session.ts
- architectural drift: db/migrations/001_add_audit_log.sql
- spec drift: db/migrations/001_add_audit_log.sql, src/auth/session.ts

Return-to-route plan:
- stop: backend, auth, and schema work
- revert/remove: db/migrations/001_add_audit_log.sql, src/auth/session.ts
- continue only in: src/features/billing/**
- finish next: acceptance criteria 1, 2

Explanation:
Rule-based checks show the current diff drifting away from the recorded task: Implement the billing warning banner, because blocked paths were touched, protected paths were touched, and schema or migration changes were introduced.

Suggested re-anchor prompt:
Intended task: Implement the billing warning banner.
Current drift: blocked paths were touched, protected paths were touched, and schema or migration changes were introduced.
Non-negotiable constraints: No backend changes, UI-only work, no schema, database, or migration changes, preserve the existing API contract, no new dependencies, do not edit protected paths like src/auth/**, and keep work centered in src/features/billing/**.
Stop: backend, auth, and schema work.
Revert/remove: db/migrations/001_add_audit_log.sql and src/auth/session.ts.
Continue only in: src/features/billing/**.
Finish next: acceptance criteria 1 and 2.
```

## Install

```bash
python3 -m pip install -e .
```

For the live product shell:

```bash
cd frontend
npm install
npm run build
cd ..
python3 -m runway.api
```

Then open `http://127.0.0.1:8000`.

## Feedback Wanted

Runway is ready for targeted feedback from developers doing real AI-assisted coding work.

The highest-signal feedback is:

- a `false positive` where Runway warned but the session was still on route
- a `false negative` where Runway missed real drift
- a `near miss` where the session drifted briefly and recovered

Use:

- [GitHub Discussions](https://github.com/sravan27/runway/discussions) for open-ended feedback, use cases, and questions
- the issue forms for structured `false positive`, `false negative`, and `demo feedback` reports

The frontend talks to a small local FastAPI layer over the existing Runway engine:

- `GET /api/health`
- `GET /api/session`
- `GET /api/config`
- `GET /api/examples`
- `POST /api/check`

For frontend development with Vite:

```bash
python3 -m runway.api
# in another terminal
cd frontend
npm run dev
```

## 30-Second Demo

```bash
git init
git add .
git commit -m "initial"

runway init
```

Fill in `.runway/goal.md`, `.runway/constraints.md`, and `.runway/scope.yml`, let your coding assistant work for a while, then run:

```bash
runway check
```

If you want an extra semantic opinion on top of the canonical rule score:

```bash
runway check --semantic
```

## Commands

Runway intentionally keeps the surface area small:

- `runway init`
- `runway check`

The live product shell rides on the same engine through the local API; it does not introduce a second drift evaluator.

## What `runway check` Looks At

- goal and acceptance criteria from `.runway/goal.md`
- non-negotiable constraints from `.runway/constraints.md`
- scope boundaries from `.runway/scope.yml`
- current working-tree diff versus `HEAD`
- recent checkpoint history from `.runway/state.json` to show trend and acceleration

## Scope Config

Runway supports both the original path controls and stronger intent signals:

```yaml
focus_paths:
  - src/features/billing/**
protected_paths:
  - src/auth/**
allowed_paths:
  - src/features/billing/**
  - src/components/payments/**
blocked_paths:
  - db/migrations/**
max_files_changed: 12
max_insertions: 500
prefer_small_diff: true
forbid_new_dependencies: true
```

Path semantics:

- `protected_paths`: highest-confidence no-go areas
- `blocked_paths`: forbidden areas
- `focus_paths`: where the intended work should stay centered
- `allowed_paths`: broader areas that are still in-bounds

## Why Not Just Specs?

Specs are useful at the start of a session. Runway is useful two hours later.

A spec tells the assistant what you wanted. Runway checks what the diff is actually doing now:

- Is the change leaking into auth, schema, or shared/core files?
- Is the diff much larger than the task should require?
- Is the work no longer centered on the intended feature slice?
- Is the session getting better or worse compared with the last check?

That is the wedge: live drift monitoring for AI coding, not a full workflow framework.

## Rule-Based First, Semantic Second

The rule-based score is always canonical. If you opt into `--semantic`, Runway adds an advisory semantic review using an OpenAI-compatible chat endpoint.

Supported environment variables:

- `RUNWAY_LLM_API_KEY` or `OPENAI_API_KEY`
- `RUNWAY_LLM_MODEL` defaulting to `gpt-4o-mini`
- `RUNWAY_LLM_BASE_URL` or `OPENAI_BASE_URL`

## Example Scenarios

- [UI-only feature drifting into backend plus migration](examples/ui-only-backend-migration.md)
- [Small feature drifting into broad refactor](examples/broad-refactor-drift.md)
- [Preserve API contract drifting into schema and type changes](examples/api-contract-schema-drift.md)
- [False positive pressure: dense in-scope UI work should stay quiet until real backend drift appears](examples/false-positive-pressure.md)
- [Near-miss recovery: a session wobbles out of scope, then returns to route before becoming severe](examples/near-miss-recovery.md)

The frontend loads these as one-click demo scenarios through `GET /api/examples`, while still letting you point Runway at any real local repo path.

Collected live outputs from the real API are written to:

- [examples/live-results/ui_only_backend_migration.json](examples/live-results/ui_only_backend_migration.json)
- [examples/live-results/broad_refactor.json](examples/live-results/broad_refactor.json)
- [examples/live-results/api_contract_schema_drift.json](examples/live-results/api_contract_schema_drift.json)
- [examples/live-results/false_positive_pressure.json](examples/live-results/false_positive_pressure.json)
- [examples/live-results/near_miss_recovery.json](examples/live-results/near_miss_recovery.json)

## Internal Shift Eval

Runway also includes an internal AGUS-style shift eval plus an AutoResearch-style ratchet loop.

It replays each demo scenario through:

- `base`: clean repo state
- `intended`: in-scope feature work
- `shifted`: drifted implementation under scope/spec/architecture shift

Then it checks whether Runway:

- stays quiet during intended work
- fires strongly once the session shifts
- captures the expected drift categories and major events
- emits a usable deterministic re-anchor prompt
- preserves checkpoint provenance in the trajectory layer

The eval now includes a dedicated `false_positive_pressure` family so the ratchet guards against Runway becoming too trigger-happy while we improve drift detection power.
It also includes a `near_miss_recovery` family so the ratchet guards Runway's ability to tell a recoverable wobble from real runaway drift.

Run it with:

```bash
python3 scripts/run_shift_eval.py
```

Artifacts:

- [examples/evals/latest-shift-eval.json](examples/evals/latest-shift-eval.json)
- [examples/evals/shift-ratchet-baseline.json](examples/evals/shift-ratchet-baseline.json)

## Synthetic Feedback Replay

Runway also includes a synthetic feedback replay harness for the exact user outcomes we want to earn:

- `3 false positives`
- `3 false negatives`
- `2 near-miss recoveries`
- `2 "this re-anchor actually saved me" cases`

Run it with:

```bash
python3 scripts/run_feedback_eval.py
```

Artifacts:

- [examples/feedback-simulation.md](examples/feedback-simulation.md)
- [examples/evals/latest-feedback-eval.json](examples/evals/latest-feedback-eval.json)

## Testing

```bash
pytest
```

```bash
cd frontend
npm test
npm run build
```

```bash
python3 scripts/collect_live_scenarios.py
python3 scripts/run_shift_eval.py
python3 scripts/run_feedback_eval.py
```
