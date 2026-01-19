# HSBC Internal Skills Hub – Technical Design Document

---

## 1. Purpose

This document describes the **technical design** of the HSBC Internal Skills Hub. It focuses on system architecture, technology choices, data flow, and implementation details. It is intended for engineers, architects, and platform reviewers.

This document is **separate from the product/spec requirements** and answers the question:

> *How is the HSBC Internal Skills Hub built?*

---

## 2. Design Goals

- Simple, maintainable architecture
- Fast internal delivery (low operational overhead)
- GitHub as the single source of truth for Skills
- Clear separation between **Skill definition** and **Skill indexing/search**
- Enterprise-appropriate governance and auditability

---

## 3. Non-Goals

- Building a full Agent runtime
- Executing production workflows
- Frontend / backend separation
- Providing a public marketplace

---

## 4. High-Level Architecture

### 4.1 Architectural Style

- **Monolithic Flask application** (modular code structure)
- Server-side rendered UI
- Periodic background indexing jobs

### 4.2 Component Overview

- Flask Web Application
- GitHub Connector
- Skill Indexer
- Metadata Database (SQLite)
- Optional Skill Playground (DEV-only)

---

## 5. Technology Stack

### 5.1 Backend

- Python 3.x
- Flask
- SQLAlchemy
- SQLite (with FTS5)
- PyYAML / ruamel.yaml
- GitHub API (REST or PyGithub)
- APScheduler

### 5.2 Frontend (Server-rendered)

- Jinja2 templates
- TailwindCSS
- HTMX
- Alpine.js (minimal usage)

---

## 6. Skill Storage Model (GitHub)

### 6.1 Source of Truth

All Skills are stored in **internal GitHub repositories**. GitHub provides:
- Version control
- Ownership and review (Pull Requests)
- Change history and audit trail

### 6.2 Standard Skill Directory Structure

The Hub adopts a **Skill-first documentation structure** aligned with common Agent Skills conventions.

**Required**
- `SKILL.md` – the canonical Skill definition and usage contract (human + model readable)

**Optional**
- `reference.md` – extended technical reference (schemas, tool contracts, limits)
- `examples.md` – curated examples and expected outputs
- `scripts/` – utilities (e.g., validation, local tests, sample data generators)

Conceptual structure:

```text
my-skill/
├── SKILL.md
├── reference.md        # Optional
├── examples.md         # Optional
└── scripts/            # Optional utilities
```

### 6.3 Repository Layout Options

Two supported patterns:

**Option A: Monorepo (Recommended for MVP)**

```text
hsbc-internal-skills/
└── skills/
    ├── business/
    │   └── <skill-name>/
    │       ├── SKILL.md
    │       └── ...
    ├── tech/
    │   └── <skill-name>/
    └── risk/
        └── <skill-name>/
```

**Option B: Distributed Repositories**
- Each team owns one or more repositories
- Skills Hub indexes across configured repos/paths

---

## 7. Skill Definition Parsing

### 7.1 skill.yaml

- Parsed as the authoritative machine-readable definition
- Contains intent, execution guidance, tool constraints, ownership, and version

### 7.2 README.md

- Rendered as human-readable documentation
- Cached partially for UI rendering

---

## 8. Indexing & Synchronization

### 8.1 Indexing Responsibilities

- Discover Skill directories
- Validate required files
- Parse metadata and documentation
- Project Skill data into SQLite

### 8.2 Synchronization Strategy

- **Scheduled polling** (default, MVP)
- Optional GitHub webhook support (future)
- Incremental updates based on commit SHA

### 8.3 Failure Handling

- Partial failures do not block full index
- Errors logged per Skill
- Failed Skills marked as `index_error`

---

## 9. Metadata Database Design

### 9.1 Database Role

SQLite is used as a **read-optimized projection** for:
- Listing Skills
- Searching Skills
- Rendering UI pages

It is *not* the authoritative source of Skill data.

### 9.2 Core Tables

#### skills

- id (PK)
- skill_id
- skill_name
- category
- tags
- status
- description
- inputs
- outputs
- owner_team
- version
- last_updated
- repo
- path

#### skill_changelog (optional)

- id
- skill_id
- version
- commit_sha
- changed_at
- change_summary

#### skills_fts (FTS5)

- Full-text searchable projection

---

## 10. Application Routing

### 10.1 User-Facing Pages

- `/` – Skills Catalog
- `/skills/<skill_id>` – Skill Detail Page
- `/search` – Global Search
- `/categories/<category>` – Category View

### 10.2 Admin / Internal Routes

- `/admin/sync` – Trigger re-indexing
- `/admin/health` – System health

---

## 11. Skill Playground (Optional)

- DEV / sandbox environment only
- Executes Skills with sample input
- Enforced tool constraints
- Full execution logging

---

## 12. Security Considerations

- GitHub permissions define Skill visibility
- No credentials stored in Skill definitions
- Read-only execution by default
- Playground disabled in production

---

## 13. Deployment Model

- Single Flask service
- Containerized deployment recommended
- SQLite stored on mounted volume
- Stateless application logic

---

## 14. Observability

- Structured application logs
- Indexing metrics:
  - Total Skills indexed
  - Failed Skills
  - Index duration

---

## 15. Future Extensions

- GitHub webhook-based sync
- PostgreSQL migration
- Agent Builder integration
- Skill quality scoring

---

## 16. Summary

This technical design provides a lightweight, pragmatic foundation for HSBC Internal Skills Hub. By combining GitHub-based Skill definitions, a Flask monolith, and SQLite-based indexing, the system delivers discoverability and governance for Agent Skills while minimizing operational complexity.

