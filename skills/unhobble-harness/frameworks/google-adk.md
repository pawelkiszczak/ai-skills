# Google ADK (`google-adk`) Unhobbling Overlay & Remediation Recipes

Disclosed framework overlay for Python (`google.adk`) and TypeScript (`@google/adk`) repositories.

## 1. Workflow-agent necessity check

Google ADK makes composing `SequentialAgent`, `LoopAgent`, and `ParallelAgent` trees easy—which frequently leads to over-engineered fixed DAGs and org-chart hierarchies around a frontier Gemini model. Before keeping nested workflow agents, verify whether a single `LlmAgent` with clean tools (plus deterministic callbacks) solves the task faster and cheaper.

Run the scanner in Google ADK mode (or `--framework auto`):

```bash
python3 <skill-dir>/scripts/scan_harness.py /path/to/repo --framework google-adk --format markdown
```

## 2. Google ADK dimension checks

Apply these checks on top of the 7 core dimensions in [`../SKILL.md`](../SKILL.md):

1. **Verification & Review** — Flag `LoopAgent` critic loops calling an LLM reviewer after every tool call or draft step. Replace with deterministic `after_tool_callback` / `after_model_callback` checks, Pydantic `output_schema`, or a single final completion check with a tight `max_iterations`.
2. **Effort & Reasoning** — Flag text-based `PlanReActPlanner` scaffolds on frontier thinking models, `<thinking>` prompt tags, and ALL-CAPS boosters. Prefer `BuiltInPlanner(thinking_config=types.ThinkingConfig(...))` (using `thinking_level` or generous `thinking_budget`).
3. **Process Guidance** — Measure `LlmAgent(instruction=...)` sizes and audit rigid `SequentialAgent(sub_agents=[...])` pipelines that micromanage reasoning stages. Collapse sequential LLM stages into one `LlmAgent` with clear goal and completion criteria.
4. **Tool Design** — Flag 15+ narrow function tools registered eagerly on one `LlmAgent`. Consolidate into composable tools (SQL, code execution, file/search primitives) and keep narrow wrappers only for hard security boundaries.
5. **Multi-Agent Calibration** — Flag mandatory `sub_agents=[...]` org charts causing redundant transfers and duplicate lookups. Prefer one `LlmAgent` with optional `AgentTool` delegation for isolated context subtasks.
6. **Resource & Time Signals** — Inspect `RunConfig(max_llm_calls=...)`, `LoopAgent(max_iterations=...)`, and `GenerateContentConfig(max_output_tokens=...)`. Surface remaining call/step budgets proactively via `before_model_callback` so the agent wraps up cleanly instead of hitting `max_llm_calls` blindly.
7. **Feedback & Eval Loop** — Check for an unattended `report_issue` tool (treating reports as untrusted diagnostic data) and ADK's built-in evaluation suite (`adk eval` / `AgentEvaluator` `.evalset.json` trajectory + response checks).

## Google ADK scoring deltas

Apply against [`../RUBRIC.md`](../RUBRIC.md):

| Dimension | Positive Signal (Raise Toward 9–10) | Anti-Pattern Deduction |
| :--- | :--- | :--- |
| **1. Verification & Review** | Deterministic `after_tool_callback` / `output_schema` checks. | `-2.5` to `-4.0` for `LoopAgent` per-step LLM critic loops. |
| **2. Effort & Reasoning** | `BuiltInPlanner(thinking_config=types.ThinkingConfig(...))` with 0 boosters. | `-1.5` to `-2.5` for `PlanReActPlanner` text scaffolding or shouting boosters on frontier thinking models. |
| **3. Process Guidance** | Lean `LlmAgent` with clear goal + completion criteria. | `-1.5` to `-3.0` for rigid `SequentialAgent` chains splitting one task into 4+ fixed LLM passes. |
| **5. Multi-Agent** | Single `LlmAgent` or optional `AgentTool` for isolated tasks. | `-2.0` to `-3.5` for mandatory `sub_agents` org-chart delegation. |
| **6. Resource & Time** | `before_model_callback` proactive remaining-call notice + generous `max_output_tokens`. | `-1.5` to `-2.5` for tight hidden `max_llm_calls` / `max_iterations` aborts. |

---

## Drop-in Remediation Recipes

### Recipe 1: Native `BuiltInPlanner` + `ThinkingConfig` instead of `PlanReActPlanner` & boosters

```python
from google.adk.agents import LlmAgent
from google.adk.planners import BuiltInPlanner
from google.genai import types

root_agent = LlmAgent(
    name="analyst_agent",
    model="gemini-3-pro-preview",
    instruction="Analyze the user's question using tools and cite exact sources.",
    planner=BuiltInPlanner(
        thinking_config=types.ThinkingConfig(
            include_thoughts=True,
            thinking_budget=8192,
        )
    ),
    generate_content_config=types.GenerateContentConfig(
        max_output_tokens=16384,
    ),
    tools=[query_warehouse, report_issue],
)
```

### Recipe 2: Proactive budget signaling & deterministic guardrails via `before_model_callback`

```python
from google.adk.agents.callback_context import CallbackContext
from google.adk.models import LlmRequest, LlmResponse
from google.genai import types


def make_budget_callback(max_llm_calls: int = 12, warn_remaining: int = 2):
    def before_model_callback(
        callback_context: CallbackContext,
        llm_request: LlmRequest,
    ) -> LlmResponse | None:
        calls = callback_context.state.get("llm_calls", 0) + 1
        callback_context.state["llm_calls"] = calls
        remaining = max_llm_calls - calls
        if remaining <= warn_remaining and not callback_context.state.get("budget_warned"):
            callback_context.state["budget_warned"] = True
            llm_request.append_instructions([
                f"Budget notice: ~{max(remaining, 0)} model calls remain. "
                "Finish tool calls and return your best final answer."
            ])
        return None

    return before_model_callback
```

### Recipe 3: Eval gate with `adk eval`

```bash
# Measure baseline before any unhobbling change, then re-run after each class of edits
adk eval ./my_agent ./evals/core.evalset.json --print_detailed_results
```
