# ai-skills

A curated collection of agent skills for auditing, simplifying, and improving AI agent harnesses.

## Available Skill

### [`unhobble-harness`](skills/unhobble-harness/SKILL.md)

Audit, grade (`0–10` with bottleneck floor), and refactor any AI agent harness and its system prompts to remove constraints that add token cost and latency without improving accuracy—while keeping deterministic guardrails and security boundaries matched to the target model's capability tier.

Includes disclosed **framework overlays** loaded on demand when auditing:

| Framework | Languages | Overlay |
| :--- | :--- | :--- |
| **Pydantic AI** (`pydantic_ai`, `pydantic-ai-harness`) | Python | [`frameworks/pydantic-ai.md`](skills/unhobble-harness/frameworks/pydantic-ai.md) |
| **LangGraph / LangChain** (`langgraph`, `@langchain/langgraph`) | Python, TS/JS | [`frameworks/langgraph.md`](skills/unhobble-harness/frameworks/langgraph.md) |
| **OpenAI Agents SDK** (`openai-agents`, `@openai/agents`) | Python, TS/JS | [`frameworks/openai-agents.md`](skills/unhobble-harness/frameworks/openai-agents.md) |
| **Claude Agent SDK** (`claude_agent_sdk`, `@anthropic-ai/claude-agent-sdk`) | Python, TS/JS | [`frameworks/claude-agent-sdk.md`](skills/unhobble-harness/frameworks/claude-agent-sdk.md) |
| **Vercel AI SDK** (`ai`, `@ai-sdk/*`) | TS/JS | [`frameworks/vercel-ai.md`](skills/unhobble-harness/frameworks/vercel-ai.md) |
| **Google ADK** (`google.adk`, `@google/adk`) | Python, TS/JS | [`frameworks/google-adk.md`](skills/unhobble-harness/frameworks/google-adk.md) |

- **Inspired by:** Lance Martin, [*"Unhobbling agent harnesses"*](https://claude.dev/blog/unhobbling-agent-harnesses/) (`claude.dev`, Dec 8, 2026) and the official Pydantic AI skills (`building-pydantic-ai-agents` & `pydantic-ai-harness`).

```text
skills/unhobble-harness/
├── SKILL.md                           # Model-tier check, framework router, 7-dimension audit, safety/eval-gated refactor
├── ANTI-PATTERNS.md                   # 9 anti-patterns, measured costs, effort vs. security boundary guide
├── RUBRIC.md                          # Gap-free 0–10 scoring bands, bottleneck cap, calibrated archetypes
├── frameworks/
│   ├── pydantic-ai.md                 # Pydantic AI overlay, scoring deltas & recipes
│   ├── langgraph.md                   # LangGraph / LangChain overlay, scoring deltas & recipes
│   ├── openai-agents.md               # OpenAI Agents SDK overlay, scoring deltas & recipes
│   ├── claude-agent-sdk.md            # Claude Agent SDK / Anthropic overlay, scoring deltas & recipes
│   ├── vercel-ai.md                   # Vercel AI SDK overlay, scoring deltas & recipes
│   └── google-adk.md                  # Google ADK overlay, scoring deltas & recipes
├── templates/
│   └── audit-report.md                # Reusable Markdown audit report template (telemetry + P0–P4)
└── scripts/
    ├── scan_harness.py                # Zero-dep multi-language AST/regex scanner (--framework auto|generic|<fw>)
    └── render_scorecard_html.py       # Zero-dep standalone interactive HTML scorecard renderer
```

#### The 7 Audit Dimensions (`0–10` Scale)

1. **Verification & Review** — Verification rituals and redundant per-step critics vs. deterministic checks, typed validators, or a single final completion check.
2. **Effort & Reasoning** — Native `effort` / `Thinking` / `Reasoning` / `ThinkingConfig` vs. ALL-CAPS effort boosters and reasoning scaffolds (preserving security/compliance boundaries).
3. **Process Guidance** — Goal and completion criteria + progressive disclosure (`defer_loading=True`, skills, dynamic instructions) vs. monolithic system prompts and rigid DAGs.
4. **Tool Design** — General composable interfaces (shell, SQL, `CodeMode`, PTC, `activeTools`) vs. overlapping single-purpose wrappers.
5. **Multi-Agent Calibration** — Single agent + progressive capabilities and optional delegation (`as_tool`, `AgentTool`, `DynamicWorkflow`) vs. mandatory org-chart handoffs/crews.
6. **Resource & Time Signals** — Generous token budgets, proactive remaining step/time notices (`RemainingSteps`, `prepareStep`, `before_model_request`, `before_model_callback`), and output compaction vs. hidden caps.
7. **Feedback & Eval Loop** — Unattended `report_issue` tool (with telemetry safety), clean tracing, deterministic tests (`TestModel`, `MockLanguageModel`), and eval-gated verification (`adk eval`, `pydantic_evals`, LangSmith).

---

## Installation

### Via Skills CLI (Claude Code, Codex, Cursor, Antigravity, etc.)

```bash
npx skills add pawelkiszczak/ai-skills
```

### Manual Installation

```bash
git clone https://github.com/pawelkiszczak/ai-skills.git
ln -s "$PWD/ai-skills/skills/unhobble-harness" ~/.agents/skills/unhobble-harness
```

---

## Standalone Scripts

```bash
# Multi-language static scanner (auto-detects frameworks; or force --framework generic|pydantic-ai|langgraph|openai-agents|claude-agent-sdk|vercel-ai|google-adk)
python3 skills/unhobble-harness/scripts/scan_harness.py /path/to/repo --framework auto --format markdown

# Full unclipped JSON telemetry
python3 skills/unhobble-harness/scripts/scan_harness.py /path/to/repo --format json

# Inspect HTML scorecard input schema and render standalone interactive HTML
python3 skills/unhobble-harness/scripts/render_scorecard_html.py --schema > audit-data.json
python3 skills/unhobble-harness/scripts/render_scorecard_html.py audit-data.json --output audit-scorecard.html
```

---

## Development & Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

[Apache-2.0](LICENSE)
