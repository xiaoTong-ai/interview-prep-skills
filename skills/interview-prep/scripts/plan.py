#!/usr/bin/env python3
"""生成今日训练计划：到期题目/卡片、逾期项、薄弱领域，按分钟分配。"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "_shared"))
import notekit  # noqa: E402


def top_gaps(root: Path, limit: int = 3) -> list:
    """从 gaps.md 统计高频领域；文件不存在时返回空列表。"""
    path = root / "gaps.md"
    if not path.is_file():
        return []
    domains = Counter()
    for line in path.read_text(encoding="utf-8").splitlines()[-300:]:
        stripped = line.strip()
        if not stripped.startswith("- ["):
            continue
        parts = stripped.split("|")
        if len(parts) < 2:
            continue
        domain = parts[0].split("]", 1)[-1].strip()
        if domain:
            domains[domain] += 1
    return domains.most_common(limit)


def main() -> int:
    parser = argparse.ArgumentParser(description="生成今日面试训练计划")
    parser.add_argument("--root", help="notes 目录（默认 ./notes 或 $INTERVIEW_NOTES_ROOT）")
    parser.add_argument("--today", help="以指定日期为准，格式 YYYY-MM-DD")
    parser.add_argument("--minutes", type=int, default=90, help="可用训练分钟数，默认 90")
    args = parser.parse_args()

    root = notekit.resolve_root(args.root)
    today = notekit.today_from(args.today)

    problems = notekit.due_notes(root, "problem", today)
    cards = notekit.due_notes(root, "card", today)
    gaps = top_gaps(root)

    algorithm_minutes = max(25, round(args.minutes * 0.55))
    card_minutes = max(15, args.minutes - algorithm_minutes - 10)
    review_minutes = args.minutes - algorithm_minutes - card_minutes
    problem_count = max(1, min(len(problems), algorithm_minutes // 25))
    card_count = max(1, min(len(cards), card_minutes // 3))

    print(f"训练计划 · {today.isoformat()} · 共 {args.minutes} 分钟")
    print("=" * 46)
    print(f"到期：题目 {len(problems)} 道，卡片 {len(cards)} 张")
    if problems:
        print("\n逾期最久的题目：")
        for note in problems[:3]:
            print(f"  - {note.meta.get('id', '?')}（{note.meta.get('title', '')}，到期 {note.meta.get('next_review', '?')}）")
    if cards:
        print("\n到期卡片：")
        for note in cards[:3]:
            print(f"  - [{note.meta.get('topic', '?')}] {note.meta.get('id', '?')}（到期 {note.meta.get('next_review', '?')}）")
    if gaps:
        print("\n高频薄弱领域：")
        for domain, count in gaps:
            print(f"  - {domain}（{count} 次）")

    print("\n建议分配：")
    step = 1
    if problems:
        print(f"  {step}. 算法复盘：{problem_count} 题 / {algorithm_minutes} 分钟（先做逾期最久的）")
        step += 1
    if cards:
        print(f"  {step}. 八股自测：{card_count} 张 / {card_minutes} 分钟（一张一评分）")
        step += 1
    print(f"  {step}. 薄弱点回顾：{review_minutes} 分钟（按 gaps.md 的领域顺序）")
    if not problems and not cards:
        print("  今天没有到期项：建议做 1 道新题并复盘，或补一次项目拷打。")

    print("\n下一步：加载对应子技能开始执行。")
    if problems:
        print("  - 题目：加载 leetcode-coach")
    if cards:
        print("  - 卡片：加载 bagu-cards")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
