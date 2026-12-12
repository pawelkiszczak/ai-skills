# Unhobbling Harness Audit Report — `<repo-name>`

> **Date:** YYYY-MM-DD  
> **Primary Framework:** Lance Martin, *"Unhobbling agent harnesses"* (`claude.dev/blog/unhobbling-agent-harnesses/`, Dec 8, 2026)  
> **Detected Stack / Overlay:** `<framework>` (`generic` / `pydantic-ai` / `langgraph` / `openai-agents` / `claude-agent-sdk` / `vercel-ai` / `google-adk`)  
> **Scoring Mode:** `hybrid` (deterministic baseline + bounded `±2.0` AI adjustment) / `rubric`  
> **Model Tier:** Frontier / Local / Non-Agentic (`<model-id>`)

## 1. Model-Tier & Stack Verdict

- **Stack:** `<framework, model(s), reasoning/effort config, detected positive primitives>`
- **Goldilocks Assessment:** `<1–2 sentences on whether current structure matches the model tier>`
- **Bottleneck Callout:** `<lowest-scoring dimension and whether bottleneck cap applies>`

## 2. Scanner Telemetry Summary

| Metric | Value | Notes / Top Locations |
| :--- | :---: | :--- |
| Files scanned (excl. tests) | `N` | `<languages / frameworks detected>` |
| Largest prompt / doc | `N chars` | `<path:line>` |
| ALL-CAPS boosters (prompts + docs) | `N` | `<effort boosters vs. security boundaries>` |
| Tool definitions (inventory) | `N` | `<eager vs. deferred / CodeMode>` |
| Positive primitives detected | `N` | `<e.g., Thinking, defer_loading, CodeMode, Hooks, TestModel>` |
| Anti-pattern signals detected | `N` | `<verification rituals, reasoning scaffolds, deprecated APIs>` |
| Git provenance (checks traced) | `N` | `<initial scaffolding vs. reactive_fix scars / vague commits>` |

## 3. 0–10 Scorecard Matrix

| Dimension | Baseline (`hybrid`) | AI Δ (`±2.0`) | Final Score | Primary Evidence (`path:line` or absent proof) | Adjustment Justification / Summary |
| :--- | :---: | :---: | :---: | :--- | :--- |
| 1. Verification & Review | `B.B` | `±0.0` | `X.X` | `path:line` | |
| 2. Effort & Reasoning | `B.B` | `±0.0` | `X.X` | `path:line` | |
| 3. Process Guidance | `B.B` | `±0.0` | `X.X` | `path:line` | |
| 4. Tool Design | `B.B` | `±0.0` | `X.X` | `path:line` | |
| 5. Multi-Agent Calibration | `B.B` | `±0.0` | `X.X` | `path:line` | |
| 6. Resource & Time Signals | `B.B` | `±0.0` | `X.X` | `path:line` | |
| 7. Feedback & Eval Loop | `B.B` | `±0.0` | `X.X` | `path:line` | |
| **Overall Average (Min Bottleneck)** | **`B.B`** | — | **`X.X` (`min Y.Y`)** | — | `<Status label per RUBRIC.md>` |

*(In `rubric` mode, set Baseline and AI Δ to `—`.)*

## 4. Dimension Findings

### Already Unhobbled & Load-Bearing Scars (Keep)
- `<path:line>` — `<what works well or why a historical fix (commit/issue) remains load-bearing>`

### Security & Compliance Guardrails (Preserve / Harden)
- `<path:line>` — `<safety/PII/trust boundaries that must not be pruned>`

### Hobbling Risks & Anti-Patterns
- `<path:line>` (`<origin: initial | reactive_fix sha (#ref): why it went in>`) — `<anti-pattern category, measured evidence, concrete fix>`

## 5. Prioritized Action Plan (Eval-Gated)

| Priority | Change | Existing Eval Gate | Expected Impact |
| :---: | :--- | :--- | :--- |
| **P0** | | | |
| **P1** | | | |
| **P2** | | | |
| **P3** | | | |
| **P4** | | | |

## 6. Ready-to-Run Fix Prompts

Copy any prompt below into your coding agent to apply one class of unhobbling change safely with an eval gate.

### P0 — `<short action title>`

```text
Apply P0 from the unhobbling audit to `<repo-name>`:

1. Scar-to-Test pre-step (include when target traces to an uncovered `reactive_fix` incident `<sha/#ref>`): encode `<originating failure mode>` as a regression test in `<test-path>` (or deterministic post-check) first and confirm it passes before removing the check.
2. Target: `<path:line>` — `<specific anti-pattern to remove/model-gate and exact replacement primitive>`.
3. Preserve guardrails & load-bearing scars: keep security/compliance rules and verified invariants at `<path:line>` intact (rephrase calmly or enforce deterministically in code).
4. Eval gate: run `<baseline eval command>` (plus any new incident test) before and after editing. Apply only this P0 change class; keep the diff only if accuracy is preserved or improved while reducing cost/latency, otherwise revert and report why.
```

### P1 — `<short action title>`

```text
Apply P1 from the unhobbling audit to `<repo-name>`:

1. Target: `<path:line>` — `<specific anti-pattern to remove and exact replacement primitive>`.
2. Preserve guardrails: keep `<security/compliance boundaries>` intact.
3. Eval gate: measure baseline with `<eval command>`, apply ONLY this P1 change, re-verify, and keep only measured wins.
```

### P2 — `<short action title>`

```text
Apply P2 from the unhobbling audit to `<repo-name>`:

1. Target: `<path:line>` — `<specific anti-pattern to remove and exact replacement primitive>`.
2. Preserve guardrails: keep `<security/compliance boundaries>` intact.
3. Eval gate: measure baseline with `<eval command>`, apply ONLY this P2 change, re-verify, and keep only measured wins.
```

