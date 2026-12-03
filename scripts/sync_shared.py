#!/usr/bin/env python3
"""把 `shared/` 下的权威资源同步到各 Skill 的 `_shared/` 目录。

设计原因：Skill 需要能单独安装（每个 Skill 目录自包含），但评分标准与笔记约定
不应该抄 N 份。仓库里以 `shared/` 为唯一真源，同步生成副本，CI 用 `--check`
防止副本与源文件漂移。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SKILLS = ("interview-prep", "leetcode-coach", "bagu-cards", "project-grill", "mock-interview")

MD_HEADER = "<!-- 由 scripts/sync_shared.py 生成；请修改 shared/ 下的源文件，勿直接编辑本文件。 -->\n\n"
PY_HEADER = "# 由 scripts/sync_shared.py 生成；请修改 shared/scripts/ 下的源文件，勿直接编辑本文件。\n\n"

# (源文件, [(skill, 目标相对路径), ...])
SYNC_PLAN = [
    (
        "shared/references/note-conventions.md",
        [(skill, "references/_shared/note-conventions.md") for skill in SKILLS],
    ),
    (
        "shared/rubrics/review-quality.md",
        [("leetcode-coach", "references/_shared/review-quality.md")],
    ),
    (
        "shared/rubrics/interview-signals.md",
        [
            ("project-grill", "references/_shared/interview-signals.md"),
            ("mock-interview", "references/_shared/interview-signals.md"),
        ],
    ),
    (
        "shared/scripts/notekit.py",
        [
            ("interview-prep", "scripts/_shared/notekit.py"),
            ("leetcode-coach", "scripts/_shared/notekit.py"),
            ("bagu-cards", "scripts/_shared/notekit.py"),
        ],
    ),
]


def render(source: Path) -> str:
    text = source.read_text(encoding="utf-8")
    header = PY_HEADER if source.suffix == ".py" else MD_HEADER
    return header + text


def planned_outputs() -> list:
    outputs = []
    for source_rel, targets in SYNC_PLAN:
        source = REPO / source_rel
        if not source.is_file():
            raise SystemExit(f"缺少共享源文件：{source_rel}")
        content = render(source)
        for skill, target_rel in targets:
            outputs.append((REPO / "skills" / skill / target_rel, content))
    return outputs


def main() -> int:
    parser = argparse.ArgumentParser(description="同步 shared/ 到各 Skill 的 _shared/ 目录")
    parser.add_argument("--apply", action="store_true", help="写入生成文件")
    parser.add_argument("--check", action="store_true", help="只校验副本是否与源文件一致（CI 用）")
    args = parser.parse_args()

    outputs = planned_outputs()
    stale, missing = [], []
    for target, content in outputs:
        if not target.is_file():
            missing.append(target)
            continue
        if target.read_text(encoding="utf-8") != content:
            stale.append(target)

    if args.check:
        for target in missing:
            print(f"MISSING  {target.relative_to(REPO)}")
        for target in stale:
            print(f"STALE    {target.relative_to(REPO)}")
        if missing or stale:
            print("\n共享资源不同步：运行 `python scripts/sync_shared.py --apply` 后提交生成文件。")
            return 1
        print(f"OK: {len(outputs)} 个生成文件与 shared/ 一致。")
        return 0

    if args.apply:
        for target, content in outputs:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8", newline="\n")
        print(f"已写入 {len(outputs)} 个生成文件。")
        return 0

    for target, _ in outputs:
        state = "missing" if target in missing else ("stale" if target in stale else "ok")
        print(f"{state:<8}{target.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
