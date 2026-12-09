# Idea-to-Agent Playbook Checklists

Reference checklists distilled from Abby Sticha & Anthropic FDE, *"How Anthropic's engineers turn ideas into AI agents"* (`claude.com`, Dec 7, 2026).

---

## Phase 1: Prioritization Checkpoints

### Step 0: Rule out simpler solutions first

| Work Pattern | Prefer Instead of an Agent |
| :--- | :--- |
| Already solved by an existing product | Use the existing product first |
| Numeric/tabular prediction | Classical ML model |
| Constrained optimization / scheduling | Operations Research (OR) solver |
| Fully deterministic rules once written down | Plain code / workflow script |
| One-pass classification, extraction, or summarization | Single structured LLM API call |

Most enterprise processes are hybrid: write deterministic code for deterministic steps and scope the agent strictly to the high-judgment steps.

### Checkpoint 1: "Should this be an agent?" (10 criteria)

**Technical shape (can an agent do this well?)**
1. **Orchestration** — Spans multiple steps and systems with reasoning needed between them.
2. **Judgment** — Requires interpreting context, ambiguity, or policy rather than fixed rules.
3. **Steerability** — A written SOP, policy, or template exists (or can be written in days).
4. **Verifiable output** — Output is structured and checkable (report, filing, extraction, decision memo).
5. **Definability** — Trigger, inputs, and "done" can each be stated in one sentence.

**Commercial shape (should we build it?)**
6. **Business value** — Clear measurable outcome (cost, cycle time, capacity, revenue, risk reduction).
7. **Volume & frequency** — High enough to clear ROI once cost per case is included.
8. **Error tolerance** — Workflow tolerates the agent's error mode, or viable HITL controls exist.
9. **Compensating controls** — Layered checks (maker-checker, reconciliations, attestations) prevent a single miss from escaping.
10. **Durability** — Still worth owning in 12 months rather than obsoleted by near-term model/product updates.

### Checkpoint 2: Readiness to build (5 gates)

Assign a dedicated build team only when each item is in place or has a firm date:
1. **Systems & environments** — Source systems/APIs named, credentials & network paths confirmed, prod-mirroring test environment provisioned.
2. **Process knowledge** — Current SOPs, decision logic, and unwritten edge cases accessible.
3. **Data access** — Read access to live production data (ideally snapshotable) to build realistic evals and reach shadow mode fast.
4. **People** — Business DRI (settles disputed cases), SMEs with dedicated weekly review hours, connector engineer, executive sponsor to unblock, and teams ready to adopt new workflows.
5. **Security & compliance** — Review path identified and started on day 1 in parallel with the build.

### 4-Bucket Routing Matrix

| Agent-Shaped? | Ready to Build? | Route | Required Action |
| :---: | :---: | :--- | :--- |
| Yes | Yes | **Proceed** | Assign dedicated team; start Phase 2 (Day-1 ARD). |
| Yes | No | **Delay** | Record short list of readiness blockers with named owners & dates. |
| No (high value) | Any | **Non-Agent** | Build with plain code, ML, OR solver, existing product, or 1-shot API. |
| No (low value) | Any | **Drop** | Close with rationale; revisit only if economics change. |

---

## Phase 3: Golden Dataset & Hillclimbing Rules

### 6 Golden Dataset Rules
1. **Freeze messy inputs** — Capture inputs exactly as the agent sees them; avoid pre-cleaning or cherry-picking.
2. **Match production proportions** — Mirror real mix of common paths, edge cases, and hard variants.
3. **Keep the rationale, not just the label** — Record *why* an output is right or wrong so engineers can fix root causes.
4. **Version and lock the set** — Hillclimb against a frozen version; add new cases to the next version so score deltas reflect agent changes, not shifting data.
5. **Maintain a held-out set** — Reserve untouched cases to detect overfitting before every release.
6. **Agree sensitive-data handling** — Settle masking/sanitization and storage rules before moving any production data.

*(Avoid relying on synthetic data beyond initial prototypes; if live snapshots aren't ready, use sanitized/masked historical cases with SME rationales.)*

### 4-Step Hillclimbing Loop
1. **Run the full set** (multiple trials per case; use a small smoke subset for quick checks between full runs).
2. **Read traces with SMEs** (outputs + full transcripts: tool calls, reasoning, intermediate results).
3. **Cluster failures** — Group trajectories by root cause and fix the *most common* failure mode first, not the most recent case.
4. **Patch primitives & verify** — Update prompts, tools, skills (or stale ground truth), rerun the full set to confirm improvement without regressions, and tag versioned releases within an explicit cost/stop budget.

---

## Phase 4 & 5: Go-Live & Sustainment Gates

### Go-Live Anti-Stall Checks
- [ ] Locked acceptance criteria from Phase 2 met on shadow-mode evidence.
- [ ] **Single named decision owner** empowered to call Go/No-Go.
- [ ] **Named operational owner** (tech lead + SME lead) assigned before launch.
- [ ] **Actionable rollback trigger** defined specifically enough for on-call execution without a meeting.
- [ ] Governance docs updated and front-line team trained (including that overriding the agent is expected).

### Sustainment Cadence
- **Phased rollout**: start with top-performing shadow-mode case types; taper HITL review only on agreed statistical evidence.
- **Release integration**: route prompt, tool, and model changes through standard CI/eval gates and staged rollouts.
- **Continuous measurement**: sampled live QA, regression evals on every model upgrade, alerts on drift and cost per case, shadow/live errors appended to next golden dataset version.
- **Bidirectional SOP sync**: update agent instructions whenever SOPs change, and fold SME decisions back into human SOPs.
