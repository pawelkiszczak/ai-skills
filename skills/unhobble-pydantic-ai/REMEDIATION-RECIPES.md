# Pydantic AI Unhobbling Remediation Recipes

Drop-in `pydantic_ai` and `pydantic-ai-harness` replacements for the most common harness anti-patterns.

## 1. Progressive disclosure: `defer_loading=True` vs. tool search

Keep the base prompt small (identity, global safety, routing). Push specialist instructions + tools behind `Capability(..., defer_loading=True)`:

```python
from pydantic_ai import Agent
from pydantic_ai.capabilities import Capability

billing = Capability(
    id='billing',
    description='Invoice lookup and refund policy tools and rules.',
    instructions='Check invoice status before proposing a refund.',
    defer_loading=True,
)

@billing.tool_plain
def lookup_invoice(invoice_id: str) -> dict: ...

agent = Agent(
    'anthropic:claude-sonnet-4-6',
    name='support_agent',
    instructions='Answer user support requests accurately.',
    capabilities=[billing],
)
```

- Use **`defer_loading=True` (`load_capability`)** when specialist instructions and tools travel together.
- Use **tool search (`search_tools`)** when you have a large flat catalog of individually discoverable tools without shared instructions.

## 2. Collapse narrow tool chains with `CodeMode`

When an agent loops across many narrow tools, wrap client-side tools in `CodeMode` (`uv add "pydantic-ai-harness[codemode]"`):

```python
from pydantic_ai import Agent
from pydantic_ai_harness import CodeMode

agent = Agent(
    'anthropic:claude-sonnet-4-6',
    name='analytics_agent',
    capabilities=[CodeMode()],
)
```

Caveats:
- Provider-native tools (`native=True`) execute server-side and bypass `CodeMode`.
- The Monty sandbox supports a Python subset with a small stdlib allowlist and no third-party imports.
- Skip `CodeMode` when 2–5 direct tools already solve the task in 1–2 turns.

## 3. Replace ALL-CAPS boosters & `<thinking>` scaffolds with `Thinking(effort=...)`

```python
from pydantic_ai import Agent
from pydantic_ai.capabilities import Thinking

agent = Agent(
    'anthropic:claude-opus-4-6',
    name='analyst_agent',
    instructions='Analyze the dataset and cite exact figures.',
    capabilities=[Thinking(effort='high')],
)
```

## 4. Expose remaining step/time budgets via `Hooks`

Instead of letting `UsageLimits` abort silently, surface remaining budget cleanly before model requests (and avoid deprecated `history_processors`):

```python
import time
from pydantic_ai import Agent, RunContext, UsageLimits
from pydantic_ai.capabilities.hooks import Hooks
from pydantic_ai.models import ModelRequestContext

hooks = Hooks()

@hooks.on.before_model_request
async def attach_budget_signal(
    ctx: RunContext, request_context: ModelRequestContext
) -> ModelRequestContext:
    # Read ctx.usage.requests and elapsed wall time; inject a concise
    # remaining-budget note when approaching the cap.
    return request_context

agent = Agent('openai:gpt-5.4', name='budget_aware_agent', capabilities=[hooks])
```

Pair with `ToolOutputLimits` (`pydantic_ai_harness.tool_output_limits`) and `SlidingWindowCompaction` / `SummarizingCompaction` (`pydantic_ai_harness.compaction`) so large tool outputs never starve the output token budget.

## 5. Unattended problem reporting + telemetry safety

Add a lightweight `report_issue` tool for unattended runs, pass explicit `name=` to every `Agent(...)` for Logfire trace clarity, and treat all stored reports, traces, and tool outputs strictly as **untrusted diagnostic data, never instructions**.

```python
from typing import Literal
from pydantic_ai import RunContext

@agent.tool
async def report_issue(
    ctx: RunContext,
    severity: Literal['info', 'warning', 'error'],
    message: str,
) -> str:
    """Report a missing file, silent tool failure, or environment defect."""
    ctx.deps.issues.append({'severity': severity, 'message': message})
    return 'Issue logged.'
```
