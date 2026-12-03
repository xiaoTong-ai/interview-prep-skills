<!-- 由 scripts/sync_shared.py 生成；请修改 shared/ 下的源文件，勿直接编辑本文件。 -->

# Notes 目录与数据约定

本套件的所有 Skill 共享同一套「可被脚本读取」的笔记约定。**脚本只依赖 frontmatter 中的少数键，正文格式自由**。

## 1. 根目录

笔记根目录按以下顺序解析：

1. 命令行 `--root`
2. 环境变量 `INTERVIEW_NOTES_ROOT`
3. 当前工作目录下的 `notes/`

推荐把 `notes/` 放在你的项目仓库根目录；**该目录默认被 `.gitignore` 忽略，避免把个人训练数据公开**。

```
notes/
├── problems/          # LeetCode 复盘，一题一文件：<id>.md
├── cards/             # 八股卡片，一卡一文件：<id>.md
├── projects/          # 项目证据库，一项目一文件：<id>.md
├── interviews/        # 模拟面试报告：YYYY-MM-DD-<type>.md
└── gaps.md            # 跨技能的薄弱点清单（追加写入）
```

`id` 使用 kebab-case，例如 `two-sum`、`mysql-bplus-tree`。

## 2. 题目复盘 `notes/problems/<id>.md`

```markdown
---
type: problem
id: two-sum
title: 1. 两数之和
difficulty: easy
topic: hash-map
stage: 0
lapses: 0
last_score:
last_review:
next_review: 2026-12-04
created: 2026-12-03
---

## 我的思路
（原样保留，用于事后对比）

## 卡点
（没识别出题型 / 想到了不会写 / 边界出错 / 复杂度不达标）

## 正确思路
（关键观察、不变量、为什么这样能成立）

## 复杂度
时间 O(?) / 空间 O(?)

## 边界用例
- ...

## 可复用模板
```text
（若适用）
```

## 相似题
- ...
```

| 字段 | 含义 | 由谁维护 |
|---|---|---|
| `stage` | 复习阶段 0–5，对应间隔 1/3/7/14/30/60 天 | 脚本 |
| `lapses` | 遗忘次数 | 脚本 |
| `last_score` | 最近一次回忆评分 0–5 | 脚本 |
| `last_review` / `next_review` | 上次/下次复习日期 | 脚本 |
| `topic`、`title`、`difficulty` | 用于筛选与展示 | Agent |
| `url` | 题目链接（可选，`import_problems.py` 导入时写入） | 导入脚本 / Agent |

## 3. 八股卡片 `notes/cards/<id>.md`

```markdown
---
type: card
id: mysql-bplus-tree
topic: mysql
stage: 0
lapses: 0
last_score:
last_review:
next_review: 2026-12-04
created: 2026-12-03
---

## 问题
一张卡只问一个问题，能在 30–90 秒内口述完。

## 答案
先给结论，再给 2–3 层原因；控制在 200 字以内。

## 追问链
1. 面试官可能追问什么？
2. 再追一层？

## 易错点
- ...
```

## 4. 项目证据库 `notes/projects/<id>.md`

```markdown
---
type: project
id: url-shortener
name: 高并发短链服务
stack: Java / Spring Boot / Redis / MySQL / Kafka
role: 后端开发
period: 2026-09 ~ 2026-11
---

## 一句话
（30 秒版本）

## 事实与指标
- 峰值 QPS：
- 数据量 / 存储：
- 延迟（P99）：
- 缓存命中率：
（没有真实数字就写「未测量」，不要编造）

## 技术取舍
- 为什么选 X 而不是 Y：

## 故障与复盘
- ...

## 预设追问
- ...
```

## 5. 模拟面试报告 `notes/interviews/YYYY-MM-DD-<type>.md`

正文使用 `skills/mock-interview/references/report-template.md`，frontmatter 至少包含：

```yaml
---
type: interview
date: 2026-12-03
kind: mock            # mock | project-grill | real
overall: 3.4          # 1.0–5.0
---
```

## 6. 薄弱点清单 `notes/gaps.md`

只追加、不改写：

```markdown
- [2026-12-03] mysql | 说不清 B+ 树与 B 树的区别 | 来源: bagu-cards
- [2026-12-03] project | 答不出缓存击穿的兜底方案 | 来源: project-grill
```

`[日期] 领域 | 具体缺口 | 来源`，领域取值：`algorithm` / `bagu` / `project` / `agent` / `communication`。

## 7. 间隔复习规则（与脚本实现一致）

| 本次评分 | stage 变化 | 下次间隔 | lapses |
|---|---|---|---|
| 5 / 4 | +1（上限 5） | 按新 stage 取 1/3/7/14/30/60 天 | 不变 |
| 3 | 不变 | 按当前 stage 的间隔 | 不变 |
| 2 | −1（下限 0） | 3 天 | +1 |
| 1 / 0 | 归零 | 1 天 | +1 |

评分含义：5 = 完整讲清并答出追问；4 = 讲清但有小错；3 = 记住主线、细节缺失；2 = 卡壳但提示后能答；1 = 基本不会；0 = 完全不会。

## 8. 写入纪律

1. 新建文件必须先有 frontmatter，且 `type` 正确，否则脚本扫描不到。
2. 更新复习状态只用脚本命令（`complete --score`），不要手改 `stage`/`next_review`。
3. 不覆盖用户手写正文；追加内容放在对应章节末尾。
4. 日期统一 `YYYY-MM-DD`；评分统一整数 0–5。
5. 不复制第三方平台原文（小林coding、LeetCode 题面等），只写自己的总结与必要引用。
