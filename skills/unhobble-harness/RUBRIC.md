# 0–10 Grading Rubric & Calibrated Archetype Baselines

Use this rubric when scoring an agent harness across the 7 dimensions so audits remain comparable across repositories and over time.

## Scoring modes

| Mode | Flag | How scores are settled | Best for |
| :--- | :--- | :--- | :--- |
| **`hybrid` (default)** | `--scoring-mode hybrid` | `scan_harness.py` computes a repeatable deterministic `0–10` baseline from objective metrics (prompt size, booster counts, tool counts, positive/anti-pattern signals, test/eval presence). The auditor may apply a **bounded `±2.0` AI adjustment** per dimension only with verified `path:line` justification. | Repeatable PR/CI score tracking, low run-to-run drift, fleet comparisons. |
| **`rubric`** | `--scoring-mode rubric` | The auditing LLM scores all 7 dimensions holistically using the gap-free bands, calibrated archetypes, and framework overlay deltas below, grounded in scanner evidence. | Deep bespoke architectures where static heuristics capture little of the control flow. |

## Score anchors (0–10)

| Range | Label | Meaning |
| :---: | :--- | :--- |
| **9.0 – 10.0** | Optimal | Matches the Goldilocks zone for its model tier; clean positive design, zero hobbling overhead. |
| **7.5 – 8.9** | Strong | Mostly unhobbled; minor tuning opportunities or local-model workarounds that need frontier guards. |
| **5.5 – 7.4** | Mixed | Real strengths offset by clear anti-patterns (tool sprawl, repeated verify nudges, hidden timeouts, or forced thinking cuts). |
| **3.0 – 5.4** | Hobbled | Material cost/latency drag from bloated prompts, booster clusters, or tight hidden limits. |
| **0.0 – 2.9** | Severely Hobbled | Extreme over-constraining (e.g., >100 KB monolithic system prompt, mandatory multi-critic loops, or pervasive shouting). |

## Bottleneck rule (preventing average masking)

Always report **both** the unweighted 7-dimension average and the **lowest-dimension bottleneck (`min`)**:

- If any single dimension scores **`< 4.0`**, cap the headline status label at **Hobbled** even when the arithmetic average exceeds `5.5` (a 150 KB monolithic prompt or mandatory per-tool critic dominates latency and token spend regardless of clean sub-agent design).
- Prioritize `P0` remediation on the lowest-scoring dimension(s) first.

## Dimension-specific checks (gap-free bands)

| Dimension | 9.0 – 10.0 (Optimal) | 7.5 – 8.9 (Strong) | 5.5 – 7.4 (Mixed) | 3.0 – 5.4 (Hobbled) | 0.0 – 2.9 (Severely Hobbled) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Verification & Review** | Deterministic post-checks, typed validators, or async sampled judging; 0 prompt rituals. | Single final completion check with bounded retry; at most 1 mild nudge. | Repeated tool-output verify nudges or an unnecessary intermediate review pass. | Multiple prompt verification rituals plus synchronous LLM re-checks on routine steps. | Per-tool-call or per-step mandatory LLM critic loop. |
| **2. Effort & Reasoning** | Native `effort` / `reasoning_effort` (or `Thinking(effort=...)`); 0 effort boosters; 0 reasoning scaffolds. | Native effort configured with 1–3 minor emphasis phrases, or local `<think>` prefill gated by model ID. | Native effort undermined by booster clusters, or ungated local `<think>` prefill/cutoff. | Heavy ALL-CAPS shouting (15+ boosters) or `<scratchpad>` / `think` tool on frontier models. | Pervasive shouting (50+ boosters) combined with forced mid-stream `</think>` truncation on frontier APIs. |
| **3. Process Guidance** | Concise goal-driven prompt (<5 KB) or deterministic non-agentic pipeline; branch logic deferred. | Moderate prompt (5–15 KB) or clean progressive skills/deferred capabilities with mild stage structure. | Growing prompt (15–35 KB), eager loading of specialist modules, or partial step micromanagement. | Bloated prompt (35–80 KB), rigid multi-stage DAG, or stacked legacy middlewares. | Monolithic >80–100 KB system prompt with contradictory legacy rules and fixed step scripts. |
| **4. Tool Design** | 0–6 general composable primitives (shell, SQL, code mode) with clean boundaries. | Focused domain set (7–12 tools) or larger toolset cleanly mitigated by PTC / `CodeMode` / tool search. | 12–20 tools with noticeable overlap and no code mode or deferral. | 20–40 overlapping narrow wrappers where the author pre-decides every action. | 40+ narrow CRUD wrappers eagerly loaded on every turn with overlapping schemas. |
| **5. Multi-Agent Calibration** | Single agent with progressive skills/capabilities, or optional general-purpose delegation. | Single primary agent plus optional specialist delegation with light guidance. | Multiple specialist sub-agents offered with soft nudges causing occasional duplicate lookups. | Mandatory handoffs between fixed roles on common paths. | Rigid org-chart pipeline forcing sequential delegation across 3+ specialist agents per request. |
| **6. Resource & Time Signals** | Generous token budget for thinking + proactive remaining-step/time signal before cap + output compaction. | Adequate token cap with post-exhaustion notice or partial context hygiene. | Adequate cap but hidden turn/tool limits that abort silently without prior warning. | Tight `max_tokens` paired with thinking or aggressive hidden caps causing frequent mid-task aborts. | Severely starved output budget (e.g., <=4k–6k with thinking on) and abrupt silent termination. |
| **7. Feedback & Eval Loop** | Unattended `report_issue` tool (telemetry-safe) + automated before/after eval suite + clean trace naming. | Automated eval suite + deterministic tests, missing `report_issue` tool. | Partial unit tests or manual benchmark scripts; no `report_issue` hook. | Ad-hoc manual spot checks only; no reproducible eval gate. | Neither evals, automated tests, nor environment issue reporting. |

For framework-specific deductions and positive signals, also apply the matching overlay in [`frameworks/`](SKILL.md#framework-overlays-progressive-disclosure) (`pydantic-ai`, `langgraph`, `openai-agents`, `claude-agent-sdk`, `vercel-ai`, or `google-adk`).

## Calibrated archetype baselines

| Archetype | Tier | Verif | Effort | Process | Tools | Multi-Agent | Budgets/Time | Feedback/Evals | Overall (Min) | Calibration Anchor |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Non-agentic pipeline** | Local | 9.5 | 9.0 | 10.0 | 9.5 | 10.0 | 8.5 | 7.0 | **9.1** (`7.0`) | Deterministic decisions + 1 structured JSON call (<1 KB prompt, 0 boosters). |
| **Lean local visual agent** | Local | 9.0 | 7.5 | 8.5 | 9.5 | 9.0 | 7.0 | 7.5 | **8.3** (`7.0`) | 3 general visual primitives + post-run judge; `<think>` prefill gated to local model IDs. |
| **Lean frontier retrieval agent** | Frontier | 9.5 | 9.0 | 8.0 | 9.0 | 8.5 | 4.5 | 7.0 | **7.9** (`4.5`) | Async sampled judge + 4 clean tools; docked for tight hidden call cap & low `max_tokens`. |
| **Local structured pipeline** | Local | 9.0 | 4.5 | 8.5 | 8.5 | 9.0 | 6.0 | 7.5 | **7.6** (`4.5`) | Deterministic verification + MCP tools; docked for mid-stream `</think>` cutoff transport. |
| **Multi-pass frontier agent** | Frontier | 6.0 | 7.5 | 6.5 | 5.5 | 8.5 | 9.0 | 9.5 | **7.5** (`5.5`) | Proactive budget nudge + `report_issue` tool; docked for 40+ narrow tools & repeated verify nudges. |
| **Monolithic deep agent** | Frontier | 8.0 | 5.0 | 2.5 | 6.5 | 9.0 | 5.5 | 7.5 | **6.3** (`2.5`, *capped Hobbled*) | Code interpreter + context diet + deterministic post-checks; bottlenecked by >150 KB prompt & 80+ boosters. |
| **Over-scaffolded org-chart agent** | Frontier | 2.5 | 3.0 | 3.5 | 4.0 | 2.5 | 4.0 | 4.0 | **3.4** (`2.5`) | Per-step LLM critic, mandatory 4-agent org chart, 40+ shouting boosters, 25 narrow wrappers, hidden 10-turn crash cap, no evals. |
