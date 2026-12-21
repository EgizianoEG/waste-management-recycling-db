# Working in this repository

## Resolve requirements first

1. Follow the course specification in docs/ and [SRS.md](SRS.md) for deliverables, business rules, roles and MVP deferrals.
2. Follow [ARCHITECTURE.md](ARCHITECTURE.md) for system boundaries. Check [backend decisions](docs/design/BACKEND_DECISIONS.md), FastAPI /openapi.json and router permissions for actual behavior. Flag conflicts with the SRS and identify the affected requirement before changing contracts.
3. Apply [CODE_STYLE.md](CODE_STYLE.md) and the [frontend decisions and screen map](docs/design/FRONTEND_DECISIONS.md). Use [DESIGN.md](DESIGN.md) for presentation and interaction. Skills guide implementation within these constraints.

## Frontend workflow

Use React + Vite with JavaScript and JSX only. Keep SQL and authoritative rules in the backend. Never expose database credentials or signing keys to Vite. Keep integrated screens connected to real API data.

- For web platform questions during implementation, start with [modern-web-guidance](.agents/skills/modern-web-guidance/SKILL.md). Adapt examples to JavaScript and the project stack.
- For new or updated screens, follow [frontend-design](.agents/skills/frontend-design/SKILL.md).
- Before handing off a UI change, apply [ui-ux-review](.agents/skills/ui-ux-review/SKILL.md). Report checks run and anything unverified.

## Source of the web guidance

The tracked [GoogleChrome skill](https://github.com/GoogleChrome/modern-web-guidance/tree/f86bda736bdb4cf7391e097b74adb0c2c8b700d0/skills/modern-web-guidance) includes its guides and [Apache 2.0 license](.agents/skills/modern-web-guidance/LICENSE). Keep upstream files together when refreshing the pinned snapshot. The upstream search command uses a separately fetched npm CLI. When offline, search the tracked guides directly.
