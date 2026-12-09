#!/usr/bin/env python3
"""Zero-dependency static scanner for AI agent harness anti-patterns.

Extracts objective telemetry from a repository to accelerate an
`unhobble-harness` audit:
- Large prompt string constants (via Python AST) + ALL-CAPS booster counts
- Markdown skill / instruction file sizes (CLAUDE.md, AGENTS.md, *skill*.md)
- Tool registrations (@tool, @agent.tool, StructuredTool, FunctionToolset)
- Token/step/timeout limit locations
- Reasoning/effort/scaffold signals
- Sub-agent orchestration and problem-reporting tool presence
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

LINE_PATTERNS = {
    "tool_definitions": re.compile(
        r"(@\w*\.?tool\b|StructuredTool|BaseTool|FunctionToolset|@mcp\.tool\b)"
    ),
    "limits_and_timeouts": re.compile(
        r"\b(max_tokens|max_output_tokens|UsageLimits|request_limit|tool_calls_limit|"
        r"recursion_limit|max_turns|max_steps|max_iterations|timeout)\b"
    ),
    "reasoning_and_effort": re.compile(
        r"(<thinking>|<brainstorm>|<scratchpad>|reasoning_effort|thinking_budget|"
        r"ThinkingConfig|enable_thinking|</think>)",
        re.I,
    ),
    "verification_rituals": re.compile(
        r"(double[- ]check|re-verify|check your work|verify visually|self-check)",
        re.I,
    ),
    "subagents": re.compile(
        r"\b(subagent|sub_agent|GENERAL_PURPOSE_SUBAGENT|handoff|supervisor)\b",
        re.I,
    ),
    "env_report_tool": re.compile(
        r"\bdef\s+(report_issue|report_problem|report_env_issue|report_harness_issue)\b"
    ),
}


def _scan_python_prompts(path: Path, rel: str, min_chars: int = 300) -> list[dict[str, Any]]:
    """Extract top-level / assigned string literals >= min_chars via AST."""
    findings: list[dict[str, Any]] = []
    try:
        src = path.read_text(encoding="utf-8", errors="ignore")
        tree = ast.parse(src)
    except SyntaxError:
        return findings

    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                val = node.value.value
                if len(val) >= min_chars:
                    names = [t.id for t in node.targets if isinstance(t, ast.Name)]
                    if names:
                        boosters = BOOSTER_RE.findall(val)
                        counts = {k: boosters.count(k) for k in sorted(set(boosters))}
                        findings.append({
                            "path": rel,
                            "line": node.lineno,
                            "symbol": names[0],
                            "chars": len(val),
                            "lines": len(val.splitlines()),
                            "boosters": len(boosters),
                            "booster_breakdown": counts,
                        })
    return findings


def scan_repository(root: Path, *, min_prompt_chars: int = 300) -> dict[str, Any]:
    root = root.resolve()
    prompts: list[dict[str, Any]] = []
    agent_docs: list[dict[str, Any]] = []
    signals: dict[str, list[dict[str, Any]]] = {k: [] for k in LINE_PATTERNS}
    py_count = 0

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(
            d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".venv")
        )
        for fn in sorted(filenames):
            fpath = Path(dirpath) / fn
            rel = str(fpath.relative_to(root))
            low = fn.lower()

            if fn in ("CLAUDE.md", "AGENTS.md") or (
                low.endswith(".md") and ("skill" in low or "prompt" in low)
            ):
                txt = fpath.read_text(encoding="utf-8", errors="ignore")
                boosters = BOOSTER_RE.findall(txt)
                agent_docs.append({
                    "path": rel,
                    "chars": len(txt),
                    "lines": len(txt.splitlines()),
                    "boosters": len(boosters),
                })

            if low.endswith(".py") and "/tests/" not in f"/{rel}":
                py_count += 1
                prompts.extend(_scan_python_prompts(fpath, rel, min_chars=min_prompt_chars))
                lines = fpath.read_text(encoding="utf-8", errors="ignore").splitlines()
                for key, rx in LINE_PATTERNS.items():
                    hits = [
                        {"line": idx, "snippet": line.strip()[:120]}
                        for idx, line in enumerate(lines, 1)
                        if rx.search(line)
                    ]
                    if hits:
                        signals[key].append({
                            "path": rel,
                            "count": len(hits),
                            "samples": hits[:5],
                        })

    prompts.sort(key=lambda x: -x["chars"])
    agent_docs.sort(key=lambda x: -x["chars"])

    return {
        "repository": root.name,
        "python_files_scanned": py_count,
        "prompt_constants": prompts[:25],
        "agent_and_skill_docs": agent_docs[:25],
        "signal_totals": {k: sum(item["count"] for item in v) for k, v in signals.items()},
        "signals": signals,
    }


def format_markdown(report: dict[str, Any]) -> str:
    out = [
        f"# Harness Scan: `{report['repository']}`",
        "",
        f"- Python files scanned (excl. tests): **{report['python_files_scanned']}**",
        f"- Signal totals: " + ", ".join(
            f"`{k}`={v}" for k, v in report["signal_totals"].items()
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

    out.extend(["", "## Agent / Skill Markdown Docs", ""])
    if not report["agent_and_skill_docs"]:
        out.append("_None found._")
    else:
        out.append("| Path | Chars | Lines | ALL-CAPS Boosters |")
        out.append("| :--- | ---: | ---: | ---: |")
        for d in report["agent_and_skill_docs"][:15]:
            out.append(f"| `{d['path']}` | {d['chars']:,} | {d['lines']} | {d['boosters']} |")

    return "\n".join(out) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Static scanner for AI agent harness anti-patterns.")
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
