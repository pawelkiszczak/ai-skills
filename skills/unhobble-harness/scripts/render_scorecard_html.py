#!/usr/bin/env python3
"""Zero-dependency standalone interactive HTML scorecard renderer for unhobble-harness.

Reads an audit JSON file (single app or multi-app comparison) and produces a
self-contained HTML presentation with:
- Astral dark default theme + manual Paper light toggle (`--theme astral`, default)
- Optional `--theme pawkis` adding the pawkis-personal-brand lowercase `pawkis.`
  Pixelify Sans wordmark and presenter footer, or `--theme neutral` for plain slate
- Leaderboard with overall average, bottleneck min, and status cap
- Sortable, click-to-inspect 0–10 heatmap matrix across all 7 dimensions
- 7-axis SVG radar chart with multi-app overlay toggles
- Per-app deep-dives (verdict, telemetry, strengths, guardrails, findings)
- Interactive What-If Roadmap Simulator with live score projection
- Ready-to-Run Fix Prompts with 1-click copy buttons (per action + combined for checked actions)

Run with `--schema` to print the expected JSON schema and example payload.
"""

from __future__ import annotations

import argparse
import base64
import html
import json
from pathlib import Path
from typing import Any

DIMENSIONS: list[tuple[str, str]] = [
    ("verification", "Verification"),
    ("effort", "Effort"),
    ("process", "Process"),
    ("tools", "Tools"),
    ("multi_agent", "Multi-Agent"),
    ("budgets", "Budgets"),
    ("feedback", "Feedback"),
]

PAWKIS_DEFAULT_BRAND_DIRS = (
    Path.home() / ".codex" / "skills" / "pawkis-personal-brand",
    Path.home() / ".agents" / "skills" / "pawkis-personal-brand",
    Path.home() / ".claude" / "skills" / "pawkis-personal-brand",
)

EXAMPLE_SCHEMA: dict[str, Any] = {
    "title": "AI Harness Unhobbling Audit",
    "date": "2026-12-09",
    "scoring_mode": "hybrid",
    "apps": [
        {
            "id": "support-agent",
            "name": "Support Agent",
            "model_tier": "Frontier (anthropic:claude-opus-5)",
            "framework": "pydantic-ai",
            "verdict": "Strong core tools, bottlenecked by 42 KB monolithic prompt and 35 ALL-CAPS boosters.",
            "baseline_scores": {
                "verification": 8.5,
                "effort": 5.0,
                "process": 4.0,
                "tools": 7.0,
                "multi_agent": 9.0,
                "budgets": 5.5,
                "feedback": 7.0,
            },
            "scores": {
                "verification": 8.0,
                "effort": 4.5,
                "process": 3.5,
                "tools": 7.0,
                "multi_agent": 9.0,
                "budgets": 6.0,
                "feedback": 7.5,
            },
            "telemetry": {
                "files_scanned": 18,
                "largest_prompt_chars": 42100,
                "boosters": 35,
                "tools": 14,
            },
            "strengths": [
                "app/agent.py:42 — Typed output_type Pydantic validator eliminates verification rituals."
            ],
            "guardrails": [
                "app/prompts.py:118 — PII redaction rule (rephrase calmly and enforce in output validator)."
            ],
            "findings": [
                {
                    "dimension": "process",
                    "location": "app/prompts.py:12",
                    "summary": "42 KB monolithic prompt eagerly loads billing, refund, and fraud runbooks on every turn.",
                    "benchmark": "Claude Code cut >80% of system prompt with 0 eval loss.",
                },
                {
                    "dimension": "effort",
                    "location": "app/prompts.py:45",
                    "summary": "35 ALL-CAPS boosters without native Thinking(effort=...).",
                    "origin": "reactive_fix a1b2c3d (#412) — added shouting rules after skipped refund check",
                    "benchmark": "+11% cost/ticket from uncalibrated emphasis shouting.",
                },
            ],
            "actions": [
                {
                    "priority": "P0",
                    "title": "Defer specialist runbooks behind Capability(..., defer_loading=True)",
                    "eval_gate": "pytest evals/test_support_evals.py",
                    "impact": "-60% prompt tokens, 0 accuracy loss",
                    "deltas": {"process": 4.5, "tools": 1.5},
                    "fix_prompt": (
                        "Apply P0 to support-agent:\n"
                        "1. Split specialist billing, refund, and fraud sections out of app/prompts.py:12 into "
                        "Capability(..., defer_loading=True) bundles with concise descriptions.\n"
                        "2. Preserve guardrails: keep the PII redaction rule at app/prompts.py:118 (rephrase calmly "
                        "and enforce deterministically in an @agent.output_validator).\n"
                        "3. Eval gate: run `pytest evals/test_support_evals.py` before and after; keep only if "
                        "accuracy holds while reducing prompt tokens."
                    ),
                },
                {
                    "priority": "P1",
                    "title": "Replace effort boosters with Thinking(effort='medium')",
                    "incident_test": "Add a TestModel unit test in tests/test_refund_guard.py asserting refund eligibility check runs before completion (#412)",
                    "eval_gate": "pytest evals/test_support_evals.py",
                    "impact": "-11% cost/ticket",
                    "deltas": {"effort": 4.0},
                },
            ],
        }
    ],
}


def _validate_and_normalize(data: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(data, dict) or not isinstance(data.get("apps"), list) or not data["apps"]:
        raise ValueError("Input JSON must be an object with a non-empty 'apps' list.")

    dim_keys = [k for k, _ in DIMENSIONS]
    normalized_apps: list[dict[str, Any]] = []
    for idx, raw in enumerate(data["apps"]):
        if not isinstance(raw, dict):
            raise ValueError(f"apps[{idx}] must be an object.")
        scores_raw = raw.get("scores", {})
        if not isinstance(scores_raw, dict):
            raise ValueError(f"apps[{idx}].scores must be an object.")
        scores: dict[str, float] = {}
        for k in dim_keys:
            val = float(scores_raw.get(k, 0.0))
            scores[k] = round(max(0.0, min(10.0, val)), 2)

        avg = round(sum(scores.values()) / len(dim_keys), 2)
        min_key = min(dim_keys, key=lambda k: scores[k])
        min_score = scores[min_key]
        status = _score_label(avg, min_score)

        base_raw = raw.get("baseline_scores")
        baseline_scores: dict[str, float] | None = None
        if isinstance(base_raw, dict):
            baseline_scores = {
                k: round(max(0.0, min(10.0, float(base_raw.get(k, scores[k])))), 2)
                for k in dim_keys
            }

        normalized_apps.append({
            "id": str(raw.get("id") or f"app-{idx + 1}"),
            "name": str(raw.get("name") or f"App {idx + 1}"),
            "model_tier": str(raw.get("model_tier") or "Unspecified"),
            "framework": str(raw.get("framework") or "generic"),
            "verdict": str(raw.get("verdict") or ""),
            "baseline_scores": baseline_scores,
            "scores": scores,
            "average": avg,
            "min_dimension": min_key,
            "min_score": min_score,
            "status": status,
            "bottleneck_capped": min_score < 4.0 and avg >= 5.5,
            "telemetry": raw.get("telemetry") if isinstance(raw.get("telemetry"), dict) else {},
            "strengths": [str(x) for x in (raw.get("strengths") or [])],
            "guardrails": [str(x) for x in (raw.get("guardrails") or [])],
            "findings": raw.get("findings") if isinstance(raw.get("findings"), list) else [],
            "actions": raw.get("actions") if isinstance(raw.get("actions"), list) else [],
        })

    normalized_apps.sort(key=lambda a: (-a["average"], -a["min_score"]))
    scoring_mode = str(data.get("scoring_mode") or "hybrid")
    return {
        "title": str(data.get("title") or "Unhobbling Harness Audit Scorecard"),
        "date": str(data.get("date") or ""),
        "presenter": str(data.get("presenter") or ""),
        "scoring_mode": scoring_mode,
        "dimensions": [{"key": k, "label": label} for k, label in DIMENSIONS],
        "apps": normalized_apps,
    }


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


def _resolve_brand_dir(brand_dir: Path | None) -> Path | None:
    if brand_dir is not None:
        return brand_dir if brand_dir.is_dir() else None
    for candidate in PAWKIS_DEFAULT_BRAND_DIRS:
        if candidate.is_dir():
            return candidate
    return None


def _build_font_css(
    brand_dir: Path | None, *, include_pixelify: bool, embed_fonts: bool = False
) -> str:
    resolved = _resolve_brand_dir(brand_dir)
    if resolved is None:
        return ""

    font_specs = [
        ("JetBrains Mono", resolved / "assets/fonts/JetBrainsMono-Variable.ttf", "truetype", "font/ttf", "normal", "100 800"),
        ("Inter", resolved / "assets/fonts/InterVariable.woff2", "woff2", "font/woff2", "normal", "100 900"),
        ("Inter", resolved / "assets/fonts/InterVariable-Italic.woff2", "woff2", "font/woff2", "italic", "100 900"),
    ]
    if include_pixelify:
        font_specs.insert(
            0,
            ("Pixelify Sans", resolved / "assets/fonts/pixel-options/PixelifySans.ttf", "truetype", "font/ttf", "normal", "400 700"),
        )

    rules = ["/* Fonts licensed under SIL OFL. */"]
    for family, fpath, fmt, mime, style, weight in font_specs:
        if not fpath.is_file():
            continue
        if embed_fonts:
            b64 = base64.b64encode(fpath.read_bytes()).decode("ascii")
            src = f"data:{mime};base64,{b64}"
        else:
            src = fpath.resolve().as_uri()
        rules.append(
            f'@font-face {{ font-family:"{family}"; src:url("{src}") format("{fmt}"); '
            f"font-style:{style}; font-weight:{weight}; font-display:swap; }}"
        )
    return "\n".join(rules) if len(rules) > 1 else ""


def _neutral_theme_css() -> str:
    return """
  :root {
    color-scheme: dark;
    --bg: #0f172a;
    --surface: #1e293b;
    --surface-2: #263348;
    --code-bg: #0b1220;
    --border: #334155;
    --text: #f1f5f9;
    --muted: #94a3b8;
    --heading: #e2e8f0;
    --accent: #38bdf8;
    --action: #38bdf8;
    --action-text: #38bdf8;
    --focus: #38bdf8;
    --opt: #10b981;
    --band-opt: rgba(16, 185, 129, 0.30);
    --band-str: rgba(52, 211, 153, 0.22);
    --band-mix: rgba(245, 158, 11, 0.24);
    --band-hob: rgba(249, 115, 22, 0.28);
    --band-sev: rgba(239, 68, 68, 0.34);
    --radar-grid: #334155;
    --radar-label: #cbd5e1;
    --radar-proj: #10b981;
    --radius: 12px;
    --radius-sm: 6px;
    --radius-pill: 999px;
    --panel-border: 1px solid var(--border);
    --panel-shadow: none;
    --panel-top: none;
    --font-ui: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    --font-heading: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    --font-technical: ui-monospace, "SF Mono", Menlo, monospace;
    --font-brand: var(--font-heading);
    --heading-weight: 700;
  }
"""


def _astral_theme_css(font_css: str) -> str:
    return f"""
{font_css}
  :root {{
    color-scheme: dark;
    --bg: #0D1025;
    --surface: #181C38;
    --surface-2: #252B4A;
    --code-bg: #0D1025;
    --border: #8790B4;
    --text: #F5E9D8;
    --muted: #C2C5DD;
    --heading: #F5E9D8;
    --accent: #88DFEB;
    --action: #FFBD80;
    --action-text: #FFBD80;
    --focus: #FFBD80;
    --violet: #C6B5FF;
    --glow-cyan: 136 223 235;
    --glow-violet: 198 181 255;
    --opt: #88DFEB;
    --band-opt: rgba(136, 223, 235, 0.26);
    --band-str: rgba(136, 223, 235, 0.16);
    --band-mix: rgba(255, 189, 128, 0.22);
    --band-hob: rgba(255, 140, 90, 0.28);
    --band-sev: rgba(239, 98, 98, 0.34);
    --radar-grid: #4E567A;
    --radar-label: #C2C5DD;
    --radar-proj: #FFBD80;
    --radius: 0px;
    --radius-sm: 0px;
    --radius-pill: 0px;
    --panel-border: 2px solid var(--border);
    --panel-shadow: 5px 5px 0 var(--surface-2);
    --panel-top: 4px solid var(--action);
    --font-brand: "Pixelify Sans", monospace;
    --font-heading: "JetBrains Mono", ui-monospace, monospace;
    --font-technical: "JetBrains Mono", ui-monospace, monospace;
    --font-ui: "Inter", system-ui, -apple-system, sans-serif;
    --heading-weight: 400;
  }}
  :root[data-theme="paper"] {{
    color-scheme: light;
    --bg: #F4EFDF;
    --surface: #EAE3CF;
    --surface-2: #DDD4BB;
    --code-bg: #F4EFDF;
    --border: #6D7582;
    --text: #242C3C;
    --muted: #50596A;
    --heading: #242C3C;
    --accent: #254BBB;
    --action: #B74728;
    --action-text: #8F341E;
    --focus: #254BBB;
    --violet: #62449B;
    --glow-cyan: 23 108 117;
    --glow-violet: 98 68 155;
    --opt: #176C75;
    --band-opt: rgba(23, 108, 117, 0.22);
    --band-str: rgba(23, 108, 117, 0.13);
    --band-mix: rgba(183, 71, 40, 0.16);
    --band-hob: rgba(183, 71, 40, 0.26);
    --band-sev: rgba(165, 38, 38, 0.30);
    --radar-grid: #9AA2AF;
    --radar-label: #242C3C;
    --radar-proj: #B74728;
  }}
  body::before {{
    position: fixed;
    z-index: -1;
    inset: 0;
    content: "";
    pointer-events: none;
    background:
      radial-gradient(ellipse at 85% 12%, rgb(var(--glow-violet) / .08), transparent 64%),
      radial-gradient(ellipse at 18% 72%, rgb(var(--glow-cyan) / .06), transparent 60%);
  }}
  :focus-visible {{ outline: 3px solid var(--focus); outline-offset: 4px; }}
  .brand-bar {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    padding-bottom: 14px;
    margin-bottom: 18px;
    border-bottom: 2px solid var(--border);
  }}
  .brand-wordmark {{
    font-family: var(--font-brand);
    font-weight: 400;
    font-size: 1.75rem;
    letter-spacing: 0.01em;
    color: var(--text);
    text-decoration: none;
  }}
  .brand-wordmark span {{ color: var(--action-text); }}
  .brand-controls {{ display: flex; align-items: center; gap: 12px; }}
  .theme-switch {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-height: 44px;
    padding: 0 14px;
    font-family: var(--font-ui);
    font-weight: 500;
    font-size: 0.9rem;
    color: var(--text);
    background: var(--surface);
    border: 2px solid var(--border);
    box-shadow: 4px 4px 0 var(--surface-2);
    cursor: pointer;
  }}
  .theme-switch:hover {{ color: var(--action-text); border-color: var(--action); }}
  .theme-switch[hidden] {{ display: none; }}
  .eyebrow {{
    font-family: var(--font-technical);
    font-size: 0.82rem;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: var(--action-text);
    margin-bottom: 6px;
  }}
  .brand-footer {{
    margin-top: 28px;
    padding-top: 16px;
    border-top: 2px solid var(--border);
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    font-family: var(--font-technical);
    font-size: 0.82rem;
    color: var(--muted);
  }}
  .brand-footer .brand-wordmark {{ font-size: 1.25rem; }}
"""


def render_html(
    data: dict[str, Any],
    *,
    theme: str = "astral",
    brand_dir: Path | None = None,
    embed_fonts: bool = False,
    presenter: str | None = None,
) -> str:
    if theme == "default":
        theme = "astral"
    if theme not in ("astral", "pawkis", "neutral"):
        raise ValueError(f"Unsupported theme: {theme}")

    payload = _validate_and_normalize(data)
    is_astral_family = theme in ("astral", "pawkis")
    is_pawkis = theme == "pawkis"
    title_esc = html.escape(payload["title"])
    date_esc = html.escape(payload["date"])
    presenter_name = presenter if presenter is not None else (
        payload["presenter"] or ("Paweł Kiszczak" if is_pawkis else "")
    )
    presenter_esc = html.escape(presenter_name)
    json_blob = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")

    theme_css = (
        _astral_theme_css(
            _build_font_css(brand_dir, include_pixelify=is_pawkis, embed_fonts=embed_fonts)
        )
        if is_astral_family
        else _neutral_theme_css()
    )
    radar_colors = (
        '["#88DFEB", "#FFBD80", "#C6B5FF", "#6EE7B7", "#F472B6", "#FACC15"]'
        if is_astral_family
        else '["#38bdf8", "#a78bfa", "#34d399", "#fbbf24", "#fb7185", "#2dd4bf"]'
    )
    paper_radar_colors = '["#176C75", "#B74728", "#62449B", "#254BBB", "#8F341E", "#50596A"]'

    brand_header_html = ""
    eyebrow_html = ""
    brand_footer_html = ""
    theme_init_script = ""
    header_right_html = f'<div class="meta">{date_esc}</div>'

    if is_astral_family:
        eyebrow_html = '<div class="eyebrow">unhobble-harness // audit scorecard</div>'
        theme_init_script = """
(function initAstralTheme() {
  const btn = document.getElementById("theme-toggle");
  if (!btn) return;
  let stored = null;
  try { stored = window.localStorage.getItem("pawkis-theme"); } catch (_) {}
  let current = stored === "paper" ? "paper" : "astral";

  function applyTheme(next) {
    current = next;
    if (next === "paper") {
      document.documentElement.setAttribute("data-theme", "paper");
      btn.textContent = "Astral dark";
    } else {
      document.documentElement.removeAttribute("data-theme");
      btn.textContent = "Paper light";
    }
    try { window.localStorage.setItem("pawkis-theme", next); } catch (_) {}
    if (typeof renderRadar === "function") renderRadar();
  }

  btn.hidden = false;
  applyTheme(current);
  btn.addEventListener("click", () => applyTheme(current === "paper" ? "astral" : "paper"));
})();
"""
        if is_pawkis:
            brand_header_html = f"""
  <div class="brand-bar">
    <div class="brand-wordmark" aria-label="pawkis">pawkis<span>.</span></div>
    <div class="brand-controls">
      <span class="meta">{date_esc}</span>
      <button type="button" class="theme-switch" id="theme-toggle" hidden aria-label="Switch color theme">Paper light</button>
    </div>
  </div>"""
            header_right_html = ""
            credit_parts = ["Prepared by " + presenter_esc] if presenter_esc else []
            if date_esc:
                credit_parts.append(date_esc)
            credit_line = " &middot; ".join(credit_parts)
            brand_footer_html = f"""
  <footer class="brand-footer">
    <div class="brand-wordmark" aria-label="pawkis">pawkis<span>.</span></div>
    <div>{credit_line}</div>
  </footer>"""
        else:
            header_right_html = f"""
    <div class="brand-controls">
      <span class="meta">{date_esc}</span>
      <button type="button" class="theme-switch" id="theme-toggle" hidden aria-label="Switch color theme">Paper light</button>
    </div>"""
            if presenter_esc:
                brand_footer_html = f"""
  <footer class="brand-footer">
    <div>unhobble-harness</div>
    <div>Prepared by {presenter_esc}{f" &middot; {date_esc}" if date_esc else ""}</div>
  </footer>"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{title_esc}</title>
<style>
{theme_css}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    font-family: var(--font-ui);
    font-synthesis: none;
    background: var(--bg);
    color: var(--text);
    line-height: 1.55;
  }}
  .wrap {{ max-width: 1280px; margin: 0 auto; padding: 28px 24px 56px; }}
  header {{
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
    gap: 12px; border-bottom: var(--panel-border); padding-bottom: 16px; margin-bottom: 24px;
  }}
  h1, h2, h3 {{ font-family: var(--font-heading); font-weight: var(--heading-weight); }}
  h1 {{ margin: 0; font-size: 1.8rem; letter-spacing: -0.02em; color: var(--heading); }}
  h2 {{ margin: 0 0 12px; font-size: 1.15rem; color: var(--heading); }}
  h3 {{ margin: 16px 0 8px; font-size: 0.96rem; color: var(--action-text); }}
  .meta {{ color: var(--muted); font-family: var(--font-technical); font-size: 0.85rem; }}
  .grid {{ display: grid; gap: 20px; }}
  .grid-2 {{ grid-template-columns: repeat(auto-fit, minmax(360px, 1fr)); }}
  .card {{
    background: var(--surface);
    border: var(--panel-border);
    border-top: var(--panel-top, var(--panel-border));
    border-radius: var(--radius);
    box-shadow: var(--panel-shadow);
    padding: 18px 20px;
    min-width: 0;
  }}
  table {{ width: 100%; border-collapse: separate; border-spacing: 3px 4px; font-size: 0.84rem; }}
  th, td {{ padding: 8px 7px; border-bottom: 1px solid var(--border); text-align: left; vertical-align: middle; }}
  th {{
    color: var(--muted); font-family: var(--font-technical); font-weight: 600;
    cursor: pointer; user-select: none; white-space: nowrap; font-size: 0.78rem;
  }}
  th:hover {{ color: var(--text); }}
  tr.app-row {{ cursor: pointer; transition: background 0.12s; }}
  tr.app-row:hover {{ background: var(--surface-2); }}
  tr.app-row.active td {{ background: color-mix(in srgb, var(--action) 10%, transparent); }}
  tr.app-row.active td:first-child {{ box-shadow: inset 4px 0 0 var(--action); }}
  .cell-score {{
    text-align: center;
    font-family: var(--font-technical);
    font-weight: 700;
    border-radius: var(--radius-sm);
    border-bottom: none;
    font-variant-numeric: tabular-nums;
    min-width: 48px;
  }}
  .pill {{
    display: inline-block;
    padding: 2px 8px;
    border-radius: var(--radius-pill);
    font-family: var(--font-technical);
    font-size: 0.73rem;
    font-weight: 600;
    white-space: nowrap;
    background: var(--surface-2);
    border: 1px solid var(--border);
  }}
  .radar-box {{ display: flex; flex-direction: column; align-items: center; }}
  .radar-toggles {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 10px; }}
  .radar-toggle {{
    display: inline-flex; align-items: center; gap: 6px;
    font-size: 0.82rem; padding: 5px 10px; border-radius: var(--radius-pill);
    background: var(--surface-2); border: 1px solid var(--border); cursor: pointer;
  }}
  .swatch {{ width: 10px; height: 10px; border-radius: var(--radius-pill); display: inline-block; }}
  .kv-row {{ display: flex; flex-wrap: wrap; gap: 10px; margin: 10px 0 14px; }}
  .kv {{
    background: var(--surface-2); border: 1px solid var(--border);
    border-radius: var(--radius-sm); padding: 8px 12px; min-width: 120px;
  }}
  .kv .k {{ font-family: var(--font-technical); font-size: 0.72rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }}
  .kv .v {{ font-family: var(--font-technical); font-size: 1.05rem; font-weight: 700; }}
  .list {{ margin: 0; padding-left: 18px; }}
  .list li {{ margin: 6px 0; font-size: 0.9rem; }}
  code {{
    font-family: var(--font-technical);
    background: var(--code-bg);
    border: 1px solid color-mix(in srgb, var(--border) 45%, transparent);
    padding: 1px 5px;
    border-radius: var(--radius-sm);
    font-size: 0.82em;
    color: var(--accent);
  }}
  .sim-item {{
    display: flex; align-items: flex-start; gap: 10px;
    padding: 10px 12px; border-radius: var(--radius-sm); background: var(--surface-2);
    border: 1px solid var(--border); margin-bottom: 8px; cursor: pointer;
  }}
  .sim-item input {{ margin-top: 4px; }}
  .sim-summary {{
    display: flex; flex-wrap: wrap; gap: 12px; align-items: center; justify-content: space-between;
    padding: 10px 14px; border-radius: var(--radius-sm); background: var(--code-bg);
    border: 1px solid var(--border); margin-bottom: 12px;
    font-family: var(--font-technical); font-size: 0.85rem; font-variant-numeric: tabular-nums;
  }}
  .sim-metrics {{ display: flex; flex-wrap: wrap; gap: 14px; align-items: center; }}
  .copy-btn {{
    display: inline-flex; align-items: center; justify-content: center;
    padding: 5px 10px; min-height: 30px;
    font-family: var(--font-technical); font-size: 0.75rem; font-weight: 600;
    color: var(--text); background: var(--surface);
    border: 1px solid var(--border); border-radius: var(--radius-sm);
    cursor: pointer; white-space: nowrap;
  }}
  .copy-btn:hover {{ color: var(--action-text); border-color: var(--action); }}
  .copy-btn.primary {{
    background: var(--action); color: var(--bg); border-color: var(--action);
  }}
  .copy-btn.primary:hover {{ opacity: 0.92; color: var(--bg); }}
  .copy-btn:disabled {{ opacity: 0.45; cursor: not-allowed; }}
  .prompts-grid {{ display: grid; gap: 12px; margin-top: 10px; }}
  .prompt-card {{
    background: var(--code-bg);
    border: 1px solid var(--border);
    border-left: 4px solid var(--action);
    border-radius: var(--radius-sm);
    padding: 12px 14px;
  }}
  .prompt-card-head {{
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
    gap: 8px; margin-bottom: 8px;
  }}
  .prompt-block {{
    margin: 0;
    font-family: var(--font-technical);
    font-size: 0.8rem;
    line-height: 1.5;
    color: var(--text);
    white-space: pre-wrap;
    word-break: break-word;
  }}
  .muted {{ color: var(--muted); }}
  .delta-pos {{ color: var(--opt); font-family: var(--font-technical); font-weight: 700; }}
  .overflow-x {{ overflow-x: auto; }}
</style>
</head>
<body>
<div class="wrap">
  {brand_header_html}
  <header>
    <div>
      {eyebrow_html}
      <h1>{title_esc}</h1>
      <div class="meta">0–10 Unhobbling Harness Scorecard &middot; Scoring mode: <strong>{html.escape(payload['scoring_mode'])}</strong> &middot; Click any row to inspect deep-dive, what-if roadmap &amp; ready-to-run fix prompts</div>
    </div>
    {header_right_html}
  </header>

  <div class="grid">
    <section class="card">
      <h2>Leaderboard &amp; Sortable 0–10 Heatmap Matrix</h2>
      <div class="overflow-x">
        <table id="heatmap-table"></table>
      </div>
    </section>

    <div class="grid grid-2">
      <section class="card radar-box">
        <h2 style="align-self:flex-start;">7-Axis Radar Comparison</h2>
        <div class="radar-toggles" id="radar-toggles"></div>
        <svg id="radar-svg" viewBox="0 0 420 380" width="100%" style="max-width:420px;" aria-label="7-axis radar chart"></svg>
      </section>

      <section class="card" id="simulator-card">
        <h2>What-If Roadmap Simulator</h2>
        <div id="sim-content"></div>
      </section>
    </div>

    <section class="card" id="deepdive-card">
      <h2 id="deepdive-title">App Deep-Dive</h2>
      <div id="deepdive-content"></div>
    </section>
  </div>
  {brand_footer_html}
</div>

<script>
const DATA = {json_blob};
const DARK_COLORS = {radar_colors};
const PAPER_COLORS = {paper_radar_colors};
const IS_ASTRAL_FAMILY = {"true" if is_astral_family else "false"};

let sortKey = "average";
let sortDesc = true;
let selectedId = DATA.apps[0].id;
const radarVisible = new Set(DATA.apps.slice(0, 3).map(a => a.id));
const checkedActions = new Map(DATA.apps.map(a => [a.id, new Set()]));

function activePalette() {{
  return IS_ASTRAL_FAMILY && document.documentElement.getAttribute("data-theme") === "paper"
    ? PAPER_COLORS
    : DARK_COLORS;
}}

function cssVar(name) {{
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}}

function esc(str) {{
  return String(str ?? "").replace(/[&<>"']/g, c => (
    {{"&":"&amp;","<":"&lt;",">":"&gt;","\\"":"&quot;","'":"&#39;"}}[c]
  ));
}}

function bandColor(score) {{
  if (score >= 9.0) return "var(--band-opt)";
  if (score >= 7.5) return "var(--band-str)";
  if (score >= 5.5) return "var(--band-mix)";
  if (score >= 3.0) return "var(--band-hob)";
  return "var(--band-sev)";
}}

function copyText(text, btn) {{
  const done = () => {{
    const orig = btn.textContent;
    btn.textContent = "Copied!";
    setTimeout(() => {{ btn.textContent = orig; }}, 1400);
  }};
  if (navigator.clipboard && navigator.clipboard.writeText) {{
    navigator.clipboard.writeText(text).then(done).catch(() => fallbackCopy(text, done));
  }} else {{
    fallbackCopy(text, done);
  }}
}}

function fallbackCopy(text, cb) {{
  const ta = document.createElement("textarea");
  ta.value = text;
  ta.style.position = "fixed";
  ta.style.opacity = "0";
  document.body.appendChild(ta);
  ta.select();
  try {{ document.execCommand("copy"); }} catch (_) {{}}
  document.body.removeChild(ta);
  cb();
}}

function buildFixPrompt(app, act) {{
  if (act.fix_prompt && String(act.fix_prompt).trim()) return String(act.fix_prompt).trim();
  const prio = act.priority || "P0";
  const dims = Object.keys(act.deltas || {{}});
  const relFindings = (app.findings || []).filter(f => dims.includes(f.dimension));
  const stripDot = s => String(s || "").trim().replace(/\\.+$/, "");
  const locLine = relFindings.length
    ? relFindings.map(f => `${{f.location || "n/a"}} (${{stripDot(f.summary)}}${{f.origin ? ` [origin: ${{stripDot(f.origin)}}]` : ""}})`).join("; ")
    : "inspect the relevant files flagged in the audit";
  const guardrails = (app.guardrails || []).length
    ? app.guardrails.map(stripDot).join("; ")
    : "keep all security, PII, and trust boundaries intact (rephrase calmly or enforce in code, never prune)";
  const gate = act.eval_gate
    ? `run \\`${{act.eval_gate}}\\` before and after; keep the diff only if accuracy holds or improves while reducing cost/latency, otherwise revert.`
    : "no eval suite was detected—build a minimal regression test first (or confirm before editing), then verify before/after behavior.";
  const lines = [
    `Apply ${{prio}} from the unhobbling audit to \\`${{app.name}}\\` (framework: \\`${{app.framework}}\\`):`,
  ];
  let step = 1;
  if (act.incident_test && String(act.incident_test).trim()) {{
    lines.push(`${{step++}}. Scar-to-Test pre-step: ${{stripDot(act.incident_test)}}.`);
  }}
  lines.push(
    `${{step++}}. Change: ${{stripDot(act.title)}}.`,
    `${{step++}}. Target evidence: ${{locLine}}.`,
    `${{step++}}. Preserve guardrails: ${{guardrails}}.`,
    `${{step++}}. Eval gate: ${{gate}}`,
  );
  return lines.join("\\n");
}}

function buildCombinedPrompt(app, indices) {{
  const selected = indices.map(i => app.actions[i]).filter(Boolean);
  if (!selected.length) return "";
  if (selected.length === 1) return buildFixPrompt(app, selected[0]);
  const steps = selected.map((act, idx) => {{
    const prio = act.priority || `P${{idx}}`;
    const scar = act.incident_test && String(act.incident_test).trim()
      ? ` [scar-to-test first: ${{String(act.incident_test).trim()}}]`
      : "";
    return `${{idx + 1}}. [${{prio}}] ${{act.title}}${{scar}}${{act.eval_gate ? ` (gate: \\`${{act.eval_gate}}\\`)` : ""}}`;
  }}).join("\\n");
  const guardrails = (app.guardrails || []).length
    ? app.guardrails.join("; ")
    : "keep all security, PII, and trust boundaries intact";
  return [
    `Apply the selected unhobbling roadmap items to \\`${{app.name}}\\` (framework: \\`${{app.framework}}\\`) ONE class at a time:`,
    steps,
    "",
    `Guardrails to preserve (never delete): ${{guardrails}}.`,
    "After EACH step, re-run its eval gate and record accuracy, token cost, and latency. Keep only measured wins; revert any regression before moving to the next item.",
  ].join("\\n");
}}

function projectedScores(app) {{
  const out = {{ ...app.scores }};
  const chosen = checkedActions.get(app.id) || new Set();
  (app.actions || []).forEach((act, idx) => {{
    if (!chosen.has(idx)) return;
    const deltas = act.deltas || {{}};
    Object.entries(deltas).forEach(([k, d]) => {{
      if (k in out) out[k] = Math.max(0, Math.min(10, +(out[k] + Number(d)).toFixed(2)));
    }});
  }});
  return out;
}}

function statsFromScores(scores) {{
  const vals = DATA.dimensions.map(d => scores[d.key]);
  const avg = +(vals.reduce((a, b) => a + b, 0) / vals.length).toFixed(2);
  const minVal = Math.min(...vals);
  return {{ avg, minVal }};
}}

function renderTable() {{
  const apps = [...DATA.apps].sort((a, b) => {{
    const va = sortKey === "name" ? a.name : sortKey === "average" ? a.average : sortKey === "min" ? a.min_score : a.scores[sortKey];
    const vb = sortKey === "name" ? b.name : sortKey === "average" ? b.average : sortKey === "min" ? b.min_score : b.scores[sortKey];
    if (typeof va === "string") return sortDesc ? vb.localeCompare(va) : va.localeCompare(vb);
    return sortDesc ? vb - va : va - vb;
  }});

  const arrow = k => (sortKey === k ? (sortDesc ? " ▼" : " ▲") : "");
  let head = `<thead><tr>
    <th data-sort="name">App${{arrow("name")}}</th>
    <th>Tier / Stack</th>`;
  DATA.dimensions.forEach(d => {{
    head += `<th data-sort="${{d.key}}" style="text-align:center;">${{esc(d.label)}}${{arrow(d.key)}}</th>`;
  }});
  head += `<th data-sort="average" style="text-align:center;">Avg${{arrow("average")}}</th>
    <th data-sort="min" style="text-align:center;">Min${{arrow("min")}}</th>
    <th>Status</th>
  </tr></thead>`;

  let body = "<tbody>";
  apps.forEach(app => {{
    const active = app.id === selectedId ? "active" : "";
    body += `<tr class="app-row ${{active}}" data-id="${{esc(app.id)}}">
      <td><strong>${{esc(app.name)}}</strong></td>
      <td><div><span class="pill">${{esc(app.framework)}}</span></div><div class="muted" style="font-size:0.76rem; margin-top:3px; white-space:nowrap;">${{esc(app.model_tier)}}</div></td>`;
    DATA.dimensions.forEach(d => {{
      const s = app.scores[d.key];
      let tip = "";
      if (app.baseline_scores && d.key in app.baseline_scores) {{
        const base = app.baseline_scores[d.key];
        const delta = +(s - base).toFixed(2);
        const sign = delta > 0 ? `+${{delta.toFixed(1)}}` : delta.toFixed(1);
        tip = ` title="Deterministic baseline ${{base.toFixed(1)}} · AI Δ ${{sign}}"`;
      }}
      body += `<td class="cell-score" style="background:${{bandColor(s)}};"${{tip}}>${{s.toFixed(1)}}</td>`;
    }});
    body += `<td class="cell-score" style="background:${{bandColor(app.average)}};">${{app.average.toFixed(2)}}</td>
      <td class="cell-score" style="background:${{bandColor(app.min_score)}};">${{app.min_score.toFixed(1)}}</td>
      <td><span class="pill">${{esc(app.status)}}</span></td>
    </tr>`;
  }});
  body += "</tbody>";

  const tbl = document.getElementById("heatmap-table");
  tbl.innerHTML = head + body;
  tbl.querySelectorAll("th[data-sort]").forEach(th => {{
    th.onclick = () => {{
      const k = th.dataset.sort;
      if (sortKey === k) sortDesc = !sortDesc;
      else {{ sortKey = k; sortDesc = k !== "name"; }}
      renderTable();
    }};
  }});
  tbl.querySelectorAll("tr.app-row").forEach(tr => {{
    tr.onclick = () => {{
      selectedId = tr.dataset.id;
      radarVisible.add(selectedId);
      renderAll();
    }};
  }});
}}

function renderRadar() {{
  const palette = activePalette();
  const gridCol = cssVar("--radar-grid") || "#334155";
  const labelCol = cssVar("--radar-label") || "#cbd5e1";
  const projCol = cssVar("--radar-proj") || "#10b981";
  const labelFont = cssVar("--font-technical") || "monospace";

  const toggles = document.getElementById("radar-toggles");
  toggles.innerHTML = DATA.apps.map((app, idx) => {{
    const col = palette[idx % palette.length];
    const checked = radarVisible.has(app.id) ? "checked" : "";
    return `<label class="radar-toggle">
      <input type="checkbox" data-id="${{esc(app.id)}}" ${{checked}} />
      <span class="swatch" style="background:${{col}};"></span>
      ${{esc(app.name)}}
    </label>`;
  }}).join("");
  toggles.querySelectorAll("input").forEach(cb => {{
    cb.onchange = () => {{
      if (cb.checked) radarVisible.add(cb.dataset.id);
      else radarVisible.delete(cb.dataset.id);
      renderRadar();
    }};
  }});

  const svg = document.getElementById("radar-svg");
  const cx = 210, cy = 190, r = 128;
  const n = DATA.dimensions.length;
  const pt = (i, val) => {{
    const angle = -Math.PI / 2 + (2 * Math.PI * i) / n;
    const dist = (val / 10) * r;
    return [cx + dist * Math.cos(angle), cy + dist * Math.sin(angle)];
  }};

  let parts = [];
  [2, 4, 6, 8, 10].forEach(ring => {{
    const pts = DATA.dimensions.map((_, i) => pt(i, ring).join(",")).join(" ");
    parts.push(`<polygon points="${{pts}}" fill="none" stroke="${{gridCol}}" stroke-width="1" />`);
  }});
  DATA.dimensions.forEach((d, i) => {{
    const [x2, y2] = pt(i, 10);
    const [lx, ly] = pt(i, 11.9);
    parts.push(`<line x1="${{cx}}" y1="${{cy}}" x2="${{x2}}" y2="${{y2}}" stroke="${{gridCol}}" stroke-width="1" />`);
    parts.push(`<text x="${{lx}}" y="${{ly}}" fill="${{labelCol}}" font-family='${{esc(labelFont)}}' font-size="10.5" text-anchor="middle" dominant-baseline="middle">${{esc(d.label)}}</text>`);
  }});

  DATA.apps.forEach((app, idx) => {{
    if (!radarVisible.has(app.id)) return;
    const col = palette[idx % palette.length];
    const basePts = DATA.dimensions.map((d, i) => pt(i, app.scores[d.key]).join(",")).join(" ");
    parts.push(`<polygon points="${{basePts}}" fill="${{col}}" fill-opacity="0.18" stroke="${{col}}" stroke-width="2" />`);
    if (app.id === selectedId && (checkedActions.get(app.id)?.size || 0) > 0) {{
      const proj = projectedScores(app);
      const projPts = DATA.dimensions.map((d, i) => pt(i, proj[d.key]).join(",")).join(" ");
      parts.push(`<polygon points="${{projPts}}" fill="none" stroke="${{projCol}}" stroke-width="2.4" stroke-dasharray="5,4" />`);
    }}
  }});
  svg.innerHTML = parts.join("");
}}

function renderSimulator() {{
  const app = DATA.apps.find(a => a.id === selectedId) || DATA.apps[0];
  const proj = projectedScores(app);
  const {{ avg: projAvg, minVal: projMin }} = statsFromScores(proj);
  const diff = +(projAvg - app.average).toFixed(2);
  const chosen = checkedActions.get(app.id) || new Set();
  const chosenSorted = [...chosen].sort((a, b) => a - b);

  let htmlStr = `<div class="sim-summary">
    <div class="sim-metrics">
      <div><span class="muted">App:</span> <strong>${{esc(app.name)}}</strong></div>
      <div><span class="muted">Now:</span> <strong>${{app.average.toFixed(2)}}</strong> (min ${{app.min_score.toFixed(1)}})</div>
      <div><span class="muted">Proj:</span> <strong class="delta-pos">${{projAvg.toFixed(2)}}</strong> (min ${{projMin.toFixed(1)}}${{diff > 0 ? ` +${{diff.toFixed(2)}}` : ""}})</div>
    </div>
    <button type="button" class="copy-btn primary" id="copy-selected-prompt" ${{chosenSorted.length ? "" : "disabled"}}>
      Copy prompt (${{chosenSorted.length}})
    </button>
  </div>`;

  if (!app.actions || !app.actions.length) {{
    htmlStr += `<p class="muted">No prioritized actions supplied for this app.</p>`;
  }} else {{
    app.actions.forEach((act, idx) => {{
      const checked = chosen.has(idx) ? "checked" : "";
      const deltaText = Object.entries(act.deltas || {{}}).map(([k, v]) => `${{k}} +${{v}}`).join(", ");
      htmlStr += `<label class="sim-item">
        <input type="checkbox" data-idx="${{idx}}" ${{checked}} />
        <div style="flex:1; min-width:0;">
          <div><span class="pill">${{esc(act.priority || "P?")}}</span> <strong>${{esc(act.title)}}</strong></div>
          <div class="muted" style="font-size:0.84rem; margin-top:3px;">
            ${{act.impact ? `Impact: ${{esc(act.impact)}}` : ""}}
            ${{act.eval_gate ? ` &middot; Gate: <code>${{esc(act.eval_gate)}}</code>` : ""}}
            ${{deltaText ? ` &middot; <span class="delta-pos">${{esc(deltaText)}}</span>` : ""}}
          </div>
        </div>
      </label>`;
    }});
  }}

  const box = document.getElementById("sim-content");
  box.innerHTML = htmlStr;
  box.querySelectorAll("input[type=checkbox]").forEach(cb => {{
    cb.onchange = () => {{
      const idx = Number(cb.dataset.idx);
      if (cb.checked) chosen.add(idx);
      else chosen.delete(idx);
      renderSimulator();
      renderRadar();
    }};
  }});
  const copySelectedBtn = document.getElementById("copy-selected-prompt");
  if (copySelectedBtn) {{
    copySelectedBtn.onclick = () => {{
      const promptText = buildCombinedPrompt(app, chosenSorted);
      if (promptText) copyText(promptText, copySelectedBtn);
    }};
  }}
}}

function renderDeepDive() {{
  const app = DATA.apps.find(a => a.id === selectedId) || DATA.apps[0];
  document.getElementById("deepdive-title").textContent = `Deep-Dive: ${{app.name}}`;

  const kv = Object.entries(app.telemetry || {{}}).map(([k, v]) =>
    `<div class="kv"><div class="k">${{esc(k.replace(/_/g, " "))}}</div><div class="v">${{esc(v)}}</div></div>`
  ).join("");

  const renderList = (items, emptyMsg) => items && items.length
    ? `<ul class="list">${{items.map(x => `<li>${{esc(x)}}</li>`).join("")}}</ul>`
    : `<p class="muted">${{emptyMsg}}</p>`;

  const findingsHtml = (app.findings && app.findings.length)
    ? `<ul class="list">${{app.findings.map(f => `<li>
        <span class="pill">${{esc(f.dimension || "general")}}</span>
        <code>${{esc(f.location || "n/a")}}</code> — ${{esc(f.summary || "")}}
        ${{f.origin ? `<div class="muted" style="font-size:0.84rem;">Origin / why added: ${{esc(f.origin)}}</div>` : ""}}
        ${{f.benchmark ? `<div class="muted" style="font-size:0.84rem;">Benchmark exposure: ${{esc(f.benchmark)}}</div>` : ""}}
      </li>`).join("")}}</ul>`
    : `<p class="muted">No hobbling findings recorded.</p>`;

  const promptsHtml = (app.actions && app.actions.length)
    ? `<div class="prompts-grid">${{app.actions.map((act, idx) => {{
        const promptText = buildFixPrompt(app, act);
        return `<div class="prompt-card">
          <div class="prompt-card-head">
            <div><span class="pill">${{esc(act.priority || "P?")}}</span> <strong>${{esc(act.title)}}</strong></div>
            <button type="button" class="copy-btn" data-copy-action="${{idx}}">Copy prompt</button>
          </div>
          <pre class="prompt-block">${{esc(promptText)}}</pre>
        </div>`;
      }}).join("")}}</div>`
    : `<p class="muted">No fix prompts needed for this app.</p>`;

  const container = document.getElementById("deepdive-content");
  container.innerHTML = `
    <p><strong>Model Tier:</strong> ${{esc(app.model_tier)}} &middot; <strong>Framework:</strong> <code>${{esc(app.framework)}}</code> &middot; <strong>Status:</strong> <span class="pill">${{esc(app.status)}}</span></p>
    <p>${{esc(app.verdict)}}</p>
    ${{kv ? `<div class="kv-row">${{kv}}</div>` : ""}}
    <div class="grid grid-2">
      <div>
        <h3>Already Unhobbled (Keep)</h3>
        ${{renderList(app.strengths, "None listed.")}}
        <h3>Security &amp; Compliance Guardrails (Preserve)</h3>
        ${{renderList(app.guardrails, "None listed.")}}
      </div>
      <div>
        <h3>Hobbling Findings &amp; Benchmark Exposure</h3>
        ${{findingsHtml}}
      </div>
    </div>
    <h3>Ready-to-Run Fix Prompts</h3>
    ${{promptsHtml}}`;

  container.querySelectorAll("button[data-copy-action]").forEach(btn => {{
    btn.onclick = () => {{
      const act = app.actions[Number(btn.dataset.copyAction)];
      if (act) copyText(buildFixPrompt(app, act), btn);
    }};
  }});
}}

function renderAll() {{
  renderTable();
  renderRadar();
  renderSimulator();
  renderDeepDive();
}}

renderAll();
{theme_init_script}
</script>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Render a standalone interactive HTML scorecard from unhobble-harness JSON."
    )
    parser.add_argument("input_json", nargs="?", type=Path, help="Path to audit JSON file.")
    parser.add_argument("--output", "-o", type=Path, help="Output HTML path (defaults to stdout).")
    parser.add_argument(
        "--theme",
        choices=("astral", "pawkis", "neutral"),
        default="astral",
        help="Visual theme ('astral' dark + Paper light toggle [default], 'pawkis' with personal brand wordmark/footer, or 'neutral' plain slate).",
    )
    parser.add_argument(
        "--brand-dir",
        type=Path,
        default=None,
        help="Optional path to pawkis-personal-brand skill directory for local fonts.",
    )
    parser.add_argument(
        "--embed-fonts",
        action="store_true",
        help="Base64-embed local brand fonts so the HTML stays portable across machines.",
    )
    parser.add_argument(
        "--presenter",
        type=str,
        default=None,
        help="Optional presenter/author credit shown in the footer.",
    )
    parser.add_argument(
        "--schema",
        action="store_true",
        help="Print example input JSON schema and exit.",
    )
    args = parser.parse_args()

    if args.schema:
        print(json.dumps(EXAMPLE_SCHEMA, indent=2))
        return 0

    if args.input_json is None:
        parser.error("Provide input_json or pass --schema.")
    if not args.input_json.is_file():
        parser.error(f"File not found: {args.input_json}")

    data = json.loads(args.input_json.read_text(encoding="utf-8"))
    rendered = render_html(
        data,
        theme=args.theme,
        brand_dir=args.brand_dir,
        embed_fonts=args.embed_fonts,
        presenter=args.presenter,
    )
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
