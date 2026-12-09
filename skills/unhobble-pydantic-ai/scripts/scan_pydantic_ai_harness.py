#!/usr/bin/env python3
"""Zero-dependency static scanner for Pydantic AI agent harnesses.

Measures both hobbling anti-patterns and positive unhobbled Pydantic AI
primitives (defer_loading, CodeMode, DynamicWorkflow, Thinking(effort=...),
Hooks, ToolOutputLimits, compaction, explicit Agent(name=...)).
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
    ".turbo", "site-packages", ".tox", ".eggs",
}

BOOSTER_RE = re.compile(
    r"\b(IMPORTANT|CRITICAL|MUST|NEVER|ALWAYS|STRICTLY|MANDATORY|DO NOT|EXTRA CAREFUL)\b"
)

ANTI_PATTERN_REGEXES = {
    "tool_definitions": re.compile(r"(@\w+\.tool(?:_plain)?\b|Tool\(|FunctionToolset)"),
    "limits_and_timeouts": re.compile(
        r"\b(max_tokens|max_output_tokens|UsageLimits|request_limit|tool_calls_limit|timeout)\b"
    ),
    "reasoning_scaffolds": re.compile(
        r"(<thinking>|<brainstorm>|<scratchpad>|thinking_budget|</think>)", re.I
    ),
    "verification_rituals": re.compile(
        r"(double[- ]check|re-verify|check your work|verify visually|self-check)", re.I
    ),
    "deprecated_history_processors": re.compile(r"\bhistory_processors\s*="),
}

POSITIVE_PRIMITIVE_REGEXES = {
    "deferred_capabilities": re.compile(r"\bdefer_loading\s*=\s*True\b"),
    "code_mode": re.compile(r"\bCodeMode\s*\("),
    "dynamic_workflow": re.compile(r"\bDynamicWorkflow\s*\("),
    "native_thinking_capability": re.compile(r"\bThinking\s*\(.*effort\s*="),
    "lifecycle_hooks": re.compile(r"\bHooks\s*\(|@hooks\.on\."),
    "context_hygiene": re.compile(
        r"\b(ToolOutputLimits|SlidingWindowCompaction|SummarizingCompaction)\b"
    ),
    "env_report_tool": re.compile(
        r"\bdef\s+(report_issue|report_problem|report_env_issue|report_harness_issue)\b"
    ),
    "test_model_usage": re.compile(r"\b(TestModel|FunctionModel)\s*\("),
}


def _scan_ast(path: Path, rel: str, min_prompt_chars: int) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return (large_prompts, unnamed_agent_calls)."""
    prompts: list[dict[str, Any]] = []
    unnamed_agents: list[dict[str, Any]] = []
    try:
        src = path.read_text(encoding="utf-8", errors="ignore")
        tree = ast.parse(src)
    except SyntaxError:
        return prompts, unnamed_agents

    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                val = node.value.value
                if len(val) >= min_prompt_chars:
                    names = [t.id for t in node.targets if isinstance(t, ast.Name)]
                    if names:
                        boosters = BOOSTER_RE.findall(val)
                        prompts.append({
                            "path": rel,
                            "line": node.lineno,
                            "symbol": names[0],
                            "chars": len(val),
                            "lines": len(val.splitlines()),
                            "boosters": len(boosters),
                        })
        elif isinstance(node, ast.Call):
            fn = node.func
            is_agent = (isinstance(fn, ast.Name) and fn.id == "Agent") or (
                isinstance(fn, ast.Attribute) and fn.attr == "Agent"
            )
            if is_agent:
                has_name = any(kw.arg == "name" for kw in node.keywords)
                if not has_name:
                    unnamed_agents.append({"path": rel, "line": node.lineno})

    return prompts, unnamed_agents


def scan_repository(root: Path, *, min_prompt_chars: int = 300) -> dict[str, Any]:
    root = root.resolve()
    prompts: list[dict[str, Any]] = []
    unnamed_agents: list[dict[str, Any]] = []
    anti: dict[str, list[dict[str, Any]]] = {k: [] for k in ANTI_PATTERN_REGEXES}
    pos: dict[str, list[dict[str, Any]]] = {k: [] for k in POSITIVE_PRIMITIVE_REGEXES}
    py_count = 0

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(
            d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".venv")
        )
        for fn in sorted(filenames):
            if not fn.lower().endswith(".py"):
                continue
            fpath = Path(dirpath) / fn
            rel = str(fpath.relative_to(root))
            is_test = "/tests/" in f"/{rel}" or fn.startswith("test_")
            lines = fpath.read_text(encoding="utf-8", errors="ignore").splitlines()

            if is_test:
                # Only track TestModel/FunctionModel presence in test files
                hits = [
                    {"line": idx, "snippet": line.strip()[:120]}
                    for idx, line in enumerate(lines, 1)
                    if POSITIVE_PRIMITIVE_REGEXES["test_model_usage"].search(line)
                ]
                if hits:
                    pos["test_model_usage"].append({"path": rel, "count": len(hits), "samples": hits[:3]})
                continue

            py_count += 1
            p_hits, u_hits = _scan_ast(fpath, rel, min_prompt_chars)
            prompts.extend(p_hits)
            unnamed_agents.extend(u_hits)

            for key, rx in ANTI_PATTERN_REGEXES.items():
                hits = [
                    {"line": idx, "snippet": line.strip()[:120]}
                    for idx, line in enumerate(lines, 1)
                    if rx.search(line)
                ]
                if hits:
                    anti[key].append({"path": rel, "count": len(hits), "samples": hits[:5]})

            for key, rx in POSITIVE_PRIMITIVE_REGEXES.items():
                if key == "test_model_usage":
                    continue
                hits = [
                    {"line": idx, "snippet": line.strip()[:120]}
                    for idx, line in enumerate(lines, 1)
                    if rx.search(line)
                ]
                if hits:
                    pos[key].append({"path": rel, "count": len(hits), "samples": hits[:5]})

    prompts.sort(key=lambda x: -x["chars"])
    return {
        "repository": root.name,
        "python_files_scanned": py_count,
        "prompt_constants": prompts[:25],
        "unnamed_agents": unnamed_agents[:25],
        "anti_pattern_totals": {k: sum(item["count"] for item in v) for k, v in anti.items()},
        "positive_primitive_totals": {k: sum(item["count"] for item in v) for k, v in pos.items()},
        "anti_patterns": anti,
        "positive_primitives": pos,
    }


def format_markdown(report: dict[str, Any]) -> str:
    out = [
        f"# Pydantic AI Harness Scan: `{report['repository']}`",
        "",
        f"- Python source files scanned: **{report['python_files_scanned']}**",
        f"- Unnamed `Agent(...)` calls (missing `name=`): **{len(report['unnamed_agents'])}**",
        "- Anti-pattern signals: " + ", ".join(
            f"`{k}`={v}" for k, v in report["anti_pattern_totals"].items()
        ),
        "- Positive Pydantic AI primitives: " + ", ".join(
            f"`{k}`={v}" for k, v in report["positive_primitive_totals"].items()
        ),
        "",
        "## Largest Prompt Constants",
        "",
    ]
    if not report["prompt_constants"]:
        out.append("_None found above threshold._")
    else:
        out.append("| Location | Symbol | Chars | Lines | ALL-CAPS Boosters |")
        out.append("| :--- | :--- | ---: | ---: | ---: |")
        for p in report["prompt_constants"][:15]:
            out.append(
                f"| `{p['path']}:{p['line']}` | `{p['symbol']}` | {p['chars']:,} | {p['lines']} | {p['boosters']} |"
            )
    return "\n".join(out) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Static scanner for Pydantic AI agent harnesses.")
    parser.add_argument("repo", type=Path, help="Path to repository to scan.")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.add_argument("--min-prompt-chars", type=int, default=300)
    args = parser.parse_args()

    if not args.repo.is_dir():
        parser.error(f"Not a directory: {args.repo}")

    report = scan_repository(args.repo, min_prompt_chars=args.min_prompt_chars)
    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print(format_markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
