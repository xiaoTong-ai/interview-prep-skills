# interview-prep-skills

> 面向「后端 + Agent 实习」的面试训练 Agent Skills 套件：**路由 + 刷题复盘 + 八股自测 + 项目拷打 + 模拟面试**，带间隔复习与触发评测。

[![ci](https://github.com/xiaoTong-ai/interview-prep-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/xiaoTong-ai/interview-prep-skills/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)


## 为什么做这个

面试准备的真实流程是「刷题 → 背八股 → 做项目 → 改简历 → 模拟面试」，但常见工具各自为战：

- 刷过的题一周后忘光，没有错题本与复习节奏；
- 八股背了不会用，被追问两层就露馅；
- 项目写进简历却答不出 QPS、瓶颈与失败场景；
- 模拟面试没人给结构化反馈，只知道自己“感觉不好”。

这个仓库把它们做成一套**可运行的 Agent Skills**，而不是一堆提示词：

- **一个入口路由**，按意图自动进入对应训练；
- **统一的笔记数据层**（Markdown + frontmatter），Agent 与脚本都能读；
- **间隔复习算法**落在代码里，复习日期由脚本计算，不靠模型心算；
- **评分标准唯一真源**（`shared/`），同步生成到各 Skill，CI 检查漂移；
- **触发评测集 + CI**，把“Skill 到底会不会被触发”变成可回归的指标。

## 五个 Skill

| Skill | 何时触发 | 产出 |
|---|---|---|
| `interview-prep` | 今天练什么、怎么安排、面试准备节奏 | 训练计划、路由到子技能 |
| `leetcode-coach` | 复盘某题、讲题、查看今日复习题、批量导入链接 | 结构化复盘笔记 + 复习队列更新 |
| `bagu-cards` | 整理八股主题、考考我、抽卡自测 | 一卡一问的知识卡片 + 评分 |
| `project-grill` | 拷打项目、面试官会怎么追问 | 五层追问 + 带证据的评分与补强清单 |
| `mock-interview` | 来一场模拟面试、复盘面试 | 完整面试 + 评分报告 + 7 天补强计划 |

## 架构

```mermaid
flowchart TD
    U[用户输入] --> R[interview-prep<br/>路由与计划]
    R --> L[leetcode-coach]
    R --> B[bagu-cards]
    R --> P[project-grill]
    R --> M[mock-interview]
    L --> N[(notes/<br/>problems · cards · projects · interviews · gaps.md)]
    B --> N
    P --> N
    M --> N
    S[shared/<br/>唯一权威源] -.sync_shared 生成.-> L
    S -.-> B
    S -.-> P
    S -.-> M
    S -.-> R
    EV[evals/<br/>触发评测 + CI] -.回归.-> R
```

## 快速开始

```bash
git clone https://github.com/xiaoTong-ai/interview-prep-skills.git interview-prep-skills
cd interview-prep-skills
mkdir -p notes && cp examples/notes/gaps.md notes/gaps.md   # 可选：用示例数据体验
```

安装到 Agent 的 Skill 目录（按你的运行时选择）：

```bash
# DeepSeek Harness（用户级，所有项目可用）
python scripts/install.py --target user-dsh

# OpenAI Codex（用户级，写入 $CODEX_HOME/skills，默认 ~/.codex/skills）
python scripts/install.py --target user-codex

# Claude Code（用户级）
python scripts/install.py --target user-claude

# 项目内共享：.agents/skills（DSH 与 Codex 都会扫描）
python scripts/install.py --target project-agents --project-root <项目根>
```

新开一个会话，然后：

```text
你：今天练什么？
Agent（interview-prep）：读取到期队列 → 给出 90 分钟计划
你：先复盘 two-sum
Agent（leetcode-coach）：按复盘流程执行 → 写入 notes/problems/two-sum.md
```

也可以显式调用：DSH / Claude Code 用 `/interview-prep` 等斜杠命令；Codex 用 `$interview-prep` 或直接说“用 interview-prep 排计划”。各运行时的目录、调用方式与排错见 [docs/usage.md](docs/usage.md)。

> 说明：DSH、Codex、Claude Code 都按 `SKILL.md` 约定加载；本仓库只使用共同支持的 `name` + `description` 字段，保证跨运行时可用。

## 批量导入 Hot100 链接

`leetcode-coach` 自带离线导入器：把题单链接（每行一个，也接受 Markdown 表格或整段粘贴）一次性变成复盘笔记骨架。

```bash
# 100 题分散到未来 7 天复习，避免同一天全部到期
python skills/leetcode-coach/scripts/import_problems.py --root notes --spread 7 links.txt

# 也可以直接传文本、从 stdin 读、或先预览
python skills/leetcode-coach/scripts/import_problems.py --root notes --text "https://leetcode.cn/problems/two-sum/"
python skills/leetcode-coach/scripts/import_problems.py --root notes --dry-run links.txt
```

脚本只解析 URL 里的 slug，**不联网、不抓题面**；已存在的笔记会跳过，不会覆盖手写内容；标题/难度能从行内文字识别就写入，识别不到时先用 slug 占位，首次复盘时补齐。

## 目录结构

```text
interview-prep-skills/
├── skills/                      # 五个可独立安装的 Skill
│   ├── interview-prep/          # 路由 + 今日计划脚本
│   ├── leetcode-coach/          # 复盘/复习 + review_queue.py
│   ├── bagu-cards/              # 制卡/自测 + quiz.py
│   ├── project-grill/           # 后端与 Agent 项目题库
│   └── mock-interview/          # 评分 rubric + 报告模板
├── shared/                      # 唯一权威源（写这里，不要改生成副本）
│   ├── references/note-conventions.md
│   ├── rubrics/{review-quality,interview-signals}.md
│   └── scripts/notekit.py       # 间隔复习 + frontmatter 读写
├── scripts/
│   ├── sync_shared.py           # 同步 shared → skills/*/_shared/
│   ├── validate_skills.py       # 结构/引用/覆盖度自检
│   └── install.py               # 安装到 DSH / Claude Code
├── evals/                       # 触发评测用例与运行器
├── examples/notes/              # 示例笔记（可直接复制体验）
├── tests/                       # 单元测试（标准库 unittest）
└── docs/design.md               # 设计说明与取舍
```

## 数据契约（笔记格式）

每条记录都是带 frontmatter 的 Markdown，例如题目复盘：

```markdown
---
type: problem
id: two-sum
title: 1. 两数之和
stage: 2
lapses: 1
last_score: 3
last_review: 2026-11-25
next_review: 2026-12-02
created: 2026-11-20
---
```

`stage`（0–5）决定下次复习间隔（1/3/7/14/30/60 天），由脚本更新；完整字段、卡片/项目/面试格式见
[`shared/references/note-conventions.md`](shared/references/note-conventions.md)。

## 评测

两件事分开衡量：

1. **触发准确率**（自动）：`evals/cases/routing.json` 覆盖正例、路由与“不该触发”的反例。
2. **输出质量**（半自动）：按各 Skill 的 rubric 打分，标准在 `shared/rubrics/`。

```bash
python scripts/sync_shared.py --check     # 生成副本是否漂移
python scripts/validate_skills.py         # 结构/引用/覆盖度
python -m unittest discover -s tests -v   # 调度与 frontmatter 单测
python evals/run_evals.py --check         # 评测用例校验（CI 用）
python evals/run_evals.py --run --cmd "claude -p {prompt}"   # 真实触发评测
```

本地验证（v0.1）：14 项单元测试通过；16 条触发用例通过结构校验并覆盖全部 5 个 Skill 与反例。

> 真实触发准确率在完成第一次 `--run` 后写入 `evals/reports/` 并更新本节；**仓库不预置编造的准确率**。

## 设计取舍

- **路由与执行分离**：`interview-prep` 只做判断与计划，不自己讲题、出卡、打分，避免规则复制多份。
- **Markdown + frontmatter 作为数据层**：Agent 可读，脚本可解析，Git 可 diff，不引入数据库。
- **零第三方依赖**：只用 Python 标准库，避免“装不上就演示不了”。
- **评分必须带证据**：项目拷打与模拟面试的每个分数都要求引用原话或标注“未涉及”，防止安慰式打分。
- **共享资源用生成副本**：Skill 目录必须自包含（可单独安装），但标准不允许复制多份，于是用 `sync_shared.py` + CI 漂移检查折中。
- **不做题库抓取**：不爬 LeetCode / 小林coding 原文，只存自己的总结，规避版权与稳定性风险。

## 路线图

- [x] v0.1：5 个 Skill、共享资源同步、复习脚本、触发评测、CI
- [ ] v0.2：连续使用 4 周，补齐真实训练数据与输出质量评测记录
- [ ] v0.3：增加简历证据库 Skill（`resume-evidence`），串联“训练 → 简历 → 投递”
- [ ] v0.4：把触发评测接入真实 Agent CLI 的每日回归

## 隐私与版权

- `notes/` 已被 `.gitignore` 忽略，个人训练数据不会进入仓库；
- 示例数据位于 `examples/notes/`，均为自写内容；
- 不包含 LeetCode 题面、小林coding 课程笔记等第三方原文。

## 参考

- Anthropic 工程博客：[Equipping agents for the real world with Agent Skills](https://www.anthropic.com/research/equipping-agents-for-the-real-world-with-agent-skills)
- Agent Skills 开放标准：[agentskills.io](https://agentskills.io/)
- Claude Code 文档：[Extend Claude with skills](https://code.claude.com/docs/en/skills)

## License

[MIT](LICENSE)
