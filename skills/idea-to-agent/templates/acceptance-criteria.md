# Acceptance Criteria & Go/No-Go Sign-Off — `<Use Case Name>`

> **State:** Initial Draft (Phase 2) / Calibrated on Real Data / **Locked for Production Testing**  
> **Single Decision Owner:** `<Name, Title>`

## 1. Accuracy & Quality Targets

- **Primary metric & target:** `<e.g., >= 94% rubric pass rate on golden dataset v1.0>`
- **Sampling coverage:** `<e.g., 100% in shadow mode for N cases; 10% sampled QA post-launch>`
- **Regression policy:** `<full golden set + held-out check on every prompt/tool/model change>`
- **Cost & latency ceiling:** `<max $ per case, p95 latency>`

## 2. Critical Errors (Tiered by Risk)

| Risk Tier | Error Definition | Target / Tolerance | Required Control |
| :--- | :--- | :--- | :--- |
| **Tier 1 (Critical)** | `<Mistake that must never reach output>` | `0%` unescaped | Deterministic guardrail + mandatory HITL |
| **Tier 2 (High)** | `<Material error requiring catch>` | `< e.g., < 1%` | Weighted grader + sampled QA |
| **Tier 3 (Minor)** | `<Formatting / low-impact issue>` | `< e.g., < 5%` | Tracked in hillclimb backlog |

## 3. Human-in-the-Loop Checkpoints & Entitlements

- **Agent read entitlements:** `<systems / tables / docs>`
- **Agent write entitlements:** `<systems / actions>`
- **Human-only actions:** `<actions agent can never execute>`
- **HITL taper criteria:** `<exact shadow/pilot accuracy & volume bar required to reduce review rate>`

## 4. Interaction, Cutover & Rollback

- **Trigger & user surface:** `<where outputs appear and how users override>`
- **In-flight case cutover plan:** `<how open cases transition at go-live>`
- **On-call rollback trigger (executable without a meeting):**
  - Trigger condition: `<e.g., Tier 1 error detected OR error rate > X% over Y cases OR p95 latency > Zs>`
  - Immediate action: `<feature flag / route traffic back to human queue>`
  - On-call owner: `<Name / rotation>`

## 5. Business Metrics

- **Leading indicators:** `<cycle time, straight-through rate, override rate>`
- **Lagging indicators:** `<cost per case, SLA compliance, error escape rate>`

## 6. Go/No-Go Evidence & Sign-Off (Phase 4)

- **Shadow-mode period & volume:** `<dates, N live cases graded against human baseline>`
- **Shadow-mode results vs. locked bar:** `<pass/fail per criterion>`
- **Operational readiness confirmed:**
  - [ ] Named ongoing owner (Tech Lead + SME Lead)
  - [ ] Runbook, eval suite, and rollback procedure tested
  - [ ] Governance docs updated and front-line users trained

| Stakeholder | Role | Decision (Go / No-Go) | Date |
| :--- | :--- | :--- | :--- |
| `<Name>` | Single Decision Owner | | |
| `<Name>` | Business Sponsor | | |
| `<Name>` | Risk / Compliance | | |
| `<Name>` | Engineering / Security | | |
