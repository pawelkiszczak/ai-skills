# `unslop-ui` Platform Implementation Recipes

Disclosed implementation recipes for Web (CSS Custom Properties, Tailwind CSS, inline SVG refraction) and Apple platforms (SwiftUI). Load only the section matching the target project's stack.

---

## 1. Web Recipes (CSS Custom Properties & Tailwind)

### 5 Semantic Color Tokens (`60-30-10`) + 8-Point Spacing + 4-Style Type Scale

```css
:root {
  /* Pass 3: 5 semantic color tokens (Light — >= 4.5:1 AA contrast verified) */
  --surface: oklch(0.985 0.003 260);        /* 60% dominant neutral canvas */
  --text-primary: oklch(0.18 0.01 260);     /* > 14:1 on --surface */
  --text-secondary: oklch(0.46 0.012 260);  /* >= 5.2:1 on --surface (30% neutral structure) */
  --border: oklch(0.88 0.008 260);          /* 30% neutral structure */
  --accent: oklch(0.51 0.19 258);           /* 10% single brand accent (>= 5.4:1 with white CTA label) */
  --accent-foreground: oklch(0.99 0 0);

  /* Pass 4: Closed 8-point spacing scale (only 8, 16, 24, 32, 48) */
  --space-8: 8px;
  --space-16: 16px;
  --space-24: 24px;
  --space-32: 32px;
  --space-48: 48px;
  --screen-margin: var(--space-16);

  /* Pass 5: Single typeface, 2 weights, 4 named text styles */
  --font-sans: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  --weight-regular: 400;
  --weight-strong: 600;
}

@media (min-width: 768px) {
  :root {
    --screen-margin: var(--space-32);
  }
}

[data-theme="dark"] {
  --surface: oklch(0.16 0.01 260);
  --text-primary: oklch(0.96 0.005 260);    /* > 14:1 on dark --surface */
  --text-secondary: oklch(0.71 0.012 260);  /* >= 5.3:1 on dark --surface */
  --border: oklch(0.28 0.012 260);
  --accent: oklch(0.66 0.17 255);
  --accent-foreground: oklch(0.14 0.01 260); /* >= 6.1:1 on dark --accent */
}

/* Pass 5: 4 text styles — map every text element to one of these four classes */
.text-title {
  font: var(--weight-strong) 2rem/1.2 var(--font-sans);        /* 32px / 1.2 */
  letter-spacing: -0.02em;
  color: var(--text-primary);
}

.text-headline {
  font: var(--weight-strong) 1.375rem/1.27 var(--font-sans);   /* 22px / ~1.27 */
  letter-spacing: -0.01em;
  color: var(--text-primary);
}

.text-body {
  font: var(--weight-regular) 1rem/1.5 var(--font-sans);       /* 16px / 1.5 */
  color: var(--text-primary);
}

.text-caption {
  font: var(--weight-regular) 0.75rem/1.4 var(--font-sans);    /* 12px / 1.4 */
  color: var(--text-secondary);
}
```

### Tailwind Utility Mapping (Closed 8pt Grid)

When refactoring Tailwind markup, snap every spacing utility (`p-*`, `px-*`, `py-*`, `m-*`, `gap-*`, `space-x-*`, `space-y-*`) to the 5 allowed tokens:

| Off-Grid Utilities to Replace | Allowed 8pt Token Utility | Pixels |
| :--- | :--- | :--- |
| `*-0.5`, `*-1`, `*-1.5`, `*-2.5`, `*-3` | `*-2` | `8px` |
| `*-3.5`, `*-5` | `*-4` | `16px` |
| `*-7` | `*-6` | `24px` |
| `*-9`, `*-10` | `*-8` | `32px` |
| `*-11`, `*-14`, `*-16` | `*-12` | `48px` |

### Pass 2: `24px` / `1.5px` Rounded Outline Icons + `44px` Touch Targets

```html
<!-- Inline icon optically aligned to text baseline -->
<span class="inline-icon-text text-body">
  <svg class="ui-icon" viewBox="0 0 24 24" width="24" height="24" aria-hidden="true">
    <path d="M21 21l-4.35-4.35M11 19a8 8 0 100-16 8 8 0 000 16z" />
  </svg>
  Search orders
</span>

<!-- Standalone icon button: 24px visual icon inside >= 44x44px touch target -->
<button type="button" class="icon-btn" aria-label="Filter orders">
  <svg class="ui-icon" viewBox="0 0 24 24" width="24" height="24" aria-hidden="true">
    <path d="M4 6h16M7 12h10M10 18h4" />
  </svg>
</button>
```

```css
.ui-icon {
  width: 24px;
  height: 24px;
  flex-shrink: 0;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.5;
  stroke-linecap: round;
  stroke-linejoin: round;
  /* Optical alignment beside 16px/1.5 text */
  vertical-align: -0.22em;
}

.inline-icon-text {
  display: inline-flex;
  align-items: center;
  gap: var(--space-8);
}

.icon-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 44px;
  min-height: 44px;
  padding: var(--space-8);
  color: var(--text-primary);
  background: transparent;
  border: 0;
  cursor: pointer;
}
```

For Lucide (`lucide-react`), enforce grid consistency once via a shared wrapper: `<Icon size={24} strokeWidth={1.5} />`.

### Pass 6: Floating-Layer Liquid Glass + Concentric Radii + Solid Primary CTA

Apply `.liquid-glass` **only** to floating chrome (top/bottom nav, floating search/filter bar, sheets, popovers, floating controls). Keep base cards opaque (`background: var(--surface); border: 1px solid var(--border);`) with zero drop shadows.

```css
/* Concentric corner radii: R_outer = R_inner + padding */
.liquid-glass {
  --glass-pad: var(--space-8);
  --glass-inner-radius: 16px;
  border-radius: calc(var(--glass-inner-radius) + var(--glass-pad));
  padding: var(--glass-pad);

  /* High-enough backing alpha to guarantee >= 4.5:1 text contrast over any scroll content */
  background:
    linear-gradient(
      135deg,
      oklch(1 0 0 / 0.82) 0%,
      oklch(0.98 0.005 260 / 0.74) 100%
    );
  backdrop-filter: blur(16px) saturate(165%) url(#liquid-glass-refract);
  -webkit-backdrop-filter: blur(16px) saturate(165%);

  /* Edge refraction rim + 1px top/leading specular highlight — zero outer drop shadow */
  border: 1px solid oklch(1 0 0 / 0.55);
  box-shadow:
    inset 0 1px 0 0 oklch(1 0 0 / 0.85),
    inset 1px 0 0 0 oklch(1 0 0 / 0.35),
    inset 0 -1px 0 0 oklch(0.2 0.01 260 / 0.08);
}

[data-theme="dark"] .liquid-glass {
  background:
    linear-gradient(
      135deg,
      oklch(0.22 0.012 260 / 0.82) 0%,
      oklch(0.17 0.01 260 / 0.76) 100%
    );
  border: 1px solid oklch(1 0 0 / 0.16);
  box-shadow:
    inset 0 1px 0 0 oklch(1 0 0 / 0.28),
    inset 1px 0 0 0 oklch(1 0 0 / 0.12),
    inset 0 -1px 0 0 oklch(0 0 0 / 0.32);
}

.liquid-glass-child {
  border-radius: var(--glass-inner-radius);
}

/* Primary CTA stays solid on --accent, never glass */
.btn-primary {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-8);
  min-height: 44px;
  padding: var(--space-8) var(--space-24);
  border-radius: var(--glass-inner-radius, 12px);
  background: var(--accent);
  color: var(--accent-foreground);
  border: 0;
  box-shadow: none;
  font: var(--weight-strong) 1rem/1.5 var(--font-sans);
}

/* Accessibility fallback when the user disables OS transparency */
@media (prefers-reduced-transparency: reduce) {
  .liquid-glass {
    background: var(--surface);
    backdrop-filter: none;
    -webkit-backdrop-filter: none;
    border-color: var(--border);
  }
}
```

Optional subtle inline SVG edge-refraction filter (place once at top of `<body>`, `width="0" height="0"`):

```html
<svg width="0" height="0" aria-hidden="true" style="position:absolute;pointer-events:none">
  <defs>
    <filter id="liquid-glass-refract" x="-5%" y="-5%" width="110%" height="110%">
      <feTurbulence type="fractalNoise" baseFrequency="0.015" numOctaves="2" result="noise" />
      <feDisplacementMap in="SourceGraphic" in2="noise" scale="3" xChannelSelector="R" yChannelSelector="G" />
    </filter>
  </defs>
</svg>
```

---

## 2. Apple Native Recipes (SwiftUI)

### Tokens, 8-Point Grid, 4-Style Typography & `44pt` Outline Icons

```swift
import SwiftUI

enum Space {
    static let s8: CGFloat = 8
    static let s16: CGFloat = 16
    static let s24: CGFloat = 24
    static let s32: CGFloat = 32
    static let s48: CGFloat = 48
}

enum UnslopType {
    static let title = Font.system(size: 30, weight: .semibold).leading(.tight)
    static let headline = Font.system(size: 21, weight: .semibold).leading(.tight)
    static let body = Font.system(size: 16, weight: .regular)
    static let caption = Font.system(size: 13, weight: .regular)
}

struct OutlineIconButton: View {
    let systemName: String
    let label: String
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            Image(systemName: systemName)
                .symbolVariant(.none)
                .font(.system(size: 18, weight: .regular)) // ~1.5pt stroke on 24pt box
                .frame(width: 24, height: 24)
                .frame(minWidth: 44, minHeight: 44)
                .contentShape(.rect)
        }
        .buttonStyle(.plain)
        .foregroundStyle(.primary)
        .accessibilityLabel(label)
    }
}
```

### Floating-Layer Liquid Glass (iOS 26+ / macOS Tahoe 26+ with Fallback)

Keep main scroll content on opaque `Color("Surface")`; apply Liquid Glass strictly to floating bars, search/filter pills, sheets, and floating controls, while keeping the primary CTA solid:

```swift
struct FloatingActionToolbar<Content: View>: View {
    @Environment(\.accessibilityReduceTransparency) private var reduceTransparency
    let innerRadius: CGFloat = 16
    let padding: CGFloat = Space.s8
    @ViewBuilder var content: () -> Content

    private var outerRadius: CGFloat { innerRadius + padding }

    var body: some View {
        let shape = RoundedRectangle(cornerRadius: outerRadius, style: .continuous)
        if reduceTransparency {
            HStack(spacing: Space.s8, content: content)
                .padding(padding)
                .background(Color("Surface"), in: shape)
                .overlay(shape.strokeBorder(Color("Border"), lineWidth: 1))
        } else if #available(iOS 26.0, macOS 26.0, *) {
            GlassEffectContainer(spacing: Space.s8) {
                HStack(spacing: Space.s8, content: content)
                    .padding(padding)
                    .glassEffect(.regular, in: shape)
            }
        } else {
            HStack(spacing: Space.s8, content: content)
                .padding(padding)
                .background(.ultraThinMaterial, in: shape)
                .overlay(
                    shape.strokeBorder(
                        LinearGradient(
                            colors: [.white.opacity(0.55), .white.opacity(0.12)],
                            startPoint: .topLeading,
                            endPoint: .bottomTrailing
                        ),
                        lineWidth: 1
                    )
                )
        }
    }
}
```

---

## 3. Worst-Case Contrast Check Over Translucent Glass (`>= 4.5:1`)

Because floating Liquid Glass sits above scrolling images and text, verify contrast against the **worst-case underlying pixel** rather than the resting page background:

1. Compute the worst-case composited background channel ($L_{\text{worst}}$) for glass tint alpha $\alpha \in [0, 1]$ and glass tint color $C_{\text{glass}}$:
   - **Dark text on light glass**: test over a dark underlying element ($C_{\text{bg}} = 0$): $C_{\text{eff}} = \alpha \cdot C_{\text{glass}}$.
   - **Light text on dark glass**: test over a bright white underlying element ($C_{\text{bg}} = 1$): $C_{\text{eff}} = \alpha \cdot C_{\text{glass}} + (1 - \alpha) \cdot 1$.
2. Compute WCAG relative luminance contrast $\frac{L_1 + 0.05}{L_2 + 0.05}$ between `text-primary` (and `text-secondary` if used on floating chrome) and $C_{\text{eff}}$.
3. Keep $\alpha \ge 0.72$ (or restrict floating chrome labels to `text-primary` with $\alpha \ge 0.68$) whenever lower opacity drops worst-case contrast below **`4.5:1`**.
