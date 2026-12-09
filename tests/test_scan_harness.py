import importlib.util
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCANNER_PATH = REPO_ROOT / "skills" / "unhobble-harness" / "scripts" / "scan_harness.py"

spec = importlib.util.spec_from_file_location("scan_harness", SCANNER_PATH)
assert spec and spec.loader
scan_harness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scan_harness)


class TestScanHarness(unittest.TestCase):
    def test_detects_prompt_boosters_tools_and_report_issue(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "AGENTS.md").write_text("# Agents\nALWAYS check tests.\n", encoding="utf-8")
            (root / "agent.py").write_text(
                'SYSTEM_PROMPT = """'
                + "You are a helpful agent. " * 20
                + "IMPORTANT: NEVER skip verification. MUST ALWAYS double-check."
                + '"""\n'
                + "max_tokens = 2048\n"
                + "reasoning_effort = 'low'\n"
                + "@agent.tool\n"
                + "def lookup(x): return x\n"
                + "def report_issue(msg): return msg\n",
                encoding="utf-8",
            )

            report = scan_harness.scan_repository(root, min_prompt_chars=200)
            self.assertEqual(report["python_files_scanned"], 1)
            self.assertEqual(len(report["prompt_constants"]), 1)
            prompt = report["prompt_constants"][0]
            self.assertEqual(prompt["symbol"], "SYSTEM_PROMPT")
            self.assertEqual(prompt["boosters"], 4)
            self.assertEqual(report["signal_totals"]["tool_definitions"], 1)
            self.assertEqual(report["signal_totals"]["limits_and_timeouts"], 1)
            self.assertEqual(report["signal_totals"]["reasoning_and_effort"], 1)
            self.assertEqual(report["signal_totals"]["env_report_tool"], 1)
            self.assertEqual(len(report["agent_and_skill_docs"]), 1)

            md = scan_harness.format_markdown(report)
            self.assertIn("SYSTEM_PROMPT", md)
            self.assertIn("AGENTS.md", md)

    def test_skill_frontmatter_and_links_exist(self) -> None:
        skill_dir = REPO_ROOT / "skills" / "unhobble-harness"
        skill_md = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(skill_md.startswith("---\n"))
        self.assertIn("name: unhobble-harness", skill_md)
        self.assertIn("description:", skill_md)
        for rel in ("ANTI-PATTERNS.md", "RUBRIC.md", "templates/audit-report.md", "scripts/scan_harness.py"):
            self.assertTrue((skill_dir / rel).is_file(), f"Missing {rel}")


if __name__ == "__main__":
    unittest.main()
