# 评测：触发准确率 + 输出质量

本目录把「Skill 是否可用」拆成两件可独立衡量的事，避免只凭感觉说“效果不错”。

## 1. 触发评测（自动化）

`cases/routing.json` 是黄金用例：每条包含用户会真实说出的 prompt、期望加载的 Skill（`expected`）、以及绝对不应加载的 Skill（`forbidden`）。覆盖三类边界：

- 正例：该触发子 Skill 的典型说法（含同义表达）；
- 路由：应触发总入口 `interview-prep` 的说法；
- 反例：与面试训练无关的请求，不应加载任何 Skill。

运行：

```bash
python evals/run_evals.py --check     # CI：只校验结构与覆盖度
python evals/run_evals.py --run --cmd "claude -p {prompt}"
```

`--run` 会用 `--cmd` 指定的 Agent CLI 跑每条用例，并从输出中识别实际加载的 Skill（默认识别 `<skill_content name="...">`、`Skill(...)`、`"skill": "..."` 三种形态，可用 `--pattern` 追加）。报告写入 `evals/reports/latest.json`（已 gitignore），包含：

- 总用例数、通过数、触发准确率；
- 每条用例的期望、实际、是否命中了 forbidden。

**指标口径**：触发准确率 = 期望与实际一致（反例要求“未加载任何 Skill”）的用例占比。不要把它和“回答质量”混为一谈。

## 2. 输出质量评测（人工 + 半自动）

触发正确只说明路由对了，不代表输出好用。质量评测按各 Skill 的 rubric 打分：

| Skill | 质量维度 | 参考标准 |
|---|---|---|
| `leetcode-coach` | 卡点定位、关键观察、复杂度、边界、可迁移性 | `shared/rubrics/review-quality.md` |
| `bagu-cards` | 卡片是否一卡一问、答案是否结论先行、追问链是否有效 | 卡片 schema + 人工抽查 |
| `project-grill` / `mock-interview` | 六维面试信号、证据引用、报告可执行性 | `shared/rubrics/interview-signals.md` |

建议每次改动 Skill 后，固定抽 5 条真实对话按 rubric 打分（1–5），并记录在 PR 描述里。分数没有提升就不要合并。

## 3. 局限性（写在明面上）

- 触发评测依赖外部 Agent CLI，CI 只跑结构校验，**不跑真实模型**；
- 用例数量有限（v0.1 为 16 条），覆盖的是路由边界，不是全部表达方式；
- 输出质量依赖评审者判断，本仓库只提供标准，不提供自动判分模型；
- 模型、提示词、运行时都会影响触发结果，跨版本对比时需固定运行环境。

## 4. 扩展用例

新增用例直接编辑 `cases/*.json`，`id` 唯一；每条至少包含 `id`、`prompt`、`expected`。新增后运行：

```bash
python evals/run_evals.py --check
python scripts/validate_skills.py
```
