"""notekit 的单元测试：调度与 frontmatter 读写，不依赖网络、外部模型与可写的临时目录。"""

from __future__ import annotations

import sys
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "shared" / "scripts"))

import notekit  # noqa: E402

FIXTURES = REPO / "tests" / "fixtures" / "notes"

NOTE_TEMPLATE = """---
type: problem
id: test-problem
title: 测试题
stage: 0
lapses: 0
next_review: 2026-12-01
created: 2026-11-30
---

## 我的思路

这段用户手写的内容必须保留。
"""


class FrontmatterTest(unittest.TestCase):
    def test_split_and_parse(self):
        frontmatter, body = notekit.split_frontmatter(NOTE_TEMPLATE)
        meta = notekit.parse_meta(frontmatter)
        self.assertEqual(meta["id"], "test-problem")
        self.assertEqual(meta["stage"], "0")
        self.assertIn("用户手写的内容", body)

    def test_update_frontmatter_text_preserves_body_and_other_keys(self):
        updated = notekit.update_frontmatter_text(
            NOTE_TEMPLATE, {"stage": 2, "next_review": "2026-12-08", "new_key": "x"}
        )
        frontmatter, body = notekit.split_frontmatter(updated)
        note = notekit.Note(Path("memory.md"), notekit.parse_meta(frontmatter), body)
        self.assertEqual(note.meta["stage"], "2")
        self.assertEqual(note.meta["next_review"], "2026-12-08")
        self.assertEqual(note.meta["new_key"], "x")
        self.assertEqual(note.meta["id"], "test-problem")
        self.assertIn("用户手写的内容", updated)

    def test_missing_frontmatter_raises(self):
        with self.assertRaises(ValueError):
            notekit.split_frontmatter("# 没有 frontmatter\n")


class ScheduleTest(unittest.TestCase):
    def test_pass_advances(self):
        result = notekit.schedule(5, stage=0, lapses=0, today=date(2026, 12, 1))
        self.assertEqual(result["stage"], 1)
        self.assertEqual(result["interval_days"], 3)
        self.assertEqual(result["next_review"], "2026-12-04")

    def test_bare_pass_keeps_stage(self):
        result = notekit.schedule(3, stage=2, lapses=0, today=date(2026, 12, 1))
        self.assertEqual(result["stage"], 2)
        self.assertEqual(result["interval_days"], 7)

    def test_soft_fail_steps_back(self):
        result = notekit.schedule(2, stage=3, lapses=1, today=date(2026, 12, 1))
        self.assertEqual(result["stage"], 2)
        self.assertEqual(result["lapses"], 2)
        self.assertEqual(result["interval_days"], 3)

    def test_hard_fail_resets(self):
        result = notekit.schedule(1, stage=4, lapses=2, today=date(2026, 12, 1))
        self.assertEqual(result["stage"], 0)
        self.assertEqual(result["lapses"], 3)
        self.assertEqual(result["interval_days"], 1)

    def test_stage_capped(self):
        result = notekit.schedule(5, stage=notekit.MAX_STAGE, lapses=0, today=date(2026, 12, 1))
        self.assertEqual(result["stage"], notekit.MAX_STAGE)
        self.assertEqual(result["interval_days"], 60)


class NotesTest(unittest.TestCase):
    def test_iter_notes_skips_malformed(self):
        notes = notekit.iter_notes(FIXTURES, "problem")
        self.assertEqual({note.meta["id"] for note in notes}, {"fixture-a", "fixture-b"})

    def test_due_sorted_by_overdue(self):
        due = notekit.due_notes(FIXTURES, "problem", date(2026, 12, 10))
        self.assertEqual([note.meta["id"] for note in due], ["fixture-a", "fixture-b"])

    def test_due_filters_by_kind(self):
        cards = notekit.due_notes(FIXTURES, "card", date(2026, 12, 10))
        self.assertEqual([note.meta["id"] for note in cards], ["fixture-card"])

    def test_find_note(self):
        note = notekit.find_note(FIXTURES, "fixture-b", "problem")
        self.assertEqual(Path(note.path).name, "fixture-b.md")

    def test_find_note_missing_exits(self):
        with self.assertRaises(SystemExit):
            notekit.find_note(FIXTURES, "no-such-id", "problem")

    def test_apply_review_composes_schedule_and_meta_update(self):
        note = notekit.Note(
            Path("fixture-b.md"), {"id": "fixture-b", "stage": "2", "lapses": "1"}, ""
        )
        with mock.patch.object(notekit, "read_note", return_value=note), mock.patch.object(
            notekit, "update_meta"
        ) as update_meta:
            before, after = notekit.apply_review(Path("fixture-b.md"), 5, date(2026, 12, 1))
        self.assertEqual(before["stage"], "2")
        self.assertEqual(after["stage"], 3)
        self.assertEqual(after["interval_days"], 14)
        self.assertEqual(after["next_review"], "2026-12-15")
        update_meta.assert_called_once()
        _, updates = update_meta.call_args.args
        self.assertEqual(updates["stage"], 3)
        self.assertEqual(updates["last_score"], 5)
        self.assertEqual(updates["last_review"], "2026-12-01")


if __name__ == "__main__":
    unittest.main()
