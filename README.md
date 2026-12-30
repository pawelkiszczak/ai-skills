<div align="center">

# `ai-skills`

**Audit, grade (`0–10`), and unhobble AI agent harnesses across every major framework.**

Remove legacy prompt bloat, shouting boosters, narrow tool sprawl, redundant critics, and hidden turn caps—while keeping deterministic guardrails and security boundaries matched to your model tier.

[![CI](https://github.com/pawelkiszczak/ai-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/pawelkiszczak/ai-skills/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](skills/unhobble-harness/scripts/scan_harness.py)
[![Zero Dependencies](https://img.shields.io/badge/Scripts-Zero%20Dependencies-10b981.svg)](#standalone-cli-tools)

[Quick Start](#-quick-start) · [Screenshots](#-visual-tour) · [Supported Frameworks](#-supported-frameworks) · [7 Dimensions](#-the-7-audit-dimensions) · [CLI Tools](#-standalone-cli-tools)

</div>

<br />

<p align="center">
  <img src="docs/assets/scorecard-overview.png" alt="Interactive Unhobbling Harness Scorecard — Leaderboard, 0–10 Heatmap Matrix, 7-Axis SVG Radar Comparison, and What-If Roadmap Simulator" width="100%" />
</p>

---

## 🧭 Available Skills

| Skill | What It Does | Inspired By |
| :--- | :--- | :--- |
| [`unhobble-harness`](skills/unhobble-harness/SKILL.md) | Audit, grade (`0–10`), and simplify existing AI agent harnesses across 6 frameworks (with zero-dep scanner & interactive HTML scorecard). | Lance Martin, [*"Unhobbling agent harnesses"*](https://claude.dev/blog/unhobbling-agent-harnesses/) (`claude.dev`, Dec 8, 2026) & Pydantic AI skills |
| [`idea-to-agent`](skills/idea-to-agent/SKILL.md) | Guide an AI agent use case from idea to sustained production through a 5-phase, 13-step delivery playbook (prioritization, Day-1 ARD, acceptance criteria, snapshot evals, hillclimbing, shadow mode, go-live & sustain). | Abby Sticha & Anthropic FDE, [*"How Anthropic's engineers turn ideas into AI agents"*](https://claude.com/resources/articles/how-anthropics-engineers-turn-ideas-into-ai-agents) (`claude.com`, Dec 7, 2026) |
| [`unslop-ui`](skills/unslop-ui/SKILL.md) | Query target screen, active passes, and output mode, then strip UI slop across up to 6 ordered passes (visual hierarchy, 24px/1.5px outline icons, 5-token 60-30-10 color, 8pt spacing tokens, 4-style type scale, and floating-layer Liquid Glass) with an interactive before/after HTML comparator or Markdown audit. | Apple HIG (Liquid Glass, concentric geometry, 44pt targets), 8-point grid & WCAG AA (`4.5:1`) |

---

## ✨ Why `unhobble-harness`?

Agent harnesses often accumulate rules, critics, wrappers, and caps built to patch older models. On modern frontier models, those constraints add **11%–89% token cost and latency** without improving accuracy—while on smaller local models, some guardrails are still load-bearing.

Inspired by Lance Martin's [*"Unhobbling agent harnesses"*](https://claude.dev/blog/unhobbling-agent-harnesses/) (`claude.dev`, Dec 8, 2026) and the official Pydantic AI skills, [`unhobble-harness`](skills/unhobble-harness/SKILL.md) gives your coding agent a repeatable, evidence-backed workflow:

- **Model-Tier Goldilocks Check** — Classifies frontier cloud models vs. local/smaller models vs. non-agentic pipelines *before* recommending removals.
- **Zero-Dep Multi-Language Static Scanner** — Auto-detects frameworks via AST/import analysis (Python, TypeScript/JS, Go, Rust, YAML, `.j2`, Markdown) and outputs exact `path:line` telemetry.
- **Progressive Framework Overlays** — Keeps `SKILL.md` lean and loads only the matching framework guide (`Pydantic AI`, `LangGraph`, `OpenAI Agents SDK`, `Claude Agent SDK`, `Vercel AI SDK`, `Google ADK`) on demand.
- **Deterministic-First Scoring (`hybrid` default + `rubric` mode)** — Computes repeatable deterministic `0–10` baselines from AST/regex telemetry and bounds AI adjustments to `±2.0` with cited `path:line` justifications (or switch to `--scoring-mode rubric` for holistic AI grading).
- **Gap-Free `0–10` Rubric + Bottleneck Cap** — Calibrated archetype baselines plus a bottleneck rule (`min < 4.0` caps headline status at *Hobbled*) so averages never mask a P0 blocker.
- **Eval-Gated & Scar-Aware Refactoring** — Uses `git log -S` pickaxe provenance (`--git-provenance auto`) to distinguish day-1 template boilerplate from production scars, turns uncovered incident patches into regression tests *before* removal, and preserves security/compliance/PII boundaries.
- **Ready-to-Run Fix Prompts** — Every audit report (both Markdown and interactive HTML) generates self-contained, eval-gated fix prompts per `P0–P4` item—with 1-click copy buttons for individual fixes or a combined prompt for checked What-If Simulator items.
- **Astral Dark + Paper Light Interactive HTML** — Defaults to **Astral dark** with a manual **Paper light** toggle, optional `--theme pawkis` personal branding, and offline single-file portability.

---

## 🚀 Quick Start

### Install via Skills CLI (Claude Code, Codex, Cursor, Antigravity, etc.)

```bash
npx skills add pawelkiszczak/ai-skills
```

### Manual Symlink Install

```bash
git clone https://github.com/pawelkiszczak/ai-skills.git
ln -s "$PWD/ai-skills/skills/unhobble-harness" ~/.agents/skills/unhobble-harness
ln -s "$PWD/ai-skills/skills/idea-to-agent" ~/.agents/skills/idea-to-agent
ln -s "$PWD/ai-skills/skills/unslop-ui" ~/.agents/skills/unslop-ui
```

### Example Prompts

> *"Use `unslop-ui` to strip emojis, gradients, and off-grid spacing from this screen, apply Liquid Glass to floating controls, and render an interactive before/after HTML comparison."*
>
> *"Use `idea-to-agent` to run Phase 1 prioritization and readiness checkpoints on this workflow, then draft a Day-1 ARD."*
>
> *"Audit this repository with `unhobble-harness` and give me a `0–10` scorecard with `path:line` citations."*
>
> *"Compare our 4 agent services with `unhobble-harness` and generate an interactive HTML scorecard."*
>
> *"Use `unhobble-harness` to prune ALL-CAPS effort boosters and defer specialist capabilities—gated on our pytest evals."*

---

## 📸 Visual Tour

> The hero screenshot above shows the **Leaderboard & Sortable `0–10` Heatmap Matrix**, **7-Axis SVG Radar Comparison** (dashed green line = live What-If projection), and **What-If Roadmap Simulator**.

### Per-App Deep-Dive — Guardrails, Benchmark Exposure & Ready-to-Run Fix Prompts

Click any row to inspect scanner telemetry, strengths already unhobbled, security/compliance guardrails to preserve, hobbling risks paired with benchmark impacts, and **1-click copyable fix prompts** for every `P0–P4` action:

<p align="center">
  <img src="docs/assets/scorecard-deepdive.png" alt="Interactive HTML Scorecard Deep-Dive Card" width="100%" />
</p>

### Zero-Dependency Static Scanner (`scan_harness.py`)

Automatically detects the framework, recommends the right overlay, extracts Python AST prompt constants (`Assign`, `AnnAssign`, inline `instructions=`, `@*.instructions`), flags unnamed `Agent(...)` calls, and prints exact `path:line` signal locations:

<p align="center">
  <img src="docs/assets/scanner-cli.png" alt="scan_harness.py CLI Markdown Output" width="92%" />
</p>

---

## 🧩 Supported Frameworks

`scan_harness.py --framework auto` detects imports across Python and JS/TS automatically and points the agent to the matching disclosed overlay:

| Framework | Languages | Overlay & Recipes | Key Unhobbling Primitives |
| :--- | :--- | :--- | :--- |
| **Pydantic AI** (`pydantic_ai`, `pydantic-ai-harness`) | Python | [`frameworks/pydantic-ai.md`](skills/unhobble-harness/frameworks/pydantic-ai.md) | `Capability(..., defer_loading=True)`, `CodeMode`, `Thinking(effort=...)`, `Hooks`, `ProcessHistory`, `ToolOutputLimits`, `TestModel` |
| **LangGraph / LangChain** (`langgraph`, `@langchain/langgraph`) | Python, TS/JS | [`frameworks/langgraph.md`](skills/unhobble-harness/frameworks/langgraph.md) | `RemainingSteps` pre-cap notices, minimal `create_react_agent` vs. rigid `StateGraph` DAGs, `with_structured_output` |
| **OpenAI Agents SDK** (`openai-agents`, `@openai/agents`) | Python, TS/JS | [`frameworks/openai-agents.md`](skills/unhobble-harness/frameworks/openai-agents.md) | `ModelSettings(reasoning=Reasoning(effort=...))`, optional `as_tool()` vs. mandatory `handoffs`, deterministic guardrails, `RunHooks` |
| **Claude Agent SDK** (`claude_agent_sdk`, `anthropic`) | Python, TS/JS | [`frameworks/claude-agent-sdk.md`](skills/unhobble-harness/frameworks/claude-agent-sdk.md) | `ClaudeAgentOptions(effort=..., max_turns=..., max_budget_usd=...)`, `PreToolUse`/`PostToolUse` hooks, `defer_loading`, adaptive thinking |
| **Vercel AI SDK** (`ai`, `@ai-sdk/*`) | TS/JS | [`frameworks/vercel-ai.md`](skills/unhobble-harness/frameworks/vercel-ai.md) | `stopWhen: stepCountIs(n)`, `prepareStep` budget notices & `activeTools` scoping, `providerOptions` effort, `MockLanguageModel` |
| **Google ADK** (`google.adk`, `@google/adk`) | Python, TS/JS | [`frameworks/google-adk.md`](skills/unhobble-harness/frameworks/google-adk.md) | `BuiltInPlanner(ThinkingConfig)` vs. `PlanReActPlanner`, `LlmAgent` + `AgentTool` vs. nested workflow trees, `before_model_callback`, `adk eval` |
| **Custom / Generic Harnesses** | Python, TS/JS, Go, Rust | [`SKILL.md`](skills/unhobble-harness/SKILL.md) | Framework-agnostic 7-dimension audit, `ANTI-PATTERNS.md`, and `RUBRIC.md` |

---

## 📊 The 7 Audit Dimensions

| # | Dimension | What Gets Flagged | Unhobbled Target |
| :-: | :--- | :--- | :--- |
| **1** | **Verification & Review** | Verification rituals (*"double-check"*), per-step LLM critics (`+23%` to `+89%` cost) | Deterministic post-checks, typed validators, or single bounded final check |
| **2** | **Effort & Reasoning** | ALL-CAPS effort boosters (`+11%` cost), `<brainstorm>`/`<thinking>` tags, `</think>` cutoffs | Native `effort` / `reasoning_effort` / `Thinking` params; calm positive rules |
| **3** | **Process Guidance** | Monolithic >35–100 KB system prompts, rigid multi-stage DAGs | Goal + completion criteria; progressive skills & deferred capabilities |
| **4** | **Tool Design** | 15–40+ overlapping narrow CRUD wrappers | General composable tools (shell, SQL, `CodeMode`, PTC, tool search) |
| **5** | **Multi-Agent Calibration** | Mandatory org-chart handoffs & specialist hierarchies (`+55%` cost) | Single agent + progressive skills; optional general/isolated delegation |
| **6** | **Resource & Time Signals** | Tight `max_tokens` starving thinking, hidden turn/request caps | Generous thinking budgets + proactive pre-cap notices + output compaction |
| **7** | **Feedback & Eval Loop** | Missing eval gate, no environment issue reporting, unnamed traces | Unattended `report_issue` (untrusted telemetry), named agents, automated evals |

---

## 🛠️ Standalone CLI Tools

All bundled scripts use **Python 3.10+ stdlib only**—zero `pip install` required:

```bash
# 1. Scan any repository (hybrid deterministic baseline + git pickaxe provenance by default)
python3 skills/unhobble-harness/scripts/scan_harness.py /path/to/repo --framework auto --scoring-mode hybrid --git-provenance auto --format markdown

# Use holistic rubric mode, force a framework overlay, or emit full unclipped JSON
python3 skills/unhobble-harness/scripts/scan_harness.py /path/to/repo --scoring-mode rubric --framework langgraph --format json

# Optional deterministic CI gate (zero LLM calls; exits 2 if baseline drops below threshold)
python3 skills/unhobble-harness/scripts/scan_harness.py . --fail-below 6.5 --fail-min-below 4.0

# 2. Render a standalone interactive HTML scorecard (Astral dark + Paper light toggle by default)
python3 skills/unhobble-harness/scripts/render_scorecard_html.py --schema > audit-data.json
python3 skills/unhobble-harness/scripts/render_scorecard_html.py audit-data.json --output audit-scorecard.html

# Optional: add pawkis-personal-brand wordmark & footer (--theme pawkis) or plain slate (--theme neutral)
python3 skills/unhobble-harness/scripts/render_scorecard_html.py audit-data.json --theme pawkis --embed-fonts --output audit-scorecard-pawkis.html

# 3. Render an interactive Before/After UI comparison (Split Slider, Side-by-Side, A/B Flip)
python3 skills/unslop-ui/scripts/render_before_after_html.py --schema > comparison.json
python3 skills/unslop-ui/scripts/render_before_after_html.py comparison.json --output unslop-before-after.html
```

---

## 📂 Repository Structure

```text
ai-skills/
├── docs/assets/                       # README screenshots (scorecard + CLI)
├── skills/
│   ├── idea-to-agent/                 # 5-phase, 13-step agent delivery playbook & ARD templates
│   ├── unslop-ui/
│   │   ├── SKILL.md                   # 6-pass UI cleanup workflow & completion checks
│   │   ├── RECIPES.md                 # Disclosed CSS/Tailwind, SVG refraction, SwiftUI & contrast math
│   │   └── scripts/
│   │       └── render_before_after_html.py  # Offline interactive Before/After HTML comparator
│   └── unhobble-harness/
│       ├── SKILL.md                   # Core workflow, model-tier check, framework router, eval-gated refactor
│       ├── ANTI-PATTERNS.md           # 9 anti-patterns, measured benchmark costs, effort vs. security guide
│       ├── RUBRIC.md                  # Gap-free 0–10 rubric bands, bottleneck cap, 7 calibrated archetypes
│       ├── frameworks/                # Disclosed framework overlays (loaded on demand)
│       │   ├── pydantic-ai.md
│       │   ├── langgraph.md
│       │   ├── openai-agents.md
│       │   ├── claude-agent-sdk.md
│       │   ├── vercel-ai.md
│       │   └── google-adk.md
│       ├── templates/
│       │   └── audit-report.md        # Markdown report template (telemetry + bottleneck + P0–P4)
│       └── scripts/
│           ├── scan_harness.py        # Multi-language AST/regex static scanner
│           └── render_scorecard_html.py   # Offline interactive HTML scorecard generator
└── tests/                             # Zero-dependency unittest suite (runs in CI)
```

---

## 🧪 Development & Testing

```bash
python3 -m unittest discover -s tests -v
```

## 📄 License

[Apache-2.0](LICENSE)
