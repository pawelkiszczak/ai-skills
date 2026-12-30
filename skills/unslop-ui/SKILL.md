---
name: unslop-ui
description: Strip UI slop and refactor screens in 6 ordered passes — task-ranked visual hierarchy, 24px/1.5px outline icons over emojis, 5-token 60-30-10 semantic color, 8-point spacing tokens (8/16/24/32/48), 4-style type scale, and floating-layer Liquid Glass — with an interactive before/after HTML comparison. Use when asked to unslop or declutter a screen, clean up AI-generated UI, enforce an 8pt grid or 4-style type scale, replace UI emojis and decorative gradients, or apply Liquid Glass to navigation, filters, sheets, and floating controls.
license: Apache-2.0
compatibility: Web (CSS, Tailwind, React, Vue, Svelte) and Apple platforms (SwiftUI, UIKit); requires Python 3.10+ for bundled before/after HTML comparison generator
metadata:
  version: "0.1.0"
---

Refactor cluttered or AI-generated interfaces into focused, task-first screens by executing 6 sequential cleanup passes and presenting an interactive before/after comparison.

By default, apply all 6 passes directly to the target screen's code while keeping its existing framework and component idioms. Switch to read-only mode (findings table + interactive before/after HTML prototype without editing project files) only when the user explicitly asks for an audit or preview first.

For stack-specific code patterns (CSS custom properties, Tailwind v3/v4, SVG icon wrappers, worst-case glass contrast math, and SwiftUI `.glassEffect()`), read [`RECIPES.md`](RECIPES.md).

## 0. Capture the `Before` baseline

Before touching layout or styles, record the starting state so the final comparison shows measurable change rather than guesswork:

1. **Identify the primary user task** — State in one sentence what the user came to this screen to accomplish.
2. **Snapshot the `Before` state** — Capture a rendered screenshot (`before.png`) when a browser, dev server, or simulator is available; for web views without a live browser, save a self-contained HTML/CSS snapshot (`before_html`).
3. **Count baseline slop signals** — Tally competing headlines/CTAs, emoji characters in UI chrome, distinct colors and decorative gradients, off-grid spacing values (anything outside `0, 8, 16, 24, 32, 48`), distinct font size/weight combinations, and drop shadows or misplaced glass effects.

## 1. Visual hierarchy

Rank every element on the screen by how directly it advances the user's main task, then reshape the layout around that ranking:

- **Delete non-supporting elements** — Remove decorative banners, redundant subtitles, vanity stats, duplicate action buttons, and filler cards that do not move the main task forward.
- **Give primary content the largest space and contrast** — Allocate dominant viewport area and `text-primary` contrast to the top-ranked task elements.
- **Demote secondary content via progressive disclosure** — Move filters, metadata, edge-case settings, and secondary actions into drawers, expandable disclosures, sheets, or overflow menus.
- **Keep one clear headline and one primary CTA** — Demote competing headings and convert secondary buttons to quiet text or outline actions.

Pass check: one headline, one primary CTA, secondary controls progressively disclosed, zero non-task elements remaining.

## 2. Icons, not emojis

Replace every UI emoji with a cohesive outline icon set:

- **Single outline family on a `24px` grid** — Use one library across the entire screen (such as Lucide, Tabler, Heroicons Outline, or SF Symbols Default/Regular) with a `24×24` viewBox, `1.5px` stroke width, and rounded caps and joins (`stroke-linecap="round"`, `stroke-linejoin="round"`).
- **Optical baseline alignment** — Align inline and control icons optically to the adjacent text cap/baseline height rather than raw bounding-box top edges.
- **Inherit text color** — Bind stroke color to `currentColor` (or SwiftUI template rendering) so icons track `text-primary`, `text-secondary`, and active states automatically without hardcoded hex fills.
- **`44px` minimum touch targets** — Expand every interactive icon control's hit area to at least `44×44px` (`44×44pt`) while keeping the rendered glyph crisp on its `24px` grid.

Pass check: zero UI emojis, one `24px` / `1.5px` rounded-cap outline family, `currentColor` inheritance everywhere, and `>= 44×44` hit boxes on all interactive controls.

## 3. Color usage

Rebuild the screen's palette around 5 semantic tokens and a strict `60-30-10` distribution:

- **5 semantic tokens** — Map every color reference to `surface`, `text-primary`, `text-secondary`, `border`, or `accent`.
- **`60-30-10` ratio** — Dedicate `60%` to neutral `surface` backgrounds, `30%` to neutral structure (`text-secondary`, `border`, subtle grouped containers), and `10%` to one brand `accent`.
- **Reserve `accent` for three roles** — Apply `accent` exclusively to the primary CTA, active selection states, and key data highlights.
- **Flat, quiet neutrals everywhere else** — Mute secondary badges and chrome that compete with task content, and replace decorative gradients with flat semantic token fills.

Pass check: all color styles resolve to the 5 semantic tokens, `accent` appears only on the primary CTA / active state / key data, and zero decorative gradients remain.

## 4. 8-point spacing

Refactor layout rhythm onto an 8-point grid using a closed 5-token scale:

- **Allowed spacing tokens: `8`, `16`, `24`, `32`, `48`** (`px` or `pt`, with `0` permitted only for flush resets).
- **One consistent screen margin** — Pick a single outer horizontal margin per breakpoint (`16` on compact mobile, `24` or `32` on tablet/desktop) and align every top-level section to that rail.
- **Proximity grouping** — Pair tighter tokens inside related groups (`8` between label and value, `16` inside a card) with wider tokens between separate groups (`24`, `32`, or `48` between sections).
- **Eliminate off-grid values** — Snap every `4`, `6`, `10`, `12`, `14`, `20`, `28`, `36`, `40`, or arbitrary pixel/rem offset to the nearest of the 5 tokens.

Pass check: every padding, margin, and gap resolves to `{0, 8, 16, 24, 32, 48}`, outer screen margin is uniform, and internal group gaps are smaller than inter-group gaps.

## 5. Type scale

Consolidate all typography into 4 named styles using one typeface and two weights:

| Style | Role | Typical Size / Line Height | Typical Weight & Color |
| :--- | :--- | :--- | :--- |
| **`Title`** | Single screen headline or hero metric | `28–32px` / `1.2` | Heavy weight (`600` or `500`), `text-primary` |
| **`Headline`** | Section headers and card titles | `20–22px` / `1.25–1.3` | Heavy or regular weight, `text-primary` |
| **`Body`** | Primary task copy, inputs, controls | `16px` / `1.5` | Regular weight (`400`), `text-primary` |
| **`Caption`** | Timestamps, helper text, quiet labels | `12–13px` / `1.4` | Regular weight (`400`), `text-secondary` |

- **One typeface, two weights, line height `1.2–1.5`** — Strip extra font families, intermediate weights (`300`, `700`, `800`), and extreme line heights outside `1.2–1.5`.
- **Visible size steps, size and color before weight** — Separate tiers primarily through distinct font-size steps and `text-primary` vs. `text-secondary` contrast; reserve the second weight for `Title`, `Headline`, or interactive emphasis.
- **100% layer mapping** — Assign every text node on the screen to `Title`, `Headline`, `Body`, or `Caption`.

Pass check: 1 typeface, 2 weights, line heights within `1.2–1.5`, clearly distinct size steps, and every text element mapped to one of the 4 styles.

## 6. Liquid Glass

Apply Liquid Glass exclusively to the floating chrome layer while keeping content surfaces grounded and legible:

- **Floating layer only** — Restrict glass to floating navigation bars, search bars, filter bars/pills, sheets, popovers, and floating controls. Keep scrolling base content cards and page backgrounds opaque on `surface`.
- **Four physical glass properties** — Combine light background blur, subtle edge refraction, a `1px` top/leading specular highlight rim, and concentric corner radii (`R_outer = R_inner + padding` whenever nested controls sit within `<= 24px` of even padding).
- **Zero drop shadows** — Remove elevation `box-shadow` / `.shadow()` blurs from floating glass; rely on backdrop blur, edge refraction, and the specular rim for layer separation.
- **Solid primary CTA & WCAG AA `4.5:1` contrast** — Keep the primary CTA solid (`accent` background, opaque foreground) so the main action anchors the screen. Verify text over glass holds at least **`4.5:1` contrast** against worst-case underlying scroll content (see the alpha-composited contrast check and `prefers-reduced-transparency` fallback in [`RECIPES.md`](RECIPES.md)).

Pass check: Liquid Glass appears only on floating chrome with blur + refraction + specular highlight + concentric radii, zero drop shadows, solid primary CTA, opaque reduced-transparency fallback, and `>= 4.5:1` verified text contrast.

## 7. Verify & render the interactive Before/After comparison

1. **Capture the `After` state** — Take the matching `after.png` screenshot at the identical viewport size (or save `after_html`) and verify all 6 pass checks plus `>= 4.5:1` contrast and `>= 44px` touch targets.
2. **Generate the interactive comparison HTML** using the bundled zero-dependency renderer (resolve `<skill-dir>` relative to this `SKILL.md` directory):

```bash
python3 <skill-dir>/scripts/render_before_after_html.py --schema
python3 <skill-dir>/scripts/render_before_after_html.py comparison.json --output unslop-before-after.html
```

The standalone HTML comparison embeds screenshots (as offline base64 data URIs) or sandboxed live HTML previews (`before_html` / `after_html`) with an interactive **Split Curtain Slider**, **Side-by-Side** view, **Instant A/B Flip** (`Space` key), responsive viewport presets (`390px` / `768px` / `1280px`), 6-pass metric deltas, and `path:line` change notes.

Completion criterion: all 6 pass checks hold with zero leftover emojis, decorative gradients, off-grid spacing values, unmapped text sizes, floating drop shadows, or `< 4.5:1` contrast pairs, and the user receives both a concise 6-pass delta summary and the rendered interactive `before-after.html` comparison.
