import importlib.util
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCANNER_PATH = (
    REPO_ROOT / "skills" / "unhobble-pydantic-ai" / "scripts" / "scan_pydantic_ai_harness.py"
)

spec = importlib.util.spec_from_file_location("scan_pydantic_ai_harness", SCANNER_PATH)
assert spec and spec.loader
scanner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scanner)


class TestScanPydanticAIHarness(unittest.TestCase):
    def test_detects_anti_patterns_and_positive_primitives(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app.py").write_text(
                "from pydantic_ai import Agent\n"
                "from pydantic_ai.capabilities import Capability, Thinking\n"
                "from pydantic_ai_harness import CodeMode\n"
                'PROMPT = """' + "Analyze the input carefully. " * 15 + 'IMPORTANT: NEVER guess."""\n'
                "cap = Capability(id='billing', defer_loading=True)\n"
                "named = Agent('openai:gpt-5.4', name='main', capabilities=[Thinking(effort='low'), CodeMode(), cap])\n"
                "unnamed = Agent('openai:gpt-5.4', history_processors=[])\n"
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

            report = scanner.scan_repository(root, min_prompt_chars=200)
            self.assertEqual(report["python_files_scanned"], 1)
            self.assertEqual(len(report["unnamed_agents"]), 1)
            self.assertEqual(report["prompt_constants"][0]["boosters"], 2)
            self.assertEqual(report["anti_pattern_totals"]["deprecated_history_processors"], 1)
            self.assertEqual(report["anti_pattern_totals"]["tool_definitions"], 1)
            self.assertEqual(report["positive_primitive_totals"]["deferred_capabilities"], 1)
            self.assertEqual(report["positive_primitive_totals"]["code_mode"], 1)
            self.assertEqual(report["positive_primitive_totals"]["native_thinking_capability"], 1)
            self.assertEqual(report["positive_primitive_totals"]["env_report_tool"], 1)
            self.assertEqual(report["positive_primitive_totals"]["test_model_usage"], 1)

            md = scanner.format_markdown(report)
            self.assertIn("Unnamed `Agent(...)` calls", md)
            self.assertIn("Positive Pydantic AI primitives", md)

    def test_skill_frontmatter_and_files_exist(self) -> None:
        skill_dir = REPO_ROOT / "skills" / "unhobble-pydantic-ai"
        skill_md = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(skill_md.startswith("---\n"))
        self.assertIn("name: unhobble-pydantic-ai", skill_md)
        self.assertIn("license: Apache-2.0", skill_md)
        for rel in ("REMEDIATION-RECIPES.md", "scripts/scan_pydantic_ai_harness.py"):
            self.assertTrue((skill_dir / rel).is_file(), f"Missing {rel}")


if __name__ == "__main__":
    unittest.main()
