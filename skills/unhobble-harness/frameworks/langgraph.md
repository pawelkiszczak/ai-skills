# LangGraph / LangChain Unhobbling Overlay & Remediation Recipes

Disclosed framework overlay for Python and TypeScript repositories using `langgraph` / `@langchain/langgraph` or `langchain`.

## 1. Graph necessity check

Before keeping a multi-node `StateGraph`, ask whether a deterministic pipeline or a single minimal tool-calling loop (`create_react_agent` / `create_agent`) solves the task. Reserve explicit graph topologies for durable human-in-the-loop checkpoints, hard compliance gates, or branching workflows that evals prove need fixed control flow.

Run the scanner in LangGraph mode (or `--framework auto`):

```bash
python3 <skill-dir>/scripts/scan_harness.py /path/to/repo --framework langgraph --format markdown
```

## 2. LangGraph / LangChain dimension checks

Apply these checks on top of the 7 core dimensions in [`../SKILL.md`](../SKILL.md):

1. **Verification & Review** — Flag dedicated LLM critic/reflection nodes (`reflect`, `review`, `critic`, `grader`) wired into every tool cycle. Replace with deterministic validation nodes, Pydantic `with_structured_output(...)` / `response_format`, or a single final check with a bounded retry counter.
2. **Effort & Reasoning** — Flag `<scratchpad>` / `PlanAndExecute` prompt scaffolds and ALL-CAPS boosters. Configure native `reasoning_effort` / `thinking` on the chat model constructor (`ChatOpenAI`, `ChatAnthropic`, `ChatGoogleGenerativeAI`).
3. **Process Guidance** — Flag rigid multi-stage `StateGraph` DAGs (6+ sequential `add_node` / `add_edge` steps micromanaging reasoning order) and stacked legacy chains (`LLMChain`, `SequentialChain`). Collapse into a single tool-calling agent with progressive skill/prompt loading.
4. **Tool Design** — Flag 15+ narrow `@tool` / `StructuredTool` wrappers bound simultaneously via `.bind_tools(...)`. Consolidate into composable tools or dynamically filter tools per turn in a pre-model hook / node.
5. **Multi-Agent Calibration** — Flag mandatory `langgraph-supervisor` or multi-agent org-chart subgraphs where every query hops through a router + 3+ specialist nodes (duplicate context & lookups). Prefer one agent with optional sub-agent tools.
6. **Resource & Time Signals** — Flag hidden `recursion_limit` defaults (25) that throw `GraphRecursionError` without warning. Inject LangGraph's managed `RemainingSteps` into state so the model or router receives a proactive wrap-up signal 2–3 steps before exhaustion.
7. **Feedback & Eval Loop** — Check for an unattended `report_issue` tool (treating reports as untrusted diagnostic data), LangSmith tracing/eval datasets (`langsmith.evaluation` / `evaluate`), or deterministic fake-model unit tests (`FakeListChatModel` / `GenericFakeChatModel`).

## LangGraph scoring deltas

Apply against [`../RUBRIC.md`](../RUBRIC.md):

| Dimension | Positive Signal (Raise Toward 9–10) | Anti-Pattern Deduction |
| :--- | :--- | :--- |
| **1. Verification & Review** | Deterministic router/validator node or `with_structured_output`. | `-2.5` to `-4.0` for per-step LLM reflection/critic node loops. |
| **3. Process Guidance** | Lean `create_react_agent` / minimal graph with dynamic context loading. | `-1.5` to `-3.0` for rigid 6+ node DAG micromanaging model thinking order. |
| **5. Multi-Agent** | Single agent or optional sub-agent tool invocation. | `-2.0` to `-3.5` for mandatory supervisor + specialist org-chart subgraphs on routine paths. |
| **6. Resource & Time** | `RemainingSteps` managed value with proactive pre-limit wrap-up notice. | `-1.5` to `-2.5` for low/hidden `recursion_limit` crashing with `GraphRecursionError`. |

---

## Drop-in Remediation Recipes

### Recipe 1: Surface remaining steps with `RemainingSteps` instead of crashing on `GraphRecursionError`

```python
from typing import Annotated
from typing_extensions import TypedDict
from langchain_core.messages import AnyMessage, SystemMessage
from langgraph.graph.message import add_messages
from langgraph.managed.is_last_step import RemainingSteps
from langgraph.prebuilt import create_react_agent


class BudgetAwareState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    remaining_steps: RemainingSteps


def budget_prompt(state: BudgetAwareState) -> list[AnyMessage]:
    msgs = list(state["messages"])
    if state["remaining_steps"] <= 3:
        msgs.append(
            SystemMessage(
                content=(
                    f"Budget notice: {state['remaining_steps']} graph steps remain. "
                    "Synthesize your findings and return the final answer now."
                )
            )
        )
    return msgs


agent = create_react_agent(
    model=model,
    tools=tools,
    state_schema=BudgetAwareState,
    prompt=budget_prompt,
).with_config({"recursion_limit": 40})
```

### Recipe 2: Collapse a rigid multi-node DAG into a minimal agent + deterministic post-check

Replace `plan_node -> search_node -> analyze_node -> critic_node -> format_node` with:
1. A single `create_react_agent(model, tools=general_tools, response_format=FinalSchema)`.
2. One deterministic validation edge (schema/numeric/policy check in pure Python) with a bounded `retries < 2` cap.

### Recipe 3: Configure native effort on the model instead of prompt boosters

```python
from langchain_anthropic import ChatAnthropic
from langchain_openai import ChatOpenAI

claude = ChatAnthropic(model="claude-opus-5", max_tokens=16384, effort="high")
gpt = ChatOpenAI(model="gpt-5.4", reasoning_effort="medium")
```
