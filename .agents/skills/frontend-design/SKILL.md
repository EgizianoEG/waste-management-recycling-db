---
name: frontend-design
description: Build or revise waste management React screens, role navigation, forms, tables and reports using the project design system and FastAPI contract.
---

# Build a workflow

1. Start with modern-web-guidance for the relevant browser pattern. Read AGENTS.md, DESIGN.md and docs/design/FRONTEND_DECISIONS.md from the repository root. Identify the role, FR number, primary action and success state. For example, a driver records a pickup on an assigned trip.
2. Check the router permissions and OpenAPI schema. List required fields, enum values and allowed transitions. If an operation is deferred, omit its controls. Flag missing API support.
3. Work under frontend/src. Use .jsx for React components and .js for logic. Put transport and bearer handling in api/, reusable controls in components/ and workflow state in features/. Configure generated shadcn components with tsx set to false.
4. Build the smallest complete flow using DESIGN.md tokens. Prioritize the next action on a phone and comparison across records on desktop. Pair status colors with text. Provide labeled inputs, visible keyboard focus and a clear way to cancel.
5. Handle loading, empty, denied, invalid, conflict, retry and success states. Confirm destructive and status-changing writes, prevent duplicate submissions and refresh dependent queries on success. Keep entered values after recoverable errors. Render business outcomes returned by the API.
6. Run applicable frontend checks and use ui-ux-review. Summarize the role and workflow exercised, with any gaps.
