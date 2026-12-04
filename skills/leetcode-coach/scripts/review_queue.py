#!/usr/bin/env python3
"""LeetCode 复盘笔记的复习队列：查询到期题目、评分落盘、查看统计。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "_shared"))
import notekit  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="LeetCode 复习队列")
    parser.add_argument("--root", help="notes 目录（默认 ./notes 或 $INTERVIEW_NOTES_ROOT）")
    parser.add_argument("--today", help="以指定日期为准，格式 YYYY-MM-DD（用于测试）")
    sub = parser.add_subparsers(dest="command", required=True)

    list_parser = sub.add_parser("list", help="列出到期题目")
    list_parser.add_argument("--limit", type=int, default=5, help="最多显示几道，默认 5")
    list_parser.add_argument("--json", action="store_true", help="输出 JSON")

    complete_parser = sub.add_parser("complete", help="记录一次复习评分")
    complete_parser.add_argument("--id", required=True, help="题目 id（frontmatter 中的 id）")
    complete_parser.add_argument("--score", type=int, required=True, choices=range(0, 6), help="回忆评分 0-5")

    sub.add_parser("stats", help="查看复习统计")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    notes_root = notekit.resolve_root(args.root)
    today = notekit.today_from(args.today)

    if args.command == "list":
        notes = notekit.due_notes(notes_root, "problem", today)[: args.limit]
        rows = [
            {
                "id": note.meta.get("id", ""),
                "title": note.meta.get("title", ""),
                "next_review": note.meta.get("next_review", ""),
                "stage": note.meta.get("stage", "0"),
                "lapses": note.meta.get("lapses", "0"),
            }
            for note in notes
        ]
        if args.json:
            print(json.dumps(rows, ensure_ascii=False, indent=2))
            return 0
        if not rows:
            print("今天没有到期的题目。")
            return 0
        print(f"到期题目：{len(rows)} 道（按逾期时间排序）\n")
        id_width = max(26, max(len(row["id"]) for row in rows) + 1)
        print(f"{'#':<3}{'到期':<12}{'id':<{id_width}}{'stage':<7}{'lapses':<7}标题")
        for index, row in enumerate(rows, 1):
            print(
                f"{index:<3}{row['next_review']:<12}{row['id']:<{id_width}}"
                f"{row['stage']:<7}{row['lapses']:<7}{row['title']}"
            )
        print("\n一次只复习 1 题；评分后运行：")
        print("  python scripts/review_queue.py complete --id <id> --score <0-5>")
        return 0

    if args.command == "complete":
        note = notekit.find_note(notes_root, args.id, "problem")
        before, after = notekit.apply_review(note.path, args.score, today)
        print(f"已更新 {args.id}")
        print(f"  stage {before.get('stage', '0')} -> {after['stage']}；lapses {before.get('lapses', '0')} -> {after['lapses']}")
        print(f"  本次评分 {args.score}；下次复习 {after['next_review']}（{after['interval_days']} 天）")
        return 0

    # stats
    notes = notekit.iter_notes(notes_root, "problem")
    due = notekit.due_notes(notes_root, "problem", today)
    by_stage = {}
    for note in notes:
        stage = str(note.meta.get("stage", "0"))
        by_stage[stage] = by_stage.get(stage, 0) + 1
    print(f"题目总数：{len(notes)}；今天到期：{len(due)}")
    print("stage 分布：" + "  ".join(f"{key}:{by_stage[key]}" for key in sorted(by_stage)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
