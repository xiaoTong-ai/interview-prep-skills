# 由 scripts/sync_shared.py 生成；请修改 shared/scripts/ 下的源文件，勿直接编辑本文件。

"""notekit — 面试训练套件的共享笔记与间隔复习基础库。

本文件是 `shared/scripts/notekit.py` 的生成副本，由 `scripts/sync_shared.py`
写入各 Skill 的 `scripts/_shared/` 目录；请修改 `shared/` 下的源文件。

设计目标：
- 只用 Python 标准库，零依赖，Windows/macOS/Linux 都能跑；
- frontmatter 采用「只读必要键、按行更新」的策略，保留用户手写内容与格式；
- 笔记目录缺省为 `./notes`，可用 `--root` 或 `INTERVIEW_NOTES_ROOT` 覆盖。
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from datetime import date, timedelta

import sys
from pathlib import Path

# stage -> 间隔天数；stage 上限为 len(INTERVALS) - 1
INTERVALS = (1, 3, 7, 14, 30, 60)
MAX_STAGE = len(INTERVALS) - 1
PASS_SCORE = 3
FM_DELIM = "---"

_KEY_RE = re.compile(r"^([A-Za-z0-9_-]+)\s*:\s*(.*?)\s*$")


@dataclass
class Note:
    """一篇带 frontmatter 的笔记。"""

    path: Path
    meta: dict
    body: str


def split_frontmatter(text: str):
    """拆出 frontmatter 行与正文；不合法时抛 ValueError。"""
    text = text.lstrip("\ufeff")
    lines = text.splitlines()
    if not lines or lines[0].strip() != FM_DELIM:
        raise ValueError("缺少 frontmatter（文件第一行必须是 ---）")
    for index in range(1, len(lines)):
        if lines[index].strip() == FM_DELIM:
            return lines[1:index], "\n".join(lines[index + 1:])
    raise ValueError("frontmatter 未闭合（找不到第二个 ---）")


def _unquote(raw: str) -> str:
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in ("'", '"'):
        return raw[1:-1]
    return raw


def parse_meta(frontmatter_lines) -> dict:
    """解析简单的 `key: value` 行；嵌套结构与列表内容保持原样不展开。"""
    meta = {}
    for line in frontmatter_lines:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith((" ", "\t", "-")):
            continue  # 嵌套结构的子行
        match = _KEY_RE.match(line)
        if match:
            meta[match.group(1)] = _unquote(match.group(2))
    return meta


def read_note(path: Path) -> Note:
    text = Path(path).read_text(encoding="utf-8")
    frontmatter_lines, body = split_frontmatter(text)
    return Note(Path(path), parse_meta(frontmatter_lines), body)


def iter_notes(notes_root: Path, kind: str = None) -> list:
    """递归扫描笔记；坏文件跳过而不中断。"""
    notes = []
    for path in sorted(Path(notes_root).rglob("*.md")):
        if path.name.startswith("."):
            continue
        try:
            note = read_note(path)
        except (ValueError, OSError):
            continue
        if kind is None or note.meta.get("type") == kind:
            notes.append(note)
    return notes


def parse_date(value, default=None):
    if value is None:
        return default
    try:
        return date.fromisoformat(str(value).strip())
    except ValueError:
        return default


def due_notes(notes_root: Path, kind: str = None, today: date = None) -> list:
    """返回今天到期（含逾期）的笔记，逾期最久的排前面。"""
    today = today or date.today()
    result = []
    for note in iter_notes(notes_root, kind):
        next_review = parse_date(note.meta.get("next_review"))
        if next_review is None or next_review <= today:
            result.append((next_review or date.min, note.meta.get("id", ""), note))
    result.sort(key=lambda item: (item[0], item[1]))
    return [item[2] for item in result]


def find_note(notes_root: Path, note_id: str, kind: str = None) -> Note:
    for note in iter_notes(notes_root, kind):
        if note.meta.get("id") == note_id:
            return note
    raise SystemExit(f"找不到 id 为 {note_id!r} 的笔记（检查 --root 或 frontmatter 的 id）")


def schedule(score: int, stage: int, lapses: int, today: date = None) -> dict:
    """根据回忆评分计算新的复习安排（见 shared/references/note-conventions.md）。"""
    score = max(0, min(5, int(score)))
    stage = max(0, min(MAX_STAGE, int(stage or 0)))
    lapses = max(0, int(lapses or 0))
    today = today or date.today()

    if score >= 4:
        stage = min(MAX_STAGE, stage + 1)
        interval = INTERVALS[stage]
    elif score == PASS_SCORE:
        interval = INTERVALS[stage]
    elif score == 2:
        stage = max(0, stage - 1)
        lapses += 1
        interval = 3
    else:
        stage = 0
        lapses += 1
        interval = 1

    return {
        "stage": stage,
        "lapses": lapses,
        "interval_days": interval,
        "next_review": (today + timedelta(days=interval)).isoformat(),
    }


def update_frontmatter_text(text: str, updates: dict) -> str:
    """纯函数：按行更新 frontmatter 指定键，返回新文本（不落盘）。"""
    frontmatter_lines, body = split_frontmatter(text)
    rendered = {key: str(value) for key, value in updates.items()}
    seen = set()
    new_lines = []
    for line in frontmatter_lines:
        match = _KEY_RE.match(line)
        if match and match.group(1) in rendered:
            key = match.group(1)
            new_lines.append(f"{key}: {rendered[key]}")
            seen.add(key)
        else:
            new_lines.append(line)
    for key in rendered:
        if key not in seen:
            new_lines.append(f"{key}: {rendered[key]}")
    return "\n".join([FM_DELIM, *new_lines, FM_DELIM]) + "\n" + body


def update_meta(path: Path, updates: dict) -> None:
    """按行更新 frontmatter 指定键，其余内容原样保留。"""
    path = Path(path)
    path.write_text(
        update_frontmatter_text(path.read_text(encoding="utf-8"), updates),
        encoding="utf-8",
        newline="\n",
    )


def apply_review(path: Path, score: int, today: date = None) -> tuple:
    """应用一次复习评分并落盘，返回 (旧 meta, 新状态)。

    新状态包含 stage、lapses、interval_days、next_review，便于 CLI 直接展示。
    """
    note = read_note(path)
    stage = int(note.meta.get("stage") or 0)
    lapses = int(note.meta.get("lapses") or 0)
    result = schedule(score, stage, lapses, today)
    updates = {
        "stage": result["stage"],
        "lapses": result["lapses"],
        "last_score": max(0, min(5, int(score))),
        "last_review": (today or date.today()).isoformat(),
        "next_review": result["next_review"],
    }
    update_meta(path, updates)
    return note.meta, {**result, "last_score": updates["last_score"], "last_review": updates["last_review"]}


def resolve_root(explicit: str = None) -> Path:
    """按 --root > INTERVIEW_NOTES_ROOT > ./notes 的顺序解析笔记根目录。"""
    candidates = [explicit, os.environ.get("INTERVIEW_NOTES_ROOT"), Path.cwd() / "notes"]
    for candidate in candidates:
        if not candidate:
            continue
        path = Path(candidate).expanduser()
        if path.is_dir():
            return path.resolve()
    raise SystemExit(
        "找不到 notes 目录。请先创建 notes/（可参考仓库 examples/notes），"
        "或用 --root 指定，或设置环境变量 INTERVIEW_NOTES_ROOT。"
    )


def today_from(value: str = None) -> date:
    return parse_date(value, date.today()) or date.today()


def ensure_dirs(root: Path) -> None:
    for name in ("problems", "cards", "projects", "interviews"):
        (Path(root) / name).mkdir(parents=True, exist_ok=True)
