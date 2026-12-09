import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = REPO_ROOT / "skills" / "idea-to-agent"


class TestIdeaToAgentSkill(unittest.TestCase):
    def test_frontmatter_and_all_markdown_links_valid(self) -> None:
        skill_md = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(skill_md.startswith("---\n"))
        for required in (
            "name: idea-to-agent",
            "description:",
            "license: Apache-2.0",
            "compatibility:",
        ):
            self.assertIn(required, skill_md)

        for rel in (
            "CHECKLISTS.md",
            "templates/ard.md",
            "templates/acceptance-criteria.md",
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

    def test_no_all_caps_boosters_in_skill_body(self) -> None:
        skill_md = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        booster_re = re.compile(r"\b(IMPORTANT|CRITICAL|MUST|NEVER|ALWAYS|STRICTLY|MANDATORY|DO NOT)\b")
        self.assertEqual(booster_re.findall(skill_md), [])


if __name__ == "__main__":
    unittest.main()
