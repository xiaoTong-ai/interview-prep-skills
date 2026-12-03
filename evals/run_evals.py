#!/usr/bin/env python3
"""评测运行器：校验触发用例，并可选地用真实 Agent CLI 跑一遍。

- `--check`（默认）：校验用例结构、覆盖度，不调用模型，CI 使用。
- `--run --cmd "<agent cli 模板>"`：对每条用例执行命令，从输出里识别被加载的 Skill，
  计算触发准确率并写出报告。

模板中的 `{prompt}` 会被替换为用例 prompt，例如：
  python evals/run_evals.py --run --cmd "claude -p {prompt}"
"""

from __future__ import annotations

import argparse
import json
import re
import shlex
import subprocess
import sys
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CASES_DIR = REPO / "evals" / "cases"
REPORT_DIR = REPO / "evals" / "reports"

DEFAULT_PATTERNS = (
    r'<skill_content name="([a-z0-9-]+)"',
    r'Skill\(([a-z0-9-]+)\)',
    r'"skill"\s*:\s*"([a-z0-9-]+)"',
)


def load_cases() -> list:
    cases = []
    for case_file in sorted(CASES_DIR.glob("*.json")):
        data = json.loads(case_file.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            raise SystemExit(f"{case_file.name}: 必须是 JSON 数组")
        for case in data:
            case.setdefault("forbidden", [])
            case["_source"] = case_file.name
            cases.append(case)
    return cases


def validate(cases: list) -> list:
    problems = []
    skill_names = {path.name for path in (REPO / "skills").iterdir() if path.is_dir()}
    seen = set()
    for case in cases:
        case_id = case.get("id")
        if not case_id:
            problems.append(f"{case.get('_source')}: 用例缺少 id")
            continue
        if case_id in seen:
            problems.append(f"重复用例 id：{case_id}")
        seen.add(case_id)
        if not case.get("prompt"):
            problems.append(f"{case_id}: 缺少 prompt")
        expected = case.get("expected")
        if expected not in skill_names and expected != "none":
            problems.append(f"{case_id}: expected 无效：{expected}")
        for forbidden in case.get("forbidden", []):
            if forbidden not in skill_names:
                problems.append(f"{case_id}: forbidden 无效：{forbidden}")
    if not cases:
        problems.append("没有用例")
    return problems


def invoked_skills(text: str, patterns) -> list:
    found = set()
    for pattern in patterns:
        found.update(re.findall(pattern, text))
    return sorted(found)


def run_case(case: dict, command: str, patterns, timeout: int) -> dict:
    argv = shlex.split(command)
    argv = [part.replace("{prompt}", case["prompt"]) for part in argv]
    try:
        completed = subprocess.run(
            argv, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout
        )
        output = (completed.stdout or "") + "\n" + (completed.stderr or "")
        returncode = completed.returncode
    except subprocess.TimeoutExpired:
        output = "[timeout]"
        returncode = -1
    except OSError as exc:
        output = f"[spawn error] {exc}"
        returncode = -1

    invoked = invoked_skills(output, patterns)
    expected = case["expected"]
    forbidden_hit = [name for name in case.get("forbidden", []) if name in invoked]
    if expected == "none":
        passed = not invoked and not forbidden_hit
    else:
        passed = expected in invoked and not forbidden_hit
    return {
        "id": case["id"],
        "prompt": case["prompt"],
        "expected": expected,
        "invoked": invoked,
        "forbidden_hit": forbidden_hit,
        "passed": passed,
        "returncode": returncode,
        "output_head": output[:2000],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Skill 触发评测")
    parser.add_argument("--check", action="store_true", help="只校验用例（默认行为）")
    parser.add_argument("--run", action="store_true", help="调用真实 Agent 执行用例")
    parser.add_argument("--cmd", default="", help="Agent CLI 命令模板，用 {prompt} 占位")
    parser.add_argument("--timeout", type=int, default=180, help="单条用例超时秒数")
    parser.add_argument("--limit", type=int, default=0, help="只跑前 N 条")
    parser.add_argument("--pattern", action="append", default=[], help="额外的 Skill 加载识别正则")
    parser.add_argument("--report", default=str(REPORT_DIR / "latest.json"))
    args = parser.parse_args()

    cases = load_cases()
    problems = validate(cases)
    if problems:
        for problem in problems:
            print(f"ERROR {problem}")
        return 1

    if not args.run:
        print(f"用例校验通过：{len(cases)} 条")
        by_expected = {}
        for case in cases:
            by_expected[case["expected"]] = by_expected.get(case["expected"], 0) + 1
        for name, count in sorted(by_expected.items()):
            print(f"  {name:<16}{count} 条")
        return 0

    if not args.cmd:
        print("--run 需要 --cmd，例如：--cmd \"claude -p {prompt}\"", file=sys.stderr)
        return 2

    patterns = tuple(DEFAULT_PATTERNS) + tuple(args.pattern)
    selected = cases[: args.limit] if args.limit > 0 else cases
    results = []
    for case in selected:
        result = run_case(case, args.cmd, patterns, args.timeout)
        results.append(result)
        mark = "PASS" if result["passed"] else "FAIL"
        print(f"{mark}  {result['id']:<32} expected={result['expected']:<14} invoked={result['invoked']}")

    passed = sum(1 for result in results if result["passed"])
    accuracy = passed / len(results) if results else 0.0
    report = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "command": args.cmd,
        "total": len(results),
        "passed": passed,
        "accuracy": round(accuracy, 4),
        "results": results,
    }
    report_path = Path(args.report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n触发准确率：{passed}/{len(results)} = {accuracy:.1%}")
    print(f"报告：{report_path}")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
