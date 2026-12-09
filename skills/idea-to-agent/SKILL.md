---
name: idea-to-agent
description: Guide an AI agent use case from idea to production using Anthropic FDE's 5-phase, 13-step delivery playbook. Use when triaging whether an idea should be an agent, checking build readiness, drafting an Agent Requirement Document (ARD), locking acceptance criteria, designing golden-dataset evals and hillclimbing loops, planning production shadow mode, or preparing go-live sign-off and rollout.
license: Apache-2.0
compatibility: Framework-agnostic; works for any enterprise or product AI agent build
metadata:
  version: "0.1.0"
  inspired_by: "Abby Sticha & Anthropic FDE team (How Anthropic's engineers turn ideas into AI agents, claude.com, Dec 7, 2026)"
---

Take an AI agent from raw idea to sustained production by tackling the surrounding operational bottlenecks — system access, SME bandwidth, acceptance criteria, live-data evals, and risk sign-off — from day one rather than the week before launch.

Primary source: Abby Sticha & Anthropic Forward Deployed Engineering, *"How Anthropic's engineers turn ideas into AI agents"* (`claude.com/resources/articles/how-anthropics-engineers-turn-ideas-into-ai-agents`, Dec 7, 2026).

## 1. Identify the current phase

Locate where the user's use case sits in the 5-phase, 13-step lifecycle and enter directly at the right gate — skip completed phases rather than re-running solved work:

| Phase | Steps | Entry Trigger | Primary Deliverable |
| :--- | :--- | :--- | :--- |
| **1. Prioritize** | 01 | Evaluating a new idea or backlog of candidates | 4-bucket routing verdict (`Proceed`, `Delay`, `Non-Agent`, `Drop`) + readiness blocker list |
| **2. Discover & Design** | 02–05 | Idea passed Phase 1 checkpoints | Day-1 [ARD](templates/ard.md), reimagined workflow diff, platform plan, locked [Acceptance Criteria](templates/acceptance-criteria.md) |
| **3. Build, Eval & Prove** | 06–10 | ARD and acceptance bar agreed | Day-0 prototype, snapshot-based golden dataset, clustered hillclimb log, prod smoke test, shadow-mode scorecard |
| **4. Go Live** | 11 | Shadow mode cleared locked criteria | Mechanical Go/No-Go packet with named decision owner & rollback trigger |
| **5. Sustain** | 12–13 | Agent signed off for live traffic | Phased rollout plan, HITL taper criteria, named owner, SOP-sync & regression cadence |

## 2. Run the active phase

For full scoring rubrics, readiness gates, eval rules, and rollout checklists, read [`CHECKLISTS.md`](CHECKLISTS.md).

### Phase 1: Prioritize (Step 01)
1. **Rule out simpler solutions first** — Inspect the workflow step by step. Recommend plain code for deterministic rules, ML for prediction, an OR solver for optimization, an existing product when it covers the job, or a single API call for one-pass classification/summarization.
2. **Score Agent Shape** — Evaluate all 5 technical criteria (Orchestration, Judgment, Steerability, Verifiable output, Definability) and all 5 commercial criteria (Business value, Volume/frequency, Error tolerance, Compensating controls, Durability).
3. **Check Build Readiness** — Verify all 5 operational prerequisites (Systems & environments, Process knowledge, Live data/snapshot access, People/DRI/SMEs/sponsor, Security & compliance path started on day 1).
4. **Route to one bucket** — `Proceed`, `Delay` (with explicit unblockers and owners), `Non-Agent`, or `Drop`.

### Phase 2: Discover & Design (Steps 02–05)
1. **Draft the ARD on day 1** using [`templates/ard.md`](templates/ard.md) — leave unknown sections explicitly blank so gaps set the agenda for SME discovery sessions. Capture baseline metrics (volume, cycle time, error rate, quality).
2. **Reimagine the workflow** — Write the target-state process at the same granularity as the current state so SMEs can compare side by side and verify no step is dropped. Define triggers, tools, decision points, HITL checkpoints, and escalation paths.
3. **Design a reusable platform** — Group task-shaped MCP tools by source system (avoid 1:1 API mirroring), isolate the runtime/credentials/network, and set up session state and observability once per business unit.
4. **Lock written acceptance criteria** using [`templates/acceptance-criteria.md`](templates/acceptance-criteria.md) — define accuracy targets, tiered critical errors, HITL guardrails, read/write entitlements, override UX, and leading/lagging business metrics. Calibrate on initial real data, then lock before production testing.

### Phase 3: Build, Evaluate & Prove (Steps 06–10)
1. **Ship a day-0 prototype** from the SOP and ARD so SMEs react to real behavior rather than prose.
2. **Build golden-dataset evals from production snapshots** served via mock MCP servers matching prod shape. Follow the 6 eval rules in [`CHECKLISTS.md`](CHECKLISTS.md): freeze messy inputs, match prod proportions, capture rationale (not just pass/fail), version & lock sets, keep a held-out set, and agree sensitive-data handling. Weight graders by error cost.
3. **Hillclimb systematically** — Run full set (multiple trials) → read traces with SMEs → cluster failure modes (fix the most common cluster first, not the latest anecdote) → patch prompt/tools/skills (or fix stale ground truth) → ship versioned releases within an explicit cost/stop budget.
4. **Promote to prod & run shadow mode early** — Deploy MCP servers, prod credentials, triggers, UI, and entitlements; run a smoke test; then run on live cases alongside humans on the same rubric without acting on outputs. Fold shadow errors back into the golden dataset.

### Phase 4: Go Live (Step 11)
Make the Go/No-Go call mechanical against Phase 2's locked criteria and Phase 3's shadow-mode evidence. Block launch until both stall traps are cleared: a **single named decision owner** and **operational readiness** (named owner, trained team, updated governance docs, and an on-call rollback trigger executable without a meeting).

### Phase 5: Sustain (Steps 12–13)
1. **Phased rollout & change management** — Start with the case types that performed best in shadow mode; taper human review only when agreed evidence thresholds are met; plan in-flight cutover; train users on what the agent does/doesn't do, how to escalate, and that overriding it is expected.
2. **Named ongoing ownership** — Assign a tech lead + SME lead to fold agent changes into standard release pipelines, run sampled live QA + regression evals on model upgrades, alert on drift and cost per case, and keep agent instructions and human SOPs synchronized bidirectionally.

## 3. Deliverable & completion criterion

Unless the user already chose a format, ask whether they want the phase output as **Markdown (`.md`)** (using the bundled templates) or an **interactive HTML summary (`.html`)** (for multi-use-case prioritization matrices or executive readiness reviews).

Completion criterion: every active phase step has concrete, written evidence (owners, metrics, blockers, or acceptance bars) with zero hand-waved TBDs left unowned.
