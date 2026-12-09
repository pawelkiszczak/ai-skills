# OpenAI Agents SDK Unhobbling Overlay & Remediation Recipes

Disclosed framework overlay for Python (`openai-agents` / `from agents import ...`) and TypeScript (`@openai/agents`) repositories.

## 1. Handoff & agent-count check

OpenAI Agents SDK makes `handoffs=[...]` effortless—which makes org-chart multi-agent sprawl its #1 hobbling anti-pattern. Before keeping multiple agents wired by `handoffs`, verify whether a single `Agent` with clean tools (or optional `specialist.as_tool(...)`) avoids duplicate lookups and context handoff overhead.

Run the scanner in OpenAI Agents mode (or `--framework auto`):

```bash
python3 <skill-dir>/scripts/scan_harness.py /path/to/repo --framework openai-agents --format markdown
```

## 2. OpenAI Agents SDK dimension checks

Apply these checks on top of the 7 core dimensions in [`../SKILL.md`](../SKILL.md):

1. **Verification & Review** — Flag prompt verification rituals and LLM judge loops inside every turn. Use deterministic `@output_guardrail` / `@input_guardrail` functions and Pydantic `output_type` models to enforce hard invariants cheaply without extra model calls.
2. **Effort & Reasoning** — Flag ALL-CAPS boosters and `<thinking>` scaffolds. Use `ModelSettings(reasoning=Reasoning(effort="low" | "medium" | "high"))`.
3. **Process Guidance** — Measure `Agent(instructions=...)` length and dynamic instruction functions. Move branch-specific guidance out of the base prompt into on-demand tools or dynamic `instructions(ctx, agent)` callbacks.
4. **Tool Design** — Flag 15+ narrow `@function_tool` wrappers. Consolidate into composable tools (or hosted `CodeInterpreterTool` / shell / SQL) and keep narrow wrappers only for hard permission boundaries.
5. **Multi-Agent Calibration** — Audit `handoffs=[...]` carefully. Flag mandatory triage-agent -> specialist-agent org charts where a single agent with tools performs better and avoids duplicate fact-finding (+55% cost). Prefer `agent.as_tool(...)` for optional isolated subtasks.
6. **Resource & Time Signals** — Check `Runner.run(..., max_turns=...)` and `ModelSettings(max_tokens=...)`. Flag tight `max_turns` that raise `MaxTurnsExceeded` silently without warning, and surface remaining turns via `RunHooks` / dynamic `instructions` callback.
7. **Feedback & Eval Loop** — Check for a `report_issue` `@function_tool` (telemetry treated as untrusted data), explicit `Agent(name=...)` for OpenAI Traces clarity, and reproducible evals / deterministic mock-model unit tests.

## OpenAI Agents SDK scoring deltas

Apply against [`../RUBRIC.md`](../RUBRIC.md):

| Dimension | Positive Signal (Raise Toward 9–10) | Anti-Pattern Deduction |
| :--- | :--- | :--- |
| **1. Verification & Review** | Deterministic `input_guardrails` / `output_guardrails` + typed `output_type`. | `-2.0` to `-3.5` for LLM-based guardrails or critics firing on every step when deterministic code suffices. |
| **2. Effort & Reasoning** | `ModelSettings(reasoning=Reasoning(effort=...))` with 0 effort boosters. | `-1.5` to `-2.5` for shouting boosters without native `Reasoning(effort=...)`. |
| **5. Multi-Agent** | Single agent with tools, or optional `agent.as_tool(...)` delegation. | `-2.0` to `-3.5` for mandatory multi-hop `handoffs=[...]` org charts on routine tasks. |
| **6. Resource & Time** | Generous `max_tokens` + turn-aware dynamic instructions / `RunHooks` budget notice. | `-1.5` to `-2.5` for tight hidden `max_turns` terminating via `MaxTurnsExceeded`. |

---

## Drop-in Remediation Recipes

### Recipe 1: Replace ALL-CAPS boosters with `ModelSettings(reasoning=Reasoning(effort=...))`

```python
from openai.types.shared import Reasoning
from agents import Agent, ModelSettings

analyst = Agent(
    name="analyst_agent",
    model="gpt-5.4",
    instructions="Analyze the query using available tools and cite exact figures.",
    model_settings=ModelSettings(
        reasoning=Reasoning(effort="medium"),
        max_tokens=16384,
    ),
)
```

### Recipe 2: Replace mandatory `handoffs` org charts with optional `as_tool()` (or a single agent)

```python
# Instead of mandatory triage -> researcher -> writer handoffs:
# Keep one primary agent; expose heavy isolated subtasks as optional tools.
primary = Agent(
    name="support_agent",
    model="gpt-5.4",
    instructions="Resolve the user request directly; call deep_audit only for multi-quarter anomalies.",
    tools=[
        query_sql,
        deep_audit_agent.as_tool(
            tool_name="deep_audit",
            tool_description="Optional isolated audit for complex multi-quarter billing discrepancies.",
        ),
    ],
)
```

### Recipe 3: Deterministic guardrails + turn-budget awareness via `RunHooks`

```python
from dataclasses import dataclass
from agents import Agent, GuardrailFunctionOutput, RunContextWrapper, RunHooks, Runner, output_guardrail


@dataclass
class RunBudget:
    max_turns: int = 12
    turns_used: int = 0


class BudgetHooks(RunHooks[RunBudget]):
    async def on_agent_start(self, context: RunContextWrapper[RunBudget], agent: Agent) -> None:
        context.context.turns_used += 1


def budget_aware_instructions(ctx: RunContextWrapper[RunBudget], agent: Agent) -> str:
    remaining = ctx.context.max_turns - ctx.context.turns_used
    base = "Solve the task accurately using the provided tools."
    if remaining <= 2:
        return f"{base}\nBudget notice: ~{max(remaining, 0)} turns remain. Finalize and return your answer."
    return base


@output_guardrail
async def block_raw_secrets(ctx: RunContextWrapper[RunBudget], agent: Agent, output: str) -> GuardrailFunctionOutput:
    has_secret = "sk-" in output
    return GuardrailFunctionOutput(output_info={"secret_detected": has_secret}, tripwire_triggered=has_secret)


agent = Agent[RunBudget](
    name="budget_guarded_agent",
    model="gpt-5.4",
    instructions=budget_aware_instructions,
    output_guardrails=[block_raw_secrets],
)
# result = await Runner.run(agent, prompt, context=RunBudget(max_turns=12), max_turns=12, hooks=BudgetHooks())
```
