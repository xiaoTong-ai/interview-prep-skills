# 在不同 Agent 软件中使用本套件

本仓库的 Skill 遵循 **Agent Skills** 约定（`<skill-name>/SKILL.md`，frontmatter 只依赖 `name` + `description`），因此可以直接放进支持该约定的运行时。下面按软件分别说明。

## 通用原理

不同软件只差三件事：

1. **扫描目录**：Skill 放在它约定的目录下；
2. **发现方式**：启动/新会话时加载 `name` + `description` 摘要，按需读取 `SKILL.md` 正文；
3. **调用方式**：自然语言触发、显式命令（`/name`、`$name`）或模型自动判断。

本套件的所有脚本都支持 `--root` 与 `INTERVIEW_NOTES_ROOT`，所以安装位置不影响数据目录。

---

## 1. DeepSeek Harness（DSH）

### 安装

```bash
# 用户级：所有项目可用
python scripts/install.py --target user-dsh          # 写入 ~/.dsh/skills

# 项目级：只在某个项目内生效
python scripts/install.py --target project-dsh --project-root <项目根>
# 或使用共享目录（DSH 也扫描）：
python scripts/install.py --target project-agents --project-root <项目根>
```

DSH 的本地 Skill 扫描顺序（rank 越小优先级越高）：

| Rank | 路径 |
|---|---|
| 100 | `<项目根>/.dsh/skills` |
| 200 | `<项目根>/.agents/skills` |
| 300 | 配置的 `customSkillDirs` |
| 400 | `~/.dsh/skills`（跳过 `.system`） |
| 500 | `~/.agents/skills` |
| 600 | 内置 Skill 目录 |

项目根 = 最近的包含 `.git` 的祖先目录，没有则用当前工作目录。

### 使用

新开会话后：

- 会话目录里会出现每个 Skill 的名称 + 描述（描述默认截断 500 字符）；
- 模型在动手前用 `skill` 工具按名称加载完整正文；
- 你也可以直接输入 `/interview-prep`、`/leetcode-coach`、`/bagu-cards`、`/project-grill`、`/mock-interview`。

### 验证与排错

- 说“今天练什么”，应出现计划而不是普通回答；
- 修改 `SKILL.md` 会在下一个模型步骤刷新目录（热加载），改 `references/`、`scripts/` 不刷新目录但下次加载会读到新内容；
- 看不到 Skill：检查目录层级（只扫描一层：`<root>/<name>/SKILL.md`）、`name` 是否为 kebab-case、frontmatter 是否以第一行 `---` 开头。

---

## 2. OpenAI Codex

Codex 也支持 Agent Skills：用户级目录为 `$CODEX_HOME/skills`（默认 `~/.codex/skills`），仓库级使用 `.agents/skills`；技能会以“slash-command 包”的形式列出，模型按需读取 `SKILL.md`。

### 安装

```bash
# 用户级（推荐）
python scripts/install.py --target user-codex        # 写入 $CODEX_HOME/skills
# 未设置 CODEX_HOME 时即 ~/.codex/skills

# 仓库级：放进项目的 .agents/skills
python scripts/install.py --target project-agents --project-root <项目根>
```

### 使用

新开 Codex 会话后：

- Codex 会在上下文中注入 `### Available skills` 列表（名称 + 描述 + 文件路径）；
- 显式调用：输入 `$interview-prep`，或直接说“用 interview-prep 帮我排今天的训练计划”；
- 自然语言触发：描述与 Skill 匹配时，模型会自行读取对应的 `SKILL.md`。

示例：

```text
$interview-prep 今天练什么？
$leetcode-coach 复盘一下 two-sum
$mock-interview 来一场 45 分钟模拟面试
```

### 说明

- Codex 还支持可选的 `SKILL.json` / `agents/openai.yaml` 界面元数据（显示名、图标）；本套件不依赖它们，不添加也能正常工作；
- 仓库级 `.agents/skills` 与 DSH 的兼容目录一致，因此同一份安装可以同时服务两个运行时；
- 更新 Skill 后新开会话生效。

---

## 3. Claude Code

### 安装

```bash
python scripts/install.py --target user-claude       # ~/.claude/skills
# 或项目级：
python scripts/install.py --target project-claude --project-root <项目根>
```

### 使用

- 输入 `/interview-prep` 等斜杠命令显式调用；
- 或直接说“复盘 two-sum”“今天练什么”，匹配描述时自动加载；
- 本套件只使用 `name` + `description` 两个字段，Claude Code 支持的扩展字段（`when_to_use`、`context: fork` 等）没有使用，因此跨运行时一致。

---

## 4. 不支持 Agent Skills 的 Agent（通用兜底）

如果某个客户端只支持系统提示、规则文件或自定义命令，可以用“指针 + 手动读取”的方式：

1. 把仓库放在固定位置（如 `~/interview-prep-skills`）；
2. 在它的全局规则文件（如 `AGENTS.md`、系统提示、自定义指令）中加入一段路由说明：

```markdown
## Interview training skills

Skills 位于 `~/interview-prep-skills/skills/`，每个目录包含 SKILL.md。
当任务匹配下列意图时，先读取对应 SKILL.md 并严格按其流程执行：
- 面试训练计划 / 路由 → skills/interview-prep/SKILL.md
- 刷题复盘、复习队列 → skills/leetcode-coach/SKILL.md
- 八股制卡、自测 → skills/bagu-cards/SKILL.md
- 项目拷打 → skills/project-grill/SKILL.md
- 模拟面试、评分报告 → skills/mock-interview/SKILL.md
数据目录为 `notes/`（或 INTERVIEW_NOTES_ROOT）；脚本用 `python <skill>/scripts/xxx.py --root notes`。
```

3. 或者把每个 `SKILL.md` 做成该客户端的自定义命令/提示模板（如 Codex 的 prompt 文件、其他 CLI 的 command 模板），正文照搬，并把 `references/`、`scripts/` 的相对路径改成本机绝对路径。

---

## 附：数据目录

默认读取当前工作目录下的 `notes/`。如果 Agent 的工作目录不是仓库根，用环境变量指定：

```bash
# macOS / Linux
export INTERVIEW_NOTES_ROOT=/path/to/interview-prep-skills/notes

# Windows PowerShell
$env:INTERVIEW_NOTES_ROOT = "D:\interview-prep-skills\notes"
```

脚本也支持临时指定：`python skills/leetcode-coach/scripts/review_queue.py --root <notes 路径> list`。

## 附：安装后自检清单

- [ ] 新会话的 Skill 列表中出现 5 个名称（或能 `/interview-prep` 调用）；
- [ ] 说“今天练什么”能返回计划；
- [ ] `python skills/leetcode-coach/scripts/review_queue.py --root notes list` 能运行；
- [ ] `notes/` 位于你希望的位置（不在仓库里也没关系，用环境变量指向即可）。
