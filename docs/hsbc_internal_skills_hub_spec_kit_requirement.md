# HSBC Internal Skills Hub

> **Spec-Kit Style Requirement Document**

---

## 1. Problem Statement

As HSBC moves towards Agent-based AI systems, Large Language Models (LLMs) alone are insufficient to reliably execute real-world tasks. Pure prompt-driven approaches result in:
- Unstable and non-deterministic behavior
- Limited reuse across agents and applications
- Poor governance and auditability
- Tight coupling between reasoning and execution logic

To address this, modern Agent architectures introduce **Skills** as structured, executable capability units that can be automatically selected and invoked by the model. However, these Skills are currently scattered across repositories, inconsistently defined, and difficult to discover or govern.

---

## 2. Goal

Establish **HSBC Internal Skills Hub** as a centralized, GitHub-backed registry for **Agent Skills**, where a Skill is defined as:

> A structured, executable capability unit that encapsulates *how to perform a class of tasks*, enabling LLMs to reliably turn reasoning into action through standardized execution logic.

The Hub aims to:
- Make Agent Skills discoverable and reusable across teams
- Standardize how Skills are defined, documented, and versioned
- Enable model-driven Skill selection and invocation
- Improve execution reliability, safety, and governance

---

## 3. Non-Goals

The following are explicitly out of scope for this phase:
- Hosting or executing models
- Replacing existing Agent platforms
- Acting as a public or external marketplace
- Enforcing a single implementation framework (e.g., MCP-only)

---

## 4. Key Principles

1. **GitHub as Source of Truth**  
   All skills are defined, versioned, and reviewed via internal GitHub repositories.

2. **Skill-first Abstraction**  
   Skills describe *what can be done*, not *how it is implemented*.

3. **Framework-agnostic**  
   A skill may be implemented via MCP tools, APIs, scripts, or workflows.

4. **Discoverable by Default**  
   Every skill must be searchable and understandable without reading source code.

5. **Enterprise-ready Governance**  
   Ownership, status, and lifecycle must be explicit.

---

## 5. User Personas

### 5.1 Business User
- Wants to know what AI can help with
- Reads skill descriptions and use cases

### 5.2 Agent / App Builder
- Wants reusable skills
- Copies usage references into agents or apps

### 5.3 Skill Owner
- Publishes and maintains skills
- Manages versions and lifecycle

### 5.4 Platform / Governance Team
- Oversees quality, compliance, and reuse

---

## 6. Skill Definition (GitHub-based)

In this context, **Skills are not simple APIs or plugins**. A Skill represents a **method of doing work**, designed to be automatically triggered by an Agent.

Each Skill encapsulates:
- When it should be used
- How it should be executed
- Which Tools it may call
- What constraints and boundaries apply

Each Skill MUST be represented in GitHub with the following structure:

```
repo-or-folder/
 ├─ skill.yaml
 ├─ README.md
 └─ examples/
     └─ example.md
```

### 6.1 skill.yaml (Mandatory)

```yaml
skill_name: Jira Ticket Summarization
skill_id: jira_ticket_summarization
category: Productivity / Engineering
status: Production

intent:
  description: Summarize and analyze Jira tickets for operational awareness
  triggers:
    - incident review
    - daily standup
    - backlog triage

audience:
  - Engineering
  - Ops

description: >
  A structured execution method that guides an Agent to summarize Jira tickets
  into actionable insights, including risks and next steps.

inputs:
  - Jira ticket ID
outputs:
  - Summary
  - Key risks
  - Suggested next actions

tools:
  allowed:
    - jira.get_ticket
    - jira.get_comments
  constraints:
    - read-only

execution:
  steps:
    - Retrieve ticket metadata
    - Analyze description and comments
    - Identify risks and blockers
    - Produce structured summary

owner:
  team: AI Platform
  contact: ai-platform@hsbc.com

version: 1.0.0
last_updated: 2026-01-18
```

### 6.2 README.md (Human-readable)

Required sections:
- What problem this Skill solves
- When the Agent should use it
- Execution logic overview (non-code)
- Tool usage boundaries
- Limitations and assumptions

### 6.3 examples/example.md (Recommended)

- Example user intent
- Skill selection rationale
- Sample input
- Sample output (masked)

---

## 7. GitHub Repository Model

Two supported patterns:

### Option A: Monorepo (Recommended for MVP)
```
hsbc-internal-skills/
 ├─ productivity/
 ├─ engineering/
 ├─ risk/
```

### Option B: Distributed Repos
- Each team owns its own repo
- Skills Hub indexes across repos

---

## 8. Skills Hub Functional Requirements

The core functionality of **HSBC Internal Skills Hub** is intentionally aligned with agentskillshub.dev, with adaptations for an internal, enterprise-grade Agent Skills system.

The Hub MUST support the following core capabilities:

| agentskillshub.dev Feature | HSBC Internal Skills Hub Capability |
|----------------------------|------------------------------------|
| Skills list | Internal Skills Catalog |
| Skill card | Skill Detail Page |
| Categories / tags | Business / Tech / Risk classification |
| Search | Global Skill Search |
| Skill examples | Example / Use Case |
| Skill input / output | Simplified I/O description |
| Copy prompt | Copy Usage Snippet |
| Playground | Internal Skill Test (DEV / sandbox) |
| Submit skill | Internal Skill Registration |
| Changelog | Version / Changelog |

---

### 8.1 Internal Skills Catalog

- Display all registered Skills
- Grid or list-based layout
- Each Skill shows:
  - Name
  - One-line description
  - Category
  - Status (Draft / Experimental / Production)

---

### 8.2 Skill Detail Page

Each Skill MUST have a dedicated detail page including:
- What the Skill does (business-oriented)
- Typical use cases / scenarios
- Input and output description (non-technical)
- Example usage
- Status, version, and owner

---

### 8.3 Classification & Tags

- Skills MUST belong to at least one primary category:
  - Business
  - Technology
  - Risk / Compliance
- Optional tags may be used for finer-grained discovery (e.g. summarization, search, automation)

---

### 8.4 Global Skill Search

- Full-text search across:
  - Skill name
  - Description
  - README content
  - Tags

---

### 8.5 Examples / Use Cases

- Each Skill SHOULD provide at least one example
- Examples MUST explain:
  - When the Skill is selected by an Agent
  - What input is provided
  - What output is produced

---

### 8.6 Input / Output Description

- Inputs and outputs MUST be described in simplified, human-readable terms
- Technical schemas MAY be included but are optional

---

### 8.7 Copy Usage Snippet

- Users MUST be able to copy a usage reference for a Skill
- The snippet MAY be used in:
  - Agent configuration
  - Prompt scaffolding
  - Low-code builders

---

### 8.8 Internal Skill Test (Playground)

- Optional for MVP, recommended for later phases
- Allows testing a Skill with sample input
- Restricted to non-production environments
- Execution must be auditable

---

### 8.9 Internal Skill Registration

- Skills are registered via GitHub Pull Requests
- Registration requires:
  - skill.yaml
  - README.md
- Approval workflow enforced via code review

---

### 8.10 Version & Changelog

- Each Skill MUST declare a version
- Changes MUST be tracked via Git history
- Breaking changes SHOULD be documented

---

## 9. Governance & Lifecycle

### 9.1 Skill Status
- Draft
- Experimental
- Pilot
- Production
- Deprecated

### 9.2 Change Process
- Changes via Pull Request
- Mandatory review for:
  - Status change
  - Breaking changes

---

## 10. Security & Access Control

- GitHub access controls apply by default
- Skills Hub respects repository visibility
- No direct credential storage in skill definitions

---

## 11. Success Metrics

- Number of registered skills
- Number of unique teams contributing
- Skill reuse across multiple agents/apps
- Reduction in duplicated implementations

---

## 12. Open Questions

- Single monorepo vs distributed repos long-term
- Automated quality checks for skill definitions
- Integration with Agent Builder / Low-code tools

---

## 13. Summary

HSBC Internal Skills Hub establishes GitHub as the authoritative registry for AI capabilities, enabling discoverability, reuse, and governance of skills across the organization, while remaining framework-agnostic and enterprise-ready.

