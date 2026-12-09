---
name: unhobble-harness
description: Audit, grade (0-10), or refactor an AI agent harness and system prompts to remove hobbling constraints. Use when reviewing agent architecture, pruning bloated prompts or boosters, consolidating narrow tools, calibrating sub-agents, or fixing token and time budget signals.
---

Remove harness constraints that cost tokens and latency without improving accuracy, while keeping deterministic guardrails that match the target model's capability tier.

Primary source: Lance Martin, *"Unhobbling agent harnesses"* (`claude.dev/blog/unhobbling-agent-harnesses/`, Dec 8, 2026).

## 1. Classify the model tier first

Harness structure has a model-dependent **Goldilocks zone**. Before flagging any constraint as hobbling, check which model runs inside the harness:

- **Frontier cloud models** (e.g., Claude Opus 5 / Fable 5, GPT-5.4, GPT-6): native interleaved thinking, strong self-verification, high prompt responsiveness. Heavy rules, boosters, fixed step pipelines, narrow tool wrappers, and forced reasoning caps actively degrade speed and cost.
- **Local / smaller models** (e.g., Qwen3.6-35B, small VLMs): tighter tool sets, explicit schemas, and thinking caps are often load-bearing. Keep them, document *why* in code comments, and gate them by model ID so they disengage automatically when upgrading to frontier APIs.
- **Non-agentic alternative**: when deterministic code plus a classifier or single structured JSON call solves the task cleanly, skip building an agent loop altogether.

## 2. Audit and grade across 7 dimensions

Run the bundled scanner first to collect exact prompt sizes, ALL-CAPS booster counts, tool counts, and limit/timeout locations:

```bash
python3 scripts/scan_harness.py /path/to/repo --format markdown
```

Then inspect the flagged runtime code, system prompts, skill docs, tool definitions, middleware, config limits, and evals. Cite `path:line` for every finding.

1. **Verification & Review** — Flag verification rituals (*"double-check your work"*, repeated tool-output verify nudges) and per-step / per-tool LLM critics. Prefer deterministic post-checks or a single completion check with a bounded retry loop.
2. **Effort & Reasoning** — Flag ALL-CAPS emphasis boosters (`IMPORTANT`, `MUST`, `CRITICAL`, `NEVER`, `ALWAYS`), `<brainstorm>` / `<thinking>` prompt scaffolds, dedicated `think` tools, and mid-stream `</think>` truncation. Prefer native `effort` / `reasoning_effort` parameters.
3. **Process Guidance** — Measure system prompt size (chars/lines) and inspect fixed multi-stage DAGs or stacked middlewares. Replace step-by-step micromanagement with goal, reasons, and completion criteria; move branch-specific guidance into progressive skills.
4. **Tool Design** — Count exposed tools and check for overlapping single-purpose wrappers (e.g., 15+ narrow `record_*` tools). Prefer general composable interfaces (shell, SQL, code interpreter / PTC); keep narrow tools only for hard security/data boundaries or eval-proven wins.
5. **Multi-Agent Calibration** — Check whether sub-agent delegation is mandatory or mirrors an org chart. Prefer a single agent with progressive skills and optional general-purpose delegation.
6. **Resource & Time Signals** — Check `max_tokens`, thinking budgets, request/tool-call caps, and timeouts. Flag tight token caps paired with thinking, and hidden limits that abort runs without prior notice. Expose remaining step/time budgets so the model can pace work.
7. **Feedback & Eval Loop** — Check for an unattended problem-reporting tool (e.g., `report_issue`) and a reproducible eval suite for before/after verification.

Completion criterion: every dimension has a `0–10` grade, at least one verified `path:line` citation, and a model-tier verdict.

For exact benchmark impacts and positive replacements, read [`ANTI-PATTERNS.md`](ANTI-PATTERNS.md).  
For `0–10` scoring anchors and calibrated archetype baselines, read [`RUBRIC.md`](RUBRIC.md).

## 3. Produce the audit report

Before writing the final deliverable (unless the user already specified a format), ask which output format they prefer:

- **Markdown (`.md`)** — structured audit report following [`templates/audit-report.md`](templates/audit-report.md)
- **Interactive HTML (`.html`)** — standalone interactive scorecard presentation (leaderboard, sortable click-to-inspect `0–10` heatmap matrix, 7-axis radar comparison, per-app deep-dives, benchmark exposure, and what-if roadmap simulator)
- **Both (`.md` + `.html`)**

Every report must include:

1. **Model-Tier Verdict** — Target model tier (frontier / local / non-agentic) and its Goldilocks-zone implications.
2. **0–10 Scorecard Matrix** — Scores across all 7 dimensions plus overall average (side-by-side table when comparing multiple apps).
3. **Dimension Findings** — Verified `path:line` citations, strengths already unhobbled, and concrete hobbling risks per area.
4. **Prioritized Action Plan** — Ranked `P0–P4` changes paired with the repo's existing eval gate and expected cost/latency/accuracy impact.

## 4. Refactor with an eval gate

When asked to apply fixes rather than only audit:

1. **Measure baseline** — Run the repo's eval suite and record accuracy, cost/tokens, and latency.
2. **Change one class at a time** — Start with the lowest-scoring dimension (typically prompt/booster pruning, narrow-tool consolidation, or budget signaling).
3. **Verify against baseline** — Re-run the eval suite after each change. Keep only changes that preserve or improve score while reducing cost/latency.
4. **Add an issue-reporting hook** — For unattended harnesses lacking one, add a `report_issue` tool that logs environment defects (missing files, silent tool failures, broken credentials) into telemetry for future audits.
