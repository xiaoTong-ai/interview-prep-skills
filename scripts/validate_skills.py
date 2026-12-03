#!/usr/bin/env python3
"""仓库自检：Skill 结构、frontmatter、引用路径、共享资源同步、评测集覆盖。"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SKILLS_DIR = REPO / "skills"
EVALS_DIR = REPO / "evals" / "cases"
SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
PATH_REF_RE = re.compile(r"`((?:references|scripts)/[^`\s]+)`")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")

errors = []
warnings = []


def error(message: str) -> None:
    errors.append(message)


def warn(message: str) -> None:
    warnings.append(message)


def split_frontmatter(text: str):
    text = text.lstrip("\ufeff")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("文件第一行不是 ---")
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            return lines[1:index], "\n".join(lines[index + 1:])
    raise ValueError("frontmatter 未闭合")


def parse_scalar(frontmatter_lines) -> dict:
    meta = {}
    for line in frontmatter_lines:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith((" ", "\t", "-")):
            continue
        match = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*?)\s*$", line)
        if match:
            meta[match.group(1)] = match.group(2).strip("'\"")
    return meta


def check_skills() -> None:
    if not SKILLS_DIR.is_dir():
        error("缺少 skills/ 目录")
        return
    skill_dirs = sorted(path for path in SKILLS_DIR.iterdir() if path.is_dir())
    names = [path.name for path in skill_dirs]
    if len(names) != len(set(names)):
        error("skills/ 下存在重名目录")

    for skill_dir in skill_dirs:
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.is_file():
            error(f"{skill_dir.name}: 缺少 SKILL.md")
            continue
        try:
            frontmatter_lines, body = split_frontmatter(skill_md.read_text(encoding="utf-8"))
        except ValueError as exc:
            error(f"{skill_dir.name}: {exc}")
            continue
        meta = parse_scalar(frontmatter_lines)
        name = meta.get("name", "")
        description = meta.get("description", "")

        if not name:
            error(f"{skill_dir.name}: 缺少 name")
        elif not SKILL_NAME_RE.match(name):
            error(f"{skill_dir.name}: name 不是 kebab-case：{name}")
        elif name != skill_dir.name:
            error(f"{skill_dir.name}: 目录名与 name 不一致（{name}）")
        if len(name) > 64:
            error(f"{skill_dir.name}: name 超过 64 字符")
        if not description:
            error(f"{skill_dir.name}: 缺少 description")
        if description and len(description) > 1024:
            error(f"{skill_dir.name}: description 超过 1024 字符")
        if description and len(description) < 20:
            warn(f"{skill_dir.name}: description 过短，可能无法稳定触发")
        if not body.strip():
            error(f"{skill_dir.name}: 正文为空")
        if len(body.splitlines()) > 500:
            warn(f"{skill_dir.name}: 正文超过 500 行，建议拆分到 references/")

        for reference in PATH_REF_RE.findall(body):
            if not (skill_dir / reference).exists():
                error(f"{skill_dir.name}: 引用的路径不存在：{reference}")
        for link in LINK_RE.findall(body):
            if link.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target = link.split("#", 1)[0]
            if target and not (skill_dir / target).exists():
                error(f"{skill_dir.name}: 链接指向不存在的文件：{link}")

    router = SKILLS_DIR / "interview-prep" / "SKILL.md"
    if router.is_file():
        router_body = router.read_text(encoding="utf-8")
        for name in names:
            if name != "interview-prep" and name not in router_body:
                error(f"interview-prep 路由表未提及子技能：{name}")


def check_shared_sync() -> None:
    module_path = REPO / "scripts" / "sync_shared.py"
    spec = importlib.util.spec_from_file_location("sync_shared", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    try:
        outputs = module.planned_outputs()
    except SystemExit as exc:
        error(f"共享资源计划失败：{exc}")
        return
    for target, content in outputs:
        if not target.is_file():
            error(f"共享资源未生成：{target.relative_to(REPO)}")
        elif target.read_text(encoding="utf-8") != content:
            error(f"共享资源与源文件不一致：{target.relative_to(REPO)}")


def check_evals() -> None:
    if not EVALS_DIR.is_dir():
        warn("缺少 evals/cases/ 目录")
        return
    skill_names = {path.name for path in SKILLS_DIR.iterdir() if path.is_dir()}
    seen = set()
    coverage = {name: 0 for name in skill_names}
    for case_file in sorted(EVALS_DIR.glob("*.json")):
        try:
            cases = json.loads(case_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            error(f"{case_file.name}: JSON 解析失败：{exc}")
            continue
        if not isinstance(cases, list) or not cases:
            error(f"{case_file.name}: 必须是非空 JSON 数组")
            continue
        for case in cases:
            if not isinstance(case, dict):
                error(f"{case_file.name}: 用例必须是对象")
                continue
            case_id = case.get("id")
            if not case_id:
                error(f"{case_file.name}: 用例缺少 id")
                continue
            if case_id in seen:
                error(f"{case_file.name}: 重复用例 id：{case_id}")
            seen.add(case_id)
            if not case.get("prompt"):
                error(f"{case_id}: 缺少 prompt")
            expected = case.get("expected")
            if expected not in skill_names and expected != "none":
                error(f"{case_id}: expected 不是有效 Skill：{expected}")
            elif expected in coverage:
                coverage[expected] += 1
            for forbidden in case.get("forbidden", []):
                if forbidden not in skill_names:
                    error(f"{case_id}: forbidden 不是有效 Skill：{forbidden}")
    for name, count in sorted(coverage.items()):
        if count == 0:
            error(f"{name}: 评测集中没有正例")
        elif count < 2:
            warn(f"{name}: 只有 {count} 条评测用例，建议至少 2 条")


def main() -> int:
    check_skills()
    check_shared_sync()
    check_evals()

    for message in warnings:
        print(f"WARN  {message}")
    for message in errors:
        print(f"ERROR {message}")
    if errors:
        print(f"\n自检失败：{len(errors)} 个错误，{len(warnings)} 个警告。")
        return 1
    print(f"自检通过：{len(warnings)} 个警告。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
