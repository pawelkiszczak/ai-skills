#!/usr/bin/env python3
"""Zero-dependency interactive Before/After HTML comparison renderer for unslop-ui.

Reads a JSON payload (one or more refactored screens) and emits a standalone,
offline-ready HTML file featuring:
- Interactive Split Curtain Slider (pointer drag + keyboard-accessible range input)
- Side-by-Side dual view and Instant A/B Flip mode (keyboard 1/2/3 + F to flip)
- Support for both screenshots (auto-inlined as base64 data URIs) and live
  sandboxed HTML/CSS previews (`before_html` / `after_html`) with viewport presets
- 6-pass Unslop metric deltas (Visual hierarchy, Icons, Color 60-30-10,
  8-point spacing, Type scale, Liquid Glass) and progressive `path:line` disclosures
- Built with the 6 unslop-ui rules itself (5 semantic tokens, 8pt grid,
  4 text styles, 24px/1.5px outline SVGs, floating Liquid Glass toolbar, >= 4.5:1 AA)

Run with `--schema` to print an example JSON payload.
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import mimetypes
from pathlib import Path
from typing import Any

PASS_DEFINITIONS: list[tuple[str, str]] = [
    ("hierarchy", "1. Visual hierarchy"),
    ("icons", "2. Icons, not emojis"),
    ("color", "3. Color usage (60-30-10)"),
    ("spacing", "4. 8-point spacing"),
    ("typography", "5. Type scale (4 styles)"),
    ("liquid_glass", "6. Liquid Glass"),
]

_DEMO_BEFORE_HTML = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><style>
  body { margin: 0; padding: 14px 19px; font-family: Georgia, Arial, sans-serif; background: linear-gradient(135deg, #eef2ff, #fce7f3, #fef3c7); color: #1f2937; }
  .banner { background: linear-gradient(90deg, #ec4899, #8b5cf6, #06b6d4); color: #fff; padding: 11px 15px; border-radius: 14px; font-size: 13px; box-shadow: 0 10px 25px rgba(139,92,246,0.35); margin-bottom: 13px; }
  .topbar { display: flex; gap: 7px; align-items: center; justify-content: space-between; background: rgba(255,255,255,0.55); padding: 10px 13px; border-radius: 18px; box-shadow: 0 12px 28px rgba(0,0,0,0.18); margin-bottom: 15px; }
  h1 { font-size: 23px; font-weight: 800; margin: 0 0 5px; }
  h2 { font-size: 18px; font-weight: 700; color: #7c3aed; margin: 0 0 11px; }
  .cta-row { display: flex; gap: 9px; margin-bottom: 15px; flex-wrap: wrap; }
  .btn { border: 0; padding: 9px 13px; border-radius: 9px; font-weight: 700; font-size: 12px; color: #fff; box-shadow: 0 6px 16px rgba(0,0,0,0.2); }
  .b1 { background: linear-gradient(90deg, #3b82f6, #6366f1); }
  .b2 { background: linear-gradient(90deg, #10b981, #14b8a6); }
  .b3 { background: linear-gradient(90deg, #f59e0b, #ef4444); }
  .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 11px; }
  .card { background: #fff; border-radius: 15px; padding: 13px; box-shadow: 0 10px 24px rgba(0,0,0,0.12); border: 2px solid #e0e7ff; }
  .eyebrow { font-size: 10px; text-transform: uppercase; color: #ec4899; font-weight: 800; }
  .val { font-size: 26px; font-weight: 900; color: #4f46e5; margin: 6px 0; }
  .sub { font-size: 11px; color: #9ca3af; line-height: 1.15; }
</style></head><body>
  <div class="banner">🎉🚀✨ SUPER PRO ANALYTICS HUB v4.2 — UPGRADE NOW FOR BONUS GEMS! ✨🔥</div>
  <div class="topbar"><span>🏠 Home &nbsp; 📊 Stats &nbsp; 💬 Chat &nbsp; ⚙️ Prefs</span><span>🔔 99+</span></div>
  <h1>👋 Welcome Back, Alex!!</h1>
  <h2>⚡ Quick Actions &amp; Daily Pulse Overview</h2>
  <div class="cta-row">
    <button class="btn b1">🚀 Send Payout</button>
    <button class="btn b2">📥 Export CSV</button>
    <button class="btn b3">✨ Invite Team</button>
  </div>
  <div class="grid">
    <div class="card"><div class="eyebrow">💰 READY TO PAY</div><div class="val">$14,820</div><div class="sub">3 approved contractor invoices due today</div></div>
    <div class="card"><div class="eyebrow">🏆 STREAK SCORE</div><div class="val">98.4%</div><div class="sub">Top 5% of workspaces this quarter!!</div></div>
  </div>
</body></html>"""

_DEMO_AFTER_HTML = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><style>
  :root {
    --surface: #fafafa; --text-primary: #17181c; --text-secondary: #5e626e;
    --border: #e2e4e9; --accent: #1d5eff; --accent-fg: #ffffff;
    --s8: 8px; --s16: 16px; --s24: 24px; --s32: 32px;
    --font: "Inter", -apple-system, BlinkMacSystemFont, sans-serif;
  }
  * { box-sizing: border-box; }
  body { margin: 0; padding: var(--s24); font-family: var(--font); background: var(--surface); color: var(--text-primary); }
  .glass-bar {
    display: flex; align-items: center; justify-content: space-between; gap: var(--s8);
    padding: var(--s8); margin-bottom: var(--s32);
    border-radius: calc(12px + var(--s8));
    background: linear-gradient(135deg, rgba(255,255,255,0.86), rgba(246,247,250,0.78));
    backdrop-filter: blur(16px) saturate(165%); -webkit-backdrop-filter: blur(16px) saturate(165%);
    border: 1px solid rgba(255,255,255,0.7);
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.95), inset 0 -1px 0 rgba(23,24,28,0.06);
  }
  .search-pill { display: inline-flex; align-items: center; gap: var(--s8); padding: var(--s8) var(--s16); min-height: 44px; border-radius: 12px; color: var(--text-secondary); font: 400 16px/1.5 var(--font); }
  .icon-hit { display: inline-flex; align-items: center; justify-content: center; width: 44px; height: 44px; border-radius: 12px; border: 0; background: transparent; color: var(--text-primary); }
  svg { width: 24px; height: 24px; fill: none; stroke: currentColor; stroke-width: 1.5; stroke-linecap: round; stroke-linejoin: round; }
  .t-title { font: 600 30px/1.2 var(--font); letter-spacing: -0.02em; margin: 0; }
  .t-headline { font: 600 20px/1.3 var(--font); margin: 0; }
  .t-body { font: 400 16px/1.5 var(--font); margin: 0; }
  .t-caption { font: 400 12px/1.4 var(--font); color: var(--text-secondary); margin: 0; }
  .hero { display: flex; align-items: flex-end; justify-content: space-between; gap: var(--s24); padding-bottom: var(--s24); border-bottom: 1px solid var(--border); margin-bottom: var(--s24); }
  .hero-stack { display: flex; flex-direction: column; gap: var(--s8); }
  .key-data { color: var(--accent); }
  .cta { display: inline-flex; align-items: center; gap: var(--s8); min-height: 44px; padding: var(--s8) var(--s24); border-radius: 12px; border: 0; background: var(--accent); color: var(--accent-fg); font: 600 16px/1.5 var(--font); }
  .list { display: flex; flex-direction: column; gap: var(--s16); }
  .row { display: flex; align-items: center; justify-content: space-between; padding: var(--s16); border: 1px solid var(--border); border-radius: 16px; background: var(--surface); }
  .row-meta { display: flex; flex-direction: column; gap: var(--s8); }
</style></head><body>
  <nav class="glass-bar" aria-label="Payout controls">
    <span class="search-pill">
      <svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>
      Search invoices
    </span>
    <button class="icon-hit" aria-label="More actions">
      <svg viewBox="0 0 24 24"><circle cx="5" cy="12" r="1.25"/><circle cx="12" cy="12" r="1.25"/><circle cx="19" cy="12" r="1.25"/></svg>
    </button>
  </nav>
  <section class="hero">
    <div class="hero-stack">
      <p class="t-caption">Due today · 3 approved invoices</p>
      <h1 class="t-title">Approve <span class="key-data">$14,820</span> payout</h1>
    </div>
    <button class="cta">
      <svg viewBox="0 0 24 24"><path d="M5 12h14M13 6l6 6-6 6"/></svg>
      Send payout
    </button>
  </section>
  <section class="list">
    <div class="row">
      <div class="row-meta"><h2 class="t-headline">Studio Nord</h2><p class="t-caption">INV-204 · Net 15</p></div>
      <p class="t-body">$8,400</p>
    </div>
    <div class="row">
      <div class="row-meta"><h2 class="t-headline">Kova Systems</h2><p class="t-caption">INV-205 · Net 15</p></div>
      <p class="t-body">$6,420</p>
    </div>
  </section>
</body></html>"""

EXAMPLE_SCHEMA: dict[str, Any] = {
    "title": "Contractor Payout Screen — Unslop Refactor",
    "date": "2026-12-30",
    "default_mode": "split",
    "screens": [
        {
            "id": "payout-overview",
            "name": "Payout Overview",
            "task": "Review and release today's approved contractor payout batch.",
            "selected_passes": [
                "hierarchy",
                "icons",
                "color",
                "spacing",
                "typography",
                "liquid_glass",
            ],
            "before_html": _DEMO_BEFORE_HTML,
            "after_html": _DEMO_AFTER_HTML,
            "passes": {
                "hierarchy": {
                    "before": "2 headlines, 3 competing CTAs, promo + streak clutter",
                    "after": "1 headline, 1 solid CTA, secondary actions in overflow",
                    "changes": [
                        "src/views/PayoutScreen.tsx:18 — Removed promo banner and vanity streak card.",
                        "src/views/PayoutScreen.tsx:41 — Demoted Export CSV and Invite Team behind 44px overflow menu.",
                    ],
                },
                "icons": {
                    "before": "12 inline emojis across nav, headings, and buttons",
                    "after": "0 emojis; 24px / 1.5px rounded outline icons, 44px hit targets",
                    "changes": [
                        "src/components/Icon.tsx:9 — Standardized 24x24 viewBox, 1.5px stroke, round caps, currentColor.",
                    ],
                },
                "color": {
                    "before": "9 hues + 4 decorative gradients competing with payout amount",
                    "after": "5 semantic tokens (60-30-10); accent reserved for CTA + $14,820 key data",
                    "changes": [
                        "src/styles/tokens.css:4 — Defined --surface, --text-primary, --text-secondary, --border, --accent.",
                    ],
                },
                "spacing": {
                    "before": "11 off-grid values (5, 7, 9, 10, 11, 13, 14, 15, 19px)",
                    "after": "0 off-grid values; 24px screen margin + {8, 16, 24, 32} tokens",
                    "changes": [
                        "src/views/PayoutScreen.tsx:24 — Snapped padding and group gaps to 8pt proximity scale.",
                    ],
                },
                "typography": {
                    "before": "2 font families, 4 weights (400/700/800/900), 8 ad-hoc sizes",
                    "after": "1 typeface (Inter), 2 weights (400/600), 4 mapped styles",
                    "changes": [
                        "src/styles/typography.css:12 — Mapped every text layer to Title, Headline, Body, or Caption.",
                    ],
                },
                "liquid_glass": {
                    "before": "4 heavy drop shadows across cards, buttons, and top bar",
                    "after": "Liquid Glass on floating nav bar only (concentric 20px/12px radii, 0 drop shadows, >= 7.4:1 AA)",
                    "changes": [
                        "src/components/FloatingToolbar.css:6 — Added blur, specular rim, concentric radius, and reduced-transparency fallback.",
                    ],
                },
            },
        }
    ],
}


def _resolve_image_uri(raw_uri: str | None, base_dir: Path | None) -> str | None:
    if not raw_uri:
        return None
    uri = raw_uri.strip()
    if not uri:
        return None
    lowered = uri.lower()
    if lowered.startswith(("javascript:", "vbscript:", "data:text/html")):
        raise ValueError(f"Disallowed unsafe image URI scheme: {uri[:32]}")
    if lowered.startswith(("data:image/", "https://", "http://")):
        return uri

    candidate = Path(uri)
    if not candidate.is_absolute() and base_dir is not None:
        candidate = (base_dir / candidate).resolve()
    if not candidate.is_file():
        raise FileNotFoundError(f"Image file not found: {candidate}")

    mime, _ = mimetypes.guess_type(str(candidate))
    if not mime or not mime.startswith("image/"):
        mime = "image/png"
    encoded = base64.b64encode(candidate.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def _normalize_payload(data: dict[str, Any], base_dir: Path | None = None) -> dict[str, Any]:
    if not isinstance(data, dict) or not isinstance(data.get("screens"), list) or not data["screens"]:
        raise ValueError("Input JSON must be an object with a non-empty 'screens' list.")

    default_mode = str(data.get("default_mode") or "split").lower()
    if default_mode not in {"split", "side", "flip"}:
        raise ValueError(f"default_mode must be 'split', 'side', or 'flip', got: {default_mode!r}")

    valid_pass_keys = {k for k, _ in PASS_DEFINITIONS}
    top_selected = data.get("selected_passes") if isinstance(data.get("selected_passes"), list) else None

    screens: list[dict[str, Any]] = []
    for idx, raw in enumerate(data["screens"]):
        if not isinstance(raw, dict):
            raise ValueError(f"screens[{idx}] must be an object.")
        before_img = _resolve_image_uri(raw.get("before_image"), base_dir)
        after_img = _resolve_image_uri(raw.get("after_image"), base_dir)
        before_html = raw.get("before_html") if isinstance(raw.get("before_html"), str) else None
        after_html = raw.get("after_html") if isinstance(raw.get("after_html"), str) else None

        raw_selected = raw.get("selected_passes") if isinstance(raw.get("selected_passes"), list) else top_selected
        selected_set: set[str] | None = None
        if raw_selected is not None:
            unknown = [str(k) for k in raw_selected if str(k) not in valid_pass_keys]
            if unknown:
                raise ValueError(f"Unknown pass key(s) in selected_passes: {unknown}")
            selected_set = {str(k) for k in raw_selected}

        raw_passes = raw.get("passes") if isinstance(raw.get("passes"), dict) else {}
        passes: list[dict[str, Any]] = []
        for key, label in PASS_DEFINITIONS:
            if selected_set is not None and key not in selected_set:
                continue
            entry = raw_passes.get(key) if isinstance(raw_passes.get(key), dict) else {}
            if entry.get("skipped") is True:
                continue
            changes = entry.get("changes") if isinstance(entry.get("changes"), list) else []
            passes.append(
                {
                    "key": key,
                    "label": label,
                    "before": str(entry.get("before", "—")),
                    "after": str(entry.get("after", "—")),
                    "changes": [str(c) for c in changes if str(c).strip()],
                }
            )

        screens.append(
            {
                "id": str(raw.get("id") or f"screen-{idx + 1}"),
                "name": str(raw.get("name") or f"Screen {idx + 1}"),
                "task": str(raw.get("task") or ""),
                "before_image": before_img,
                "after_image": after_img,
                "before_html": before_html,
                "after_html": after_html,
                "passes": passes,
            }
        )

    return {
        "title": str(data.get("title") or "Unslop UI — Before / After Comparison"),
        "date": str(data.get("date") or ""),
        "default_mode": default_mode,
        "screens": screens,
    }


def _render_surface(image_uri: str | None, html_doc: str | None, label: str) -> str:
    esc_label = html.escape(label, quote=True)
    if image_uri:
        esc_uri = html.escape(image_uri, quote=True)
        return f'<img class="stage-media" src="{esc_uri}" alt="{esc_label} snapshot" />'
    if html_doc is not None:
        esc_doc = html.escape(html_doc, quote=True)
        return (
            f'<iframe class="stage-frame" sandbox="" srcdoc="{esc_doc}" '
            f'title="{esc_label} preview"></iframe>'
        )
    return f'<div class="stage-empty t-caption">No visual snapshot supplied for {esc_label}.</div>'


def render_html(data: dict[str, Any], *, base_dir: Path | None = None) -> str:
    norm = _normalize_payload(data, base_dir=base_dir)
    title_esc = html.escape(norm["title"])
    date_esc = html.escape(norm["date"])

    tabs_html = ""
    if len(norm["screens"]) > 1:
        tab_btns = []
        for idx, scr in enumerate(norm["screens"]):
            active = "true" if idx == 0 else "false"
            tab_btns.append(
                f'<button type="button" class="pill-btn t-body" role="tab" '
                f'aria-selected="{active}" data-screen-tab="{idx}">'
                f'{html.escape(scr["name"])}</button>'
            )
        tabs_html = f'<div class="tab-group" role="tablist" aria-label="Screens">{"".join(tab_btns)}</div>'

    panels_html: list[str] = []
    for idx, scr in enumerate(norm["screens"]):
        hidden_attr = "" if idx == 0 else " hidden"
        before_surface = _render_surface(scr["before_image"], scr["before_html"], f'{scr["name"]} Before')
        after_surface = _render_surface(scr["after_image"], scr["after_html"], f'{scr["name"]} After')

        task_line = (
            f'<p class="t-body task-line"><span class="t-caption">Main task:</span> {html.escape(scr["task"])}</p>'
            if scr["task"]
            else ""
        )

        pass_cards: list[str] = []
        for p in scr["passes"]:
            changes_html = ""
            if p["changes"]:
                items = "".join(f'<li class="t-caption">{html.escape(c)}</li>' for c in p["changes"])
                changes_html = (
                    f'<details class="pass-details">'
                    f'<summary class="t-caption">Code changes ({len(p["changes"])})</summary>'
                    f'<ul class="change-list">{items}</ul>'
                    f"</details>"
                )
            pass_cards.append(
                f'<article class="pass-card">'
                f'<h3 class="t-headline">{html.escape(p["label"])}</h3>'
                f'<div class="delta-pair">'
                f'<div class="delta-row"><span class="t-caption">Before</span><p class="t-body muted">{html.escape(p["before"])}</p></div>'
                f'<div class="delta-row"><span class="t-caption accent-text">After</span><p class="t-body">{html.escape(p["after"])}</p></div>'
                f"</div>"
                f"{changes_html}"
                f"</article>"
            )

        panels_html.append(
            f'<section class="screen-panel" data-screen-panel="{idx}"{hidden_attr}>'
            f"{task_line}"
            f'<div class="stage-viewport">'
            f'<div class="stage" data-stage>'
            f'<div class="pane pane-before"><span class="pane-tag t-caption">Before</span>{before_surface}</div>'
            f'<div class="pane pane-after"><span class="pane-tag pane-tag-after t-caption">After</span>{after_surface}</div>'
            f'<div class="divider" aria-hidden="true"><span class="handle">'
            f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 7l-5 5 5 5M15 7l5 5-5 5"/></svg>'
            f"</span></div>"
            f"</div>"
            f'<div class="scrubber-bar">'
            f'<label class="t-caption" for="split-range-{idx}">Curtain split</label>'
            f'<input id="split-range-{idx}" class="split-range" type="range" min="0" max="100" value="50" data-split-input />'
            f'<span class="t-caption" data-split-readout>50%</span>'
            f"</div>"
            f"</div>"
            f'<section class="passes-section" aria-label="Pass summary">'
            f'<h2 class="t-headline">{len(scr["passes"])}-pass refactor summary</h2>'
            f'<div class="passes-grid">{"".join(pass_cards)}</div>'
            f"</section>"
            f"</section>"
        )

    meta_date = f'<span class="t-caption">{date_esc}</span>' if date_esc else ""
    default_mode = norm["default_mode"]
    split_pressed = "true" if default_mode == "split" else "false"
    side_pressed = "true" if default_mode == "side" else "false"
    flip_pressed = "true" if default_mode == "flip" else "false"

    return f"""<!DOCTYPE html>
<html lang="en" data-theme="dark" data-mode="{default_mode}" data-viewport="full" data-ab="after">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{title_esc}</title>
  <style>
    /* Built strictly with unslop-ui rules:
       5 semantic tokens, 8pt spacing (8/16/24/32/48), 4 text styles,
       24px/1.5px outline icons, floating Liquid Glass bar, >= 4.5:1 AA */
    :root {{
      --surface: #111318;
      --text-primary: #f3f4f6;
      --text-secondary: #a1a6b3;
      --border: #282c37;
      --accent: #5b8cff;
      --accent-fg: #0b0e14;
      --glass-fill-1: rgba(24, 27, 36, 0.84);
      --glass-fill-2: rgba(17, 19, 24, 0.78);
      --glass-rim: rgba(255, 255, 255, 0.16);
      --glass-spec: rgba(255, 255, 255, 0.28);

      --s8: 8px;
      --s16: 16px;
      --s24: 24px;
      --s32: 32px;
      --s48: 48px;
      --screen-margin: var(--s16);
      --split: 50%;
      --stage-max: 100%;

      --font: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }}

    :root[data-theme="light"] {{
      --surface: #fafafa;
      --text-primary: #16181d;
      --text-secondary: #595e6b;
      --border: #dfe2e8;
      --accent: #1d5eff;
      --accent-fg: #ffffff;
      --glass-fill-1: rgba(255, 255, 255, 0.86);
      --glass-fill-2: rgba(246, 247, 250, 0.78);
      --glass-rim: rgba(255, 255, 255, 0.72);
      --glass-spec: rgba(255, 255, 255, 0.94);
    }}

    @media (min-width: 768px) {{
      :root {{ --screen-margin: var(--s32); }}
    }}

    * {{ box-sizing: border-box; }}

    body {{
      margin: 0;
      padding: var(--s24) var(--screen-margin) var(--s48);
      background: var(--surface);
      color: var(--text-primary);
      font-family: var(--font);
    }}

    .shell {{
      max-width: 1280px;
      margin: 0 auto;
      display: flex;
      flex-direction: column;
      gap: var(--s24);
    }}

    /* Pass 5: 4 text styles, 1 typeface, 2 weights (400, 600), line-height 1.2-1.5 */
    .t-title {{ font: 600 1.875rem/1.2 var(--font); letter-spacing: -0.02em; margin: 0; color: var(--text-primary); }}
    .t-headline {{ font: 600 1.25rem/1.3 var(--font); letter-spacing: -0.01em; margin: 0; color: var(--text-primary); }}
    .t-body {{ font: 400 1rem/1.5 var(--font); margin: 0; color: var(--text-primary); }}
    .t-caption {{ font: 400 0.75rem/1.4 var(--font); margin: 0; color: var(--text-secondary); }}

    .muted {{ color: var(--text-secondary); }}
    .accent-text {{ color: var(--accent); }}

    /* Pass 2: 24px / 1.5px rounded outline icons inheriting currentColor */
    svg {{
      width: 24px;
      height: 24px;
      flex-shrink: 0;
      fill: none;
      stroke: currentColor;
      stroke-width: 1.5;
      stroke-linecap: round;
      stroke-linejoin: round;
    }}

    .header-row {{
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      justify-content: space-between;
      gap: var(--s16);
    }}

    /* Pass 6: Floating Liquid Glass control bar — concentric radii (20 = 12 + 8), 0 drop shadows */
    .glass-toolbar {{
      position: sticky;
      top: var(--s16);
      z-index: 20;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: var(--s8);
      padding: var(--s8);
      border-radius: calc(12px + var(--s8));
      background: linear-gradient(135deg, var(--glass-fill-1), var(--glass-fill-2));
      backdrop-filter: blur(16px) saturate(165%) url(#unslop-edge-refract);
      -webkit-backdrop-filter: blur(16px) saturate(165%);
      border: 1px solid var(--glass-rim);
      box-shadow:
        inset 0 1px 0 0 var(--glass-spec),
        inset 0 -1px 0 0 rgba(0, 0, 0, 0.14);
    }}

    @media (prefers-reduced-transparency: reduce) {{
      .glass-toolbar {{
        background: var(--surface);
        backdrop-filter: none;
        -webkit-backdrop-filter: none;
        border-color: var(--border);
      }}
    }}

    .control-cluster, .tab-group {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: var(--s8);
    }}

    /* >= 44px touch targets on every interactive control */
    .pill-btn, .solid-cta {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: var(--s8);
      min-height: 44px;
      min-width: 44px;
      padding: var(--s8) var(--s16);
      border-radius: 12px;
      border: 1px solid transparent;
      background: transparent;
      color: var(--text-secondary);
      cursor: pointer;
    }}

    .pill-btn[aria-pressed="true"],
    .pill-btn[aria-selected="true"] {{
      color: var(--text-primary);
      border-color: var(--accent);
    }}

    .solid-cta {{
      background: var(--accent);
      color: var(--accent-fg);
      font-weight: 600;
    }}

    .pill-btn:focus-visible,
    .solid-cta:focus-visible,
    .split-range:focus-visible,
    summary:focus-visible {{
      outline: 2px solid var(--accent);
      outline-offset: 2px;
    }}

    .screen-panel {{
      display: flex;
      flex-direction: column;
      gap: var(--s32);
    }}

    .screen-panel[hidden] {{ display: none; }}

    .task-line {{
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      gap: var(--s8);
    }}

    :root[data-viewport="mobile"] {{ --stage-max: 390px; }}
    :root[data-viewport="tablet"] {{ --stage-max: 768px; }}
    :root[data-viewport="full"] {{ --stage-max: 100%; }}

    .stage-viewport {{
      display: flex;
      flex-direction: column;
      gap: var(--s16);
      align-items: center;
    }}

    .stage {{
      position: relative;
      width: 100%;
      max-width: var(--stage-max);
      min-height: 440px;
      border: 1px solid var(--border);
      border-radius: 16px;
      overflow: hidden;
      background: var(--surface);
      user-select: none;
    }}

    .pane {{
      position: relative;
      width: 100%;
      min-height: 440px;
      background: var(--surface);
    }}

    .stage-media {{
      display: block;
      width: 100%;
      height: auto;
    }}

    .stage-frame {{
      display: block;
      width: 100%;
      height: 480px;
      border: 0;
      background: #ffffff;
    }}

    .stage-empty {{
      display: flex;
      align-items: center;
      justify-content: center;
      min-height: 440px;
      padding: var(--s24);
    }}

    .pane-tag {{
      position: absolute;
      top: var(--s16);
      left: var(--s16);
      z-index: 5;
      padding: var(--s8) var(--s16);
      border-radius: 8px;
      background: var(--surface);
      border: 1px solid var(--border);
      color: var(--text-primary);
      pointer-events: none;
    }}

    .pane-tag-after {{
      left: auto;
      right: var(--s16);
      border-color: var(--accent);
    }}

    /* Mode 1: Split curtain slider */
    :root[data-mode="split"] .pane-after {{
      position: absolute;
      inset: 0;
      clip-path: inset(0 0 0 var(--split));
    }}

    :root[data-mode="split"] .divider {{
      position: absolute;
      top: 0;
      bottom: 0;
      left: var(--split);
      width: 2px;
      background: var(--accent);
      transform: translateX(-1px);
      z-index: 10;
      pointer-events: none;
    }}

    .handle {{
      position: absolute;
      top: 50%;
      left: 50%;
      transform: translate(-50%, -50%);
      width: 44px;
      height: 44px;
      border-radius: 22px;
      background: var(--accent);
      color: var(--accent-fg);
      display: inline-flex;
      align-items: center;
      justify-content: center;
    }}

    /* Mode 2: Side-by-side */
    :root[data-mode="side"] .stage {{
      display: grid;
      grid-template-columns: 1fr;
      gap: var(--s16);
      border: 0;
      border-radius: 0;
      max-width: 100%;
    }}

    @media (min-width: 900px) {{
      :root[data-mode="side"] .stage {{ grid-template-columns: 1fr 1fr; }}
    }}

    :root[data-mode="side"] .pane {{
      border: 1px solid var(--border);
      border-radius: 16px;
      overflow: hidden;
    }}

    :root[data-mode="side"] .divider,
    :root[data-mode="side"] .scrubber-bar,
    :root[data-mode="flip"] .divider,
    :root[data-mode="flip"] .scrubber-bar {{
      display: none;
    }}

    /* Mode 3: Instant A/B flip */
    :root[data-mode="flip"][data-ab="after"] .pane-before {{ display: none; }}
    :root[data-mode="flip"][data-ab="before"] .pane-after {{ display: none; }}

    .flip-btn {{ display: none; }}
    :root[data-mode="flip"] .flip-btn {{ display: inline-flex; }}

    .scrubber-bar {{
      width: 100%;
      max-width: var(--stage-max);
      display: flex;
      align-items: center;
      gap: var(--s16);
      padding: var(--s8) var(--s16);
      border: 1px solid var(--border);
      border-radius: 16px;
    }}

    .split-range {{
      flex: 1;
      min-height: 44px;
      accent-color: var(--accent);
      cursor: ew-resize;
    }}

    .passes-section {{
      display: flex;
      flex-direction: column;
      gap: var(--s16);
    }}

    .passes-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
      gap: var(--s16);
    }}

    .pass-card {{
      display: flex;
      flex-direction: column;
      gap: var(--s16);
      padding: var(--s24);
      border: 1px solid var(--border);
      border-radius: 16px;
      background: var(--surface);
    }}

    .delta-pair {{
      display: flex;
      flex-direction: column;
      gap: var(--s8);
    }}

    .delta-row {{
      display: flex;
      flex-direction: column;
      gap: var(--s8);
      padding-bottom: var(--s8);
      border-bottom: 1px solid var(--border);
    }}

    .delta-row:last-child {{
      padding-bottom: 0;
      border-bottom: 0;
    }}

    .pass-details summary {{
      cursor: pointer;
      min-height: 44px;
      display: inline-flex;
      align-items: center;
    }}

    .change-list {{
      margin: var(--s8) 0 0;
      padding-left: var(--s16);
      display: flex;
      flex-direction: column;
      gap: var(--s8);
    }}
  </style>
</head>
<body>
  <svg width="0" height="0" aria-hidden="true" style="position:absolute;pointer-events:none">
    <defs>
      <filter id="unslop-edge-refract" x="-5%" y="-5%" width="110%" height="110%">
        <feTurbulence type="fractalNoise" baseFrequency="0.015" numOctaves="2" result="noise" />
        <feDisplacementMap in="SourceGraphic" in2="noise" scale="2" xChannelSelector="R" yChannelSelector="G" />
      </filter>
    </defs>
  </svg>

  <main class="shell">
    <header class="header-row">
      <h1 class="t-title">{title_esc}</h1>
      {meta_date}
    </header>

    <nav class="glass-toolbar" aria-label="Comparison controls">
      <div class="control-cluster" role="group" aria-label="Comparison view mode">
        <button type="button" class="pill-btn t-body" data-set-mode="split" aria-pressed="{split_pressed}">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v18M8 8l-4 4 4 4M16 8l4 4-4 4"/></svg>
          Split
        </button>
        <button type="button" class="pill-btn t-body" data-set-mode="side" aria-pressed="{side_pressed}">
          <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="4" width="8" height="16" rx="2"/><rect x="13" y="4" width="8" height="16" rx="2"/></svg>
          Side-by-side
        </button>
        <button type="button" class="pill-btn t-body" data-set-mode="flip" aria-pressed="{flip_pressed}">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M17 3l4 4-4 4M3 11V9a2 2 0 012-2h16M7 21l-4-4 4-4M21 13v2a2 2 0 01-2 2H3"/></svg>
          A/B Flip
        </button>
        <button type="button" class="solid-cta flip-btn t-body" data-toggle-ab>
          Showing: After (press F)
        </button>
      </div>

      {tabs_html}

      <div class="control-cluster" role="group" aria-label="Viewport and theme">
        <button type="button" class="pill-btn t-caption" data-set-vp="mobile" aria-pressed="false">390px</button>
        <button type="button" class="pill-btn t-caption" data-set-vp="tablet" aria-pressed="false">768px</button>
        <button type="button" class="pill-btn t-caption" data-set-vp="full" aria-pressed="true">Full</button>
        <button type="button" class="pill-btn t-caption" data-toggle-theme aria-label="Toggle color theme">
          <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/></svg>
        </button>
      </div>
    </nav>

    {"".join(panels_html)}
  </main>

  <script>
    (() => {{
      const root = document.documentElement;
      const setSplit = (pct) => {{
        const clamped = Math.max(0, Math.min(100, Math.round(Number(pct))));
        root.style.setProperty("--split", clamped + "%");
        document.querySelectorAll("[data-split-input]").forEach((el) => {{ el.value = String(clamped); }});
        document.querySelectorAll("[data-split-readout]").forEach((el) => {{ el.textContent = clamped + "%"; }});
      }};

      const setMode = (mode) => {{
        root.dataset.mode = mode;
        document.querySelectorAll("[data-set-mode]").forEach((btn) => {{
          btn.setAttribute("aria-pressed", String(btn.dataset.setMode === mode));
        }});
      }};

      const toggleAb = () => {{
        const next = root.dataset.ab === "after" ? "before" : "after";
        root.dataset.ab = next;
        const label = next === "after" ? "Showing: After (press F)" : "Showing: Before (press F)";
        document.querySelectorAll("[data-toggle-ab]").forEach((btn) => {{ btn.textContent = label; }});
      }};

      document.querySelectorAll("[data-set-mode]").forEach((btn) => {{
        btn.addEventListener("click", () => setMode(btn.dataset.setMode));
      }});
      document.querySelectorAll("[data-toggle-ab]").forEach((btn) => {{
        btn.addEventListener("click", toggleAb);
      }});
      document.querySelectorAll("[data-set-vp]").forEach((btn) => {{
        btn.addEventListener("click", () => {{
          root.dataset.viewport = btn.dataset.setVp;
          document.querySelectorAll("[data-set-vp]").forEach((b) => {{
            b.setAttribute("aria-pressed", String(b === btn));
          }});
        }});
      }});
      document.querySelectorAll("[data-toggle-theme]").forEach((btn) => {{
        btn.addEventListener("click", () => {{
          root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
        }});
      }});
      document.querySelectorAll("[data-screen-tab]").forEach((tab) => {{
        tab.addEventListener("click", () => {{
          const target = tab.dataset.screenTab;
          document.querySelectorAll("[data-screen-tab]").forEach((t) => {{
            t.setAttribute("aria-selected", String(t.dataset.screenTab === target));
          }});
          document.querySelectorAll("[data-screen-panel]").forEach((p) => {{
            p.hidden = p.dataset.screenPanel !== target;
          }});
        }});
      }});
      document.querySelectorAll("[data-split-input]").forEach((inp) => {{
        inp.addEventListener("input", () => setSplit(inp.value));
      }});

      document.querySelectorAll("[data-stage]").forEach((stage) => {{
        let dragging = false;
        const updateFromEvent = (e) => {{
          if (root.dataset.mode !== "split") return;
          const rect = stage.getBoundingClientRect();
          if (!rect.width) return;
          setSplit(((e.clientX - rect.left) / rect.width) * 100);
        }};
        stage.addEventListener("pointerdown", (e) => {{
          if (root.dataset.mode !== "split") return;
          dragging = true;
          stage.setPointerCapture(e.pointerId);
          updateFromEvent(e);
        }});
        stage.addEventListener("pointermove", (e) => {{ if (dragging) updateFromEvent(e); }});
        stage.addEventListener("pointerup", () => {{ dragging = false; }});
        stage.addEventListener("pointercancel", () => {{ dragging = false; }});
      }});

      document.addEventListener("keydown", (e) => {{
        if (e.target && ["INPUT", "TEXTAREA", "SELECT"].includes(e.target.tagName)) return;
        if (e.key === "1") setMode("split");
        else if (e.key === "2") setMode("side");
        else if (e.key === "3") setMode("flip");
        else if (e.key === "f" || e.key === "F") {{ setMode("flip"); toggleAb(); }}
      }});
    }})();
  </script>
</body>
</html>
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Render a standalone interactive Before/After HTML comparison for unslop-ui."
    )
    parser.add_argument(
        "input_json",
        nargs="?",
        help="Path to comparison JSON file (omit when passing --schema).",
    )
    parser.add_argument(
        "-o",
        "--output",
        default="unslop-before-after.html",
        help="Output HTML file path (default: unslop-before-after.html).",
    )
    parser.add_argument(
        "--schema",
        action="store_true",
        help="Print example input JSON schema to stdout and exit.",
    )
    args = parser.parse_args(argv)

    if args.schema:
        print(json.dumps(EXAMPLE_SCHEMA, indent=2, ensure_ascii=False))
        return 0

    if not args.input_json:
        parser.error("Provide input_json or pass --schema.")

    in_path = Path(args.input_json).resolve()
    payload = json.loads(in_path.read_text(encoding="utf-8"))
    html_out = render_html(payload, base_dir=in_path.parent)
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html_out, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
