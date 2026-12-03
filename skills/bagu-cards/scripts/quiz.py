#!/usr/bin/env python3
"""八股卡片的抽卡与复习队列：按到期时间抽取卡片、评分落盘、查看统计。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "_shared"))
import notekit  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="八股卡片自测")
    parser.add_argument("--root", help="notes 目录（默认 ./notes 或 $INTERVIEW_NOTES_ROOT）")
    parser.add_argument("--today", help="以指定日期为准，格式 YYYY-MM-DD（用于测试）")
    sub = parser.add_subparsers(dest="command", required=True)

    list_parser = sub.add_parser("list", help="列出到期卡片")
    list_parser.add_argument("--limit", type=int, default=5)
    list_parser.add_argument("--topic", help="只取某个 topic")
    list_parser.add_argument("--json", action="store_true")

    complete_parser = sub.add_parser("complete", help="记录一次卡片评分")
    complete_parser.add_argument("--id", required=True)
    complete_parser.add_argument("--score", type=int, required=True, choices=range(0, 6))

    sub.add_parser("stats", help="查看卡片统计")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    notes_root = notekit.resolve_root(args.root)
    today = notekit.today_from(args.today)

    if args.command == "list":
        notes = notekit.due_notes(notes_root, "card", today)
        if args.topic:
            notes = [note for note in notes if note.meta.get("topic") == args.topic]
        notes = notes[: args.limit]
        rows = [
            {
                "id": note.meta.get("id", ""),
                "topic": note.meta.get("topic", ""),
                "question": first_question(note.body),
                "next_review": note.meta.get("next_review", ""),
                "stage": note.meta.get("stage", "0"),
            }
            for note in notes
        ]
        if args.json:
            print(json.dumps(rows, ensure_ascii=False, indent=2))
            return 0
        if not rows:
            print("今天没有到期的卡片。")
            return 0
        print(f"到期卡片：{len(rows)} 张（一次只问一张）\n")
        for index, row in enumerate(rows, 1):
            print(f"{index}. [{row['topic']}] {row['id']}（stage {row['stage']}，到期 {row['next_review']}）")
            print(f"   问题：{row['question']}")
        print("\n评分后运行：")
        print("  python scripts/quiz.py complete --id <id> --score <0-5>")
        return 0

    if args.command == "complete":
        note = notekit.find_note(notes_root, args.id, "card")
        before, after = notekit.apply_review(note.path, args.score, today)
        print(f"已更新 {args.id}")
        print(f"  stage {before.get('stage', '0')} -> {after['stage']}；lapses {before.get('lapses', '0')} -> {after['lapses']}")
        print(f"  本次评分 {args.score}；下次复习 {after['next_review']}（{after['interval_days']} 天）")
        return 0

    notes = notekit.iter_notes(notes_root, "card")
    due = notekit.due_notes(notes_root, "card", today)
    by_topic = {}
    for note in notes:
        topic = note.meta.get("topic", "other")
        by_topic[topic] = by_topic.get(topic, 0) + 1
    print(f"卡片总数：{len(notes)}；今天到期：{len(due)}")
    print("topic 分布：" + "  ".join(f"{key}:{by_topic[key]}" for key in sorted(by_topic)))
    return 0


def first_question(body: str) -> str:
    """从卡片正文的「## 问题」一节取第一句，用于列表展示。"""
    lines = body.splitlines()
    in_question = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("## 问题"):
            in_question = True
            continue
        if in_question:
            if stripped.startswith("#"):
                break
            if stripped:
                return stripped[:80]
    return "(未找到问题小节)"


if __name__ == "__main__":
    raise SystemExit(main())
