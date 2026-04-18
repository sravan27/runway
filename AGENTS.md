# Runway Agent Instructions

Runway is a live drift detection and course-correction product for long AI coding sessions.

Product wedge
- Preserve canonical rule-based scoring as the source of truth.
- Semantic review is advisory only.
- Do not turn Runway into a generic AI platform, spec framework, benchmark UX, or agent orchestration tool.
- The trajectory panel and re-anchor flow are the signature surfaces.

UI direction
- High-trust, premium, restrained, non-generic.
- No chatbot UX.
- No neon AI visuals.
- Fewer panels, stronger hierarchy, more negative space.
- Trajectory and re-anchor are the emotional center.

Engineering rules
- Reuse existing logic before adding abstractions.
- Do not break the CLI while improving API/frontend.
- Prefer subtraction over addition.
- Optimize for a 45-second demo.
- Keep backend local-first.

Run/test commands
- pytest
- cd frontend && npm test -- --run
- cd frontend && npm run build

Definition of done
- Canonical rule score still drives severity.
- API and frontend match backend models.
- UI is clearer, not broader.
- Tests/build stay green.

Always use the OpenAI developer documentation MCP server if you need to work with the OpenAI API, ChatGPT Apps SDK, Codex, or MCP configuration without me having to explicitly ask.
