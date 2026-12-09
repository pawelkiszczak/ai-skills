# ai-skills

A curated collection of agent skills for auditing, simplifying, and improving AI agent harnesses.

## Available Skills

### [`unhobble-harness`](skills/unhobble-harness/SKILL.md)

Audit, grade (`0–10`), and refactor an AI agent harness and its system prompts to remove constraints that add token cost and latency without improving accuracy.

Inspired by Lance Martin's playbook, [*"Unhobbling agent harnesses"*](https://claude.dev/blog/unhobbling-agent-harnesses/) (`claude.dev`, Dec 8, 2026).

#### What's included

```text
skills/unhobble-harness/
├── SKILL.md                   # Entry point: model-tier check, 7-dimension audit, report contract, eval-gated refactor
├── ANTI-PATTERNS.md           # 9 anti-patterns, measured benchmark costs, and positive replacements
├── RUBRIC.md                  # 0–10 scoring anchors and calibrated archetype baselines
├── templates/
│   └── audit-report.md        # Reusable Markdown audit report template
└── scripts/
    └── scan_harness.py        # Zero-dependency Python AST/regex scanner for prompt bloat, boosters, tools & limits
```

#### The 7 Audit Dimensions (`0–10` Scale)

1. **Verification & Review** — Verification rituals and redundant per-step critics vs. deterministic or final completion checks.
2. **Effort & Reasoning** — Native `effort` / thinking vs. ALL-CAPS boosters (`IMPORTANT`, `MUST`, `CRITICAL`) and reasoning scaffolds.
3. **Process Guidance** — Goal and completion criteria vs. monolithic system prompts and rigid step DAGs.
4. **Tool Design** — General composable interfaces (shell, SQL, code interpreter) vs. overlapping single-purpose wrappers.
5. **Multi-Agent Calibration** — Single agent + progressive skills and optional delegation vs. mandatory org-chart roles.
6. **Resource & Time Signals** — Generous token budgets and visible remaining step/time limits vs. hidden caps.
7. **Feedback & Eval Loop** — Unattended problem-reporting tool (`report_issue`) and eval-gated before/after verification.

---

## Installation

### Via Skills CLI (Claude Code, Codex, Cursor, Antigravity, etc.)

```bash
npx skills add pawelkiszczak/ai-skills
```

### Manual Installation

Clone this repository and copy or symlink the skill into your global or project skills folder:

```bash
git clone https://github.com/pawelkiszczak/ai-skills.git
ln -s "$PWD/ai-skills/skills/unhobble-harness" ~/.agents/skills/unhobble-harness
```

---

## Usage

### In your coding agent

Invoke `/unhobble-harness` (or ask your agent to *"audit and grade this agent harness"*):

- Audits prompts, tool surfaces, verification/review loops, sub-agent configs, token/time limits, and evals with exact `path:line` citations.
- Produces a structured Markdown audit report with a `0–10` scorecard matrix and a prioritized `P0–P4` eval-gated action plan (plus an interactive HTML scorecard deck for multi-app comparisons).

### Standalone static scanner

Run the bundled zero-dependency Python scanner directly on any repository:

```bash
python3 skills/unhobble-harness/scripts/scan_harness.py /path/to/repo --format markdown
python3 skills/unhobble-harness/scripts/scan_harness.py /path/to/repo --format json
```

---

## Development & Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

[Apache-2.0](LICENSE)
