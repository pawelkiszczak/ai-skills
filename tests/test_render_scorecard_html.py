import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
RENDERER_PATH = (
    REPO_ROOT / "skills" / "unhobble-harness" / "scripts" / "render_scorecard_html.py"
)

spec = importlib.util.spec_from_file_location("render_scorecard_html", RENDERER_PATH)
assert spec and spec.loader
renderer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(renderer)


class TestRenderScorecardHtml(unittest.TestCase):
    def test_renders_example_and_applies_bottleneck_cap(self) -> None:
        html_out = renderer.render_html(renderer.EXAMPLE_SCHEMA)
        self.assertIn("<!DOCTYPE html>", html_out)
        self.assertIn("Support Agent", html_out)
        # EXAMPLE_SCHEMA has avg ~6.5 and min 3.5 (<4.0), so bottleneck cap applies
        self.assertIn("Hobbled (Bottleneck Cap)", html_out)
        self.assertIn("radar-svg", html_out)
        self.assertIn("What-If Roadmap Simulator", html_out)

    def test_escapes_script_breakout_and_html_entities(self) -> None:
        payload = {
            "title": "Audit <script>alert(1)</script>",
            "date": "2026-12-09",
            "apps": [
                {
                    "id": "xss-app",
                    "name": "<b>BadApp</b></script>",
                    "scores": {
                        "verification": 9.0,
                        "effort": 9.0,
                        "process": 9.0,
                        "tools": 9.0,
                        "multi_agent": 9.0,
                        "budgets": 9.0,
                        "feedback": 9.0,
                    },
                }
            ],
        }
        html_out = renderer.render_html(payload)
        self.assertNotIn("<script>alert(1)</script>", html_out)
        self.assertNotIn("<b>BadApp</b></script>", html_out)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html_out)
        self.assertIn("<\\/script>", html_out)

    def test_cli_schema_and_file_output(self) -> None:
        schema_proc = subprocess.run(
            [sys.executable, str(RENDERER_PATH), "--schema"],
            check=True,
            capture_output=True,
            text=True,
        )
        schema_data = json.loads(schema_proc.stdout)
        self.assertIn("apps", schema_data)

        with tempfile.TemporaryDirectory() as tmp:
            in_json = Path(tmp) / "audit.json"
            out_html = Path(tmp) / "scorecard.html"
            in_json.write_text(json.dumps(schema_data), encoding="utf-8")
            subprocess.run(
                [sys.executable, str(RENDERER_PATH), str(in_json), "--output", str(out_html)],
                check=True,
                capture_output=True,
                text=True,
            )
            content = out_html.read_text(encoding="utf-8")
            self.assertIn("<!DOCTYPE html>", content)
            self.assertIn("Support Agent", content)


if __name__ == "__main__":
    unittest.main()
