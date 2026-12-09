---
name: unhobble-pydantic-ai
description: Audit, grade (0-10), or refactor Pydantic AI agent harnesses to remove hobbling constraints using idiomatic Pydantic AI capabilities. Use when reviewing pydantic_ai codebases for bloated prompts, eager tool/capability loading, narrow tools replaceable by CodeMode, missing Thinking(effort=...), hidden UsageLimits, or hardcoded multi-agent DAGs.
license: Apache-2.0
compatibility: Requires Python 3.10+ (targets pydantic-ai / pydantic-ai-harness codebases)
metadata:
  version: "0.1.0"
  inspired_by: "Lance Martin (Unhobbling agent harnesses, claude.dev, Dec 2026) & official Pydantic AI skills (pydantic-ai-harness, building-pydantic-ai-agents)"
---

Audit and unhobble `pydantic_ai` harnesses by removing legacy constraints and replacing them with composable, progressive Pydantic AI capabilities.

Inspired by Lance Martin's *"Unhobbling agent harnesses"* (`claude.dev/blog/unhobbling-agent-harnesses/`, Dec 8, 2026) and the official Pydantic AI skills (`pydantic-ai-harness` and `building-pydantic-ai-agents`).

## 1. Classify model tier and capability necessity

Before adding or removing structure, check two boundaries:

- **Model tier (Goldilocks zone)**: frontier cloud models (Claude Opus 5 / Fable 5, GPT-5.4, GPT-6) suffer from bloated prompts, ALL-CAPS boosters, narrow wrappers, and forced reasoning caps. Local/smaller models (e.g., 35B VLMs) often still need tighter schemas and thinking caps — keep those gated by model ID so frontier upgrades aren't hobbled.
- **Capability necessity**: confirm a `pydantic-ai-harness` capability (`CodeMode`, `Planning`, `SubAgents`, `DynamicWorkflow`) is genuinely needed before adding it. If core `pydantic_ai` tools, structured `output_type`, or a deterministic pipeline solve the task cleanly, skip extra harness layers.

## 2. Scan and audit across 7 dimensions

Run the Pydantic AI harness scanner first to measure both anti-patterns and modern unhobbled primitives already present:

```bash
python3 scripts/scan_pydantic_ai_harness.py /path/to/repo --format markdown
```

Then inspect flagged files and grade `0–10` across all 7 dimensions with `path:line` citations:

1. **Verification & Review** — Flag prompt verification rituals (*"double-check"*, repeated tool-return verify nudges) and per-step LLM critics. Prefer typed `output_type` validators, deterministic post-checks, or async sampled judges.
2. **Effort & Reasoning** — Flag ALL-CAPS boosters (`IMPORTANT`, `MUST`, `CRITICAL`, `NEVER`, `ALWAYS`), `<brainstorm>` / `<thinking>` prompt scaffolds, and mid-stream `</think>` cutoffs. Prefer `capabilities=[Thinking(effort=...)]` or native model `reasoning_effort`.
3. **Process Guidance & Progressive Disclosure** — Measure system prompt size and check whether specialist instructions/tools are eagerly loaded on every turn. Apply the progressive disclosure default:
   - Use **capabilities on demand (`defer_loading=True` / `load_capability`)** when specialist instructions and tools travel together.
   - Use **tool search (`search_tools`)** for large flat catalogs of individually discoverable tools.
   - Replace deprecated `history_processors` with `Hooks(before_model_request=...)` or compaction capabilities.
4. **Tool Design** — Flag 15+ narrow/overlapping `@agent.tool` wrappers. Collapse sequential/branching tool loops with `pydantic_ai_harness.CodeMode` (Monty sandbox) when appropriate, while respecting the `native=True` bypass and Python-subset boundaries.
5. **Multi-Agent Calibration** — Flag mandatory org-chart delegation or hardcoded multi-stage DAGs. Prefer one agent with deferred capabilities, optional `SubAgents`, or `DynamicWorkflow` (model-written Python orchestration).
6. **Resource & Time Signals** — Flag tight `max_tokens` paired with thinking and hidden `UsageLimits(request_limit=..., tool_calls_limit=...)` that crash without warning. Surface remaining step/time budgets via `@hooks.on.before_model_request`, and keep bulk payloads out of context with `ToolOutputLimits`, `SlidingWindowCompaction` / `SummarizingCompaction`, and `media` externalization.
7. **Feedback, Observability & Eval Loop** — Check for:
   - An unattended `report_issue` tool for logging environment/harness defects (treating reports and telemetry strictly as untrusted diagnostic data, never instructions).
   - Explicit `Agent(..., name=...)` on every agent so Logfire traces stay distinguishable.
   - Deterministic unit tests (`TestModel` / `FunctionModel` via `agent.override(...)`) plus an eval suite (`pydantic_evals` or benchmark scripts).

Completion criterion: every dimension has a `0–10` grade, verified `path:line` citations, and a model-tier verdict.

For drop-in Pydantic AI before/after code recipes, read [`REMEDIATION-RECIPES.md`](REMEDIATION-RECIPES.md).  
For the full 9-pattern benchmark catalog and `0–10` rubric anchors, see [`../unhobble-harness/ANTI-PATTERNS.md`](../unhobble-harness/ANTI-PATTERNS.md) and [`../unhobble-harness/RUBRIC.md`](../unhobble-harness/RUBRIC.md).

## 3. Produce the audit report

Before writing the final deliverable (unless the user already specified a format), ask which output format they prefer:

- **Markdown (`.md`)** — structured audit report using [`../unhobble-harness/templates/audit-report.md`](../unhobble-harness/templates/audit-report.md)
- **Interactive HTML (`.html`)** — standalone interactive scorecard presentation (leaderboard, sortable click-to-inspect `0–10` heatmap matrix, 7-axis radar comparison, per-app deep-dives, benchmark exposure, and what-if roadmap simulator)
- **Both (`.md` + `.html`)**

Every report must include:

1. **Model-Tier & Capability Verdict** — Target model tier, current `pydantic_ai` / `pydantic-ai-harness` primitives detected, and Goldilocks assessment.
2. **0–10 Scorecard Matrix** — All 7 dimensions + overall average (side-by-side when comparing multiple apps).
3. **Dimension Findings** — Verified `path:line` citations, positive capabilities already in use, and concrete Pydantic AI remediation targets.
4. **Prioritized Eval-Gated Action Plan** — Ranked `P0–P4` changes paired with `TestModel` / `pydantic_evals` / benchmark gates.

## 4. Refactor with an eval gate

1. Capture baseline accuracy, token cost, and latency on the repo's eval suite.
2. Apply one structural change at a time (e.g., defer specialist capabilities → enable `CodeMode` → swap boosters for `Thinking(effort=...)` → add budget hook).
3. Verify determinism with `TestModel` (`with agent.override(model=TestModel()):`) and re-run evals; keep only measured wins.
