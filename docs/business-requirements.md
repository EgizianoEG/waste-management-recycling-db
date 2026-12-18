# Business & System Requirements Specification (Initial Draft)

> **Status:** Baseline Complete (R#1 & R#2 Complete; R#3 DDL Pending)  
> **Project:** #6: Waste Management & Recycling System  
> **Course:** CNC314 Database Systems Course; Mini-Project (Fall 2026)  
> **Source Specification:** [Mini- Project Specs 2026.pdf](./Mini-%20Project%20Specs%202026.pdf)

---

## 1. Document Purpose

This document is the initial business requirements baseline for the **Waste Management & Recycling System**. It is a clean, structured rewrite of the official project specification and deliverable requirements from the course brief. It serves as the starting point for system analysis (R#1) and will remain the living reference document through ERD modeling, relational schema design, SQL implementation, reporting, and GUI development.

---

## 2. Project Metadata & Team Roster

Per course instructions, the group must consist of **5 students** (no more, no less) from the **same section and same lab**. A printed cover page with this table is required on discussion day (**Week 14**).

---

## 3. System Overview

The **Waste Management & Recycling System** is a centralized database-driven platform for managing:

- Waste collection operations
- Recycling center operations
- Waste bins and their fill levels
- Collection routes, trucks, and drivers
- Citizen complaints and service requests
- Analytical reporting for environmental planning

---

## 4. Core Business Requirements (Baseline Scope)

Each requirement below is extracted directly from the official project description as the initial functional scope:

| ID | Domain | Requirement Description |
| :--- | :--- | :--- |
| **BR-01** | Zone-Based Collection Scheduling | Schedule waste collection operations organized by geographic zone. |
| **BR-02** | Bin Management & Fill-Level Tracking | Manage waste bins and track their fill levels across zones. |
| **BR-03** | Fleet & Route Optimization | Manage trucks and drivers, and optimize waste collection routes assigned to them. |
| **BR-04** | Recycling Center Operations | Record recycling center waste intake and material processing activities. |
| **BR-05** | Citizen Reports & Requests | Receive, record, and handle citizen complaints and waste-related service requests. |
| **BR-06** | Operational & Environmental Reporting | Generate analytical reports on **recycling rates**, **collection efficiency**, and **zone-wise waste statistics** to support environmental planning. |

---

## 5. Stakeholders & Initial Requirements

Per **R#1**, stakeholders and their high-level needs are identified below based on the roles stated or directly implied in the project description (to be refined during detailed analysis):

| Stakeholder | Description | Primary System Requirements |
| :--- | :--- | :--- |
| **Operations / Dispatch Administrators** | Staff responsible for coordinating municipal waste collection and system oversight. | Schedule collections by zone, monitor bin fill levels, assign/optimize routes for trucks and drivers, and oversee service requests. |
| **Drivers / Collection Crew** | Personnel operating collection trucks along assigned routes. | View assigned collection schedules, routes, trucks, and target bins/zones, and log collection completion. |
| **Recycling Center Staff** | Personnel managing recycling facilities. | Record incoming waste/recyclable intake and log processing outcomes at recycling centers. |
| **Citizens** | Residents using municipal waste services. | Submit complaints (e.g., overflowing/damaged bins, missed collections) and service requests, and have them handled/tracked. |
| **Environmental Planners / Management** | Decision-makers evaluating sustainability and operational performance. | Access reports on recycling rates, collection efficiency, and zone-wise waste statistics to support environmental planning. |

---

## 6. Course Deliverable Requirements & Checklist

All deliverables below are required by the course specification (see [README.md](../README.md) for live progress):

### Core Requirements

- [x] **R#1: Business & System Requirements Specification**
  - Document complete business and system requirements specification.
  - Define all stakeholders and their requirements.
- [x] **R#2: Entity-Relationship Diagram (ERD)**
  - Design the ERD according to the functional requirements.
  - Deliver the ERD as an **A3 hard copy**.
- [ ] **R#3: Database Schema & Data Dictionary** _(Data dictionary & mapping complete in `docs/design/`; SQL Server DDL pending)_
  - Design the relational database schema.
  - Document the complete data dictionary.
- [ ] **R#4: Reports, DQL Queries & Relational Algebra**
  - Build multiple reports using `SELECT` queries (DQL).
  - Define and print each query alongside screenshots of its actual database output.
  - Print the corresponding **Relational Algebra** expression for each query.
  - Demonstrate SQL coverage including **Aggregate functions**, **Set Operators**, **Conditions**, **Joins**, etc.

### Bonus Requirements _(All items required for bonus credit, not partial)_

- [ ] **GUI Implementation**
  - Build a GUI for the system supporting **all DML statements** (`INSERT`, `UPDATE`, `DELETE`).
  - Enhance the GUI or database as required by the system.
- [ ] **Database Objects & Security**
  - Create **Views** and **Synonyms**.
  - Apply **User Control** (roles, privileges, and access control) to the database.

### Final Submission & Defense Constraints

- [ ] Deliver a **hard copy** document containing:
  - Cover page with team roster table (Team Leader + 4 members)
  - Business Requirements
  - Schemas & Data Dictionary
  - A3 ERD
  - SQL coding (DDL/DML/DQL) and Relational Algebra
  - Screenshots from the database state and query outputs
- [ ] Present and discuss the project with the TA in the lab during **Week 14** (practical and theoretical levels).

---

## 7. Next Steps (Pending DDL & Database Implementation)

Detailed requirements (`SRS.md`), the 28-entity ERD (`docs/erd/`), ER-to-Relational mapping, normalization proof, and data dictionary (`docs/design/`) are complete. Subsequent work focuses on:

1. SQL Server DDL, constraints, views, synonyms, RBAC roles, and seed scripts (`database/`).
2. Relational Algebra expressions, query optimization plans, and DQL analytical reports (`RPT-01..10`).
3. FastAPI + `pyodbc` backend and React + Vite web GUI (`#Bonus`).
