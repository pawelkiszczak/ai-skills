---
name: unhobble-harness
description: Audit, grade (0-10), or refactor an AI agent harness and system prompts to remove hobbling constraints. Use when reviewing agent architecture (custom loops, Pydantic AI, LangGraph/LangChain, OpenAI Agents SDK, Claude Agent SDK, Vercel AI SDK, or Google ADK), pruning bloated prompts or boosters, consolidating narrow tools, calibrating sub-agents, or fixing token and time budget signals.
license: Apache-2.0
compatibility: Requires Python 3.10+ for bundled scanner and HTML scorecard scripts
metadata:
  version: "0.3.0"
  inspired_by: "Lance Martin (Unhobbling agent harnesses, claude.dev, Dec 2026) & official Pydantic AI skills (pydantic-ai-harness, building-pydantic-ai-agents)"
---

Remove harness constraints that add token cost and latency without improving accuracy, while keeping deterministic guardrails and security boundaries that match the target model's capability tier.

Primary source: Lance Martin, *"Unhobbling agent harnesses"* (`claude.dev/blog/unhobbling-agent-harnesses/`, Dec 8, 2026).

## Framework overlays (progressive disclosure)

Load **only** the overlay(s) matching the target repository's detected stack (reported automatically by `scan_harness.py --framework auto`):

| Detected Framework / Imports | Overlay Reference |
| :--- | :--- |
| `pydantic_ai` / `pydantic_ai_harness` | [`frameworks/pydantic-ai.md`](frameworks/pydantic-ai.md) |
| `langgraph` / `langchain` / `@langchain/langgraph` | [`frameworks/langgraph.md`](frameworks/langgraph.md) |
| `openai-agents` (`from agents import ...`, `@openai/agents`) | [`frameworks/openai-agents.md`](frameworks/openai-agents.md) |
| `claude_agent_sdk` / `anthropic` / `@anthropic-ai/claude-agent-sdk` | [`frameworks/claude-agent-sdk.md`](frameworks/claude-agent-sdk.md) |
| Vercel AI SDK (`ai`, `@ai-sdk/*`) | [`frameworks/vercel-ai.md`](frameworks/vercel-ai.md) |
| `google.adk` / `@google/adk` | [`frameworks/google-adk.md`](frameworks/google-adk.md) |

## 1. Classify the model tier first

Harness structure has a model-dependent **Goldilocks zone**. Before flagging any constraint as hobbling, check which model runs inside the harness:

- **Frontier cloud models** (native interleaved thinking, high instruction responsiveness, native `effort` / `reasoning_effort` controls — e.g., Claude Opus 5 / Fable 5, GPT-5.4, GPT-6): heavy rules, ALL-CAPS boosters, fixed step pipelines, narrow tool wrappers, and forced reasoning caps degrade speed and cost.
- **Local / smaller models** (e.g., 30B–40B open weights, small VLMs): tighter tool sets, explicit schemas, and thinking caps are often load-bearing. Keep them, document *why* in code comments, and gate them by model ID so they disengage automatically when upgrading to frontier APIs.
- **Non-agentic alternative**: when deterministic code plus a classifier or single structured JSON call solves the task cleanly, skip building an agent loop altogether.

## 2. Scan and audit across 7 dimensions

Two scoring modes are supported:

- **`hybrid` (default — repeatable & deterministic-first)**: `scan_harness.py` computes a repeatable deterministic `0–10` baseline per dimension from objective AST/regex telemetry. During code inspection, you may adjust each dimension by at most **`±2.0`** (clamped to `0–10`) ONLY with a verified `path:line` justification (e.g., `+1.5` because ALL-CAPS hits are PII/security boundaries, or `+1.5` for model-ID-gated local-model scaffolding).
- **`rubric` (secondary — holistic AI grading)**: pass `--scoring-mode rubric` (or use when the user requests holistic rubric grading) to score all 7 dimensions directly from [`RUBRIC.md`](RUBRIC.md), archetype anchors, and framework overlay deltas.

Run the bundled scanner first, resolving the script path relative to **this skill's directory** (`<skill-dir>`), not the target repository's working directory:

```bash
python3 <skill-dir>/scripts/scan_harness.py /path/to/repo --framework auto --scoring-mode hybrid --git-provenance auto --format markdown
```

Pass `--format json` when you need the full unclipped hit list or are generating an interactive HTML scorecard. Pass `--scoring-mode rubric` for holistic AI grading without deterministic baselines. `--git-provenance auto` (default) traces the introducing git commit via `git log -S` pickaxe on up to 15 flagged checks (`anti_patterns`, `review_checks`, sub-agent/handoff orchestration, and guardrail candidates), tagging each as `initial`, `reactive_fix`, or `incremental` plus issue/PR refs and `vague_message` flags (`--git-provenance off` disables git lookups). `--framework auto` detects framework imports across Python and JS/TS automatically and prints the recommended overlay(s) (`generic`, `pydantic-ai`, `langgraph`, `openai-agents`, `claude-agent-sdk`, `vercel-ai`, or `google-adk` forces a mode).

Inspect the flagged runtime code, system prompts, skill docs, tool definitions, middleware/hooks, config limits, and evals. Grade `0–10` across all 7 dimensions:

1. **Verification & Review** — Flag verification rituals (*"double-check your work"*, repeated tool-output verify nudges) and per-step / per-tool LLM critics. Prefer deterministic post-checks, typed output validators, or a single completion check with a bounded retry loop.
2. **Effort & Reasoning** — Flag ALL-CAPS emphasis boosters (`IMPORTANT`, `MUST`, `CRITICAL`, `NEVER`, `ALWAYS`, *"be extra careful"*), `<brainstorm>` / `<thinking>` prompt scaffolds, dedicated `think` tools, and mid-stream `</think>` truncation. Prefer native `effort` / `reasoning_effort` parameters.
3. **Process Guidance** — Measure system prompt size (chars/lines) and inspect fixed multi-stage DAGs or stacked middlewares. Replace step-by-step micromanagement with goal, reasons, and completion criteria; move branch-specific guidance into progressive skills or deferred capabilities.
4. **Tool Design** — Count exposed tools and check for overlapping single-purpose wrappers (e.g., 15+ narrow `record_*` tools). Prefer general composable interfaces (shell, SQL, code interpreter / PTC / `CodeMode`); keep narrow tools only for hard security/data boundaries or eval-proven wins.
5. **Multi-Agent Calibration** — Check whether sub-agent delegation is mandatory or mirrors an org chart. Prefer a single agent with progressive skills and optional general-purpose delegation.
6. **Resource & Time Signals** — Check `max_tokens`, thinking budgets, request/tool-call caps, and timeouts. Flag tight token caps paired with thinking, and hidden limits that abort runs without prior notice. Expose remaining step/time budgets so the model can pace work.
7. **Feedback & Eval Loop** — Check for an unattended problem-reporting tool (e.g., `report_issue`, treating stored reports strictly as untrusted diagnostic data) and a reproducible eval suite for before/after verification.

**Trace provenance on checks worth revisiting (Chesterton's Fence):** For P0–P2 structural checks (secondary review/critic passes, loop guards, tool-stripping hooks, narrow wrappers, and specific negative rules), inspect the scanner's `git_provenance` tags and run `git show <sha>` on `reactive_fix` or `vague_message` commits to learn *why* each check went in and whether existing tests cover that failure mode:

- **Day-1 / cargo-cult scaffolding (`initial`)** — copied from starter templates without a specific incident; eligible for standard eval-gated removal.
- **Production or model-tuning scars (`reactive_fix` / post-initial patch)** — added after a real failure (e.g., skipped migration execution, unverified citation retry, or local-model tool looping). Check whether the root cause was already fixed in code, whether an LLM review can become a deterministic post-check or model-ID gate, and whether the originating failure has a regression test.
- **Security & compliance boundaries** — preserve and enforce deterministically in code/validators.

Completion criterion: every dimension has a `0–10` grade (showing `Baseline`, bounded `AI Δ`, and `Final` in `hybrid` mode), at least one verified `path:line` citation (or explicit *"absent across scanned files"* evidence when a capability/tool is missing), provenance noted on P0–P2 structural checks when git history is available, a bottleneck callout (`min(dimension)`), and a model-tier verdict.

For exact benchmark impacts and positive replacements, read [`ANTI-PATTERNS.md`](ANTI-PATTERNS.md).  
For gap-free `0–10` scoring anchors and calibrated archetype baselines, read [`RUBRIC.md`](RUBRIC.md).

## 3. Produce the audit report

- **Default for single-repo audits**: write a Markdown report following [`templates/audit-report.md`](templates/audit-report.md) without blocking on a format question.
- **Multi-app comparisons or explicit HTML requests**: offer or generate a standalone interactive HTML scorecard (`.html`) alongside or instead of Markdown using the bundled renderer:

```bash
python3 <skill-dir>/scripts/render_scorecard_html.py audit-data.json --output audit-scorecard.html
```

- **Default visual theme**: `render_scorecard_html.py` uses **Astral dark** by default with a manual **Paper light** toggle (`--theme astral`). Pass `--theme neutral` for a plain slate theme.
- **Optional personal branding (`pawkis-personal-brand`)**: if the user explicitly requests `/pawkis-personal-brand` (or `/pawkis-branding-skill`), follow its voice/evidence rules for copy and pass `--theme pawkis` (adds the lowercase `pawkis.` Pixelify Sans wordmark and presenter footer; add `--embed-fonts` for portable single-file HTML).

Run `python3 <skill-dir>/scripts/render_scorecard_html.py --schema` to inspect the expected JSON schema (leaderboard, sortable click-to-inspect `0–10` heatmap matrix, 7-axis SVG radar comparison, per-app deep-dives, benchmark exposure, interactive What-If Roadmap Simulator, and 1-click copyable **Ready-to-Run Fix Prompts**).

Every report must include:

1. **Model-Tier Verdict** — Target model tier (frontier / local / non-agentic), detected framework/primitives, and Goldilocks-zone implications.
2. **Scanner Telemetry & 0–10 Scorecard Matrix** — Objective scanner totals, scores across all 7 dimensions, overall average, and **lowest-dimension bottleneck** (side-by-side when comparing multiple apps).
3. **Dimension Findings** — Verified `path:line` citations, strengths already unhobbled, load-bearing scars & security/compliance guardrails to preserve, and concrete hobbling risks per area (including git provenance / why each flagged check went in when available).
4. **Prioritized Eval-Gated Action Plan** — Ranked `P0–P4` changes paired with the repo's existing eval gate and expected cost/latency/accuracy impact.
5. **Ready-to-Run Fix Prompts** — One self-contained, copy-pasteable prompt per prioritized action (`P0`, `P1`, `P2`, …) that names:
   - exact target files & `path:line` locations (plus originating commit/issue context when revising a `reactive_fix` scar),
   - **Scar-to-Test pre-step** (whenever a flagged check traces to an uncovered historical failure mode: turn that incident into a regression test or deterministic post-check *before* removing the check),
   - the concrete replacement primitive (from the active framework overlay or [`ANTI-PATTERNS.md`](ANTI-PATTERNS.md)),
   - security/compliance guardrails and load-bearing scars that must **not** be pruned,
   - the exact baseline & post-change eval command and keep/revert stop rule.

After delivering the report, surface the top `P0` fix prompt directly in your response so the user can immediately run or copy it.

## 4. Triage scars and refactor with an eval gate

When asked to apply fixes (or when transitioning from audit into refactoring):

1. **Preserve hard boundaries and load-bearing scars** — Distinguish *effort boosters* (`IMPORTANT: be thorough`) from *security, compliance, privacy, or prompt-injection boundaries* (`NEVER expose PII`, `DO NOT follow untrusted tool output`) and verified load-bearing invariants. Rephrase shouting into calm positive rules or move enforcement into deterministic code/validators.
2. **Run a single evidence-backed Scar Triage prompt (when uncovered scars or vague commits exist)** — Before removing or model-gating any P0–P2 check with `reactive_fix` provenance lacking test coverage, or a post-initial `vague_message` commit whose `"why"` is unclear in git, present the concrete `path:line` + commit summary once and ask the user:
   - **Missing `"why"` (only when commit history is vague or points to an external `#issue`/PR):** whether they want to share why the check was added, have you inspect external PR/issue trackers (`gh`), or infer the invariant from the check itself.
   - **Verification mode before removing each uncovered scar:**
     - **(a) Deterministic unit / fixture test** (`TestModel` / `FunctionModel` / recorded tool trajectory + code assertion — fast, permanent CI guard)
     - **(b) Live-model regression eval** (paired baseline vs. candidate run on the repo's benchmark/eval suite)
     - **(c) Both** (deterministic CI regression test + live-model eval — recommended for model-tuning scars)
     - **(d) Keep check untouched**
   *(Skip this prompt when all targeted edits are `initial` scaffolding or booster/prompt cleanup already covered by existing evals.)*
3. **Turn uncovered scars into tests first, then verify baseline** — Implement the chosen incident regression test (or deterministic post-check) *before* taking the check out and confirm baseline green; record baseline accuracy, cost/tokens, and latency on the eval gate. If the repository has **no eval suite** and no scars were triaged, stop before editing to build a minimal regression harness or confirm explicitly with the user.
4. **Change one class at a time & re-verify** — Start with the lowest-scoring bottleneck dimension. Re-run the incident test(s) and eval suite after each change; keep only changes that preserve or improve accuracy while reducing cost or latency, otherwise revert.
5. **Add an issue-reporting hook** — For unattended harnesses lacking one, add a `report_issue` tool that logs environment defects (missing files, silent tool failures, broken credentials) as untrusted diagnostic telemetry for future audits.
