import base64
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = REPO_ROOT / "skills" / "unslop-ui"
RENDERER_PATH = SKILL_DIR / "scripts" / "render_before_after_html.py"

spec = importlib.util.spec_from_file_location("render_before_after_html", RENDERER_PATH)
assert spec and spec.loader
renderer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(renderer)

_TINY_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
)


class TestUnslopUiSkill(unittest.TestCase):
    def test_frontmatter_links_and_six_passes_present(self) -> None:
        skill_md = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(skill_md.startswith("---\n"))
        for required in (
            "name: unslop-ui",
            "description:",
            "license: Apache-2.0",
            "compatibility:",
            "### Step 0a: Confirm target, passes, and output mode",
            "**What to unslop**",
            "**Which passes to take**",
            "**How to apply & show the results**",
            "## 1. Visual hierarchy",
            "## 2. Icons, not emojis",
            "## 3. Color usage",
            "## 4. 8-point spacing",
            "## 5. Type scale",
            "## 6. Liquid Glass",
            "44×44px",
            "60-30-10",
            "`8`, `16`, `24`, `32`, `48`",
            "4.5:1",
        ):
            self.assertIn(required, skill_md)

        for rel in (
            "RECIPES.md",
            "scripts/render_before_after_html.py",
        ):
            self.assertTrue((SKILL_DIR / rel).is_file(), f"Missing {rel}")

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

    def test_no_all_caps_boosters_in_skill_docs(self) -> None:
        booster_re = re.compile(
            r"\b(IMPORTANT|CRITICAL|MUST|NEVER|ALWAYS|STRICTLY|MANDATORY|DO NOT)\b"
        )
        for md_file in SKILL_DIR.rglob("*.md"):
            text = md_file.read_text(encoding="utf-8")
            self.assertEqual(
                booster_re.findall(text),
                [],
                f"Found ALL-CAPS boosters in {md_file.name}",
            )

    def test_renders_example_schema_with_all_modes_and_passes(self) -> None:
        html_out = renderer.render_html(renderer.EXAMPLE_SCHEMA)
        self.assertIn("<!DOCTYPE html>", html_out)
        self.assertIn('data-mode="split"', html_out)
        self.assertIn('data-set-mode="side"', html_out)
        self.assertIn('data-set-mode="flip"', html_out)
        self.assertIn("glass-toolbar", html_out)
        self.assertIn("prefers-reduced-transparency: reduce", html_out)
        self.assertIn('sandbox=""', html_out)
        for _, label in renderer.PASS_DEFINITIONS:
            self.assertIn(label, html_out)

    def test_inlines_local_images_and_supports_multiple_screens(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            before_png = tmp_path / "before.png"
            after_png = tmp_path / "after.png"
            before_png.write_bytes(_TINY_PNG)
            after_png.write_bytes(_TINY_PNG)

            payload = {
                "title": "Two Screen Comparison",
                "screens": [
                    {
                        "id": "s1",
                        "name": "Home",
                        "before_image": "before.png",
                        "after_image": "after.png",
                    },
                    {
                        "id": "s2",
                        "name": "Settings",
                        "before_html": "<p>Old</p>",
                        "after_html": "<p>New</p>",
                    },
                ],
            }
            html_out = renderer.render_html(payload, base_dir=tmp_path)
            self.assertIn("data:image/png;base64,", html_out)
            self.assertIn('role="tablist"', html_out)
            self.assertIn('data-screen-tab="0"', html_out)
            self.assertIn('data-screen-tab="1"', html_out)

    def test_blocks_unsafe_uris_and_escapes_html(self) -> None:
        with self.assertRaises(ValueError):
            renderer.render_html(
                {
                    "screens": [
                        {
                            "name": "Bad",
                            "before_image": "javascript:alert(1)",
                        }
                    ]
                }
            )

        html_out = renderer.render_html(
            {
                "title": "Test <script>alert(1)</script>",
                "screens": [
                    {
                        "name": "<b>Injected</b>",
                        "before_html": "<script>alert(2)</script>",
                        "after_html": "<p>Clean</p>",
                        "passes": {
                            "hierarchy": {
                                "before": "<img src=x onerror=alert(3)>",
                                "after": "1 CTA",
                            }
                        },
                    }
                ],
            }
        )
        self.assertNotIn("<script>alert(1)</script>", html_out)
        self.assertNotIn("<img src=x onerror=alert(3)>", html_out)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html_out)
        self.assertIn("&lt;img src=x onerror=alert(3)&gt;", html_out)

    def test_cli_schema_and_file_output(self) -> None:
        schema_proc = subprocess.run(
            [sys.executable, str(RENDERER_PATH), "--schema"],
            check=True,
            capture_output=True,
            text=True,
        )
        schema_data = json.loads(schema_proc.stdout)
        self.assertIn("screens", schema_data)

        with tempfile.TemporaryDirectory() as tmp:
            in_json = Path(tmp) / "comparison.json"
            out_html = Path(tmp) / "comparison.html"
            in_json.write_text(json.dumps(schema_data), encoding="utf-8")
            subprocess.run(
                [sys.executable, str(RENDERER_PATH), str(in_json), "--output", str(out_html)],
                check=True,
                capture_output=True,
                text=True,
            )
            content = out_html.read_text(encoding="utf-8")
            self.assertIn("<!DOCTYPE html>", content)
            self.assertIn("Contractor Payout Screen", content)


    def test_selected_passes_subset_and_default_mode(self) -> None:
        html_out = renderer.render_html(
            {
                "title": "Subset Run",
                "default_mode": "side",
                "selected_passes": ["hierarchy", "spacing"],
                "screens": [
                    {
                        "name": "Checkout",
                        "before_html": "<p>Before</p>",
                        "after_html": "<p>After</p>",
                        "passes": {
                            "hierarchy": {"before": "3 CTAs", "after": "1 CTA"},
                            "spacing": {"before": "9 off-grid", "after": "0 off-grid"},
                        },
                    }
                ],
            }
        )
        self.assertIn('data-mode="side"', html_out)
        self.assertIn('data-set-mode="side" aria-pressed="true"', html_out)
        self.assertIn("2-pass refactor summary", html_out)
        self.assertIn("1. Visual hierarchy", html_out)
        self.assertIn("4. 8-point spacing", html_out)
        self.assertNotIn("6. Liquid Glass", html_out)

        with self.assertRaises(ValueError):
            renderer.render_html(
                {
                    "selected_passes": ["unknown_pass"],
                    "screens": [{"name": "Bad"}],
                }
            )


if __name__ == "__main__":
    unittest.main()
