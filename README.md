# ai-skills

A curated collection of agent skills for auditing, simplifying, and improving AI agent harnesses.

## Available Skills

| Skill | Best For | Inspired By |
| :--- | :--- | :--- |
| [`unhobble-harness`](skills/unhobble-harness/SKILL.md) | Framework-agnostic audit, `0–10` grading, and refactoring of any agent harness (LangGraph, Claude Platform, OpenAI, custom loops). | Lance Martin, [*"Unhobbling agent harnesses"*](https://claude.dev/blog/unhobbling-agent-harnesses/) (`claude.dev`, Dec 8, 2026) |
| [`unhobble-pydantic-ai`](skills/unhobble-pydantic-ai/SKILL.md) | Pydantic AI–specific audit, `0–10` grading, and idiomatic remediation using `defer_loading=True`, `CodeMode`, `Thinking(effort=...)`, `Hooks`, `DynamicWorkflow`, `ToolOutputLimits`, and `TestModel`. | Lance Martin's *"Unhobbling agent harnesses"* + the official Pydantic AI skills (`pydantic-ai-harness` & `building-pydantic-ai-agents`) |

---

### 1. [`unhobble-harness`](skills/unhobble-harness/SKILL.md) (Framework-Agnostic)

Audit, grade (`0–10`), and refactor an AI agent harness and its system prompts to remove constraints that add token cost and latency without improving accuracy.

```text
skills/unhobble-harness/
├── SKILL.md                   # Model-tier check, 7-dimension audit, report contract, eval-gated refactor
├── ANTI-PATTERNS.md           # 9 anti-patterns, measured benchmark costs, and positive replacements
├── RUBRIC.md                  # 0–10 scoring anchors and calibrated archetype baselines
├── templates/
│   └── audit-report.md        # Reusable Markdown audit report template
└── scripts/
    └── scan_harness.py        # Zero-dependency Python AST/regex scanner
```

### 2. [`unhobble-pydantic-ai`](skills/unhobble-pydantic-ai/SKILL.md) (Pydantic AI Variation)

A dedicated variation for `pydantic_ai` / `pydantic-ai-harness` repositories, inspired by both Lance Martin's unhobbling playbook and the official Pydantic AI skills (`pydantic-ai-harness` & `building-pydantic-ai-agents`).

```text
skills/unhobble-pydantic-ai/
├── SKILL.md                           # Pydantic AI 7-dimension audit, capability-necessity check & eval-gated refactor
├── REMEDIATION-RECIPES.md             # Drop-in recipes: defer_loading=True vs search_tools, CodeMode, Thinking, Hooks, report_issue
└── scripts/
    └── scan_pydantic_ai_harness.py    # Scanner detecting both anti-patterns and positive Pydantic AI primitives
```

#### The 7 Audit Dimensions (`0–10` Scale)

1. **Verification & Review** — Verification rituals and redundant per-step critics vs. deterministic or final completion checks.
2. **Effort & Reasoning** — Native `effort` / `Thinking(effort=...)` vs. ALL-CAPS boosters (`IMPORTANT`, `MUST`, `CRITICAL`) and reasoning scaffolds.
3. **Process Guidance** — Goal and completion criteria + progressive disclosure (`defer_loading=True` / skills) vs. monolithic system prompts and rigid DAGs.
4. **Tool Design** — General composable interfaces (shell, SQL, `CodeMode`) vs. overlapping single-purpose wrappers.
5. **Multi-Agent Calibration** — Single agent + progressive capabilities and optional delegation (`DynamicWorkflow`) vs. mandatory org-chart roles.
6. **Resource & Time Signals** — Generous token budgets, visible remaining step/time limits (`Hooks`), and `ToolOutputLimits`/compaction vs. hidden caps.
7. **Feedback & Eval Loop** — Unattended `report_issue` tool (with telemetry safety), explicit `Agent(name=...)`, and eval-gated verification.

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
ln -s "$PWD/ai-skills/skills/unhobble-pydantic-ai" ~/.agents/skills/unhobble-pydantic-ai
```

---

## Standalone Static Scanners

```bash
# Framework-agnostic scanner
python3 skills/unhobble-harness/scripts/scan_harness.py /path/to/repo --format markdown

# Pydantic AI–specific scanner (anti-patterns + positive capabilities + unnamed Agent checks)
python3 skills/unhobble-pydantic-ai/scripts/scan_pydantic_ai_harness.py /path/to/repo --format markdown
```

---

## Development & Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

[Apache-2.0](LICENSE)
