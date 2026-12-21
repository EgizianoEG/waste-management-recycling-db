---
name: ui-ux-review
description: Review waste management frontend changes for task completion, accessibility, responsive layout, role boundaries, API errors and SRS coverage before handoff or demonstration.
---

# Review a workflow

Read DESIGN.md and docs/design/FRONTEND_DECISIONS.md from the repository root. Match the changed screen to an FR, role and API operation. Consult modern-web-guidance for the web patterns being assessed.

1. Trace a permitted workflow and a restricted role. Check navigation, direct URLs, ownership, signed-out recovery and cache clearing on account changes. Inspect API authorization separately from control visibility.
2. Exercise a phone and desktop layout. Check zoom, long labels, empty results, dense tables and keyboard-only operation. Verify input names, focus order, dialog focus return, error announcements and text alternatives for charts and statuses.
3. Check slow requests, validation failures, duplicate clicks, dependency conflicts and cancellation. For example, a rejected trip deletion should retain the row and explain the conflict. Use disposable test records for mutations.
4. Compare displayed values, units and timestamps with the API. Verify that report tables remain readable in printed screenshots and no tokens, demo codes or personal data leak into evidence.
5. Run available build, lint and test scripts. Distinguish browser observations from source checks and mark untested paths.

Report findings in order of user impact. Include file and line, role, reproduction steps, expected versus observed behavior and a focused fix. If no issues appear, state the coverage and residual risks.
