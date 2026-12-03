"""import_problems 的单元测试：只测解析与渲染，不写文件。"""

from __future__ import annotations

import sys
import unittest
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "skills" / "leetcode-coach" / "scripts"))

import import_problems  # noqa: E402


class ParseEntryTest(unittest.TestCase):
    def test_bare_url(self):
        entry = import_problems.parse_entry("https://leetcode.cn/problems/two-sum/")
        self.assertEqual(entry["id"], "two-sum")
        self.assertEqual(entry["title"], "two-sum")
        self.assertEqual(entry["url"], "https://leetcode.cn/problems/two-sum/")
        self.assertIsNone(entry["difficulty"])

    def test_numbered_title_and_difficulty(self):
        line = "1. 两数之和 https://leetcode.cn/problems/two-sum/ 简单"
        entry = import_problems.parse_entry(line)
        self.assertEqual(entry["id"], "two-sum")
        self.assertEqual(entry["title"], "两数之和")
        self.assertEqual(entry["difficulty"], "easy")

    def test_markdown_table_row(self):
        line = "| 42 | [接雨水](https://leetcode.cn/problems/trapping-rain-water/) | 困难 |"
        entry = import_problems.parse_entry(line)
        self.assertEqual(entry["id"], "trapping-rain-water")
        self.assertEqual(entry["title"], "接雨水")
        self.assertEqual(entry["difficulty"], "hard")

    def test_bare_slug_line(self):
        entry = import_problems.parse_entry("two-sum")
        self.assertEqual(entry["id"], "two-sum")
        self.assertEqual(entry["title"], "two-sum")

    def test_invalid_line(self):
        self.assertIsNone(import_problems.parse_entry("今天先刷三道题"))
        self.assertIsNone(import_problems.parse_entry("# 注释"))


class RenderNoteTest(unittest.TestCase):
    def test_frontmatter_and_sections(self):
        entry = {
            "id": "two-sum",
            "title": "两数之和",
            "difficulty": "easy",
            "url": "https://leetcode.cn/problems/two-sum/",
        }
        text = import_problems.render_note(entry, date(2026, 12, 3), date(2026, 12, 3))
        self.assertTrue(text.startswith("---\n"))
        self.assertIn('title: "两数之和"', text)
        self.assertIn("difficulty: easy", text)
        self.assertIn("url: https://leetcode.cn/problems/two-sum/", text)
        self.assertIn("next_review: 2026-12-03", text)
        self.assertIn("created: 2026-12-03", text)
        self.assertIn("## 题目链接", text)
        self.assertIn("## 卡点", text)

    def test_unknown_title_falls_back_to_slug(self):
        entry = {"id": "two-sum", "title": "two-sum", "difficulty": None, "url": ""}
        text = import_problems.render_note(entry, date(2026, 12, 3), date(2026, 12, 3))
        self.assertIn('title: "two-sum"', text)
        self.assertNotIn("## 题目链接", text)


if __name__ == "__main__":
    unittest.main()
