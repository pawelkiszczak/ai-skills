# Harness Anti-Patterns & Positive Replacements

Reference catalog distilled from Lance Martin, *"Unhobbling agent harnesses"* (`claude.dev/blog/unhobbling-agent-harnesses/`, Dec 8, 2026).

## Category 1: Patching gaps frontier models no longer have

| Anti-Pattern | Measured Cost (Article) | Positive Replacement |
| :--- | :--- | :--- |
| **Verification rituals** — Prescriptive prompts like *"double-check your work"* or mandatory re-lookups after actions. | **+23% cost/ticket**, 0 accuracy gain (Fig 2). | Verify *finished* work against explicit completion criteria in code or a final check; return specific failures with a retry cap. |
| **Redundant review steps** — Per-tool-call or per-stage evaluator/critic LLM calls. | **+89% cost/ticket**, 0 accuracy gain (Fig 3). | Replace intermediate critics with deterministic checks (e.g., numeric grounding, schema/geometry checks), async sampled auditing, or a single final completion check. |
| **Reasoning scaffolds** — `<brainstorm>` / `<scratchpad>` tags, *"think out loud"* instructions, dedicated `think` tools, or mid-stream `</think>` cutoffs. | Redundant with native interleaved thinking; asking to write out reasoning can trigger declines on Opus 5.5. | Use native thinking and the model's `effort` parameter. Gate any local-model `<think>` prefill or stream cutoff strictly to local server IDs. |

## Category 2: Telling the model *how* to solve problems

| Anti-Pattern | Measured Cost (Article) | Positive Replacement |
| :--- | :--- | :--- |
| **Fixed process guidance** — Hardcoded step-by-step workflows and bloated system prompts full of legacy rules. | Claude Code cut **>80%** of its system prompt with 0 eval loss; FLT replaced Prove2Me with git + SQL and finished faster using **1/3 output tokens** (Fig 5). | Give the goal, why it matters, and completion criteria. State *when* and *why* for any kept rule. Move branch-specific guidance into progressive on-demand skills. |
| **Narrow tools** — Overlapping single-purpose wrappers whose author pre-decides every action. | Caps model capability and bloats tool-schema context. | Provide general tools with simple interfaces (shell, SQL, code interpreter / programmatic tool calling). Keep narrow tools only to enforce a hard boundary or when evals prove a win. |
| **Mis-calibrated sub-agents** — Mandatory delegation to fixed specialist roles mirroring an org chart. | **+55% cost/ticket** from duplicate lookups when fact-finding delegation was mandated (Fig 6). | Offer sub-agents as optional; prefer one agent with progressive skills letting the model split work by context needed. |

## Category 3: Hiding or distorting resource signals

| Anti-Pattern | Measured Cost (Article) | Positive Replacement |
| :--- | :--- | :--- |
| **Undersized token budgets** — Tight `max_tokens` caps (especially with always-on thinking). | 6k vs 40k budget dropped late-shift resolution from **100% to 41%** (Fig 8). | Size output budgets generously for thinking models; keep hard limits as safety backstops. |
| **No sense of time / steps** — Hidden timeouts, turn limits, or tool-call caps. | Agent starts unfinishable work or stops prematurely with unused budget. | Surface real elapsed/remaining time, step, or tool-call budgets (e.g., a proactive nudge 2 turns before the cap) and state whether to finish fast or be thorough. |
| **Boosters** — Emphasis shouting (`IMPORTANT`, `MUST`, `CRITICAL`, `NEVER`, *"be extra careful"*). | **+11% cost/ticket** as an uncalibrated effort signal (Fig 9). | Control thoroughness via the native `effort` / `reasoning_effort` parameter; write calm, positive rules. |

## Bonus: Unattended environment reporting & eval-gated audits

- **Problem-reporting tool**: Give unattended agents a tool to report missing files, broken credentials, or silent tool failures. Stored reports turn hidden harness bugs into audit evidence.
- **Eval-gated auditing**: Planting 8 anti-patterns one by one and running `/claude-api prompt-audit` / `harness-audit` cut cost **~23%** while lifting accuracy **~0.8 points** (Fig 10). Always measure before and after on your own evals.
