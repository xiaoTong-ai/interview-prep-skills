#!/usr/bin/env python3
"""把仓库里的 Skill 安装到 Agent 的 Skill 目录。

支持 DeepSeek Harness、OpenAI Codex、Claude Code，以及共享的 .agents/skills 约定。

示例：
  python scripts/install.py --target user-dsh       # ~/.dsh/skills
  python scripts/install.py --target user-codex     # $CODEX_HOME/skills（默认 ~/.codex/skills）
  python scripts/install.py --target user-claude    # ~/.claude/skills
  python scripts/install.py --target project-agents # <cwd>/.agents/skills（DSH 与 Codex 都扫描）
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SKILLS_DIR = REPO / "skills"


def codex_home() -> Path:
    """Codex 的配置根目录：优先 $CODEX_HOME，否则 ~/.codex。"""
    configured = os.environ.get("CODEX_HOME")
    return Path(configured).expanduser() if configured else Path.home() / ".codex"


TARGETS = {
    # 仓库级
    "project-dsh": lambda root: root / ".dsh" / "skills",
    "project-agents": lambda root: root / ".agents" / "skills",  # DSH 与 Codex 共用
    "project-claude": lambda root: root / ".claude" / "skills",
    # 用户级
    "user-dsh": lambda root: Path.home() / ".dsh" / "skills",
    "user-agents": lambda root: Path.home() / ".agents" / "skills",  # DSH 兼容根
    "user-codex": lambda root: codex_home() / "skills",
    "user-claude": lambda root: Path.home() / ".claude" / "skills",
}

RUNTIME_HINTS = {
    "project-dsh": "DeepSeek Harness：项目根目录开新会话后生效",
    "project-agents": "DeepSeek Harness 与 OpenAI Codex 都会扫描 <项目根>/.agents/skills",
    "project-claude": "Claude Code：在项目内开新会话后生效",
    "user-dsh": "DeepSeek Harness：所有项目可用（~/.dsh/skills）",
    "user-agents": "共享用户根：DeepSeek Harness 会扫描 ~/.agents/skills",
    "user-codex": "OpenAI Codex：所有项目可用（$CODEX_HOME/skills，默认 ~/.codex/skills）",
    "user-claude": "Claude Code：所有项目可用（~/.claude/skills）",
}


def sync_shared() -> None:
    subprocess.run([sys.executable, str(REPO / "scripts" / "sync_shared.py"), "--apply"], check=True)


def install_skill(source: Path, destination: Path, force: bool) -> str:
    if destination.exists():
        if not force:
            raise SystemExit(f"目标已存在：{destination}；确认覆盖请加 --force")
        shutil.rmtree(destination)
    try:
        if os.name != "nt":
            os.symlink(source, destination, target_is_directory=True)
            return "symlink"
    except OSError:
        pass
    shutil.copytree(source, destination, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    return "copy"


def main() -> int:
    parser = argparse.ArgumentParser(description="安装面试训练 Skill 套件")
    parser.add_argument("--target", choices=sorted(TARGETS), default="user-dsh")
    parser.add_argument("--project-root", default=str(Path.cwd()), help="project-* 目标的项目根目录")
    parser.add_argument("--dest", help="直接指定目标目录（优先级最高，便于测试）")
    parser.add_argument("--force", action="store_true", help="覆盖已存在的同名 Skill")
    args = parser.parse_args()

    sync_shared()
    base = Path(args.dest) if args.dest else TARGETS[args.target](Path(args.project_root))
    base.mkdir(parents=True, exist_ok=True)

    installed = []
    for skill_dir in sorted(path for path in SKILLS_DIR.iterdir() if path.is_dir()):
        destination = base / skill_dir.name
        mode = install_skill(skill_dir, destination, args.force)
        installed.append((skill_dir.name, mode))

    print(f"已安装 {len(installed)} 个 Skill 到 {base}")
    for name, mode in installed:
        print(f"  - {name}（{mode}）")
    print(f"\n{RUNTIME_HINTS[args.target]}")
    if args.target == "user-codex":
        print("下一步：新开 Codex 会话，输入 $interview-prep，或直接说“今天练什么”。")
    elif args.target == "project-agents":
        print("下一步：新开会话，输入 /interview-prep（Codex 用 $interview-prep），或直接说“今天练什么”。")
    else:
        print("下一步：新开会话（或重启），输入 /interview-prep，或直接说“今天练什么”。")
    print("注意：notes/ 请放在当前项目根目录，或用 INTERVIEW_NOTES_ROOT 指定。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
