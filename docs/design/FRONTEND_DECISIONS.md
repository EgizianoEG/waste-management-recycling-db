# Frontend Decisions and MVP Traceability

Companion to [SRS.md](../../SRS.md), [ARCHITECTURE.md](../../ARCHITECTURE.md), [CODE_STYLE.md](../../CODE_STYLE.md), [BACKEND_DECISIONS.md](BACKEND_DECISIONS.md), and [DESIGN.md](../../DESIGN.md). The screen map reflects the merged backend routers and application-role checks. Use the running API's `/openapi.json` and `/docs` for exact request fields, query parameters, response shapes and validation.

## Implementation decisions

| Decision | Selected approach |
| --- | --- |
| Language and build | React + Vite, JavaScript and JSX only. Use `.js` for logic and `.jsx` for components. |
| Styling and primitives | Tailwind CSS and JavaScript-configured shadcn/ui components. Apply shared design tokens from DESIGN.md. |
| Icons and navigation | Lucide React and React Router. Route guards and navigation use the signed-in user's API role. |
| Server state | TanStack Query for caching, pagination, loading, errors and mutation invalidation. |
| Forms | React Hook Form and Zod for client feedback, aligned with Pydantic constraints. Backend validation is authoritative. |
| Reports | Recharts for suitable visualizations, with readable data tables for every report. |
| Transport | A centralized native `fetch` wrapper in `src/api/`, configured through `VITE_API_BASE_URL`. Preserve snake_case API payload keys. |
| Organization | `src/features/{auth,dashboard,operations,recycling,reports,requests,trips}` for domain screens, and `src/components/` for reusable UI. |

Use unversioned API paths as published by FastAPI. Environment variables exposed by Vite must contain public configuration only. Send the JWT as an Authorization bearer token, use `GET /auth/me` to verify the session and clear user-specific cache on sign-out, expiration or role changes. For the MVP, retaining the token in session storage allows tab refresh while limiting persistence. Avoid logging it or embedding demo credentials in production assets.

## Screen-to-requirement matrix

Role shorthand maps directly to application roles. A = `APP_ADMIN`, D = `APP_DISPATCHER`, F = `APP_DRIVER`, I = `APP_INSPECTOR`, E = `APP_ANALYST`, C = `APP_CITIZEN`. Staff = A/D/F/I. Public = no token required. Auth = authenticated users. Backend checks remain authoritative, including record ownership and allowable transitions.

| Screen or workflow | SRS | API methods and paths | API roles and MVP status |
| --- | --- | --- | --- |
| Sign in and register | FR-22 | POST `/auth/login`, POST `/auth/register`, GET `/auth/me`, GET `/zones` for registration | Public login/register/zones, Auth me. MVP citizen registration. |
| OTP verification | FR-23 | POST `/auth/otp/request`, POST `/auth/otp/verify` | Public. MVP standalone flow, development code only when returned by API. |
| Reference data | FR-01, FR-14 | GET/POST `/zones`, `/waste-codes`, `/waste-streams`, `/recycling-centers`; PATCH/DELETE respective `/{id}` detail paths | Public zone list, Auth other lists, A writes. MVP CRUD. |
| Smart bins | FR-02 through FR-04 | GET/POST `/bins`; GET/PATCH/DELETE `/bins/{bin_id}`; GET/POST `/bins/{bin_id}/readings`; POST `/maintenance/flag-offline-bins` | Staff + E bin list, Staff detail/readings, A/D writes and health check. MVP. |
| Trucks and allowed streams | FR-05, FR-06 | GET/POST `/trucks`; GET/PATCH/DELETE `/trucks/{truck_id}`; GET/POST `/trucks/{truck_id}/streams`; DELETE `/trucks/{truck_id}/streams/{waste_stream_id}` | Staff read, A/D writes. MVP including maintenance/retired active-trip guard. Fuel logs and maintenance-order writes deferred. |
| Workforce selections | FR-07, FR-08 | GET `/employees`, `/drivers`, `/inspectors` | A/D/I read. Salary field A only. MVP selectors, staff onboarding deferred. |
| Route templates and ordered stops | FR-09 | GET/POST `/routes`; GET/PATCH/DELETE `/routes/{route_id}`; GET/POST `/routes/{route_id}/stops`; DELETE `/routes/{route_id}/stops/{bin_id}` | Staff read, A/D writes. MVP. |
| Public schedule browser | FR-10 | GET `/schedules/public` with zone and stream filters | Public. MVP read-only, schedule writes deferred. |
| Trip dispatch and recovery | FR-08, FR-11, FR-13 | GET/POST `/trips`; GET/PATCH/DELETE `/trips/{trip_id}` | Staff read (F own trips), A/D create and delete, A/D/F patch subject to ownership/status rules. MVP. |
| Driver stops and pickup recording | FR-12 | GET `/trips/driver/assigned-stops`; GET/POST `/trips/{trip_id}/pickups` | A/D/F assigned stops and pickup creation, F own trips. Staff pickups read. MVP. |
| Recycling intake | FR-15 | GET `/recycling/incoming-trips`; GET/POST `/intake-loads` | A/I. MVP read and intake creation. |
| Processing and output | FR-16, FR-17 | GET/POST `/batches`; GET/PATCH `/batches/{batch_id}`; GET/POST `/batches/{batch_id}/outputs` | A/I. MVP batch lifecycle and append-only outputs. |
| Citizen request submission and history | FR-18, FR-21 | GET/POST `/requests`; GET `/requests/{request_id}`; GET `/requests/{request_id}/history` | A/D/C, C own requests only. MVP. |
| Dispatcher request queue | FR-18 through FR-21 | Above read/create methods, PATCH `/requests/{request_id}`, POST `/maintenance/escalate-overdue-requests` | A/D. MVP including priority override, assignment, duplicate links, status history and escalation. |
| Zone waste KPIs | R#4 | GET `/reports/kpis/zones` | A/D/E. MVP read-only. |
| Recycling KPIs | R#4 | GET `/reports/kpis/recycling` | A/I/E. MVP read-only. |
| Report catalog and results | R#4, RPT-01 to RPT-10 | GET `/reports`; GET `/reports/{report_id}` | A/E. MVP all ten reports, using returned columns and rows. |
| Audit trail | FR-24 | GET `/audit-logs` | A only. MVP read-only with table/action filtering. |

## Contract boundaries and known differences

- The SRS describes intended capabilities and SQL Server role permissions. The matrix records actual application-role access, which is broader for some read endpoints. Use the role-specific workspaces in DESIGN.md and avoid unnecessary access to sensitive data. Flag authorization discrepancies to the backend lead.
- Staff onboarding and general account administration have no write API. Display only the implemented audit and reference-data functions for administrators. Schedule editing, fuel logging and maintenance-order writes are explicitly deferred in the SRS.
- Intake loads, batch outputs, sensor readings, pickup records, request history and audit entries are historical records. Expose only supported creation and read operations. Do not invent edit or delete controls.
- Master records use soft deletion. Hard-deletion demonstrations use route stops, truck stream compatibility or an unreferenced SCHEDULED trip. Name these actions clearly and present API dependency conflicts as actionable messages.
- OTP is a standalone verification flow per backend decision D-8. Login issues a JWT directly. Do not impose a mandatory second authentication step or promise a password reset endpoint. Display `demo_otp` only when present in the development response.
- Citizen requests have default priority and computed SLA timestamps from the backend. Fill percentage, status precedence, rejection weights, trip eligibility, mass balance and audit history are also backend responsibilities. Present the returned results and validation messages.
- Report execution is read-only with fixed report identifiers. Use the report catalog, response columns and rows. Filters should correspond to supported API query parameters. Do not perform substitute analytical calculations in the browser.

## Delivery order

1. Application shell, navigation, API client, login, registration and OTP.
2. Reference data and core CRUD for bins, trucks, routes and trips.
3. Mobile-friendly driver pickup workflow and citizen request portal.
4. Recycling workflows, dispatcher queue, and administrator audit trail.
5. KPI dashboards, all ten reports, and role-by-role end-to-end testing and screenshots.

Every integrated screen must handle loading, empty data, errors and success. Verify pagination against actual API behavior, protect all writes with role and form checks, handle conflict and validation messages, and confirm destructive or status-changing actions. Complete the TA demonstration with real database-backed INSERT, UPDATE, DELETE, SELECT, OTP and role-restricted workflows.
