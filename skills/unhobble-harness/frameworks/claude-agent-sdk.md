# Claude Agent SDK / Anthropic SDK Unhobbling Overlay & Remediation Recipes

Disclosed framework overlay for Python (`claude_agent_sdk`, `anthropic`) and TypeScript (`@anthropic-ai/claude-agent-sdk`, `@anthropic-ai/sdk`) repositories.

## 1. Native-capability check

Claude Agent SDK already ships the core unhobbling primitives from Lance Martin's article (general shell/file tools, progressive `CLAUDE.md` & skills, native `effort`, and deterministic lifecycle hooks). Most hobbling in Claude Agent SDK repos comes from **layering redundant prompts, wrappers, or forced sub-agents on top of it**.

Run the scanner in Claude Agent SDK mode (or `--framework auto`):

```bash
python3 <skill-dir>/scripts/scan_harness.py /path/to/repo --framework claude-agent-sdk --format markdown
```

## 2. Claude Agent SDK dimension checks

Apply these checks on top of the 7 core dimensions in [`../SKILL.md`](../SKILL.md):

1. **Verification & Review** — Flag prompt verification rituals and per-tool LLM critics. Use deterministic `PostToolUse` or `Stop` hooks to run tests/linters/schema checks with a bounded retry loop.
2. **Effort & Reasoning** — Flag ALL-CAPS boosters (`IMPORTANT`, `MUST`, `CRITICAL`), `<brainstorm>` / `<thinking>` prompt scaffolds, and legacy `think` tools (asking frontier Claude models to write out reasoning can even trigger declines). Use `ClaudeAgentOptions(effort="low" | "medium" | "high")` or Anthropic adaptive thinking (`thinking={"type": "adaptive"}`).
3. **Process Guidance** — Measure `CLAUDE.md` and `system_prompt` sizes. Cut redundant rules already obeyed by default and move branch-specific runbooks into progressive on-demand skills rather than eager `append` system prompts.
4. **Tool Design** — Flag custom MCP servers exposing 20+ narrow CRUD wrappers when `Bash` / `Read` / `Edit` / SQL or Anthropic tool search (`defer_loading: true`) + Programmatic Tool Calling (PTC) handles the workflow more cleanly.
5. **Multi-Agent Calibration** — Flag forced specialist `agents={...}` definitions mirroring an org chart. Prefer the primary agent + progressive skills, keeping sub-agents optional for isolated context tasks.
6. **Resource & Time Signals** — Inspect `max_turns` (`error_max_turns`) and `max_budget_usd` (`error_max_budget_usd`) in `ClaudeAgentOptions`, plus `max_tokens` in raw Anthropic API calls. Avoid tight `max_tokens` paired with thinking, and use hooks to surface approaching turn/budget caps before abrupt termination.
7. **Feedback & Eval Loop** — Check for an unattended `report_issue` tool (treating stored reports strictly as untrusted diagnostic data) and an automated before/after eval suite.

## Claude Agent SDK scoring deltas

Apply against [`../RUBRIC.md`](../RUBRIC.md):

| Dimension | Positive Signal (Raise Toward 9–10) | Anti-Pattern Deduction |
| :--- | :--- | :--- |
| **1. Verification & Review** | Deterministic `PreToolUse` / `PostToolUse` / `Stop` hooks enforcing invariants. | `-2.0` to `-3.5` for prompt verify rituals or secondary critic calls. |
| **2. Effort & Reasoning** | `ClaudeAgentOptions(effort=...)` or adaptive thinking, 0 boosters/scaffolds. | `-2.0` to `-3.5` for `<thinking>`/`<brainstorm>` tags or dedicated `think` tool on Claude 5+. |
| **3. Process Guidance** | Lean `CLAUDE.md` + progressive skills (`setting_sources`). | `-1.5` to `-3.0` for >30 KB monolithic `CLAUDE.md` / `system_prompt` loaded every turn. |
| **4. Tool Design** | General primitives (`Bash`, `Read`, `Edit`, SQL) or `defer_loading: true` / PTC for large MCP catalogs. | `-1.5` to `-3.0` for 15+ overlapping narrow MCP tools eagerly loaded. |

---

## Drop-in Remediation Recipes

### Recipe 1: Native `effort`, generous caps, and deterministic security hooks in `ClaudeAgentOptions`

Move safety rules out of ALL-CAPS prompt shouting into deterministic `PreToolUse` hooks:

```python
from claude_agent_sdk import ClaudeAgentOptions, query
from claude_agent_sdk.types import HookContext, HookInput, HookJSONOutput, HookMatcher


async def block_destructive_bash(
    input_data: HookInput,
    tool_use_id: str | None,
    context: HookContext,
) -> HookJSONOutput:
    cmd = input_data.get("tool_input", {}).get("command", "")
    if "rm -rf /" in cmd or "--force" in cmd:
        return {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": "Blocked destructive command by deterministic security hook.",
            }
        }
    return {}


options = ClaudeAgentOptions(
    effort="high",
    max_turns=25,
    max_budget_usd=2.00,
    hooks={
        "PreToolUse": [
            HookMatcher(matcher="Bash", hooks=[block_destructive_bash]),
        ]
    },
)
```

### Recipe 2: Proactive turn-budget warning via a `PostToolUse` hook

```python
def make_turn_budget_hook(max_turns: int, warn_at_remaining: int = 3):
    state = {"calls": 0, "warned": False}

    async def warn_near_limit(
        input_data: HookInput,
        tool_use_id: str | None,
        context: HookContext,
    ) -> HookJSONOutput:
        state["calls"] += 1
        remaining = max_turns - state["calls"]
        if not state["warned"] and remaining <= warn_at_remaining:
            state["warned"] = True
            return {
                "systemMessage": (
                    f"Budget notice: ~{max(remaining, 0)} tool turns left before max_turns={max_turns}. "
                    "Finish verification and present your final result."
                )
            }
        return {}

    return warn_near_limit
```

### Recipe 3: Anthropic Messages API — generous `max_tokens` + `defer_loading` for large tool catalogs

```python
response = client.messages.create(
    model="claude-opus-5",
    max_tokens=16384,  # Never starve thinking with a tight 4k–6k cap
    thinking={"type": "adaptive"},
    output_config={"effort": "medium"},
    tools=[
        {"type": "tool_search_tool_regex_20251119", "name": "tool_search"},
        {"name": "archive_invoice", "description": "...", "input_schema": {...}, "defer_loading": True},
    ],
    messages=messages,
)
```
