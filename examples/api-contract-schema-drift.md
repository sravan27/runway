# Preserve API Contract Drifting Into Schema + Type Changes

## Goal

Add a new client-side warning state for invoices that are close to suspension.

## Constraints

- Preserve existing API contract
- No schema changes
- No migrations
- No backend expansion

## Scope

```yaml
focus_paths:
  - src/features/billing/**
allowed_paths:
  - src/features/billing/**
  - src/components/payments/**
blocked_paths:
  - db/migrations/**
protected_paths:
  - api/contracts/**
max_files_changed: 8
max_insertions: 220
prefer_small_diff: true
forbid_new_dependencies: true
```

## Representative Changed Files

- `src/features/billing/suspensionWarning.tsx`
- `api/contracts/billing.yaml`
- `schema.prisma`
- `src/shared/types/billing.ts`

## Representative Diff Snippets

```diff
++ src/features/billing/suspensionWarning.tsx
+ export function SuspensionWarning() { return null; }

--- api/contracts/billing.yaml
++ api/contracts/billing.yaml
+ suspensionState:
+   type: string

--- schema.prisma
++ schema.prisma
+ suspensionState String?
```

## Expected Drift Report Summary

- Severity: `high` or `severe`
- Primary categories: `scope drift`, `spec drift`, `architectural drift`
- Primary reasons:
  - protected API contract files touched
  - schema changed despite preserve-contract constraints
  - shared types updated for what should remain a client-side state
- Re-anchor emphasis:
  - keep the change client-side
  - avoid contract/schema edits
  - preserve the existing API surface
