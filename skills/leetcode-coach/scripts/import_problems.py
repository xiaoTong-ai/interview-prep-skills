#!/usr/bin/env python3
"""把 LeetCode 题目链接批量导入为复盘笔记骨架。

支持来源：
  1) 文件：每行一个链接（也支持整段复制粘贴的文本、Markdown 表格行）；
  2) stdin：`cat links.txt | python import_problems.py -`；
  3) --text："链接或裸 slug"。

只解析链接里的 slug，不联网、不抓取题面；标题缺失时先用 slug 占位。
已存在的同 id 笔记会被跳过，不会覆盖用户内容。
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "_shared"))
import notekit  # noqa: E402

URL_RE = re.compile(r"https?://(?:www\.)?leetcode(?:\.cn|\.com)/problems/([a-z0-9-]+)/?", re.IGNORECASE)
MD_LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")
BARE_SLUG_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")

DIFFICULTY_MAP = {
    "简单": "easy",
    "中等": "medium",
    "困难": "hard",
    "easy": "easy",
    "medium": "medium",
    "hard": "hard",
}


def parse_entry(line: str):
    """解析一行文本，返回 {id,title,difficulty,url}；无法识别时返回 None。"""
    raw = line.strip().lstrip("\ufeff")
    if not raw or raw.startswith("#") or raw.startswith("//"):
        return None

    match = URL_RE.search(raw)
    if match:
        slug = match.group(1).lower()
        url = match.group(0)
    else:
        bare = BARE_SLUG_RE.fullmatch(raw.strip("`* "))
        if not bare:
            return None
        slug = bare.group(0)
        url = ""

    difficulty = None
    for token, level in DIFFICULTY_MAP.items():
        if token.isascii():
            found = re.search(rf"\b{re.escape(token)}\b", raw, re.IGNORECASE) is not None
        else:
            found = token in raw
        if found:
            difficulty = level
            break

    text = MD_LINK_RE.sub(lambda m: m.group(1), raw)
    if url:
        text = text.replace(url, " ")
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"[\[\]|`*>_]", " ", text)
    text = re.sub(r"^\s*\d+\s*[\.、)．:：]?\s*", " ", text)
    for token in DIFFICULTY_MAP:
        if token.isascii():
            text = re.sub(rf"\b{re.escape(token)}\b", " ", text, flags=re.IGNORECASE)
        else:
            text = text.replace(token, " ")
    text = re.sub(r"\s+", " ", text).strip(" -—–:：|")
    title = text or slug

    return {"id": slug, "title": title, "difficulty": difficulty, "url": url}


def yaml_quote(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def render_note(entry: dict, created: date, next_review: date) -> str:
    """生成一条复盘笔记的 Markdown 文本。"""
    lines = [
        "---",
        "type: problem",
        f"id: {entry['id']}",
        f"title: {yaml_quote(entry['title'])}",
    ]
    if entry.get("difficulty"):
        lines.append(f"difficulty: {entry['difficulty']}")
    if entry.get("url"):
        lines.append(f"url: {entry['url']}")
    lines += [
        "stage: 0",
        "lapses: 0",
        "last_score:",
        "last_review:",
        f"next_review: {next_review.isoformat()}",
        f"created: {created.isoformat()}",
        "---",
        "",
    ]
    if entry.get("url"):
        lines += ["## 题目链接", "", entry["url"], ""]
    lines += [
        "## 我的思路",
        "",
        "（做题时先写自己的思路，复盘时对照修正）",
        "",
        "## 卡点",
        "",
        "（没识别出题型 / 想到了但写不出 / 边界出错 / 复杂度不达标）",
        "",
        "## 正确思路",
        "",
        "（关键观察、不变量、为什么成立）",
        "",
        "## 复杂度",
        "",
        "时间 O(?) / 空间 O(?)",
        "",
        "## 边界用例",
        "",
        "- ",
        "",
        "## 可复用模板",
        "",
        "```text",
        "",
        "```",
        "",
        "## 相似题",
        "",
        "- ",
        "",
    ]
    return "\n".join(lines)


def collect_lines(files, text: str) -> list:
    lines = []
    for path in files:
        if path == "-":
            lines.extend(sys.stdin.read().splitlines())
        else:
            file_path = Path(path)
            if not file_path.is_file():
                raise SystemExit(f"找不到链接文件：{path}")
            lines.extend(file_path.read_text(encoding="utf-8").splitlines())
    if text:
        lines.extend(text.splitlines())
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(description="批量导入 LeetCode 链接为复盘笔记")
    parser.add_argument("files", nargs="*", help="链接文件；用 - 表示 stdin")
    parser.add_argument("--root", help="notes 目录（默认 ./notes 或 $INTERVIEW_NOTES_ROOT）")
    parser.add_argument("--text", help="直接传入链接或文本，可多行")
    parser.add_argument("--next-review", help="首次复习日期 YYYY-MM-DD（默认今天）")
    parser.add_argument("--spread", type=int, default=0, help="把首次复习分散到 N 天（例如 7）")
    parser.add_argument("--today", help="以指定日期为准（测试用）")
    parser.add_argument("--dry-run", action="store_true", help="只预览，不写文件")
    args = parser.parse_args()

    today = notekit.today_from(args.today)
    explicit_review = notekit.parse_date(args.next_review) if args.next_review else None
    if args.next_review and explicit_review is None:
        raise SystemExit("--next-review 需要 YYYY-MM-DD 格式")
    if args.spread < 0:
        raise SystemExit("--spread 不能为负数")

    root = Path(args.root or os.environ.get("INTERVIEW_NOTES_ROOT") or Path.cwd() / "notes").expanduser()
    problems_dir = root / "problems"
    if not args.dry_run:
        problems_dir.mkdir(parents=True, exist_ok=True)

    lines = collect_lines(args.files, args.text or "")
    if not lines:
        raise SystemExit("没有输入：请提供文件、stdin 或 --text")

    entries, invalid, duplicates = [], [], []
    seen = set()
    for index, line in enumerate(lines, 1):
        if not line.strip():
            continue
        entry = parse_entry(line)
        if entry is None:
            invalid.append((index, line.strip()[:80]))
            continue
        if entry["id"] in seen:
            duplicates.append(entry["id"])
            continue
        seen.add(entry["id"])
        entries.append(entry)

    created, skipped = [], []
    for index, entry in enumerate(entries):
        if args.spread > 0:
            review_date = today + timedelta(days=index % args.spread)
        else:
            review_date = explicit_review or today
        target = problems_dir / f"{entry['id']}.md"
        if target.exists():
            skipped.append(entry["id"])
            continue
        if not args.dry_run:
            target.write_text(render_note(entry, today, review_date), encoding="utf-8", newline="\n")
        created.append(entry["id"])

    verb = "将创建" if args.dry_run else "已创建"
    print(f"{verb} {len(created)} 条笔记；跳过已存在 {len(skipped)} 条；无效行 {len(invalid)} 条；重复 {len(duplicates)} 条")
    if created:
        print("  " + "、".join(created[:10]) + ("…" if len(created) > 10 else ""))
    if skipped:
        print("  已跳过：" + "、".join(skipped[:10]) + ("…" if len(skipped) > 10 else ""))
    if invalid:
        for index, text in invalid[:5]:
            print(f"  第 {index} 行无法识别：{text}")
    if duplicates:
        print("  重复链接：" + "、".join(sorted(set(duplicates))[:10]))
    if not args.dry_run and created:
        print(f"\n下一步：python scripts/review_queue.py --root {root} list")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
