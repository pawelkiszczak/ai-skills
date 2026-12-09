# Agent Requirement Document (ARD) — `<Use Case Name>`

> **Status:** Draft (Day 1) / Reviewed / Locked  
> **Business DRI:** `<Name>` · **Tech Lead:** `<Name>` · **SME Lead:** `<Name>` · **Exec Sponsor:** `<Name>`  
> **Note:** Leave unknown fields explicitly marked `[OPEN — SME session agenda]` on Day 1 so gaps drive discovery.

## 1. Business Problem & Impact

- **Trigger (1 sentence):** `<What starts a case?>`
- **Inputs (1 sentence):** `<What data/systems enter?>`
- **Definition of Done (1 sentence):** `<What verifiable output ends the case?>`
- **Baseline Metrics (Current State):**
  - Volume / frequency: `<cases per week/month>`
  - Cycle time: `<avg / p95>`
  - Current error rate / rework: `<%>`
  - Current quality measure: `<metric>`
- **Target Business Outcome:** `<cost, cycle time, capacity, revenue, or risk reduction>`

## 2. Current-State vs. Reimagined Workflow

*(Write both at the same level of granularity so SMEs can diff side by side and confirm no step is dropped.)*

| Step | Current Human Process | Reimagined Target Process | Owner (Agent / Human / Code) | Systems / Tools |
| :---: | :--- | :--- | :--- | :--- |
| 1 | | | | |
| 2 | | | | |
| 3 | | | | |

- **Downstream / dependent workflows affected:** `<list>`
- **Escalation path for unhandled cases:** `<exact queue, SLA, and owner>`

## 3. Proposed Agent Scope & Architecture

- **Deterministic steps (keep in plain code):** `<list>`
- **High-judgment steps (agent scope):** `<list>`
- **Out of scope (explicitly excluded):** `<list>`
- **Triggers:** `<schedule / event / user request>`
- **MCP Servers & Tools (grouped by source system, task-shaped):**
  - `<System A>`: `<read tools>` / `<write tools>`
  - `<System B>`: `<read tools>` / `<write tools>`
- **Runtime & Platform:** `<hosted / self-hosted runtime, sandbox isolation, session state, observability>`

## 4. Guardrails & Human-in-the-Loop (HITL)

- **High-risk / irreversible actions requiring human approval:** `<list>`
- **Compensating controls:** `<maker-checker, reconciliations, attestations>`
- **Override & escalation UX:** `<where users see outputs and override them>`

## 5. Evaluation & Success Criteria

- **Golden dataset source:** `<prod snapshots + mock MCP servers / sanitized historical>`
- **Held-out set policy:** `<size & lock cadence>`
- **Grader mix:** `<code-based checks + SME-rubric LLM judges, weighted by error cost>`
- **Acceptance bar reference:** see `acceptance-criteria.md`

## 6. Security & Governance

- **Data classification & sensitive-data handling:** `<PII/masking/retention rules>`
- **Agent identity & entitlements:** `<read-only vs write permissions; human-only actions>`
- **Security / compliance review path (started Day 1):** `<reviewers, ticket ID, target date>`

## 7. Roles, Risks & Timeline

| Risk / Dependency | Category (Access / SME / Data / Compliance) | Owner | Mitigation | Target Date |
| :--- | :--- | :--- | :--- | :--- |
| | | | | |
