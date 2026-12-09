# 0–10 Grading Rubric & Calibrated Archetype Baselines

Use this rubric when scoring an agent harness across the 7 dimensions so audits remain comparable across repositories and over time.

## Score anchors (0–10)

| Range | Label | Meaning |
| :---: | :--- | :--- |
| **9.0 – 10.0** | Optimal | Matches the Goldilocks zone for its model tier; clean positive design, zero hobbling overhead. |
| **7.5 – 8.9** | Strong | Mostly unhobbled; minor tuning opportunities or local-model workarounds that need frontier guards. |
| **5.5 – 7.4** | Mixed | Real strengths offset by clear anti-patterns (tool sprawl, repeated verify nudges, hidden timeouts, or forced thinking cuts). |
| **3.0 – 5.4** | Hobbled | Material cost/latency drag from bloated prompts, booster clusters, or tight hidden limits. |
| **0.0 – 2.9** | Severely Hobbled | Extreme over-constraining (e.g., >100 KB monolithic system prompt, mandatory multi-critic loops, or pervasive shouting). |

## Dimension-specific checks

1. **Verification & Review** — 9–10: deterministic post-checks or async sampled judging, 0 prompt rituals. 5–7: repeated tool-output verify nudges or redundant intermediate pass. <5: per-tool-call LLM critic.
2. **Effort & Reasoning** — 9–10: native `effort` param, 0 ALL-CAPS boosters, no reasoning scaffolds. 5–7: native effort undermined by boosters, or local `<think>` prefill/cutoff without frontier guard. <5: heavy shouting + forced reasoning truncation on frontier APIs.
3. **Process Guidance** — 9–10: concise goal-driven prompt (<5 KB) or non-agentic deterministic design. 6–8: moderate prompt or clean progressive skills with mild stage-splitting. <4: monolithic >50 KB system prompt or rigid multi-layer micromanagement.
4. **Tool Design** — 9–10: 0–6 general composable primitives (or code interpreter/SQL). 6–8: larger domain toolset mitigated by PTC/code mode. <6: 15+ overlapping narrow wrappers with code mode off.
5. **Multi-Agent Calibration** — 9–10: single agent + optional general-purpose sub-agent or skills. 5–7: specialized sub-agents offered with soft nudges. <5: mandatory org-chart delegation.
6. **Resource & Time Signals** — 9–10: generous token cap + proactive remaining-step/time signal before limit. 6–8: adequate cap, post-exhaustion notice only. <5: tight hidden cap causing abrupt limit crashes or output starvation.
7. **Feedback & Eval Loop** — 9–10: unattended `report_issue` tool + automated eval suite. 7–8: strong eval suite, no `report_issue` tool. <5: neither evals nor issue reporting.

## Calibrated archetype baselines

| Archetype | Tier | Verif | Effort | Process | Tools | Multi-Agent | Budgets/Time | Feedback/Evals | Overall | Calibration Anchor |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Non-agentic pipeline** | Local | 9.5 | 9.0 | 10.0 | 9.5 | 10.0 | 8.5 | 7.0 | **9.1** | Deterministic decisions + 1 structured JSON call (<1 KB prompt, 0 boosters). |
| **Lean local visual agent** | Local | 9.0 | 7.5 | 8.5 | 9.5 | 9.0 | 7.0 | 7.5 | **8.3** | 3 general visual primitives + post-run judge; `<think>` prefill gated to local model IDs. |
| **Lean frontier retrieval agent** | Frontier | 9.5 | 9.0 | 8.0 | 9.0 | 8.5 | 4.5 | 7.0 | **7.9** | Async sampled judge + 4 clean tools; docked for tight hidden call cap & low `max_tokens`. |
| **Local structured pipeline** | Local | 9.0 | 4.5 | 8.5 | 8.5 | 9.0 | 6.0 | 7.5 | **7.6** | Deterministic verification + MCP tools; docked for mid-stream `</think>` cutoff transport. |
| **Multi-pass frontier agent** | Frontier | 6.0 | 7.5 | 6.5 | 5.5 | 8.5 | 9.0 | 9.5 | **7.5** | Proactive budget nudge + `report_issue` tool; docked for 40+ narrow tools & repeated verify nudges. |
| **Monolithic deep agent** | Frontier | 8.0 | 5.0 | 2.5 | 6.5 | 9.0 | 5.5 | 7.5 | **6.3** | Code interpreter + context diet + deterministic post-checks; docked for >150 KB prompt & 80+ boosters. |
