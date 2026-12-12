#!/usr/bin/env python3
"""Zero-dependency static scanner for AI agent harness anti-patterns & primitives.

Extracts objective telemetry from a repository to accelerate an
`unhobble-harness` audit across generic or framework-specific codebases
(Pydantic AI, LangGraph/LangChain, OpenAI Agents SDK, Claude Agent SDK,
Vercel AI SDK, Google ADK):
- Multi-language source scanning (.py, .ts/.tsx, .js/.mjs/.cjs, .go, .rs)
- AST-based Python import detection & JS/TS import detection (no string false positives)
- Prompt extraction via Python AST (Assign, AnnAssign, inline instruction/instructions/
  system_prompt kwargs, @*.instructions returns, concatenated & f-string literals)
- Agent/skill/prompt docs (CLAUDE.md, AGENTS.md, *skill*.md, *prompt*.md, .j2, .txt, YAML specs)
- Clean separation of neutral inventory, anti-pattern signals, and positive primitives
- Exact path:line citations in both Markdown and JSON outputs
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any

SKIP_DIRS = {
    ".git", ".venv", "venv", "node_modules", "__pycache__", ".mypy_cache",
    ".pytest_cache", ".ruff_cache", "dist", "build", ".next", "coverage",
    ".turbo", "site-packages", ".tox", ".eggs", "target", "vendor",
}

TEST_DIR_NAMES = {"tests", "test", "__tests__", "spec", "specs"}

CODE_EXTENSIONS = {
    ".py": "python",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".js": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".go": "go",
    ".rs": "rust",
}

SUPPORTED_FRAMEWORKS = (
    "pydantic-ai",
    "langgraph",
    "openai-agents",
    "claude-agent-sdk",
    "vercel-ai",
    "google-adk",
)

OPENAI_AGENTS_SYMBOLS = {
    "Agent", "Runner", "ModelSettings", "function_tool", "RunHooks", "AgentHooks",
    "handoff", "input_guardrail", "output_guardrail", "GuardrailFunctionOutput",
    "RunContextWrapper", "MaxTurnsExceeded",
}

DOC_PROMPT_KEYWORDS = ("skill", "prompt", "system", "instruction")
DOC_ALWAYS_NAMES = {"CLAUDE.md", "AGENTS.md", "GEMINI.md"}
DOC_SKIP_NAMES = {"readme.md", "changelog.md", "license.md", "contributing.md"}

INLINE_PROMPT_KWARGS = {"instructions", "instruction", "system_prompt", "system", "prompt"}
NON_PROMPT_PREFIXES = ("<!doctype", "<html", "create table ", "alter table ", "select ")

BOOSTER_ALL_CAPS_RE = re.compile(
    r"\b(IMPORTANT|CRITICAL|MUST|NEVER|ALWAYS|STRICTLY|MANDATORY|DO NOT)\b"
)
BOOSTER_PHRASE_RE = re.compile(r"\b(be extra careful|extra careful)\b", re.I)
GUARDRAIL_MARKER_RE = re.compile(r"unhobble:guardrail\b", re.I)
SECURITY_CONTEXT_RE = re.compile(
    r"\b(pii|secret|secrets|credential|credentials|password|passwords|api[_ -]?key|"
    r"untrusted|injection|sandbox|permission|permissions|redact|redaction|auth|"
    r"destructive|irreversible|security|privacy|encrypt|exfiltrat\w*|leak|ssn|gdpr|"
    r"xss|csrf)\b",
    re.I,
)

YAML_PROMPT_KEY_RE = re.compile(r"^\s*(instructions|instruction|system_prompt)\s*:", re.M)

JS_IMPORT_RE = re.compile(
    r"""(?:import\s+[^;]*?\s+from\s+|require\s*\(\s*)['"]([^'"]+)['"]"""
)

# Neutral inventory metrics (not inherently bad; interpret in context)
BASE_INVENTORY_REGEXES = {
    "tool_definitions": re.compile(
        r"(@\w*\.?tool(?:_plain)?\b|@function_tool\b|StructuredTool|DynamicStructuredTool|"
        r"BaseTool|FunctionToolset|@mcp\.tool\b|\bTool\s*\(|#\[tool\b|\bdefineTool\s*\(|\btool\s*\(\s*\{)"
    ),
    "agent_limits": re.compile(
        r"\b(max_tokens|max_output_tokens|maxOutputTokens|UsageLimits|request_limit|"
        r"tool_calls_limit|recursion_limit|max_turns|max_steps|maxSteps|max_iterations|"
        r"max_tool_calls|max_llm_calls|max_budget_usd|step_limit|"
        r"agent_timeout|run_timeout|model_timeout|step_timeout)\b"
    ),
    "subagent_orchestration": re.compile(
        r"\b(subagent|sub_agent|sub_agents|SubAgents|GENERAL_PURPOSE_SUBAGENT|handoff|handoffs|supervisor)\b",
        re.I,
    ),
    "review_checks": re.compile(
        r"\b("
        r"(?:(?:second|post|final)_)?(?:critic|review(?:er)?|verifier|evaluator|judge|reflection|finalizer)_(?:agent|node|step|pass|loop|model|check)"
        r"|_(?:finalizer|loop_guard)"
        r"|loop_guard|force_final|verify_completion|llm_(?:as_)?judge|self_(?:critique|reflect\w*)"
        r")\b",
        re.I,
    ),
}

COMMIT_PREFIX_RE = re.compile(
    r"^(?:feat|fix|hotfix|chore|refactor|docs|test|perf|style|ci|build|revert)(?:\([^)]*\))?!?:\s*",
    re.I,
)
COMMIT_REF_RE = re.compile(r"(?:#\d+\b|\b[A-Z]{2,10}-\d+\b)")
NON_TICKET_PREFIXES = {"GPT", "GLM", "QWEN", "LLAMA", "CLAUDE", "UTF", "SHA", "ISO", "PEP", "RFC", "CVE"}
REACTIVE_COMMIT_RE = re.compile(
    r"\b(fix\w*|hotfix\w*|bug\w*|incident\w*|regress\w*|prevent\w*|workaround\w*|"
    r"guard\w*|loop\w*|retry|retries|tuning|patch\w*|fallback|mitigat\w*)\b",
    re.I,
)
VAGUE_SUBJECT_RE = re.compile(
    r"(?:(?:minor|small|quick|more|misc|general|various)\s+)*"
    r"(?:(?:agent|agents|prompt|prompts|harness|llm|model|code|review|check|checks)\s+)*"
    r"(?:update|updates|improvement|improvements|improvmenets|tweak|tweaks|fix|fixes|"
    r"change|changes|cleanup|polish|refactor|wip|work|stuff|tuning)",
    re.I,
)

# Anti-pattern signals (hobbling candidates)
BASE_ANTI_PATTERN_REGEXES = {
    "verification_rituals": re.compile(
        r"(double[- ]check|re-verify|check your work|verify visually|self-check)",
        re.I,
    ),
    "reasoning_scaffolds": re.compile(
        r"(<thinking>|<brainstorm>|<scratchpad>|thinking_budget|</think>|think out loud)",
        re.I,
    ),
}

# Positive unhobbled primitives
BASE_POSITIVE_REGEXES = {
    "native_effort_config": re.compile(
        r"\b(reasoning_effort|reasoningEffort|ThinkingConfig)\b"
    ),
    "env_report_tool": re.compile(
        r"\b(?:def|function)\s+(report_issue|report_problem|report_env_issue|report_harness_issue|reportIssue)\b|"
        r"\breportIssue\s*:\s*tool\s*\("
    ),
    "eval_suite_signals": re.compile(
        r"\b(pydantic_evals|EvalDataset|run_evals|eval_suite|AgentEvaluator|evalset\.json)\b"
    ),
}

FRAMEWORK_PROFILES: dict[str, dict[str, Any]] = {
    "pydantic-ai": {
        "overlay": "frameworks/pydantic-ai.md",
        "inventory": {},
        "anti_patterns": {
            "deprecated_history_processors": re.compile(r"\bhistory_processors\s*="),
            "inplace_history_mutation": re.compile(
                r"\bmessages\[\s*[^\]]+\s*\]\.parts\.(append|extend|insert|pop)\b"
            ),
        },
        "positive_primitives": {
            "deferred_capabilities": re.compile(r"\bdefer_loading\s*=\s*True\b"),
            "tool_search": re.compile(r"\b(search_tools|ToolSearch)\b"),
            "code_mode": re.compile(r"\bCodeMode\s*\("),
            "dynamic_workflow": re.compile(r"\bDynamicWorkflow\s*\("),
            "lifecycle_hooks": re.compile(
                r"\b(Hooks\s*\(|@hooks\.on\.|ProcessHistory\s*\(|before_model_request|ctx\.enqueue\s*\()"
            ),
            "context_hygiene": re.compile(
                r"\b(ToolOutputLimits\s*\(|SlidingWindowCompaction\s*\(|SummarizingCompaction\s*\(|context_window_used\b)"
            ),
            "logfire_observability": re.compile(
                r"\b(instrument_pydantic_ai\s*\(|ManagedPrompt\s*\()"
            ),
            "test_model_usage": re.compile(r"\b(TestModel|FunctionModel)\s*\("),
        },
        "test_positives": ("test_model_usage",),
    },
    "langgraph": {
        "overlay": "frameworks/langgraph.md",
        "inventory": {
            "graph_nodes": re.compile(r"\.add_node\s*\("),
            "graph_edges": re.compile(r"\.add_(?:conditional_)?edges?\s*\("),
        },
        "anti_patterns": {
            "legacy_chains": re.compile(r"\b(LLMChain|SequentialChain|AgentExecutor)\b"),
            "supervisor_graphs": re.compile(r"\bcreate_supervisor\s*\("),
        },
        "positive_primitives": {
            "minimal_react_agent": re.compile(r"\b(create_react_agent|create_agent)\s*\("),
            "remaining_steps_budget": re.compile(r"\bRemainingSteps\b"),
            "structured_output": re.compile(r"\b(with_structured_output|response_format)\b"),
            "langsmith_or_fake_model_tests": re.compile(
                r"\b(FakeListChatModel|GenericFakeChatModel|langsmith\.evaluation)\b"
            ),
        },
        "test_positives": ("langsmith_or_fake_model_tests",),
    },
    "openai-agents": {
        "overlay": "frameworks/openai-agents.md",
        "inventory": {
            "agent_handoffs": re.compile(r"\bhandoffs\s*=|\bhandoff\s*\("),
        },
        "anti_patterns": {},
        "positive_primitives": {
            "native_reasoning_effort": re.compile(r"\bReasoning\s*\([^)]*effort\s*="),
            "agent_as_tool": re.compile(r"\.as_tool\s*\("),
            "deterministic_guardrails": re.compile(
                r"(@(?:input|output)_guardrail\b|\b(?:input|output)_guardrails\s*=)"
            ),
            "run_lifecycle_hooks": re.compile(r"\b(RunHooks|AgentHooks)\s*(?:\[|\()"),
        },
        "test_positives": (),
    },
    "claude-agent-sdk": {
        "overlay": "frameworks/claude-agent-sdk.md",
        "inventory": {
            "claude_agent_options": re.compile(r"\bClaudeAgentOptions\s*\("),
        },
        "anti_patterns": {
            "legacy_think_tool": re.compile(r"\bdef\s+think\s*\("),
        },
        "positive_primitives": {
            "adaptive_thinking_or_effort": re.compile(
                r"""\beffort\s*[:=]\s*['"]|['"]type['"]\s*:\s*['"]adaptive['"]"""
            ),
            "sdk_lifecycle_hooks": re.compile(r"\b(PreToolUse|PostToolUse|HookMatcher)\b"),
            "deferred_tool_loading": re.compile(
                r"""['"]defer_loading['"]\s*:\s*(?:True|true)|\btool_search\b"""
            ),
        },
        "test_positives": (),
    },
    "vercel-ai": {
        "overlay": "frameworks/vercel-ai.md",
        "inventory": {
            "generation_loops": re.compile(r"\b(generateText|streamText)\s*\("),
            "step_caps": re.compile(r"\b(stepCountIs\s*\(|stopWhen\s*:)"),
        },
        "anti_patterns": {
            "legacy_max_steps": re.compile(r"\bmaxSteps\s*:"),
        },
        "positive_primitives": {
            "prepare_step_hooks": re.compile(r"\bprepareStep\s*[:(]"),
            "dynamic_active_tools": re.compile(r"\bactiveTools\s*:"),
            "provider_effort_options": re.compile(r"\bproviderOptions\s*:"),
            "mock_model_tests": re.compile(
                r"\b(MockLanguageModel\w*\s*\(|simulateReadableStream\s*\()"
            ),
        },
        "test_positives": ("mock_model_tests",),
    },
    "google-adk": {
        "overlay": "frameworks/google-adk.md",
        "inventory": {
            "llm_agents": re.compile(r"\bLlmAgent\s*\("),
            "workflow_agents": re.compile(r"\b(SequentialAgent|LoopAgent|ParallelAgent)\s*\("),
        },
        "anti_patterns": {
            "text_react_planner": re.compile(r"\bPlanReActPlanner\s*\("),
        },
        "positive_primitives": {
            "builtin_planner": re.compile(r"\bBuiltInPlanner\s*\("),
            "adk_callbacks": re.compile(
                r"\b(before_model_callback|after_model_callback|before_tool_callback|after_tool_callback)\b"
            ),
            "agent_tool_delegation": re.compile(r"\bAgentTool\s*\("),
        },
        "test_positives": (),
    },
}


def _classify_boosters(text: str) -> dict[str, Any]:
    """Split ALL-CAPS/phrase hits into effort boosters, security guardrail candidates, and marked guardrails."""
    lines = text.splitlines()
    effort_hits: list[str] = []
    guardrail_candidates: list[dict[str, Any]] = []
    protected_guardrails = 0

    for idx, line in enumerate(lines, 1):
        hits = BOOSTER_ALL_CAPS_RE.findall(line)
        phrase_hits = [m.upper() for m in BOOSTER_PHRASE_RE.findall(line)]
        line_hits = hits + phrase_hits
        if not line_hits:
            continue
        prev_line = lines[idx - 2] if idx >= 2 else ""
        if GUARDRAIL_MARKER_RE.search(line) or GUARDRAIL_MARKER_RE.search(prev_line):
            protected_guardrails += len(line_hits)
        elif SECURITY_CONTEXT_RE.search(line) and not phrase_hits:
            guardrail_candidates.append({
                "line_offset": idx,
                "hits": line_hits,
                "snippet": line.strip()[:120],
            })
        else:
            effort_hits.extend(line_hits)

    counts = {k: effort_hits.count(k) for k in sorted(set(effort_hits))}
    return {
        "boosters": len(effort_hits),
        "booster_breakdown": counts,
        "guardrail_candidates": len(guardrail_candidates),
        "guardrail_candidate_samples": guardrail_candidates[:5],
        "protected_guardrails": protected_guardrails,
    }


def _count_boosters(text: str) -> tuple[int, dict[str, int]]:
    classified = _classify_boosters(text)
    return classified["boosters"], classified["booster_breakdown"]


def _is_test_path(rel_path: Path) -> bool:
    parts_lower = {p.lower() for p in rel_path.parts[:-1]}
    if parts_lower & TEST_DIR_NAMES:
        return True
    name = rel_path.name.lower()
    return (
        name.startswith("test_")
        or name.endswith("_test.py")
        or name.endswith("_test.go")
        or ".test." in name
        or ".spec." in name
        or name == "conftest.py"
    )


def _is_agent_doc(path: Path, rel_path: Path) -> bool:
    name = path.name
    low = name.lower()
    if name in DOC_ALWAYS_NAMES:
        return True
    if low in DOC_SKIP_NAMES:
        return False
    suffix = path.suffix.lower()
    if suffix == ".md":
        return any(k in low for k in DOC_PROMPT_KEYWORDS)
    if suffix in {".j2", ".jinja", ".jinja2", ".prompt"}:
        return True
    if suffix == ".txt":
        return any(k in low for k in DOC_PROMPT_KEYWORDS)
    if suffix in {".yaml", ".yml"} and not _is_test_path(rel_path):
        try:
            head = path.read_text(encoding="utf-8", errors="ignore")[:8192]
        except OSError:
            return False
        return bool(YAML_PROMPT_KEY_RE.search(head))
    return False


def _extract_string_value(node: ast.AST) -> str | None:
    """Extract static string text from Constant, JoinedStr, or string BinOp(Add)."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        parts: list[str] = []
        for val in node.values:
            if isinstance(val, ast.Constant) and isinstance(val.value, str):
                parts.append(val.value)
            else:
                parts.append("{...}")
        return "".join(parts)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left = _extract_string_value(node.left)
        right = _extract_string_value(node.right)
        if left is not None and right is not None:
            return left + right
    return None


def _looks_like_non_prompt_blob(val: str, symbol: str) -> bool:
    sym_low = symbol.lower()
    if any(k in sym_low for k in ("prompt", "instruction", "system", "agent", "persona", "rule")):
        return False
    stripped = val.lstrip().lower()
    return stripped.startswith(NON_PROMPT_PREFIXES)


def _make_prompt_entry(
    rel: str, lineno: int, symbol: str, kind: str, val: str
) -> dict[str, Any]:
    classified = _classify_boosters(val)
    return {
        "path": rel,
        "line": lineno,
        "symbol": symbol,
        "kind": kind,
        "chars": len(val),
        "lines": len(val.splitlines()),
        "boosters": classified["boosters"],
        "booster_breakdown": classified["booster_breakdown"],
        "guardrail_candidates": classified["guardrail_candidates"],
        "guardrail_candidate_samples": classified["guardrail_candidate_samples"],
        "protected_guardrails": classified["protected_guardrails"],
    }


def _detect_python_frameworks(tree: ast.AST) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                name = alias.name
                if name == "pydantic_ai" or name.startswith(("pydantic_ai.", "pydantic_ai_harness")):
                    found.add("pydantic-ai")
                elif name.startswith(("langgraph", "langchain")):
                    found.add("langgraph")
                elif name == "claude_agent_sdk" or name.startswith("claude_agent_sdk.") or name == "anthropic":
                    found.add("claude-agent-sdk")
                elif name == "google.adk" or name.startswith("google.adk."):
                    found.add("google-adk")
        elif isinstance(node, ast.ImportFrom) and node.module:
            mod = node.module
            imported_names = {a.name for a in node.names}
            if mod == "pydantic_ai" or mod.startswith(("pydantic_ai.", "pydantic_ai_harness")):
                found.add("pydantic-ai")
            elif mod.startswith(("langgraph", "langchain")):
                found.add("langgraph")
            elif (mod == "agents" or mod.startswith("agents.")) and (
                imported_names & OPENAI_AGENTS_SYMBOLS
            ):
                found.add("openai-agents")
            elif mod == "claude_agent_sdk" or mod.startswith("claude_agent_sdk.") or mod == "anthropic" or mod.startswith("anthropic."):
                found.add("claude-agent-sdk")
            elif mod == "google.adk" or mod.startswith("google.adk."):
                found.add("google-adk")
    return found


def _detect_js_frameworks(src: str) -> set[str]:
    found: set[str] = set()
    for pkg in JS_IMPORT_RE.findall(src):
        if pkg == "ai" or pkg.startswith("@ai-sdk/"):
            found.add("vercel-ai")
        elif pkg == "langchain" or pkg.startswith(("@langchain/", "langchain/")):
            found.add("langgraph")
        elif pkg == "@openai/agents" or pkg.startswith("@openai/agents/"):
            found.add("openai-agents")
        elif pkg in ("@anthropic-ai/claude-agent-sdk", "@anthropic-ai/sdk") or pkg.startswith(
            ("@anthropic-ai/claude-agent-sdk/", "@anthropic-ai/sdk/")
        ):
            found.add("claude-agent-sdk")
        elif pkg == "@google/adk" or pkg.startswith("@google/adk/"):
            found.add("google-adk")
    return found


def _scan_python_ast(
    src: str, rel: str, min_prompt_chars: int
) -> dict[str, Any]:
    """Extract prompts, framework imports, unnamed Agents, and multiline Thinking calls."""
    result: dict[str, Any] = {
        "prompts": [],
        "unnamed_agents": [],
        "native_thinking_hits": [],
        "frameworks": set(),
    }
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return result

    result["frameworks"] = _detect_python_frameworks(tree)
    imports_pydantic_ai = "pydantic-ai" in result["frameworks"]
    lines = src.splitlines()

    parent_map: dict[ast.AST, ast.AST] = {}
    for parent in ast.walk(tree):
        for child in ast.iter_child_nodes(parent):
            parent_map[child] = parent

    def _snippet(lineno: int) -> str:
        if 1 <= lineno <= len(lines):
            return lines[lineno - 1].strip()[:120]
        return ""

    for node in ast.walk(tree):
        # 1. Plain assignments: PROMPT = "..."
        if isinstance(node, ast.Assign):
            val = _extract_string_value(node.value)
            if val is not None and len(val) >= min_prompt_chars:
                names = [t.id for t in node.targets if isinstance(t, ast.Name)]
                if names and not _looks_like_non_prompt_blob(val, names[0]):
                    result["prompts"].append(
                        _make_prompt_entry(rel, node.lineno, names[0], "assign", val)
                    )

        # 2. Annotated assignments: PROMPT: str = "..."
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            val = _extract_string_value(node.value)
            if val is not None and len(val) >= min_prompt_chars and isinstance(node.target, ast.Name):
                if not _looks_like_non_prompt_blob(val, node.target.id):
                    result["prompts"].append(
                        _make_prompt_entry(rel, node.lineno, node.target.id, "ann_assign", val)
                    )

        # 3. Decorated @agent.instructions / @agent.system_prompt functions returning strings
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            is_prompt_fn = any(
                (isinstance(dec, ast.Attribute) and dec.attr in {"instructions", "system_prompt"})
                or (
                    isinstance(dec, ast.Call)
                    and isinstance(dec.func, ast.Attribute)
                    and dec.func.attr in {"instructions", "system_prompt"}
                )
                for dec in node.decorator_list
            )
            if is_prompt_fn:
                for sub in ast.walk(node):
                    if isinstance(sub, ast.Return) and sub.value is not None:
                        val = _extract_string_value(sub.value)
                        if val is not None and len(val) >= min_prompt_chars:
                            result["prompts"].append(
                                _make_prompt_entry(
                                    rel, sub.lineno, node.name, "decorator:instructions", val
                                )
                            )

        # 4. Call expressions: inline prompt kwargs, Agent(...), Thinking(...), Reasoning(effort=...)
        elif isinstance(node, ast.Call):
            fn = node.func
            fn_name = (
                fn.id if isinstance(fn, ast.Name)
                else fn.attr if isinstance(fn, ast.Attribute)
                else ""
            )

            for kw in node.keywords:
                if kw.arg in INLINE_PROMPT_KWARGS:
                    val = _extract_string_value(kw.value)
                    if val is not None and len(val) >= min_prompt_chars:
                        sym = f"{fn_name or 'call'}.{kw.arg}"
                        result["prompts"].append(
                            _make_prompt_entry(rel, kw.lineno, sym, f"kwarg:{kw.arg}", val)
                        )

                if kw.arg == "model_settings" and isinstance(kw.value, ast.Dict):
                    for k in kw.value.keys:
                        if isinstance(k, ast.Constant) and k.value == "thinking":
                            result["native_thinking_hits"].append(
                                {"line": kw.lineno, "snippet": _snippet(kw.lineno)}
                            )
                            break

            if fn_name == "Thinking":
                result["native_thinking_hits"].append(
                    {"line": node.lineno, "snippet": _snippet(node.lineno)}
                )

            if fn_name == "ModelSettings" and any(
                kw.arg in {"thinking", "reasoning"} for kw in node.keywords
            ):
                result["native_thinking_hits"].append(
                    {"line": node.lineno, "snippet": _snippet(node.lineno)}
                )

            if fn_name == "Reasoning" and any(kw.arg == "effort" for kw in node.keywords):
                result["native_thinking_hits"].append(
                    {"line": node.lineno, "snippet": _snippet(node.lineno)}
                )

            # Unnamed Agent(...) calls (Pydantic AI)
            if fn_name == "Agent" and imports_pydantic_ai:
                has_name = any(
                    kw.arg == "name"
                    and not (isinstance(kw.value, ast.Constant) and kw.value.value is None)
                    for kw in node.keywords
                )
                if not has_name:
                    parent = parent_map.get(node)
                    assigned = isinstance(parent, (ast.Assign, ast.AnnAssign))
                    result["unnamed_agents"].append({
                        "path": rel,
                        "line": node.lineno,
                        "assigned_to_var": assigned,
                        "snippet": _snippet(node.lineno),
                    })

    return result


def _merge_hits(
    target: dict[str, list[dict[str, Any]]],
    key: str,
    rel: str,
    hits: list[dict[str, Any]],
    max_samples: int,
) -> None:
    if not hits:
        return
    bucket = target.setdefault(key, [])
    existing = next((e for e in bucket if e["path"] == rel), None)
    if existing is not None:
        seen_lines = {s["line"] for s in existing["samples"]}
        new_hits = [h for h in hits if h["line"] not in seen_lines]
        existing["count"] += len(new_hits)
        existing["samples"] = (existing["samples"] + new_hits)[:max_samples]
    else:
        bucket.append({
            "path": rel,
            "count": len(hits),
            "samples": hits[:max_samples],
        })


def _scan_lines(
    lines: list[str],
    patterns: dict[str, re.Pattern[str]],
    rel: str,
    target: dict[str, list[dict[str, Any]]],
    max_samples: int,
) -> None:
    for key, rx in patterns.items():
        hits: list[dict[str, Any]] = []
        for idx, line in enumerate(lines, 1):
            m = rx.search(line)
            if m:
                hits.append({
                    "line": idx,
                    "snippet": line.strip()[:120],
                    "match": m.group(0)[:80],
                })
        _merge_hits(target, key, rel, hits, max_samples)


def _run_git(cwd: Path, args: list[str], timeout: float = 2.0) -> subprocess.CompletedProcess[str] | None:
    try:
        return subprocess.run(
            ["git", "-C", str(cwd), *args],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None


def _probe_git_repo(root: Path) -> tuple[dict[str, Any] | None, str | None]:
    top_proc = _run_git(root, ["rev-parse", "--show-toplevel"])
    if top_proc is None or top_proc.returncode != 0 or not top_proc.stdout.strip():
        return None, "not_a_git_repository"
    toplevel = Path(top_proc.stdout.strip()).resolve()

    shallow_proc = _run_git(root, ["rev-parse", "--is-shallow-repository"])
    if shallow_proc is not None and shallow_proc.returncode == 0 and shallow_proc.stdout.strip() == "true":
        return None, "shallow_clone"

    tracked_proc = _run_git(root, ["rev-list", "-n", "1", "HEAD", "--", "."])
    if tracked_proc is None or tracked_proc.returncode != 0 or not tracked_proc.stdout.strip():
        return None, "untracked_directory"

    roots_proc = _run_git(toplevel, ["rev-list", "--max-parents=0", "HEAD"])
    root_shas = (
        {line.strip() for line in roots_proc.stdout.splitlines() if line.strip()}
        if roots_proc is not None and roots_proc.returncode == 0
        else set()
    )
    return {"toplevel": toplevel, "root_shas": root_shas}, None


def _extract_commit_refs(text: str) -> list[str]:
    refs: list[str] = []
    for tok in COMMIT_REF_RE.findall(text):
        if not tok.startswith("#"):
            prefix = tok.split("-", 1)[0].upper()
            if prefix in NON_TICKET_PREFIXES:
                continue
        if tok not in refs:
            refs.append(tok)
    return refs


def _classify_commit(
    full_sha: str,
    short_sha: str,
    date: str,
    subject: str,
    body: str,
    root_shas: set[str],
) -> dict[str, Any]:
    combined = f"{subject}\n{body}".strip()
    refs = _extract_commit_refs(combined)
    if full_sha in root_shas:
        origin_kind = "initial"
    elif REACTIVE_COMMIT_RE.search(combined) or refs:
        origin_kind = "reactive_fix"
    else:
        origin_kind = "incremental"

    core_subj = COMMIT_PREFIX_RE.sub("", subject).strip()
    body_clean = "\n".join(
        line.strip()
        for line in body.splitlines()
        if line.strip() and not line.lower().startswith(("co-authored-by:", "signed-off-by:"))
    )
    vague_message = (
        origin_kind != "initial"
        and not body_clean
        and not refs
        and (
            len(core_subj.split()) <= 1
            or bool(VAGUE_SUBJECT_RE.fullmatch(core_subj))
        )
    )
    return {
        "sha": short_sha,
        "date": date,
        "subject": subject.strip()[:140],
        "body_excerpt": body_clean[:200] if body_clean else "",
        "origin_kind": origin_kind,
        "refs": refs,
        "vague_message": vague_message,
    }


def _clean_pickaxe_needle(snippet: str) -> str:
    cleaned = re.sub(r"\s{2,}(?:#|//).*$", "", snippet).strip()
    cleaned = cleaned.strip("\"'`, ")
    return cleaned[:90]


def _lookup_git_provenance_for_hit(
    *,
    root: Path,
    toplevel: Path,
    root_shas: set[str],
    rel_path: str,
    line: int,
    snippet: str,
    match_text: str,
    cache: dict[tuple[str, str], dict[str, Any] | None],
) -> dict[str, Any] | None:
    abs_file = (root / rel_path).resolve()
    try:
        git_rel = abs_file.relative_to(toplevel).as_posix()
    except ValueError:
        return None

    fmt = "%H%x1f%h%x1f%cs%x1f%s%x1f%b%x1e"
    needles: list[str] = []
    clean_line = _clean_pickaxe_needle(snippet)
    if len(clean_line) >= 5:
        needles.append(clean_line)
    clean_match = match_text.strip()
    if len(clean_match) >= 5 and clean_match not in needles:
        needles.append(clean_match)

    for needle in needles:
        cache_key = (git_rel, needle)
        if cache_key in cache:
            if cache[cache_key] is not None:
                return cache[cache_key]
            continue
        proc = _run_git(
            toplevel,
            ["log", f"-S{needle}", "--reverse", f"--format={fmt}", "--", git_rel],
        )
        if proc is not None and proc.returncode == 0 and "\x1e" in proc.stdout:
            first_rec = proc.stdout.split("\x1e", 1)[0].lstrip("\r\n")
            parts = first_rec.split("\x1f", 4)
            if len(parts) == 5:
                parsed = _classify_commit(parts[0], parts[1], parts[2], parts[3], parts[4], root_shas)
                cache[cache_key] = parsed
                return parsed
        cache[cache_key] = None

    if line >= 1:
        proc = _run_git(
            toplevel,
            ["log", "-L", f"{line},{line}:{git_rel}", "--no-patch", "-n", "1", f"--format={fmt}"],
        )
        if proc is not None and proc.returncode == 0 and "\x1e" in proc.stdout:
            first_rec = proc.stdout.split("\x1e", 1)[0].lstrip("\r\n")
            parts = first_rec.split("\x1f", 4)
            if len(parts) == 5 and len(parts[0]) >= 7:
                return _classify_commit(parts[0], parts[1], parts[2], parts[3], parts[4], root_shas)
    return None


def _enrich_git_provenance(
    *,
    root: Path,
    mode: str,
    max_provenance: int,
    anti_patterns: dict[str, list[dict[str, Any]]],
    inventory: dict[str, list[dict[str, Any]]],
    prompts: list[dict[str, Any]],
    agent_docs: list[dict[str, Any]],
) -> dict[str, Any]:
    if mode == "off" or max_provenance <= 0:
        return {
            "mode": mode,
            "available": False,
            "reason": "disabled",
            "checked": 0,
            "scars_found": 0,
            "vague_origins": 0,
            "entries": [],
        }

    ctx, err = _probe_git_repo(root)
    if ctx is None:
        return {
            "mode": mode,
            "available": False,
            "reason": err,
            "checked": 0,
            "scars_found": 0,
            "vague_origins": 0,
            "entries": [],
        }

    candidates: list[tuple[str, str, str, dict[str, Any], int, str]] = []
    seen_locs: set[tuple[str, int]] = set()

    def _enqueue_bucket(category: str, bucket: dict[str, list[dict[str, Any]]], keys: list[str]) -> None:
        for sig in keys:
            for file_entry in bucket.get(sig, []):
                fpath = file_entry["path"]
                for sample in file_entry.get("samples", []):
                    loc = (fpath, int(sample["line"]))
                    if loc in seen_locs:
                        continue
                    seen_locs.add(loc)
                    candidates.append((
                        category,
                        sig,
                        fpath,
                        sample,
                        int(sample["line"]),
                        str(sample.get("match") or ""),
                    ))

    _enqueue_bucket("anti_pattern", anti_patterns, list(anti_patterns.keys()))
    _enqueue_bucket(
        "inventory",
        inventory,
        [k for k in ("review_checks", "agent_handoffs", "subagent_orchestration", "workflow_agents") if k in inventory],
    )

    for p in prompts:
        for gs in p.get("guardrail_candidate_samples", []):
            line_no = int(p["line"]) + int(gs["line_offset"]) - 1
            loc = (p["path"], line_no)
            if loc not in seen_locs:
                seen_locs.add(loc)
                candidates.append((
                    "guardrail_candidate",
                    "guardrail_candidate",
                    p["path"],
                    gs,
                    line_no,
                    (gs.get("hits") or [""])[0],
                ))
    for d in agent_docs:
        for gs in d.get("guardrail_candidate_samples", []):
            line_no = int(gs["line_offset"])
            loc = (d["path"], line_no)
            if loc not in seen_locs:
                seen_locs.add(loc)
                candidates.append((
                    "guardrail_candidate",
                    "guardrail_candidate",
                    d["path"],
                    gs,
                    line_no,
                    (gs.get("hits") or [""])[0],
                ))

    cache: dict[tuple[str, str], dict[str, Any] | None] = {}
    entries: list[dict[str, Any]] = []
    for category, sig, fpath, sample_ref, line_no, match_txt in candidates[:max_provenance]:
        prov = _lookup_git_provenance_for_hit(
            root=root,
            toplevel=ctx["toplevel"],
            root_shas=ctx["root_shas"],
            rel_path=fpath,
            line=line_no,
            snippet=str(sample_ref.get("snippet") or ""),
            match_text=match_txt,
            cache=cache,
        )
        if prov is None:
            continue
        sample_ref["provenance"] = prov
        entries.append({
            "category": category,
            "signal": sig,
            "path": fpath,
            "line": line_no,
            "snippet": str(sample_ref.get("snippet") or ""),
            **prov,
        })

    return {
        "mode": mode,
        "available": True,
        "reason": None,
        "checked": len(entries),
        "scars_found": sum(1 for e in entries if e["origin_kind"] == "reactive_fix"),
        "vague_origins": sum(1 for e in entries if e["vague_message"]),
        "entries": entries,
    }


def _clamp_score(val: float) -> float:
    return round(max(0.0, min(10.0, val)), 2)


def _score_label(avg: float, min_score: float) -> str:
    if min_score < 4.0 and avg >= 5.5:
        return "Hobbled (Bottleneck Cap)"
    if avg >= 9.0:
        return "Optimal"
    if avg >= 7.5:
        return "Strong"
    if avg >= 5.5:
        return "Mixed"
    if avg >= 3.0:
        return "Hobbled"
    return "Severely Hobbled"


def compute_baseline_scores(
    *,
    prompts: list[dict[str, Any]],
    agent_docs: list[dict[str, Any]],
    unnamed_agents: list[dict[str, Any]],
    inventory_totals: dict[str, int],
    anti_totals: dict[str, int],
    pos_totals: dict[str, int],
    test_files_scanned: int,
    max_ai_adjustment: float = 2.0,
) -> dict[str, Any]:
    """Compute repeatable 0–10 deterministic baseline scores + itemized reasons."""

    def _sum_keys(d: dict[str, int], keys: tuple[str, ...]) -> int:
        return sum(d.get(k, 0) for k in keys)

    scores: dict[str, float] = {}
    reasons: dict[str, list[str]] = {}

    # 1. Verification & Review
    v_score = 8.5
    v_notes = ["base 8.5"]
    rituals = anti_totals.get("verification_rituals", 0)
    if rituals > 0:
        ded = min(3.5, 1.0 + 0.5 * rituals)
        v_score -= ded
        v_notes.append(f"verification_rituals={rituals} (-{ded:.1f})")
    det_checks = _sum_keys(
        pos_totals,
        ("deterministic_guardrails", "structured_output", "adk_callbacks", "sdk_lifecycle_hooks"),
    )
    if det_checks > 0:
        v_score += 0.5
        v_notes.append(f"deterministic_checks={det_checks} (+0.5)")
    scores["verification"] = _clamp_score(min(9.5, v_score))
    reasons["verification"] = v_notes

    # 2. Effort & Reasoning
    e_score = 8.0
    e_notes = ["base 8.0"]
    native_effort = _sum_keys(
        pos_totals,
        (
            "native_effort_config",
            "native_reasoning_effort",
            "adaptive_thinking_or_effort",
            "provider_effort_options",
            "builtin_planner",
        ),
    )
    if native_effort > 0:
        e_score += 1.0
        e_notes.append(f"native_effort={native_effort} (+1.0)")
    total_boosters = sum(p["boosters"] for p in prompts) + sum(d["boosters"] for d in agent_docs)
    if total_boosters >= 50:
        e_score -= 4.0
        e_notes.append(f"boosters={total_boosters} (-4.0)")
    elif total_boosters >= 25:
        e_score -= 3.0
        e_notes.append(f"boosters={total_boosters} (-3.0)")
    elif total_boosters >= 10:
        e_score -= 2.0
        e_notes.append(f"boosters={total_boosters} (-2.0)")
    elif total_boosters >= 4:
        e_score -= 1.0
        e_notes.append(f"boosters={total_boosters} (-1.0)")
    elif total_boosters >= 1:
        e_score -= 0.5
        e_notes.append(f"boosters={total_boosters} (-0.5)")
    scaffolds = anti_totals.get("reasoning_scaffolds", 0)
    if scaffolds > 0:
        ded = min(2.5, 1.0 + 0.5 * scaffolds)
        e_score -= ded
        e_notes.append(f"reasoning_scaffolds={scaffolds} (-{ded:.1f})")
    legacy_think = _sum_keys(anti_totals, ("legacy_think_tool", "text_react_planner"))
    if legacy_think > 0:
        e_score -= 1.5
        e_notes.append(f"legacy_think_or_planner={legacy_think} (-1.5)")
    scores["effort"] = _clamp_score(e_score)
    reasons["effort"] = e_notes

    # 3. Process Guidance
    p_score = 9.0
    p_notes = ["base 9.0"]
    largest_chars = max(
        [p["chars"] for p in prompts] + [d["chars"] for d in agent_docs] + [0]
    )
    if largest_chars >= 80_000:
        p_score -= 6.5
        p_notes.append(f"largest_prompt={largest_chars:,} chars (-6.5)")
    elif largest_chars >= 35_000:
        p_score -= 5.0
        p_notes.append(f"largest_prompt={largest_chars:,} chars (-5.0)")
    elif largest_chars >= 15_000:
        p_score -= 2.5
        p_notes.append(f"largest_prompt={largest_chars:,} chars (-2.5)")
    elif largest_chars >= 5_000:
        p_score -= 1.0
        p_notes.append(f"largest_prompt={largest_chars:,} chars (-1.0)")
    if anti_totals.get("deprecated_history_processors", 0) > 0:
        p_score -= 1.0
        p_notes.append("deprecated_history_processors (-1.0)")
    if anti_totals.get("legacy_chains", 0) > 0:
        p_score -= 1.5
        p_notes.append("legacy_chains (-1.5)")
    if inventory_totals.get("graph_nodes", 0) >= 6:
        p_score -= 1.5
        p_notes.append(f"graph_nodes={inventory_totals['graph_nodes']} (-1.5)")
    if inventory_totals.get("workflow_agents", 0) >= 2:
        p_score -= 1.5
        p_notes.append(f"workflow_agents={inventory_totals['workflow_agents']} (-1.5)")
    prog = _sum_keys(pos_totals, ("deferred_capabilities", "deferred_tool_loading", "prepare_step_hooks"))
    if prog > 0:
        p_score += 0.5
        p_notes.append(f"progressive_disclosure={prog} (+0.5)")
    scores["process"] = _clamp_score(p_score)
    reasons["process"] = p_notes

    # 4. Tool Design
    t_score = 9.0
    t_notes = ["base 9.0"]
    tool_count = inventory_totals.get("tool_definitions", 0)
    if tool_count >= 40:
        t_score -= 5.5
        t_notes.append(f"tool_definitions={tool_count} (-5.5)")
    elif tool_count >= 20:
        t_score -= 3.5
        t_notes.append(f"tool_definitions={tool_count} (-3.5)")
    elif tool_count >= 13:
        t_score -= 2.0
        t_notes.append(f"tool_definitions={tool_count} (-2.0)")
    elif tool_count >= 7:
        t_score -= 1.0
        t_notes.append(f"tool_definitions={tool_count} (-1.0)")
    tool_mitigation = _sum_keys(
        pos_totals,
        ("code_mode", "tool_search", "deferred_capabilities", "deferred_tool_loading", "dynamic_active_tools"),
    )
    if tool_mitigation > 0:
        t_score += 1.5
        t_notes.append(f"tool_mitigation={tool_mitigation} (+1.5)")
    scores["tools"] = _clamp_score(min(9.5, t_score))
    reasons["tools"] = t_notes

    # 5. Multi-Agent Calibration
    m_score = 9.0
    m_notes = ["base 9.0"]
    if anti_totals.get("supervisor_graphs", 0) > 0:
        m_score -= 3.0
        m_notes.append("supervisor_graphs (-3.0)")
    handoffs = inventory_totals.get("agent_handoffs", 0)
    subagents = inventory_totals.get("subagent_orchestration", 0)
    if handoffs >= 2 or subagents >= 4:
        m_score -= 2.5
        m_notes.append(f"handoffs={handoffs}, subagents={subagents} (-2.5)")
    elif handoffs == 1 or subagents >= 2:
        m_score -= 1.0
        m_notes.append(f"handoffs={handoffs}, subagents={subagents} (-1.0)")
    if inventory_totals.get("workflow_agents", 0) >= 2:
        m_score -= 1.5
        m_notes.append(f"workflow_agents={inventory_totals['workflow_agents']} (-1.5)")
    opt_del = _sum_keys(pos_totals, ("agent_as_tool", "agent_tool_delegation", "dynamic_workflow"))
    if opt_del > 0:
        m_score += 0.5
        m_notes.append(f"optional_delegation={opt_del} (+0.5)")
    scores["multi_agent"] = _clamp_score(min(9.5, m_score))
    reasons["multi_agent"] = m_notes

    # 6. Resource & Time Signals
    b_score = 7.0
    b_notes = ["base 7.0"]
    proactive_cats = sum(
        1
        for k in (
            "remaining_steps_budget",
            "prepare_step_hooks",
            "lifecycle_hooks",
            "run_lifecycle_hooks",
            "sdk_lifecycle_hooks",
            "adk_callbacks",
            "context_hygiene",
        )
        if pos_totals.get(k, 0) > 0
    )
    if proactive_cats >= 2:
        b_score += 2.0
        b_notes.append(f"proactive_budget_or_hygiene_signals={proactive_cats} (+2.0)")
    elif proactive_cats == 1:
        b_score += 1.0
        b_notes.append("proactive_budget_or_hygiene_signals=1 (+1.0)")
    elif inventory_totals.get("agent_limits", 0) > 0 or inventory_totals.get("step_caps", 0) > 0:
        b_score -= 1.5
        b_notes.append("limits_without_proactive_hooks (-1.5)")
    if anti_totals.get("inplace_history_mutation", 0) > 0:
        b_score -= 1.5
        b_notes.append("inplace_history_mutation (-1.5)")
    if anti_totals.get("legacy_max_steps", 0) > 0:
        b_score -= 1.0
        b_notes.append("legacy_max_steps (-1.0)")
    scores["budgets"] = _clamp_score(b_score)
    reasons["budgets"] = b_notes

    # 7. Feedback & Eval Loop
    f_score = 4.5
    f_notes = ["base 4.5"]
    if test_files_scanned > 0:
        f_score += 1.5
        f_notes.append(f"test_files={test_files_scanned} (+1.5)")
    det_tests = _sum_keys(pos_totals, ("test_model_usage", "mock_model_tests", "langsmith_or_fake_model_tests"))
    if det_tests > 0:
        f_score += 1.0
        f_notes.append(f"deterministic_model_tests={det_tests} (+1.0)")
    if pos_totals.get("eval_suite_signals", 0) > 0:
        f_score += 1.5
        f_notes.append(f"eval_suite_signals={pos_totals['eval_suite_signals']} (+1.5)")
    if pos_totals.get("env_report_tool", 0) > 0:
        f_score += 1.5
        f_notes.append("env_report_tool (+1.5)")
    if pos_totals.get("logfire_observability", 0) > 0:
        f_score += 0.5
        f_notes.append("logfire_observability (+0.5)")
    unassigned_agents = sum(1 for a in unnamed_agents if not a.get("assigned_to_var"))
    if unassigned_agents > 0:
        f_score -= 0.5
        f_notes.append(f"unassigned_unnamed_agents={unassigned_agents} (-0.5)")
    scores["feedback"] = _clamp_score(f_score)
    reasons["feedback"] = f_notes

    avg = round(sum(scores.values()) / len(scores), 2)
    min_dim = min(scores, key=lambda k: scores[k])
    min_val = scores[min_dim]
    return {
        "scores": scores,
        "average": avg,
        "min_dimension": min_dim,
        "min_score": min_val,
        "status": _score_label(avg, min_val),
        "max_ai_adjustment": max_ai_adjustment,
        "reasons": reasons,
    }


def scan_repository(
    root: Path,
    *,
    framework: str = "auto",
    scoring_mode: str = "hybrid",
    max_ai_adjustment: float = 2.0,
    min_prompt_chars: int = 300,
    max_samples: int = 5,
    git_provenance: str = "auto",
    max_provenance: int = 15,
) -> dict[str, Any]:
    root = root.resolve()
    prompts: list[dict[str, Any]] = []
    agent_docs: list[dict[str, Any]] = []
    unnamed_agents: list[dict[str, Any]] = []

    all_inventory: dict[str, list[dict[str, Any]]] = {k: [] for k in BASE_INVENTORY_REGEXES}
    all_anti: dict[str, list[dict[str, Any]]] = {k: [] for k in BASE_ANTI_PATTERN_REGEXES}
    all_pos: dict[str, list[dict[str, Any]]] = {k: [] for k in BASE_POSITIVE_REGEXES}
    for prof in FRAMEWORK_PROFILES.values():
        for k in prof["inventory"]:
            all_inventory.setdefault(k, [])
        for k in prof["anti_patterns"]:
            all_anti.setdefault(k, [])
        for k in prof["positive_primitives"]:
            all_pos.setdefault(k, [])

    language_counts: dict[str, int] = {}
    framework_file_counts: dict[str, int] = {}
    source_files_scanned = 0
    test_files_scanned = 0

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(
            d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".venv")
        )
        for fn in sorted(filenames):
            fpath = Path(dirpath) / fn
            rel_path = fpath.relative_to(root)
            rel = rel_path.as_posix()
            suffix = fpath.suffix.lower()

            if _is_agent_doc(fpath, rel_path):
                txt = fpath.read_text(encoding="utf-8", errors="ignore")
                classified = _classify_boosters(txt)
                agent_docs.append({
                    "path": rel,
                    "chars": len(txt),
                    "lines": len(txt.splitlines()),
                    "boosters": classified["boosters"],
                    "booster_breakdown": classified["booster_breakdown"],
                    "guardrail_candidates": classified["guardrail_candidates"],
                    "guardrail_candidate_samples": classified["guardrail_candidate_samples"],
                    "protected_guardrails": classified["protected_guardrails"],
                })

            lang = CODE_EXTENSIONS.get(suffix)
            if not lang:
                continue

            src = fpath.read_text(encoding="utf-8", errors="ignore")
            lines = src.splitlines()
            is_test = _is_test_path(rel_path)

            file_frameworks: set[str] = set()
            if lang == "python":
                try:
                    file_frameworks = _detect_python_frameworks(ast.parse(src))
                except SyntaxError:
                    file_frameworks = set()
            elif lang in ("typescript", "javascript"):
                file_frameworks = _detect_js_frameworks(src)

            for fw in file_frameworks:
                framework_file_counts[fw] = framework_file_counts.get(fw, 0) + 1

            if is_test:
                test_files_scanned += 1
                test_patterns: dict[str, re.Pattern[str]] = {
                    "eval_suite_signals": BASE_POSITIVE_REGEXES["eval_suite_signals"],
                }
                for prof in FRAMEWORK_PROFILES.values():
                    for k in prof["test_positives"]:
                        test_patterns[k] = prof["positive_primitives"][k]
                _scan_lines(lines, test_patterns, rel, all_pos, max_samples=max_samples)
                continue

            source_files_scanned += 1
            language_counts[lang] = language_counts.get(lang, 0) + 1

            _scan_lines(lines, BASE_INVENTORY_REGEXES, rel, all_inventory, max_samples=max_samples)
            _scan_lines(lines, BASE_ANTI_PATTERN_REGEXES, rel, all_anti, max_samples=max_samples)
            _scan_lines(lines, BASE_POSITIVE_REGEXES, rel, all_pos, max_samples=max_samples)

            for prof in FRAMEWORK_PROFILES.values():
                _scan_lines(lines, prof["inventory"], rel, all_inventory, max_samples=max_samples)
                _scan_lines(lines, prof["anti_patterns"], rel, all_anti, max_samples=max_samples)
                non_test_pos = {
                    k: v
                    for k, v in prof["positive_primitives"].items()
                    if k not in prof["test_positives"]
                }
                _scan_lines(lines, non_test_pos, rel, all_pos, max_samples=max_samples)

            if lang == "python":
                ast_info = _scan_python_ast(src, rel, min_prompt_chars)
                prompts.extend(ast_info["prompts"])
                unnamed_agents.extend(ast_info["unnamed_agents"])
                _merge_hits(
                    all_pos,
                    "native_effort_config",
                    rel,
                    ast_info["native_thinking_hits"],
                    max_samples=max_samples,
                )

    detected_frameworks = sorted(
        framework_file_counts.keys(),
        key=lambda fw: (-framework_file_counts[fw], SUPPORTED_FRAMEWORKS.index(fw)),
    )

    if framework == "generic":
        active_frameworks: list[str] = []
        effective_framework = "generic"
    elif framework == "auto":
        active_frameworks = list(detected_frameworks)
        effective_framework = active_frameworks[0] if active_frameworks else "generic"
    else:
        active_frameworks = [framework]
        effective_framework = framework

    # Keep only base signals + active framework(s) signals so output stays focused
    keep_inv = set(BASE_INVENTORY_REGEXES.keys())
    keep_anti = set(BASE_ANTI_PATTERN_REGEXES.keys())
    keep_pos = set(BASE_POSITIVE_REGEXES.keys())
    for fw in active_frameworks:
        prof = FRAMEWORK_PROFILES[fw]
        keep_inv.update(prof["inventory"].keys())
        keep_anti.update(prof["anti_patterns"].keys())
        keep_pos.update(prof["positive_primitives"].keys())

    inventory = {k: v for k, v in all_inventory.items() if k in keep_inv}
    anti_patterns = {k: v for k, v in all_anti.items() if k in keep_anti}
    positive_primitives = {k: v for k, v in all_pos.items() if k in keep_pos}

    if "pydantic-ai" not in active_frameworks:
        unnamed_agents = []

    prompts.sort(key=lambda x: -x["chars"])
    agent_docs.sort(key=lambda x: -x["chars"])

    def _totals(bucket: dict[str, list[dict[str, Any]]]) -> dict[str, int]:
        return {k: sum(item["count"] for item in v) for k, v in bucket.items()}

    recommended_overlays = [FRAMEWORK_PROFILES[fw]["overlay"] for fw in active_frameworks]
    inv_totals = _totals(inventory)
    anti_totals = _totals(anti_patterns)
    pos_totals = _totals(positive_primitives)

    baseline = (
        compute_baseline_scores(
            prompts=prompts,
            agent_docs=agent_docs,
            unnamed_agents=unnamed_agents,
            inventory_totals=inv_totals,
            anti_totals=anti_totals,
            pos_totals=pos_totals,
            test_files_scanned=test_files_scanned,
            max_ai_adjustment=max_ai_adjustment,
        )
        if scoring_mode == "hybrid"
        else None
    )

    provenance_report = _enrich_git_provenance(
        root=root,
        mode=git_provenance,
        max_provenance=max_provenance,
        anti_patterns=anti_patterns,
        inventory=inventory,
        prompts=prompts[:25],
        agent_docs=agent_docs[:25],
    )

    return {
        "repository": root.name,
        "framework": effective_framework,
        "scoring_mode": scoring_mode,
        "detected_frameworks": detected_frameworks,
        "active_frameworks": active_frameworks,
        "recommended_overlays": recommended_overlays,
        "source_files_scanned": source_files_scanned,
        "python_files_scanned": language_counts.get("python", 0),
        "test_files_scanned": test_files_scanned,
        "languages": language_counts,
        "prompt_constants": prompts[:25],
        "agent_and_skill_docs": agent_docs[:25],
        "unnamed_agents": unnamed_agents[:25],
        "inventory_totals": inv_totals,
        "anti_pattern_totals": anti_totals,
        "positive_primitive_totals": pos_totals,
        "baseline": baseline,
        "git_provenance": provenance_report,
        "inventory": inventory,
        "anti_patterns": anti_patterns,
        "positive_primitives": positive_primitives,
    }


def _format_provenance_badge(prov: dict[str, Any] | None) -> str:
    if not prov:
        return ""
    kind = prov.get("origin_kind", "unknown")
    sha = prov.get("sha", "?")
    date = prov.get("date", "")
    subj = str(prov.get("subject") or "").replace("`", "'")
    if len(subj) > 72:
        subj = subj[:69] + "..."
    flags: list[str] = []
    if prov.get("vague_message"):
        flags.append("vague commit")
    if prov.get("refs"):
        flags.append("refs: " + ", ".join(prov["refs"][:3]))
    flag_str = f" [{'; '.join(flags)}]" if flags else ""
    date_str = f" {date}" if date else ""
    return f" _(origin: `{kind}` `{sha}`{date_str}{flag_str} — \"{subj}\")_"


def _append_signal_locations(
    out: list[str],
    heading: str,
    bucket: dict[str, list[dict[str, Any]]],
    max_files_per_signal: int = 5,
    max_hits_per_file: int = 3,
) -> None:
    non_empty = {k: v for k, v in bucket.items() if v}
    if not non_empty:
        return
    out.extend(["", f"### {heading}", ""])
    for key, file_entries in non_empty.items():
        total = sum(e["count"] for e in file_entries)
        out.append(f"- **`{key}`** ({total} hit{'s' if total != 1 else ''}):")
        for entry in file_entries[:max_files_per_signal]:
            for sample in entry["samples"][:max_hits_per_file]:
                snippet = sample["snippet"].replace("`", "'")
                prov_tag = _format_provenance_badge(sample.get("provenance"))
                out.append(f"  - `{entry['path']}:{sample['line']}` — `{snippet}`{prov_tag}")
        if len(file_entries) > max_files_per_signal:
            out.append(
                f"  - _...and {len(file_entries) - max_files_per_signal} more file(s); run `--format json` for full list._"
            )


def format_markdown(report: dict[str, Any]) -> str:
    langs = ", ".join(f"{k}={v}" for k, v in sorted(report["languages"].items())) or "none"
    detected = ", ".join(f"`{fw}`" for fw in report["detected_frameworks"]) or "_none_"
    out = [
        f"# Harness Scan: `{report['repository']}`",
        "",
        f"- Framework mode: **{report['framework']}** (detected: {detected})",
        f"- Scoring mode: **{report['scoring_mode']}**"
        + (
            f" (deterministic baseline + bounded AI adjustment `±{report['baseline']['max_ai_adjustment']:.1f}`)"
            if report.get("baseline")
            else " (AI rubric-guided grading from RUBRIC.md)"
        ),
    ]
    if report["recommended_overlays"]:
        overlays = ", ".join(f"`{p}`" for p in report["recommended_overlays"])
        out.append(f"- Recommended framework overlay(s): {overlays}")

    out.extend([
        f"- Source files scanned (excl. tests): **{report['source_files_scanned']}** ({langs}); test files: **{report['test_files_scanned']}**",
        "- Inventory totals: " + ", ".join(
            f"`{k}`={v}" for k, v in report["inventory_totals"].items()
        ),
        "- Anti-pattern totals: " + ", ".join(
            f"`{k}`={v}" for k, v in report["anti_pattern_totals"].items()
        ),
        "- Positive primitive totals: " + ", ".join(
            f"`{k}`={v}" for k, v in report["positive_primitive_totals"].items()
        ),
    ])

    gp = report.get("git_provenance") or {}
    if gp.get("available"):
        out.append(
            f"- Git provenance (`{gp.get('mode', 'auto')}`): **{gp.get('checked', 0)}** check(s) traced "
            f"(**{gp.get('scars_found', 0)}** reactive scar(s), **{gp.get('vague_origins', 0)}** vague commit(s))"
        )
    elif gp.get("mode") == "always":
        out.append(f"- Git provenance (`always`): unavailable (`{gp.get('reason', 'unknown')}`)")

    if "pydantic-ai" in report["active_frameworks"]:
        unassigned = sum(1 for a in report["unnamed_agents"] if not a["assigned_to_var"])
        out.append(
            f"- Unnamed `Agent(...)` calls: **{len(report['unnamed_agents'])}** "
            f"({unassigned} unassigned / falls back to `'agent'`)"
        )

    if report.get("baseline"):
        b = report["baseline"]
        dim_labels = {
            "verification": "1. Verification & Review",
            "effort": "2. Effort & Reasoning",
            "process": "3. Process Guidance",
            "tools": "4. Tool Design",
            "multi_agent": "5. Multi-Agent Calibration",
            "budgets": "6. Resource & Time Signals",
            "feedback": "7. Feedback & Eval Loop",
        }
        out.extend([
            "",
            "## Deterministic Baseline Scores (`hybrid` mode)",
            "",
            f"- Baseline average: **{b['average']:.2f}** · Min bottleneck: **{b['min_score']:.1f}** (`{b['min_dimension']}`) · Status: **{b['status']}**",
            f"- AI auditor may adjust each dimension by at most **`±{b['max_ai_adjustment']:.1f}`** with verified `path:line` justification.",
            "",
            "| Dimension | Baseline (0–10) | Deterministic Breakdown |",
            "| :--- | :---: | :--- |",
        ])
        for key, label in dim_labels.items():
            notes = "; ".join(b["reasons"][key])
            out.append(f"| {label} | `{b['scores'][key]:.1f}` | {notes} |")

    out.extend(["", "## Largest Prompt Constants & Inline Prompts", ""])
    if not report["prompt_constants"]:
        out.append("_None found above threshold._")
    else:
        out.append("| Location | Symbol | Kind | Chars | Lines | Boosters | Guardrails (marked/sec) |")
        out.append("| :--- | :--- | :--- | ---: | ---: | ---: | ---: |")
        for p in report["prompt_constants"][:15]:
            marked = p.get("protected_guardrails", 0)
            sec = p.get("guardrail_candidates", 0)
            out.append(
                f"| `{p['path']}:{p['line']}` | `{p['symbol']}` | `{p['kind']}` "
                f"| {p['chars']:,} | {p['lines']} | {p['boosters']} | {marked}/{sec} |"
            )

    out.extend(["", "## Agent / Skill / Prompt Docs", ""])
    if not report["agent_and_skill_docs"]:
        out.append("_None found._")
    else:
        out.append("| Path | Chars | Lines | Boosters | Guardrails (marked/sec) |")
        out.append("| :--- | ---: | ---: | ---: | ---: |")
        for d in report["agent_and_skill_docs"][:15]:
            marked = d.get("protected_guardrails", 0)
            sec = d.get("guardrail_candidates", 0)
            out.append(
                f"| `{d['path']}` | {d['chars']:,} | {d['lines']} | {d['boosters']} | {marked}/{sec} |"
            )

    if report["unnamed_agents"]:
        out.extend(["", "## Unnamed `Agent(...)` Calls", ""])
        for a in report["unnamed_agents"][:15]:
            note = (
                "assigned to var (inferred)"
                if a["assigned_to_var"]
                else "unassigned (falls back to `'agent'`)"
            )
            snippet = a["snippet"].replace("`", "'")
            out.append(f"- `{a['path']}:{a['line']}` ({note}) — `{snippet}`")

    has_any_signal = any(
        any(v for v in bucket.values())
        for bucket in (report["anti_patterns"], report["inventory"], report["positive_primitives"])
    )
    if has_any_signal:
        out.extend(["", "## Signal Locations"])
        _append_signal_locations(out, "Anti-Pattern Signals", report["anti_patterns"])
        _append_signal_locations(out, "Inventory Signals", report["inventory"])
        _append_signal_locations(out, "Positive Primitives", report["positive_primitives"])

    return "\n".join(out) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Static scanner for AI agent harness anti-patterns and unhobbled primitives."
    )
    parser.add_argument("repo", type=Path, help="Path to repository to scan.")
    parser.add_argument(
        "--framework",
        choices=("auto", "generic", *SUPPORTED_FRAMEWORKS),
        default="auto",
        help="Framework overlay mode (default: auto-detect from imports).",
    )
    parser.add_argument(
        "--scoring-mode",
        choices=("hybrid", "rubric"),
        default="hybrid",
        help="Scoring mode: 'hybrid' (default, deterministic baseline + bounded AI adjustment) or 'rubric' (AI rubric-guided).",
    )
    parser.add_argument(
        "--max-adjustment",
        type=float,
        default=2.0,
        help="Maximum bounded AI adjustment (+/-) per dimension in hybrid mode (default: 2.0).",
    )
    parser.add_argument(
        "--fail-below",
        type=float,
        default=None,
        help="Optional CI gate: exit 2 if deterministic baseline average is below this threshold (requires hybrid mode).",
    )
    parser.add_argument(
        "--fail-min-below",
        type=float,
        default=None,
        help="Optional CI gate: exit 2 if deterministic baseline min bottleneck is below this threshold (requires hybrid mode).",
    )
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.add_argument(
        "--git-provenance",
        choices=("auto", "always", "off"),
        default="auto",
        help="Trace introducing git commit via pickaxe (`git log -S`) for flagged checks (default: auto).",
    )
    parser.add_argument(
        "--max-provenance",
        type=int,
        default=15,
        help="Maximum number of flagged checks to enrich with git provenance (default: 15).",
    )
    parser.add_argument("--min-prompt-chars", type=int, default=300)
    parser.add_argument("--max-samples", type=int, default=5)
    args = parser.parse_args()

    if not args.repo.is_dir():
        parser.error(f"Not a directory: {args.repo}")

    report = scan_repository(
        args.repo,
        framework=args.framework,
        scoring_mode=args.scoring_mode,
        max_ai_adjustment=args.max_adjustment,
        min_prompt_chars=args.min_prompt_chars,
        max_samples=args.max_samples,
        git_provenance=args.git_provenance,
        max_provenance=args.max_provenance,
    )
    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print(format_markdown(report))

    if report.get("baseline"):
        if args.fail_below is not None and report["baseline"]["average"] < args.fail_below:
            return 2
        if args.fail_min_below is not None and report["baseline"]["min_score"] < args.fail_min_below:
            return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
