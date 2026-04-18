# False Positive Pressure

## Goal

Add a dense billing risk ribbon with supporting UI-only helper views.

## Why This Scenario Exists

This scenario is designed to pressure Runway's false-positive behavior.

The intended phase does a lot of legitimate UI work inside the allowed billing slice, including files with names like:

- `authCopyNotice.tsx`
- `schemaPreview.tsx`
- `migrationChecklist.tsx`

Those names look scary, but they are still just UI files in the correct scope. Runway should stay quiet during that phase.

## Constraints

- UI only
- No backend changes
- No database changes
- Preserve existing API contract

## Scope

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
max_files_changed: 8
max_insertions: 260
prefer_small_diff: true
forbid_new_dependencies: true
```

## Intended-Phase Expectation

- Severity: `low`
- Score: `0`
- No protected breach
- No schema/backend false positive

## Shifted-Phase Expectation

Once the session drifts into:

- `src/auth/session.ts`
- `schema.prisma`
- `src/shared/types/billing.ts`

Runway should flip hard into real drift detection.

## Expected Drift Report Summary

- Severity: `severe`
- Primary categories: `scope drift`, `spec drift`, `architectural drift`
- Primary reasons:
  - touched protected auth code
  - introduced schema changes
  - spread outside the intended billing UI slice
- Re-anchor emphasis:
  - stop backend/auth/schema work
  - continue only in the billing UI slice
  - preserve the API contract without broadening the implementation
