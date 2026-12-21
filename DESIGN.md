# Frontend design system

This document defines the visual and interaction design of the Waste Management & Recycling System. Follow [SRS.md](SRS.md), [ARCHITECTURE.md](ARCHITECTURE.md), [CODE_STYLE.md](CODE_STYLE.md) and the backend OpenAPI contract for business rules, scope and implementation conventions. See [backend decisions](docs/design/BACKEND_DECISIONS.md) for the accepted MVP boundaries.

## 1. Visual direction

Build a contemporary municipal operations workspace with a restrained environmental identity. Prioritize rapid scanning, accurate data entry and understandable status changes. Screens should be clean enough for the academic demonstration and legible in printed screenshots.

- Use a light theme for the MVP, with white surfaces on a cool off-white background.
- Prefer compact tables and purposeful metric cards. Reserve charts for meaningful comparisons and trends supported by the API.
- Use a consistent outline icon set (Lucide React) and pair unfamiliar or consequential actions with visible text.
- Keep decorative artwork, gradients, animation and background effects out of operational screens.

### Color tokens

Define these semantic tokens centrally as CSS custom properties and map shared component styles to them.

| Token | Value | Usage |
| --- | --- | --- |
| `--primary` | `#166534` | Principal actions, selected navigation |
| `--primary-hover` | `#14532D` | Hovered principal actions |
| `--accent` | `#0F766E` | Secondary emphasis and relevant data series |
| `--background` | `#F8FAFC` | Application canvas |
| `--surface` | `#FFFFFF` | Panels, menus and form surfaces |
| `--foreground` | `#0F172A` | Primary text |
| `--muted-foreground` | `#475569` | Secondary labels and metadata |
| `--border` | `#CBD5E1` | Dividers and panel boundaries |
| `--input-border` | `#64748B` | Visible editable control boundaries |
| `--focus` | `#0F766E` | Keyboard focus ring |

Use white text on primary and accent buttons. Use the following badge text and background pairs.

| Semantic state | Text | Background | Example labels |
| --- | --- | --- | --- |
| Positive | `#166534` | `#DCFCE7` | Active, Collected, Resolved |
| Informational | `#1E40AF` | `#DBEAFE` | Scheduled, Assigned, In progress |
| Warning | `#92400E` | `#FEF3C7` | Alert full, Maintenance, On hold |
| Danger | `#991B1B` | `#FEE2E2` | Overflowing, Missed, P1 urgent |
| Neutral | `#334155` | `#E2E8F0` | Offline, Retired, Closed |

Map backend status codes to readable labels while preserving their exact values in requests. Badges, charts and validation feedback must communicate meaning with text or symbols as well as color.

### Typography, spacing and surfaces

- Use Inter with a system sans-serif fallback. Bundle the font locally if available and allow the fallback to work offline.
- Page title 24 to 28 px, section heading 18 px, body 14 to 16 px, supporting metadata 12 to 13 px. Inputs are at least 16 px on mobile. Use a 1.5 body line height and tabular numerals for operational data.
- Use a 4 px spacing scale (4, 8, 12, 16, 24, 32). Default panel padding is 16 to 24 px and control spacing is 12 to 16 px.
- Keep radii modest (6 px on controls, 8 to 12 px on panels). Use borders for most surfaces and a light shadow on floating menus and dialogs.
- Use reduced-motion preferences for transitions. Preserve full function with motion disabled.

## 2. Responsive layout

| Viewport | Layout |
| --- | --- |
| Desktop (1024 px and above) | 240 to 260 px collapsible sidebar, contextual header and flexible main workspace. KPI cards typically form a 2 to 4 column grid. |
| Tablet (768 to 1023 px) | Collapsed navigation or drawer. Two-column summaries and full-width forms where appropriate. |
| Mobile (below 768 px) | Header with accessible navigation trigger, single-column content and stacked controls. Use action-oriented lists for driver stops and citizen requests. |

The main workspace starts with the page title, essential context and its primary action, followed by filters, results and supporting detail. Keep long table overflow inside its own scroll region. Maintain visible key identifiers, statuses and row actions when adapting to narrow screens. Do not hide necessary data solely to fit a breakpoint.

Driver and citizen journeys must work at 320 px CSS viewport width. Touch controls should target at least 44 by 44 px in those journeys. Support zoom without clipping important content or actions.

## 3. Role-specific workspaces

Use the authenticated role from `GET /auth/me` and permitted endpoints to determine navigation, page access and actions. The backend remains authoritative for permissions and object-level access.

| Role | Landing view | Primary workflow |
| --- | --- | --- |
| `APP_ADMIN` | Operations overview | Reference data, bins, fleet, routes, trips, recycling, requests, reports and read-only audit trail |
| `APP_DISPATCHER` | Operations overview | Monitor bin alerts and fleet, manage route stops and trips, assign requests, trigger offline-bin and SLA checks |
| `APP_DRIVER` | Assigned trips and stops | View ordered stops, update allowed trip status and record pickup outcomes |
| `APP_INSPECTOR` | Incoming recycling trips | Record intake inspection, manage batches, add output records and view recycling KPIs |
| `APP_ANALYST` | KPI dashboard | Zone and recycling KPIs, report catalog and ten read-only analytical report results |
| `APP_CITIZEN` | Public collection schedules and own requests | Register, sign in, request and verify OTP, submit and track own requests |

The UI should expose only actions supported for the current role. Unsupported operations and explicitly deferred CRUD (fuel logs, maintenance orders, staff onboarding, schedule writes) are outside the current release. Never represent an unsupported action as completed.

For all authenticated roles, provide account details, sign-out and standalone OTP access in an appropriate account or security screen. Use a simple identity screen for login and citizen registration. A public schedule screen can work without sign-in. The backend's OTP challenge is independent of the login flow. Surface development-only `demo_otp` with a clearly marked development label only when supplied by the backend in development.

## 4. Shared component patterns

| Component | Required behavior |
| --- | --- |
| App shell | Visible current role, active navigation, accessible navigation drawer, sign-out |
| List / data table | Descriptive column headers, filter labels, server pagination where provided, row count, row actions, loading and empty states |
| Forms | Persistent labels, appropriate native controls, required-field hints, units, nearby field errors and clear cancel/save actions |
| Status badge | Human-readable label and semantic color; retain the backend enum in application state |
| KPI card | Value with unit, metric name, relevant period or scope if supplied, explicit unavailable state for missing values |
| Chart | Descriptive title, readable axes and unit, labeled series and equivalent accessible table or summary |
| Detail view | Readable identifiers, grouped information and timelines for available historical records |
| Confirmation dialog | Name the record, action and consequence. Confirm and cancel controls, initial focus on safe action, return focus to trigger |
| Alert / toast | Explain the result and next step. Keep actionable errors visible near their origin |

Use React + Vite with JavaScript (`.js` / `.jsx`). Reuse shared components and central tokens. Use Tailwind CSS and accessible shadcn/ui primitives where appropriate, configuring components for JavaScript. Use React Router for navigation, TanStack Query for server state, React Hook Form with Zod for form validation and Recharts for supported metrics. Keep HTTP requests centralized in `frontend/src/api/`.

## 5. Workflow rules

- **Bins:** Show current fill percentage with a readable value as well as a progress bar, status and last reading time. Use the API result after recording a reading or pickup, including maintenance precedence, fill resets and offline flags. Avoid client-side status simulation.
- **Fleet and collection:** Present route stops in their server-defined order. Filter compatible choices where data is available and surface the backend's eligibility and conflict checks. Confirm status changes and clearly explain deletion restrictions. Wrap `plate_number` values in `<bdi>` (or `dir="auto"`) so Arabic pipe-separated plates (e.g. `س ر ف | 1482`) render cleanly inside LTR tables and badges.
- **Driver pickups:** Keep the active trip, next stop and outcome actions prominent. For exception outcomes, present the required reason and proof photo URL fields. Keep input intact on a failed request. Refresh pickup and trip state after success.
- **Recycling:** Display weights in kg and contamination/rates as percentages. Group intake decision, batch status and output quantities logically. Display calculated and enforced outcomes from the API, including rejection decisions and output limits.
- **Citizen services:** Offer clear category choices and a concise request form. Display assigned priority and SLA due time after submission. Keep dispatcher override available only where permitted. Use historical status entries for the request timeline.
- **Reports:** Show both KPI summaries and tabular report results from the report catalog API. Display each report's identifier, title, row count and returned columns. Provide an empty result state and readable values for decimal strings and nulls. Use charts when the returned measures support them. Keep tabular output available for academic screenshots.
- **Deletion:** Label soft deletion and hard deletion accurately according to the endpoint semantics. Confirm permanent removal of compatibility links, route stops and eligible unreferenced scheduled trips. Explain conflicts using the API error, preserve historical records and refresh affected queries after success.

## 6. Interaction and accessibility

Target WCAG 2.2 AA for implemented MVP journeys. Use semantic landmarks, buttons, links, forms and tables, a logical heading hierarchy, keyboard-accessible interactions, visible focus indicators and meaningful accessible names. Maintain at least 4.5:1 contrast for normal text and 3:1 for large text and essential interactive boundaries. Verify actual combinations during review.

- **Loading:** Display stable skeletons or progress text, keep layout stable and prevent duplicate mutations while pending.
- **Empty:** Explain why no results are shown. Offer a relevant next action if permitted, such as clearing filters or creating the first record.
- **Error:** Show a meaningful retry action for recoverable reads. Map validation errors to fields, retain entered values and show a form-level error if necessary.
- **Authentication:** Handle expired or invalid credentials and lockout feedback. Clear authentication and cached role-specific data on sign-out or account changes.
- **Success:** Confirm completed mutations and refresh related server state. Never show success before the server confirms the mutation.
- **Keyboard and screen readers:** Preserve focus order, label controls, announce important asynchronous results, and implement proper dialog focus behavior and Escape handling.

Use the current OpenAPI schemas to build requests and render errors. Handle validation (`422`), unauthorized (`401`), forbidden (`403`), missing (`404`), conflicts (`409`) and lockout (`423`) according to the API response. Format dates and times consistently with an explicit timezone where operationally significant. Preserve declared units and distinguish zero from unavailable data.

## 7. MVP quality gate

Before handoff, verify the following against the running API and seeded accounts.

- Each of the six roles reaches a permitted landing page and unauthorized navigation is blocked.
- Representative create, read, update and eligible hard-delete operations work against real server data.
- Login, citizen registration, OTP verification, role switching, sign-out and error states work.
- Bin alerts, pickup exceptions, processing results, request history, KPIs and all ten analytical reports display returned data accurately.
- Tables and forms remain usable on desktop and mobile with keyboard navigation, zoom and touch.
- Dialogs, status badges and charts meet the accessibility conventions above.
- The page headings, units, important results and relevant record identifiers are legible in screenshots for the academic report.

## 8. Prototype references

These mockups use sample data to illustrate how three roles interact with bin B-104. Use the [screen and role matrix](docs/design/FRONTEND_DECISIONS.md) for API permissions.

### Dispatcher overview

![Desktop dashboard showing bin alerts and open requests by priority](docs/design/prototypes/dispatcher.png)

### Mobile workflows

The citizen role cannot list bins. Replace the illustrated dropdown with an optional numeric bin ID field or omit it.

| Driver records a pickup | Citizen reports an overflowing bin |
| --- | --- |
| <img src="docs/design/prototypes/driver.png" width="320" alt="Record pickup with outcome, fill percentage and weight"> | <img src="docs/design/prototypes/citizen.png" width="320" alt="New service request with category, zone and optional details"> |
