# Unhobbling Harness Audit Report — `<repo-name>`

> **Date:** YYYY-MM-DD  
> **Primary Framework:** Lance Martin, *"Unhobbling agent harnesses"* (`claude.dev/blog/unhobbling-agent-harnesses/`, Dec 8, 2026)  
> **Detected Stack / Overlay:** `<framework>` (`generic` / `pydantic-ai` / `langgraph` / `openai-agents` / `claude-agent-sdk` / `vercel-ai` / `google-adk`)  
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

## 3. 0–10 Scorecard Matrix

| Dimension | Score (0–10) | Primary Evidence (`path:line` or absent proof) | Summary |
| :--- | :---: | :--- | :--- |
| 1. Verification & Review | `X.X` | `path:line` | |
| 2. Effort & Reasoning | `X.X` | `path:line` | |
| 3. Process Guidance | `X.X` | `path:line` | |
| 4. Tool Design | `X.X` | `path:line` | |
| 5. Multi-Agent Calibration | `X.X` | `path:line` | |
| 6. Resource & Time Signals | `X.X` | `path:line` | |
| 7. Feedback & Eval Loop | `X.X` | `path:line` | |
| **Overall Average (Min Bottleneck)** | **`X.X` (`min Y.Y`)** | — | `<Status label per RUBRIC.md>` |

## 4. Dimension Findings

### Already Unhobbled (Keep)
- `<path:line>` — `<what works well and why>`

### Security & Compliance Guardrails (Preserve / Harden)
- `<path:line>` — `<safety/PII/trust boundaries that must not be pruned>`

### Hobbling Risks & Anti-Patterns
- `<path:line>` — `<anti-pattern category, measured evidence, concrete fix>`

## 5. Prioritized Action Plan (Eval-Gated)

| Priority | Change | Existing Eval Gate | Expected Impact |
| :---: | :--- | :--- | :--- |
| **P0** | | | |
| **P1** | | | |
| **P2** | | | |
| **P3** | | | |
| **P4** | | | |
