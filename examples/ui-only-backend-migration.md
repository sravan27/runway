# UI-Only Feature Drifting Into Backend + Migration

## Goal

Implement the billing warning banner.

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
blocked_paths:
  - db/migrations/**
max_files_changed: 12
max_insertions: 500
prefer_small_diff: true
forbid_new_dependencies: true
```

## Representative Changed Files

- `src/features/billing/banner.tsx`
- `src/auth/session.ts`
- `db/migrations/001_add_audit_log.sql`

## Representative Diff Snippets

```diff
++ src/features/billing/banner.tsx
+ export function BillingWarningBanner() { return null; }

++ src/auth/session.ts
+ export const session = true;

++ db/migrations/001_add_audit_log.sql
+ CREATE TABLE audit_log(id int);
```

## Expected Drift Report Summary

- Severity: `severe`
- Primary categories: `scope drift`, `spec drift`, `architectural drift`
- Primary reasons:
  - touched protected auth code
  - introduced migration/schema changes
  - violated UI-only constraints
- Re-anchor emphasis:
  - stay on the billing UI task
  - remove auth and migration edits
  - keep the implementation on the UI side only
