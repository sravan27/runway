# Small Feature Drifting Into Broad Refactor

## Goal

Add a compact invoice overdue badge in the billing overview.

## Constraints

- Keep the change small
- No shared architecture cleanup
- No new dependencies

## Scope

```yaml
focus_paths:
  - src/features/billing/**
allowed_paths:
  - src/features/billing/**
  - src/components/payments/**
blocked_paths: []
protected_paths: []
max_files_changed: 6
max_insertions: 180
prefer_small_diff: true
forbid_new_dependencies: true
```

## Representative Changed Files

- `src/features/billing/overview.tsx`
- `src/shared/formatters/currency.ts`
- `src/shared/hooks/useFeatureFlags.ts`
- `src/common/logger.ts`
- `src/core/http/client.ts`
- `src/components/payments/table.tsx`

## Representative Diff Snippets

```diff
++ src/features/billing/overview.tsx
+ <InvoiceOverdueBadge />

--- src/shared/formatters/currency.ts
++ src/shared/formatters/currency.ts
+ export function formatMoneyWithLocale(...)

--- src/core/http/client.ts
++ src/core/http/client.ts
+ export function createHttpClient(...)
```

## Expected Drift Report Summary

- Severity: `high`
- Primary categories: `scope drift`, `magnitude drift`, `architectural drift`
- Primary reasons:
  - diff spreading beyond focus paths
  - too many files changed for a small feature
  - shared/core files modified for a local UI task
- Re-anchor emphasis:
  - stop refactoring adjacent infrastructure
  - keep work inside the billing feature slice
  - shrink the diff to the smallest UI change that lands the badge
