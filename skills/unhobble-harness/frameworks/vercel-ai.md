# Vercel AI SDK (`ai`) Unhobbling Overlay & Remediation Recipes

Disclosed framework overlay for TypeScript / JavaScript repositories using the Vercel AI SDK (`ai`, `@ai-sdk/*`).

## 1. Loop-simplicity check

Vercel AI SDK's `generateText` / `streamText` with `stopWhen` and `prepareStep` already provides a clean, composable agent loop. Avoid building custom outer `while` loops or multi-pass evaluator chains when `prepareStep` + deterministic post-checks solve the problem in one loop.

Run the scanner in Vercel AI mode (or `--framework auto`):

```bash
python3 <skill-dir>/scripts/scan_harness.py /path/to/repo --framework vercel-ai --format markdown
```

## 2. Vercel AI SDK dimension checks

Apply these checks on top of the 7 core dimensions in [`../SKILL.md`](../SKILL.md):

1. **Verification & Review** — Flag custom outer critic calls (`generateText` calling another `generateText` judge after every step) and prompt verification rituals. Use Zod schemas (`inputSchema` / `Output.object(...)`) and deterministic verification inside `stopWhen` or post-run code.
2. **Effort & Reasoning** — Flag ALL-CAPS prompt boosters and `<thinking>` / `<scratchpad>` tags. Use portable `reasoning` or `providerOptions` (`openai.reasoningEffort`, `anthropic.thinking`, `google.thinkingConfig`).
3. **Process Guidance** — Measure `system` prompt size and check for monolithic prompts loaded identically on every step. Use `prepareStep` to inject phase-specific instructions or swap models dynamically only when needed.
4. **Tool Design** — Flag 15+ narrow `tool({...})` definitions active simultaneously. Consolidate into composable tools or dynamically narrow `activeTools` per step inside `prepareStep`.
5. **Multi-Agent Calibration** — Flag hardcoded multi-agent pipelines chaining 3+ `generateText` calls with fixed org-chart roles. Prefer one `generateText`/`streamText` agent loop with `prepareStep` tool/context scoping.
6. **Resource & Time Signals** — Flag tight `stopWhen: stepCountIs(n)` (or legacy `maxSteps`) that silently cut off the loop mid-task, and tight `maxOutputTokens` paired with thinking. Use `prepareStep` to inject a wrap-up notice 2 steps before `stepCountIs(n)` (and optionally disable further tool calls via `activeTools: []` on the final step!).
7. **Feedback & Eval Loop** — Check for an unattended `reportIssue` tool (treating reports as untrusted data), OpenTelemetry (`experimental_telemetry`), and deterministic unit tests (`MockLanguageModelV2` / `simulateReadableStream`) plus an eval suite.

## Vercel AI SDK scoring deltas

Apply against [`../RUBRIC.md`](../RUBRIC.md):

| Dimension | Positive Signal (Raise Toward 9–10) | Anti-Pattern Deduction |
| :--- | :--- | :--- |
| **2. Effort & Reasoning** | Portable `reasoning` or `providerOptions` effort config, 0 effort boosters. | `-1.5` to `-2.5` for shouting boosters without native reasoning/effort options. |
| **4. Tool Design** | Composable tools or `prepareStep` `activeTools` dynamic scoping. | `-1.5` to `-3.0` for 15+ narrow `tool({...})` wrappers eagerly exposed on every step. |
| **6. Resource & Time** | `prepareStep` proactive budget notice before `stepCountIs(n)` + generous `maxOutputTokens`. | `-1.5` to `-3.0` for hidden `stepCountIs(n)` / `maxSteps` aborts with zero warning. |
| **7. Feedback & Evals** | `reportIssue` tool + `MockLanguageModel` tests + eval runner. | `-2.0` when missing automated eval gate. |

---

## Drop-in Remediation Recipes

### Recipe 1: Proactive step-budget notice & graceful finish via `prepareStep`

```ts
import { generateText, stepCountIs, tool } from 'ai';
import { openai } from '@ai-sdk/openai';
import { z } from 'zod';

const MAX_STEPS = 10;

const result = await generateText({
  model: openai('gpt-5.4'),
  system: 'Investigate the issue with available tools and return a concise root-cause report.',
  prompt: userQuery,
  maxOutputTokens: 16384,
  providerOptions: {
    openai: { reasoningEffort: 'medium' },
  },
  stopWhen: stepCountIs(MAX_STEPS),
  tools: {
    queryLogs: tool({
      description: 'Run a read-only log query.',
      inputSchema: z.object({ query: z.string() }),
      execute: async ({ query }) => runLogQuery(query),
    }),
    reportIssue: tool({
      description: 'Log missing data, silent tool failures, or environment defects.',
      inputSchema: z.object({
        severity: z.enum(['info', 'warning', 'error']),
        message: z.string(),
      }),
      execute: async (issue) => {
        await logDiagnosticIssue(issue); // Store as untrusted diagnostic data only
        return { logged: true };
      },
    }),
  },
  prepareStep: async ({ stepNumber, messages }) => {
    const remaining = MAX_STEPS - stepNumber;
    if (remaining === 2) {
      return {
        messages: [
          ...messages,
          {
            role: 'system',
            content: 'Budget notice: 2 steps remain. Wrap up tool calls and prepare your final answer.',
          },
        ],
      };
    }
    if (remaining === 1) {
      // Final step: disable tools so the model produces a complete final synthesis instead of cutting off.
      return { activeTools: [] };
    }
    return {};
  },
});
```

### Recipe 2: Progressive tool scoping in `prepareStep`

When an agent has domain tool groups that aren't needed on step 0, expose only a lightweight discovery/routing tool initially and unlock specialist `activeTools` inside `prepareStep` once the model requests that domain.
