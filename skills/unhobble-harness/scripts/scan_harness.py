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
}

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


def _count_boosters(text: str) -> tuple[int, dict[str, int]]:
    hits = BOOSTER_ALL_CAPS_RE.findall(text)
    phrase_hits = [m.upper() for m in BOOSTER_PHRASE_RE.findall(text)]
    all_hits = hits + phrase_hits
    counts = {k: all_hits.count(k) for k in sorted(set(all_hits))}
    return len(all_hits), counts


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
    total, counts = _count_boosters(val)
    return {
        "path": rel,
        "line": lineno,
        "symbol": symbol,
        "kind": kind,
        "chars": len(val),
        "lines": len(val.splitlines()),
        "boosters": total,
        "booster_breakdown": counts,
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
        hits = [
            {"line": idx, "snippet": line.strip()[:120]}
            for idx, line in enumerate(lines, 1)
            if rx.search(line)
        ]
        _merge_hits(target, key, rel, hits, max_samples)


def scan_repository(
    root: Path,
    *,
    framework: str = "auto",
    min_prompt_chars: int = 300,
    max_samples: int = 5,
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
                total_boosters, counts = _count_boosters(txt)
                agent_docs.append({
                    "path": rel,
                    "chars": len(txt),
                    "lines": len(txt.splitlines()),
                    "boosters": total_boosters,
                    "booster_breakdown": counts,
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

    return {
        "repository": root.name,
        "framework": effective_framework,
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
        "inventory_totals": _totals(inventory),
        "anti_pattern_totals": _totals(anti_patterns),
        "positive_primitive_totals": _totals(positive_primitives),
        "inventory": inventory,
        "anti_patterns": anti_patterns,
        "positive_primitives": positive_primitives,
    }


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
                out.append(f"  - `{entry['path']}:{sample['line']}` — `{snippet}`")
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

    if "pydantic-ai" in report["active_frameworks"]:
        unassigned = sum(1 for a in report["unnamed_agents"] if not a["assigned_to_var"])
        out.append(
            f"- Unnamed `Agent(...)` calls: **{len(report['unnamed_agents'])}** "
            f"({unassigned} unassigned / falls back to `'agent'`)"
        )

    out.extend(["", "## Largest Prompt Constants & Inline Prompts", ""])
    if not report["prompt_constants"]:
        out.append("_None found above threshold._")
    else:
        out.append("| Location | Symbol | Kind | Chars | Lines | Boosters |")
        out.append("| :--- | :--- | :--- | ---: | ---: | ---: |")
        for p in report["prompt_constants"][:15]:
            out.append(
                f"| `{p['path']}:{p['line']}` | `{p['symbol']}` | `{p['kind']}` "
                f"| {p['chars']:,} | {p['lines']} | {p['boosters']} |"
            )

    out.extend(["", "## Agent / Skill / Prompt Docs", ""])
    if not report["agent_and_skill_docs"]:
        out.append("_None found._")
    else:
        out.append("| Path | Chars | Lines | Boosters |")
        out.append("| :--- | ---: | ---: | ---: |")
        for d in report["agent_and_skill_docs"][:15]:
            out.append(f"| `{d['path']}` | {d['chars']:,} | {d['lines']} | {d['boosters']} |")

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
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.add_argument("--min-prompt-chars", type=int, default=300)
    parser.add_argument("--max-samples", type=int, default=5)
    args = parser.parse_args()

    if not args.repo.is_dir():
        parser.error(f"Not a directory: {args.repo}")

    report = scan_repository(
        args.repo,
        framework=args.framework,
        min_prompt_chars=args.min_prompt_chars,
        max_samples=args.max_samples,
    )
    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print(format_markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
