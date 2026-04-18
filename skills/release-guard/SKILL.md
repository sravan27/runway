---
name: runway-release-guard
description: Verify that changes preserve Runway's wedge, canonical scoring, and demo quality before commit or publish.
---

When using this skill:
- Confirm canonical rule-based scoring still drives severity.
- Confirm semantic mode is clearly advisory.
- Confirm CLI still works.
- Confirm API/frontend still match backend models.
- Confirm tests and build commands are green.
- Flag anything that broadens the product away from live drift monitoring.

Output:
- concise go/no-go assessment
- specific regressions or risks
- exact final fixes before commit/publish
