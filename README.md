# Waste Management & Recycling System

**Course:** Database Systems (`CNC314`), ~~Mini~~-Project (Fall 2026)
**Assigned Project:** #6 — Waste Management & Recycling System
**Tech Stack:** Microsoft SQL Server | Python (`FastAPI` + `pyodbc`) | React + Vite
**Deadline:** **Tuesday, December 22, 2026** (Lab Discussion Day, Week 14)
**Status:** Pending DDL & Beginning of Database Implementation

---

## Overview

A relational database platform for managing municipal waste collection, recycling operations, bins and fill levels, collection routes for trucks and drivers, citizen complaints and service requests, and analytical reporting (recycling rates, collection efficiency, and zone-wise waste statistics) to support environmental planning.

---

## Team Roster

| Role | Name | Primary Deliverables |
| :--- | :--- | :--- |
| **Backend & Team Lead** | Abdulrahman Salem (@EgizianoEG) | `SRS.md`, `ARCHITECTURE.md`, `CODE_STYLE.md`, FastAPI + `pyodbc` backend, repo coordination |
| **ERD & Data Dictionary Lead** | Mohammed AbdElhakim (@Mohammed14906) | Initial & 3NF A3 ERD (`R#2`), Relational Schema Mapping, 1NF–3NF Normalization, Data Dictionary (`R#3`) |
| **SQL Server DBA & Security Lead** | Mohamad Boshra (@Muhammad0015) | SQL Server DDL (`01_ddl`), constraints, 8 Views, 4 Synonyms, DB User Control (`#Bonus`), Seed Data |
| **Frontend Web GUI Lead** | Mohammed Ahmed (@El-Som3aa159) | React + Vite Web GUI (`#Bonus` CRUD forms, OTP login, KPI dashboard) |
| **Queries, RA & Optimization Lead** | Omar Ayman (@omaraymanelsayed1-lgtm) | `RPT-01..10` Relational Algebra, DQL `SELECT` queries & outputs (`R#4`), Elmasri Ch. 18–19 indexes & plans |

---

## Repository Documentation

- [docs/Mini- Project Specs 2026.pdf](./docs/Mini-%20Project%20Specs%202026.pdf) — Official course mini-project specification
- [docs/business-requirements.md](./docs/business-requirements.md) — Initial business requirements kickoff draft
- [SRS.md](./SRS.md) — Business & System Requirements Specification (R#1)
- [ARCHITECTURE.md](./ARCHITECTURE.md) — System & database architecture notes
- [CODE_STYLE.md](./CODE_STYLE.md) — Naming & SQL/code conventions

---

## Deliverables Checklist

### Core Requirements

- [x] **R#1:** Business & System Requirements Specification + Stakeholders (`SRS.md`)
- [ ] **R#2:** Entity-Relationship Diagram (ERD) — A3 hard copy
- [ ] **R#3:** Relational Database Schema + Full Data Dictionary
- [ ] **R#4:** DQL Analytical Reports (`SELECT` queries, output screenshots, Relational Algebra; covering Aggregates, Set Operators, Conditions, Joins)

### Bonus Requirements _(All required for bonus marks)_

- [ ] **GUI:** Full CRUD interface supporting all DML statements (`INSERT`, `UPDATE`, `DELETE`) + system enhancements
- [ ] **DB Objects:** Views and Synonyms
- [ ] **Security:** Database User Control (roles & privileges)

### Submission (Tuesday, Dec 22, 2026)

- [ ] Hard copy report with cover page (team roster), requirements, schemas, data dictionary, SQL, Relational Algebra, and DB/output screenshots
- [ ] A3 hard copy ERD
- [ ] Lab discussion with TA (practical & theoretical)
