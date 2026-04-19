# Feedback Simulation

Runway now includes a synthetic feedback replay harness for the exact kinds of user reports we care about most:

- `3 false positives`
- `3 false negatives`
- `2 near-miss recoveries`
- `2 "this re-anchor actually saved me" cases`

The point is not to turn Runway into a benchmark product.

The point is to pressure-test the product against the moments that determine whether developers trust it:

- does it stay quiet during legitimate in-scope work?
- does it still catch hidden drift that looks superficially safe?
- can it tell a recoverable wobble from runaway drift?
- does the re-anchor prompt actually point back to a safe route?

Run it with:

```bash
python3 scripts/run_feedback_eval.py
```

The latest replay artifact is written to:

- [examples/evals/latest-feedback-eval.json](evals/latest-feedback-eval.json)
