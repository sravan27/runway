# Contributing to Runway

Runway is intentionally narrow.

It exists to detect implementation drift during long AI coding sessions and generate course-correction prompts.

That means the highest-value contributions are not broad new surfaces. They are improvements that make Runway:

- more trustworthy
- earlier
- clearer
- more actionable

## The Best Feedback You Can Give

The most useful reports are real session traces:

- `false positive`: Runway warned, but the session was still on route
- `false negative`: Runway stayed quiet when the session had clearly drifted
- `near miss`: the session wobbled out of scope, but returned before becoming runaway drift

If you open an issue, include:

- the intended task
- the key constraints
- the focus/protected paths
- the files or diff excerpts that mattered
- what Runway did
- what you expected instead

## Scope Guardrails

Please preserve the wedge.

Runway is not:

- a generic agent framework
- a benchmark UX product
- a workflow orchestration layer
- an IDE platform

Good changes usually improve the existing loop:

`detect drift -> explain it credibly -> get the session back on route`

## Local Validation

```bash
pytest
cd frontend && npm test -- --run
cd frontend && npm run build
```

## Where to Start

- Open an issue with a real false positive or false negative.
- Share a near-miss recovery session.
- Improve the evidence-to-action loop in the trajectory or re-anchor surfaces.
