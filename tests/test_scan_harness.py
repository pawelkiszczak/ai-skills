import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = REPO_ROOT / "skills" / "unhobble-harness"
SCANNER_PATH = SKILL_DIR / "scripts" / "scan_harness.py"

spec = importlib.util.spec_from_file_location("scan_harness", SCANNER_PATH)
assert spec and spec.loader
scan_harness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scan_harness)


class TestScanHarness(unittest.TestCase):
    def test_generic_python_prompts_ast_and_markdown_locations(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "AGENTS.md").write_text("# Agents\nALWAYS check tests.\n", encoding="utf-8")
            (root / "agent.py").write_text(
                'SYSTEM_PROMPT: str = """'
                + "You are a helpful agent. " * 15
                + "IMPORTANT: NEVER skip checks. Be extra careful and double-check."
                + '"""\n'
                + 'SQL_DDL = "CREATE TABLE users (id INT, ' + "col TEXT, " * 30 + ')"\n'
                + "max_tokens = 2048\n"
                + "http_timeout = httpx.get('https://example.com', timeout=5)\n"
                + "reasoning_effort = 'low'\n"
                + "@agent.tool\n"
                + "def lookup(x): return x\n"
                + "def report_issue(msg): return msg\n"
                + "class Agent:\n"
                + "    def __init__(self, **kw): pass\n"
                + "unrelated = Agent()\n",
                encoding="utf-8",
            )

            report = scan_harness.scan_repository(root, framework="auto", min_prompt_chars=200)
            self.assertEqual(report["framework"], "generic")
            self.assertEqual(report["python_files_scanned"], 1)
            # AnnAssign prompt extracted; SQL DDL blob ignored
            self.assertEqual(len(report["prompt_constants"]), 1)
            prompt = report["prompt_constants"][0]
            self.assertEqual(prompt["symbol"], "SYSTEM_PROMPT")
            self.assertEqual(prompt["kind"], "ann_assign")
            # IMPORTANT, NEVER, BE EXTRA CAREFUL
            self.assertEqual(prompt["boosters"], 3)

            # Inventory vs Anti-pattern vs Positive separation
            self.assertEqual(report["inventory_totals"]["tool_definitions"], 1)
            # Only max_tokens matches agent_limits; generic httpx timeout=5 is ignored
            self.assertEqual(report["inventory_totals"]["agent_limits"], 1)
            self.assertEqual(report["anti_pattern_totals"]["verification_rituals"], 1)
            self.assertEqual(report["positive_primitive_totals"]["native_effort_config"], 1)
            self.assertEqual(report["positive_primitive_totals"]["env_report_tool"], 1)
            # Non-Pydantic-AI Agent() is not flagged
            self.assertEqual(report["unnamed_agents"], [])
            self.assertEqual(len(report["agent_and_skill_docs"]), 1)

            md = scan_harness.format_markdown(report)
            self.assertIn("SYSTEM_PROMPT", md)
            self.assertIn("AGENTS.md", md)
            self.assertIn("## Signal Locations", md)
            self.assertIn("agent.py:", md)
            self.assertIn("verification_rituals", md)

    def test_multilanguage_ts_yaml_and_j2_support(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src").mkdir()
            (root / "src" / "agent.ts").write_text(
                "const t = defineTool({ name: 'search' });\n"
                "const cfg = { max_steps: 12, reasoning_effort: 'medium' };\n"
                "function reportIssue(msg: string) { return msg; }\n"
                "// please double-check your work before replying\n",
                encoding="utf-8",
            )
            (root / "agent.yaml").write_text(
                "model: openai:gpt-5.4\n"
                "instructions: |\n"
                "  MUST ALWAYS verify output.\n",
                encoding="utf-8",
            )
            (root / "system.j2").write_text(
                "You are an assistant for {{ user }}.\n",
                encoding="utf-8",
            )
            (root / "src" / "agent.test.ts").write_text(
                "const max_steps = 999;\n",
                encoding="utf-8",
            )

            report = scan_harness.scan_repository(root, framework="auto")
            self.assertEqual(report["source_files_scanned"], 1)
            self.assertEqual(report["test_files_scanned"], 1)
            self.assertEqual(report["languages"], {"typescript": 1})
            self.assertEqual(report["inventory_totals"]["tool_definitions"], 1)
            self.assertEqual(report["inventory_totals"]["agent_limits"], 1)
            self.assertEqual(report["anti_pattern_totals"]["verification_rituals"], 1)
            self.assertEqual(report["positive_primitive_totals"]["native_effort_config"], 1)
            self.assertEqual(report["positive_primitive_totals"]["env_report_tool"], 1)
            doc_paths = {d["path"] for d in report["agent_and_skill_docs"]}
            self.assertIn("agent.yaml", doc_paths)
            self.assertIn("system.j2", doc_paths)

    def test_pydantic_ai_autodetect_multiline_ast_and_unnamed_agents(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "CLAUDE.md").write_text("# Rules\nBe concise.\n", encoding="utf-8")
            (root / "app.py").write_text(
                "from pydantic_ai import Agent\n"
                "from pydantic_ai.capabilities import Capability, Thinking, ProcessHistory\n"
                "from pydantic_ai_harness import CodeMode\n"
                "from pydantic_ai_harness.tool_output_limits import ToolOutputLimits\n"
                "cap = Capability(id='billing', defer_loading=True)\n"
                "think = Thinking(\n"
                "    effort='high',\n"
                ")\n"
                "named = Agent(\n"
                "    'anthropic:claude-opus-5',\n"
                "    name='main',\n"
                "    instructions='" + "Answer billing questions accurately. " * 10 + "IMPORTANT: check invoice.',\n"
                "    capabilities=[think, CodeMode(), ToolOutputLimits(), ProcessHistory(fn), cap],\n"
                ")\n"
                "var_unnamed = Agent('openai:gpt-5.4', history_processors=[])\n"
                "agents = [Agent('openai:gpt-5.4', model_settings={'thinking': 'low'})]\n"
                "@named.instructions\n"
                "def extra_rules() -> str:\n"
                "    return '" + "Additional specialist domain rule. " * 10 + "'\n"
                "@named.tool_plain\n"
                "def ping(): return 'ok'\n"
                "def report_issue(msg): return msg\n",
                encoding="utf-8",
            )
            tests_dir = root / "tests"
            tests_dir.mkdir()
            (tests_dir / "test_app.py").write_text(
                "from pydantic_ai.models.test import TestModel\n"
                "m = TestModel()\n",
                encoding="utf-8",
            )

            report = scan_harness.scan_repository(root, framework="auto", min_prompt_chars=200)
            self.assertEqual(report["framework"], "pydantic-ai")
            self.assertEqual(report["python_files_scanned"], 1)
            self.assertEqual(len(report["agent_and_skill_docs"]), 1)

            # Inline instructions kwarg + @named.instructions return both extracted
            kinds = {p["kind"] for p in report["prompt_constants"]}
            self.assertIn("kwarg:instructions", kinds)
            self.assertIn("decorator:instructions", kinds)

            # Unnamed agents distinguish assigned vs unassigned
            self.assertEqual(len(report["unnamed_agents"]), 2)
            assigned_flags = sorted(a["assigned_to_var"] for a in report["unnamed_agents"])
            self.assertEqual(assigned_flags, [False, True])

            # Signals classified cleanly
            self.assertEqual(report["inventory_totals"]["tool_definitions"], 1)
            self.assertEqual(report["anti_pattern_totals"]["deprecated_history_processors"], 1)
            self.assertEqual(report["positive_primitive_totals"]["deferred_capabilities"], 1)
            self.assertEqual(report["positive_primitive_totals"]["code_mode"], 1)
            self.assertEqual(report["positive_primitive_totals"]["lifecycle_hooks"], 1)
            self.assertEqual(report["positive_primitive_totals"]["context_hygiene"], 1)
            # Both multiline Thinking(...) and model_settings={'thinking': ...} detected
            self.assertEqual(report["positive_primitive_totals"]["native_effort_config"], 2)
            self.assertEqual(report["positive_primitive_totals"]["env_report_tool"], 1)
            self.assertEqual(report["positive_primitive_totals"]["test_model_usage"], 1)

            md = scan_harness.format_markdown(report)
            self.assertIn("Framework mode: **pydantic-ai**", md)
            self.assertIn("Recommended framework overlay(s): `frameworks/pydantic-ai.md`", md)
            self.assertIn("## Unnamed `Agent(...)` Calls", md)
            self.assertIn("unassigned (falls back to `'agent'`)", md)
            self.assertIn("## Signal Locations", md)

    def test_langgraph_autodetect_and_signals(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "graph.py").write_text(
                "from langgraph.graph import StateGraph\n"
                "from langgraph.managed.is_last_step import RemainingSteps\n"
                "from langgraph.prebuilt import create_react_agent\n"
                "g = StateGraph(dict)\n"
                "g.add_node('a', fn)\n"
                "g.add_edge('a', 'b')\n"
                "legacy = LLMChain()\n"
                "agent = create_react_agent(model, tools=[]).with_config({'recursion_limit': 30})\n",
                encoding="utf-8",
            )
            report = scan_harness.scan_repository(root, framework="auto")
            self.assertEqual(report["framework"], "langgraph")
            self.assertEqual(report["recommended_overlays"], ["frameworks/langgraph.md"])
            self.assertEqual(report["inventory_totals"]["graph_nodes"], 1)
            self.assertEqual(report["inventory_totals"]["graph_edges"], 1)
            self.assertEqual(report["anti_pattern_totals"]["legacy_chains"], 1)
            self.assertEqual(report["positive_primitive_totals"]["minimal_react_agent"], 1)
            self.assertEqual(report["positive_primitive_totals"]["remaining_steps_budget"], 1)

    def test_openai_agents_autodetect_and_signals(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app.py").write_text(
                "from openai.types.shared import Reasoning\n"
                "from agents import Agent, ModelSettings, Runner, output_guardrail, RunHooks\n"
                "@output_guardrail\n"
                "def check(ctx, a, out): return out\n"
                "a = Agent(name='main', model_settings=ModelSettings(reasoning=Reasoning(effort='medium')), handoffs=[other])\n"
                "t = other.as_tool(tool_name='sub')\n"
                "Runner.run_sync(a, 'hi', max_turns=8, hooks=RunHooks())\n",
                encoding="utf-8",
            )
            report = scan_harness.scan_repository(root, framework="auto")
            self.assertEqual(report["framework"], "openai-agents")
            self.assertEqual(report["recommended_overlays"], ["frameworks/openai-agents.md"])
            self.assertEqual(report["inventory_totals"]["agent_handoffs"], 1)
            self.assertEqual(report["positive_primitive_totals"]["native_reasoning_effort"], 1)
            self.assertEqual(report["positive_primitive_totals"]["agent_as_tool"], 1)
            self.assertEqual(report["positive_primitive_totals"]["deterministic_guardrails"], 1)
            self.assertEqual(report["positive_primitive_totals"]["run_lifecycle_hooks"], 1)

    def test_claude_agent_sdk_autodetect_and_signals(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "runner.py").write_text(
                "from claude_agent_sdk import ClaudeAgentOptions, query\n"
                "from claude_agent_sdk.types import HookMatcher\n"
                "opts = ClaudeAgentOptions(\n"
                "    effort='high',\n"
                "    max_turns=20,\n"
                "    max_budget_usd=1.5,\n"
                "    hooks={'PreToolUse': [HookMatcher(matcher='Bash', hooks=[fn])]},\n"
                ")\n"
                "tool_def = {'name': 'x', 'defer_loading': True}\n",
                encoding="utf-8",
            )
            report = scan_harness.scan_repository(root, framework="auto")
            self.assertEqual(report["framework"], "claude-agent-sdk")
            self.assertEqual(report["recommended_overlays"], ["frameworks/claude-agent-sdk.md"])
            self.assertEqual(report["inventory_totals"]["claude_agent_options"], 1)
            self.assertEqual(report["positive_primitive_totals"]["adaptive_thinking_or_effort"], 1)
            self.assertEqual(report["positive_primitive_totals"]["sdk_lifecycle_hooks"], 2)
            self.assertEqual(report["positive_primitive_totals"]["deferred_tool_loading"], 1)

    def test_vercel_ai_autodetect_and_signals(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "agent.ts").write_text(
                "import { generateText, stepCountIs, tool } from 'ai';\n"
                "import { openai } from '@ai-sdk/openai';\n"
                "const res = await generateText({\n"
                "  model: openai('gpt-5.4'),\n"
                "  maxOutputTokens: 16384,\n"
                "  stopWhen: stepCountIs(8),\n"
                "  providerOptions: { openai: { reasoningEffort: 'medium' } },\n"
                "  prepareStep: async () => ({ activeTools: [] }),\n"
                "  tools: { reportIssue: tool({ description: 'x' }) },\n"
                "});\n",
                encoding="utf-8",
            )
            (root / "agent.test.ts").write_text(
                "import { MockLanguageModelV2 } from 'ai/test';\n"
                "const m = new MockLanguageModelV2({});\n",
                encoding="utf-8",
            )
            report = scan_harness.scan_repository(root, framework="auto")
            self.assertEqual(report["framework"], "vercel-ai")
            self.assertEqual(report["recommended_overlays"], ["frameworks/vercel-ai.md"])
            self.assertEqual(report["inventory_totals"]["generation_loops"], 1)
            self.assertEqual(report["inventory_totals"]["step_caps"], 1)
            self.assertEqual(report["positive_primitive_totals"]["prepare_step_hooks"], 1)
            self.assertEqual(report["positive_primitive_totals"]["dynamic_active_tools"], 1)
            self.assertEqual(report["positive_primitive_totals"]["provider_effort_options"], 1)
            self.assertEqual(report["positive_primitive_totals"]["env_report_tool"], 1)
            self.assertEqual(report["positive_primitive_totals"]["mock_model_tests"], 1)

    def test_google_adk_autodetect_and_signals(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "agent.py").write_text(
                "from google.adk.agents import LlmAgent, SequentialAgent\n"
                "from google.adk.planners import BuiltInPlanner, PlanReActPlanner\n"
                "from google.adk.tools.agent_tool import AgentTool\n"
                "a = LlmAgent(\n"
                "    name='main',\n"
                "    instruction='" + "Solve the customer inquiry cleanly. " * 10 + "',\n"
                "    planner=BuiltInPlanner(),\n"
                "    before_model_callback=cb,\n"
                "    tools=[AgentTool(agent=helper)],\n"
                ")\n"
                "old = LlmAgent(name='old', planner=PlanReActPlanner())\n"
                "pipe = SequentialAgent(name='p', sub_agents=[a, old])\n",
                encoding="utf-8",
            )
            report = scan_harness.scan_repository(root, framework="auto", min_prompt_chars=200)
            self.assertEqual(report["framework"], "google-adk")
            self.assertEqual(report["recommended_overlays"], ["frameworks/google-adk.md"])
            self.assertEqual(report["inventory_totals"]["llm_agents"], 2)
            self.assertEqual(report["inventory_totals"]["workflow_agents"], 1)
            self.assertEqual(report["anti_pattern_totals"]["text_react_planner"], 1)
            self.assertEqual(report["positive_primitive_totals"]["builtin_planner"], 1)
            self.assertEqual(report["positive_primitive_totals"]["adk_callbacks"], 1)
            self.assertEqual(report["positive_primitive_totals"]["agent_tool_delegation"], 1)
            # Singular `instruction=` kwarg extracted via AST
            self.assertEqual(report["prompt_constants"][0]["kind"], "kwarg:instruction")

    def test_all_framework_overlays_exist(self) -> None:
        for fw, prof in scan_harness.FRAMEWORK_PROFILES.items():
            overlay = SKILL_DIR / prof["overlay"]
            self.assertTrue(overlay.is_file(), f"Missing overlay for {fw}: {overlay}")

    def test_hybrid_default_vs_rubric_scoring_modes_and_ci_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Build a clearly hobbled harness (large prompt, heavy boosters, verify rituals, no tests)
            (root / "agent.py").write_text(
                'SYSTEM_PROMPT = """'
                + ("Follow step 1 then step 2 carefully. " * 1100)
                + ("IMPORTANT MUST NEVER ALWAYS CRITICAL " * 12)
                + 'double-check your work and self-check every step."""\n'
                + "max_tokens = 2048\n",
                encoding="utf-8",
            )

            hybrid = scan_harness.scan_repository(root, framework="auto")
            self.assertEqual(hybrid["scoring_mode"], "hybrid")
            self.assertIsNotNone(hybrid["baseline"])
            b = hybrid["baseline"]
            self.assertEqual(b["max_ai_adjustment"], 2.0)
            self.assertLessEqual(b["scores"]["process"], 4.0)
            self.assertLessEqual(b["scores"]["effort"], 5.0)
            self.assertLess(b["average"], 7.0)
            md_hybrid = scan_harness.format_markdown(hybrid)
            self.assertIn("## Deterministic Baseline Scores (`hybrid` mode)", md_hybrid)

            rubric = scan_harness.scan_repository(root, framework="auto", scoring_mode="rubric")
            self.assertEqual(rubric["scoring_mode"], "rubric")
            self.assertIsNone(rubric["baseline"])
            md_rubric = scan_harness.format_markdown(rubric)
            self.assertNotIn("## Deterministic Baseline Scores", md_rubric)

            # CLI CI gate: fails with exit code 2 when below threshold, 0 when above
            fail_proc = subprocess.run(
                [sys.executable, str(SCANNER_PATH), str(root), "--fail-below", "8.0"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(fail_proc.returncode, 2)

            pass_proc = subprocess.run(
                [sys.executable, str(SCANNER_PATH), str(root), "--fail-below", "1.0"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(pass_proc.returncode, 0)

    def test_cli_json_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "main.py").write_text("max_tokens = 4096\n", encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(SCANNER_PATH), str(root), "--format", "json"],
                check=True,
                capture_output=True,
                text=True,
            )
            data = json.loads(proc.stdout)
            self.assertEqual(data["inventory_totals"]["agent_limits"], 1)

    def test_guardrail_opt_out_and_security_context_bucketing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "AGENTS.md").write_text(
                "# Guardrails\n"
                "<!-- unhobble:guardrail -->\n"
                "NEVER run destructive commands without approval.\n"
                "NEVER leak PII or API credentials.\n"
                "IMPORTANT: ALWAYS be thorough on every task.\n",
                encoding="utf-8",
            )
            (root / "agent.py").write_text(
                'SYSTEM_PROMPT = """\n'
                + "You assist users accurately. " * 12
                + "\n# unhobble:guardrail\n"
                + "MUST NOT bypass sandbox boundaries.\n"
                + "NEVER expose secrets or untrusted injection payloads.\n"
                + "IMPORTANT: ALWAYS check your formatting.\n"
                + '"""\n',
                encoding="utf-8",
            )

            report = scan_harness.scan_repository(root, framework="auto", min_prompt_chars=200)
            doc = report["agent_and_skill_docs"][0]
            self.assertEqual(doc["protected_guardrails"], 1)
            self.assertEqual(doc["guardrail_candidates"], 1)
            self.assertEqual(doc["boosters"], 2)  # IMPORTANT + ALWAYS

            prompt = report["prompt_constants"][0]
            self.assertEqual(prompt["protected_guardrails"], 1)
            self.assertEqual(prompt["guardrail_candidates"], 1)
            self.assertEqual(prompt["boosters"], 2)  # IMPORTANT + ALWAYS

            md = scan_harness.format_markdown(report)
            self.assertIn("Guardrails (marked/sec)", md)

    def test_skill_frontmatter_and_all_markdown_links_valid(self) -> None:
        skill_md = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(skill_md.startswith("---\n"))
        for required in ("name: unhobble-harness", "description:", "license: Apache-2.0", "compatibility:"):
            self.assertIn(required, skill_md)
        # Must not instruct bare relative `python3 scripts/...` without <skill-dir>
        self.assertNotIn("python3 scripts/", skill_md)

        link_re = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
        fence_re = re.compile(r"```.*?```", re.S)
        for md_file in SKILL_DIR.rglob("*.md"):
            text = fence_re.sub("", md_file.read_text(encoding="utf-8"))
            for target in link_re.findall(text):
                if target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                rel_target = target.split("#", 1)[0]
                resolved = (md_file.parent / rel_target).resolve()
                self.assertTrue(
                    resolved.is_file(),
                    f"Broken link `{target}` in {md_file.relative_to(REPO_ROOT)}",
                )


if __name__ == "__main__":
    unittest.main()
