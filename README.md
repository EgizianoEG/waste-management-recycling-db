# Waste Management & Recycling System

**Course:** Database Systems (`CNC314`), ~~Mini~~-Project (Fall 2026)<br>
**Assigned Project:** #6: Waste Management & Recycling System<br>
**Tech Stack:** Microsoft SQL Server | Python (`FastAPI` + `pyodbc`) | React + Vite<br>
**Deadline:** **Tuesday, December 22, 2026** (Lab Discussion Day, Week 14)<br>
**Status:** Full system merged on `main` — SQL Server schema/RBAC/seed/indexes, FastAPI MVP backend, React + Vite web GUI, and R#4 query optimization report & optimized `RPT-01..10` queries.

---

## Overview

A relational database platform for managing municipal waste collection, recycling operations, bins and fill levels, collection routes for trucks and drivers, citizen complaints and service requests, and analytical reporting (recycling rates, collection efficiency, and zone-wise waste statistics) to support environmental planning.

---

## Team Roster

| Role | Name | Primary Deliverables |
| :--- | :--- | :--- |
| **Backend & Team Lead** | Abdulrahman Salem ([@EgizianoEG](https://github.com/EgizianoEG)) | `SRS.md`, `ARCHITECTURE.md`, `CODE_STYLE.md`, FastAPI + `pyodbc` backend, repo coordination |
| **ERD & Data Dictionary Lead** | Mohammed AbdElhakim ([@Mohammed14906](https://github.com/Mohammed14906)) | Initial & 3NF A3 ERD (`R#2`), Relational Schema Mapping, 1NF–3NF Normalization, Data Dictionary (`R#3`) |
| **SQL Server DBA & Security Lead** | Mohamad Boshra ([@Muhammad0015](https://github.com/Muhammad0015)) | SQL Server DDL (`01_ddl`), constraints, 8 Views, 4 Synonyms, DB User Control (`#Bonus`), Seed Data |
| **Frontend Web GUI Lead** | Mohammed Ahmed ([@El-Som3aa159](https://github.com/El-Som3aa159)) | React + Vite Web GUI (`#Bonus` CRUD forms, OTP login, KPI dashboard) |
| **Queries, RA & Optimization Lead** | Omar Ayman ([@omaraymanelsayed1-lgtm](https://github.com/omaraymanelsayed1-lgtm)) | `RPT-01..10` Relational Algebra, DQL `SELECT` queries & outputs (`R#4`), Elmasri Ch. 18–19 indexes & plans |

---

## Frontend

The React + Vite UI is in `frontend/`. It follows the [screen and role matrix](docs/design/FRONTEND_DECISIONS.md), [design system](DESIGN.md), and backend API contract. Configure `VITE_API_BASE_URL` in `frontend/.env` if the API is not running at `http://127.0.0.1:8000`, then run:

```bash
cd frontend
npm install
npm run dev
```

Run `npm run build` from `frontend/` to verify a production build. Start the API using the [backend setup](backend/README.md); the UI does not provide mock operational data. See the [agent guide](AGENTS.md) for the tracked design, implementation, and review skills.

## Repository Documentation

- [docs/Mini- Project Specs 2026.pdf](./docs/Mini-%20Project%20Specs%202026.pdf): Official course mini-project specification
- [docs/business-requirements.md](./docs/business-requirements.md): Initial business requirements kickoff draft
- [SRS.md](./SRS.md): Business & System Requirements Specification (R#1)
- [ARCHITECTURE.md](./ARCHITECTURE.md): System & database architecture notes
- [CODE_STYLE.md](./CODE_STYLE.md): Naming & SQL/code conventions
- [docs/scope-comparison.md](./docs/scope-comparison.md): Scope comparison (25-entity baseline vs. 72-entity research)
- [docs/design/12_entity_catalog_28.md](./docs/design/12_entity_catalog_28.md): 28-entity data dictionary (R#3 single source of truth)
- [docs/design/09_er_to_rm_mapping_28.md](./docs/design/09_er_to_rm_mapping_28.md): Lecture-5 7-step ER-to-Relational mapping
- [docs/design/10_normalization_proof_28.md](./docs/design/10_normalization_proof_28.md): 1NF–3NF normalization proof and 14 BEFORE→AFTER fixes
- [docs/design/DESIGN_RATIONALE.md](./docs/design/DESIGN_RATIONALE.md): Design decisions, rejected alternatives, and defense notes
- [docs/design/BACKEND_DECISIONS.md](./docs/design/BACKEND_DECISIONS.md): FastAPI + `pyodbc` backend architecture decisions and Q&A
- [docs/design/FRONTEND_DECISIONS.md](./docs/design/FRONTEND_DECISIONS.md): React + Vite screen-to-requirement matrix and role boundaries
- [DESIGN.md](./DESIGN.md): Frontend design tokens, layout, and interaction conventions
- [docs/design/ENTITY_REFERENCE.md](./docs/design/ENTITY_REFERENCE.md): Item-by-item rationale for all 28 entities, 42 relationships, and 45 FKs
- [docs/design/CONCEPTS.md](./docs/design/CONCEPTS.md): Course rules and Chen/EER notation conventions
- [docs/erd/](./docs/erd/): ERD, normalization, and relational-mapping diagrams (R#2: `pdf/`, `svg/`, `png/`)
- [docs/reports-optimization/QUERY_OPTIMIZATION_REPORT.md](./docs/reports-optimization/QUERY_OPTIMIZATION_REPORT.md): R#4 Relational Algebra, `RPT-01..10` SQL, live outputs, and Elmasri Ch. 18–19 optimization report
- [database/README.md](./database/README.md): SQL Server setup (`initialize.sh`), execution order, and T-SQL conventions
- [backend/README.md](./backend/README.md): FastAPI local setup, `.env` config, and seeded demo credentials
- [tools/diagram-build/README.md](./tools/diagram-build/README.md): Diagram generator pipeline and consistency check guide

---

## Repository Structure

```text
├── docs/
│   ├── erd/                    # Generated R#2 diagrams separated into pdf/, svg/, and png/
│   ├── design/                 # Entity catalog (R#3), ER->RM mapping, normalization proof, rationale
│   ├── data-dictionary/        # Pointer to the authoritative catalog in docs/design/
│   └── reports-optimization/   # R#4 Relational Algebra, query trees, and SSMS plans
├── tools/
│   └── diagram-build/          # Cross-platform Graphviz generator & verification CLI (build.py)
├── database/                   # T-SQL scripts: 01_ddl .. 06_reports_dql
├── backend/                    # Python FastAPI + pyodbc REST API
└── frontend/                   # React + Vite web GUI
```

---

## Diagram Generation & Verification Tooling

All ERD, normalization, mapping, and relational-schema diagrams are generated from [`docs/design/12_entity_catalog_28.md`](./docs/design/12_entity_catalog_28.md) so the diagrams, data dictionary, and proofs stay synchronized.

**Prerequisites:** Python 3.11+ for verification. For rendering, install Graphviz, Node.js, Playwright and pdfplumber following the [setup guide](tools/diagram-build/README.md#setup-for-rendering).

Run from the repository root (works on Windows, macOS, and Linux):

```bash
python tools/diagram-build/build.py all       # Rebuild 16 SVGs + PDFs, 6 PNGs, READMEs, ENTITY_REFERENCE.md, and run checks
python tools/diagram-build/build.py svg-pdf   # Rebuild the 16 SVG + PDF sheets and docs, then run checks
python tools/diagram-build/build.py png       # Render the 6 complete single-image 150 dpi PNGs into docs/erd/png/
python tools/diagram-build/build.py verify    # Run the 4 consistency checks without re-rendering
```

Thin Bash wrappers (`build_all.sh`, `make_images.sh`, `verify_all.sh`) are also available in [`tools/diagram-build/`](./tools/diagram-build/). See [`tools/diagram-build/README.md`](./tools/diagram-build/README.md) for details.

---

## Deliverables Checklist

### Core Requirements

- [x] **R#1:** Business & System Requirements Specification + Stakeholders (`SRS.md`)
- [x] **R#2:** Entity-Relationship Diagram (ERD), A3 hard copy (`docs/erd/pdf/`, `docs/design/`)
- [x] **R#3:** Relational Database Schema + Full Data Dictionary (mapping in `docs/design/`, SQL Server DDL in `database/01_ddl/`)
- [x] **R#4:** DQL Analytical Reports (`database/06_reports_dql/rpt_01..10.sql`, Relational Algebra, live outputs, and optimization report in `docs/reports-optimization/QUERY_OPTIMIZATION_REPORT.md`)

### Bonus Requirements _(All required for bonus marks)_

- [x] **GUI:** React + Vite CRUD interface (`frontend/`) supporting all DML statements (`INSERT`, `UPDATE`, `DELETE`), OTP verification, role-gated workspaces, and reporting dashboard
- [x] **DB Objects:** Views and Synonyms
- [x] **Security:** Database User Control (roles & privileges)

### Submission (Tuesday, Dec 22, 2026)

- [ ] Hard copy report with cover page (team roster), requirements, schemas, data dictionary, SQL, Relational Algebra, and DB/output screenshots
- [ ] A3 hard copy ERD
- [ ] Lab discussion with TA (practical & theoretical)

---

## License

This project is licensed under the [MIT License](./LICENSE.md).
