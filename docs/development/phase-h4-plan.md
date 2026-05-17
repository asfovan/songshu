# Phase H4 — 文档 / Skills / 杂项收尾

> 起草日：2026-05-18
> 上一阶段：H3 已 merge（`a2b2eb780`），根 `hermes_*.py` 模块已全部改名为 `zhenguo_*`
> 本阶段目标：清理 H1/H2/H3 之外仍带 hermes 字眼的用户面/结构面残留——重点是 always-on kernel skill 重命名 + 3 个代码锚点同步切 + skills/ 目录改名 + README 非 attribution 字眼复核 + 几处剩余 hermes_ 标识符 module 收尾
> 风险：低-中（核心改动是 kernel skill 重命名，会影响 system prompt 注入路径）
> 工时预估：1-1.5 天
> 关联文档：`docs/development/phase-h-plan.md` §3 Phase H4、`docs/development/zhenguo-立项大纲.md` §11

---

## 1. 立项动因

H3 完成后，仓库内 hermes 字眼按类别划分剩这几块：

| 残留类别 | 数量级 | H4 处理 |
|---|---|---|
| **kernel skill 目录** `skills/autonomous-ai-agents/hermes-agent/` | 1 目录 + 3 代码锚点 | **H4 重命名 + 重写 SKILL.md** |
| `skills/software-development/{hermes-agent-skill-authoring, debugging-hermes-tui-commands}/` | 2 目录 | **H4 重命名** |
| skills/ 内 SKILL.md 散落 `hermes-agent` 字眼 | `skills/github/github-auth`、`skills/creative/excalidraw`、`skills/media/spotify` 等 | **H4 复核改名或加 attribution 备注** |
| `skills/productivity/google-workspace/scripts/_hermes_home.py` | 1 文件 | **H4 改名 `_zhenguo_home.py`** |
| `agent/transports/hermes_tools_mcp_server.py` + import 引用 | 1 文件 + 26 行引用 | **H4 改名 `zhenguo_tools_mcp_server.py`**（H3 已注，归 H4） |
| `tools/xai_http.py::hermes_xai_user_agent` 函数 | 9 行引用 | **H4 改名 `zhenguo_xai_user_agent`** |
| `agent/lsp/install.py::hermes_lsp_bin_dir` 函数 | 13 行引用 | **H4 改名 `zhenguo_lsp_bin_dir`** |
| README.md / README.zh-CN.md 非 attribution 字眼 | 各 2-3 行 | **H4 改写** |
| prod 代码 docstring / 注释里的 "hermes-agent" / "Hermes" | 约 8 处 | **H4 改写** |
| `hermes-agent.nousresearch.com` 上游 docs URL | 12+ 文件 | **保留**（指向 upstream docs，没有 zhenguo 替代站点；Z8 上线后再切，加 TODO 注释） |
| systemd `hermes-gateway.service` / launchd `ai.hermes.gateway` | 主线 4 文件 + 测试 6 文件 | **保留**（runtime deployment artifact，Z8 部署形态阶段统一处理） |
| 局部变量名 `hermes_home` / `hermes_test` / `hermes_main` 等 | 2000+ 行（多在测试 fixture） | **保留**（不影响用户面/结构；做了等于 cosmetic sweep，风险/收益比差） |
| `optional-skills/` 内 hermes 字眼 | 多处 | **保留**（opt-in skills，H 系列显式排除） |
| README 顶部 fork attribution / UPSTREAM.md / LICENSE | 多处 | **保留**（OSS 规范） |
| 历史 Phase 文档与 benchmarks log | 多处 | **保留**（git 历史不动） |

立项大纲 §11 H4 段已经决策：**kernel skill 必须重命名**（不能删，否则 always-on 注入指向不存在的 skill）。在此基础上，H4 额外吸收若干 H3 留下的 identifier/module 级清理，让 H 系列收尾后的 `grep hermes` 只剩 3 类合理保留：fork attribution / 上游 docs URL placeholder / 局部变量名。

---

## 2. 实施步骤

> 单 commit 完成。**分支名建议** `codex/phase-h4-cleanup`，基于 `main` 当前 HEAD (`a2b2eb780`)。

### Step 1 — Kernel skill 重命名（核心，最高优先级）

#### 1.1 目录与 SKILL.md

```bash
git mv skills/autonomous-ai-agents/hermes-agent skills/autonomous-ai-agents/zhenguo-agent
```

重写 `skills/autonomous-ai-agents/zhenguo-agent/SKILL.md`：

- **frontmatter**：
  - `name: hermes-agent` → `name: zhenguo-agent`
  - `description:` 改为 zhenguo 当前实际能力（Z2 后 7 个 IM、Z3 后 7 个 provider、Z4 opt-in skills、Z5 latency 优化）
  - `metadata.hermes.tags`（若存在）→ `metadata.zhenguo.tags` 或删除
  - `homepage:` 改为 zhenguo 站点占位（待 Z8）；可暂时指向 README 或 GitHub repo
- **正文**：当前 SKILL.md 45 k 字描述的是 hermes 全能力（28 IM / 29 provider / 多 profile / self-improvement）。**全文重写**为 zhenguo 减法后的实际能力清单：
  - 入口：`zhenguo` / `zhenguo gateway run` / `zhenguo dashboard`
  - 7 个 IM platform（Z2 范围）：Telegram、Feishu、企业微信、企业微信回调、Webhook、Email、OpenAI 兼容 API server
  - 7 个 LLM provider（Z3 范围）：OpenAI / Anthropic / Gemini / DeepSeek / Qwen / GLM / 自定义 endpoint
  - Skills 默认 opt-in（Z4）：用户主动 enable 才生效
  - 响应延迟：Z5 KPI（custom gpt-5.5 p50 −52.0%、deepseek-chat −39.7%）
  - 数据目录：`~/.zhenguo/`（H2 起唯一来源，无 hermes fallback）
- **docs URL** `hermes-agent.nousresearch.com/docs/...` 占位处理：
  - 选项 A：替换为 `https://github.com/asfovan/zhenguo`（GitHub repo URL，能落地的最稳路径）
  - 选项 B：保留 nousresearch URL + 加 `<!-- TODO(Z8): replace with zhenguo docs site -->` 注释
  - **推荐选项 A**：让 always-on skill 不再引用上游 URL

#### 1.2 3 个代码锚点同步切

```python
# agent/skill_utils.py:28
ALWAYS_ON_SKILLS = frozenset({"hermes-agent"})  # before
ALWAYS_ON_SKILLS = frozenset({"zhenguo-agent"})  # after

# agent/prompt_builder.py:148-149
"itself, load the `hermes-agent` skill with skill_view(name='hermes-agent') "
"before answering. Docs: https://hermes-agent.nousresearch.com/docs"
# →
"itself, load the `zhenguo-agent` skill with skill_view(name='zhenguo-agent') "
"before answering. Docs: https://github.com/asfovan/zhenguo"

# agent/prompt_builder.py:1215
"skills, voice, gateway, plugins, or any feature — load the `hermes-agent` skill "
# →
"skills, voice, gateway, plugins, or any feature — load the `zhenguo-agent` skill "

# agent/copilot_acp_client.py:524
"name": "hermes-agent",
# →
"name": "zhenguo-agent",
```

最后跑：

```bash
grep -RIn '"hermes-agent"\|'\''hermes-agent'\''\|hermes-agent\b' --include="*.py" agent/ zhenguo_cli/ 2>/dev/null | \
  grep -v "^./source/\|^./docs/\|^./.git/"
```

应只剩 README attribution / UPSTREAM.md / 上游 docs URL 注释。

### Step 2 — 其它 skills/ 目录改名

```bash
git mv skills/software-development/hermes-agent-skill-authoring \
       skills/software-development/zhenguo-agent-skill-authoring

git mv skills/software-development/debugging-hermes-tui-commands \
       skills/software-development/debugging-zhenguo-tui-commands
```

进入两个目录 review `SKILL.md` 与脚本内 hermes 字眼，按 Z2-Z6 实际行为改写。

### Step 3 — `_hermes_home.py` skill 辅助脚本改名

```bash
git mv skills/productivity/google-workspace/scripts/_hermes_home.py \
       skills/productivity/google-workspace/scripts/_zhenguo_home.py
```

跟着 grep 引用方：

```bash
grep -RIln "_hermes_home" skills/productivity/google-workspace/ --include="*.py" --include="*.md" --include="*.sh"
```

逐一改为 `_zhenguo_home`。文件 docstring 内 "Hermes process" 改为 "zhenguo process"。

### Step 4 — `agent/transports/hermes_tools_mcp_server.py` 改名

```bash
git mv agent/transports/hermes_tools_mcp_server.py \
       agent/transports/zhenguo_tools_mcp_server.py

git mv tests/agent/transports/test_hermes_tools_mcp_server.py \
       tests/agent/transports/test_zhenguo_tools_mcp_server.py
```

批量 sed import 与标识符（同 H3 两轮 sed 策略）：

```bash
# 第一轮：import 行
files=$(grep -RIl "from agent\.transports import hermes_tools_mcp_server\|from agent\.transports\.hermes_tools_mcp_server\|import hermes_tools_mcp_server" --include="*.py" . | grep -v "^./source/\|^./optional-skills/\|^./.git/")
for f in $files; do
  sed -i 's/hermes_tools_mcp_server/zhenguo_tools_mcp_server/g' "$f"
done

# 第二轮：标识符级
files=$(grep -RIl "\bhermes_tools_mcp_server\b" --include="*.py" . | grep -v "^./source/\|^./optional-skills/\|^./.git/")
for f in $files; do
  sed -i 's/\bhermes_tools_mcp_server\b/zhenguo_tools_mcp_server/g' "$f"
done
```

### Step 5 — `tools/xai_http.py::hermes_xai_user_agent` 改名

```bash
files=$(grep -RIl "\bhermes_xai_user_agent\b" --include="*.py" . | grep -v "^./source/\|^./optional-skills/\|^./.git/")
for f in $files; do
  sed -i 's/\bhermes_xai_user_agent\b/zhenguo_xai_user_agent/g' "$f"
done
```

### Step 6 — `agent/lsp/install.py::hermes_lsp_bin_dir` 改名

```bash
files=$(grep -RIl "\bhermes_lsp_bin_dir\b" --include="*.py" . | grep -v "^./source/\|^./optional-skills/\|^./.git/")
for f in $files; do
  sed -i 's/\bhermes_lsp_bin_dir\b/zhenguo_lsp_bin_dir/g' "$f"
done
```

### Step 7 — README 与 README.zh-CN 非 attribution 字眼

`README.md`：

- L1 fork attribution → 保留
- L5 "starts from the hermes-agent codebase" → "starts from the upstream hermes-agent codebase"（强调是 baseline reference，并加 link 到 UPSTREAM.md）
- L7 "leftover Hermes compatibility surfaces" → "leftover compatibility surfaces"（去掉 Hermes 形容词，因为已清完）
- L53 attribution → 保留

`README.zh-CN.md` 对应行同步改写。

### Step 8 — prod 代码 docstring / 注释 复核

逐文件改写：

- `utils.py:1` docstring `Shared utility functions for hermes-agent.` → `Shared utility functions for zhenguo.`
- `acp_adapter/__init__.py:1` docstring `ACP ... adapter for hermes-agent.` → `ACP ... adapter for zhenguo.`
- `zhenguo_cli/plugins.py:7` docstring `shipped with hermes-agent` → `shipped with zhenguo`
- `zhenguo_cli/config.py:1258, 1276, 2125` 注释/字符串中的 hermes-agent → zhenguo
- `zhenguo_cli/profile_distribution.py:114` skip list 中的 `"hermes-agent"` → `"zhenguo-agent"`（与 Step 1 kernel skill 改名保持一致）

### Step 9 — Skill SKILL.md 散落字眼

- `skills/github/github-auth/SKILL.md` L55, L134 示例 token 名字 → `zhenguo` / `zhenguo-<machine-name>`
- `skills/creative/excalidraw/SKILL.md:39` `"source": "hermes-agent"` → `"source": "zhenguo-agent"`
- `skills/media/spotify/SKILL.md` 内 docs URL → 同 Step 1.1 docs URL 决策

### Step 10 — 上游 docs URL 占位（决策记录）

不改 URL 本体（避免引用不存在的 zhenguo docs 站），但在以下文件中**首次出现 URL 处加 TODO 注释**：

- `zhenguo_cli/auth.py:106` (SPOTIFY_DOCS_URL)
- `zhenguo_cli/auth.py:110` (XAI_OAUTH_DOCS_URL)
- `zhenguo_cli/config.py:1280` (model catalog URL)
- `zhenguo_cli/kanban.py:169` (error message URL)

注释格式：

```python
# TODO(Z8): replace upstream nousresearch docs URL with zhenguo docs site
# once deployment phase publishes the zhenguo doc tree.
```

Step 1.1 已用 GitHub repo URL 替换的不需要 TODO。

### Step 11 — `phase-h-plan.md` §2 影响面盘点表更新

把 H4 行从 "H4" / "待启动" 改为 "H4 ✅"；docs/hermes-local-setup.md 行改为 "用户已删除/不存在，无需处理"。

### Step 12 — 跑两步法 + 写 notes

- `docs/benchmarks/pytest-h4-stepA.log` / `pytest-h4-stepB.log`
- `docs/development/phase-h4-notes.md` 模仿 `phase-h3-notes.md` 结构
- 更新 `docs/development/phase-h-plan.md` 顶部进度表 H4 行 + §3 H4 段尾 "实际完成范围"
- 更新 `docs/development/zhenguo-立项大纲.md` 状态快照（最新合并 commit / 最新完成项 / 下一阶段 = Z8 部署形态）

---

## 3. 验收

| 项 | 命令 | 期望 |
|---|---|---|
| Kernel skill 目录改名 | `ls skills/autonomous-ai-agents/ \| grep hermes` | 0 行 |
| Kernel skill 在 system prompt 中正常注入 | `uv run python -c "from agent.skill_utils import ALWAYS_ON_SKILLS; print(ALWAYS_ON_SKILLS)"` | `frozenset({'zhenguo-agent'})` |
| 3 代码锚点改完 | `grep -nE "'hermes-agent'\|\"hermes-agent\"" agent/skill_utils.py agent/prompt_builder.py agent/copilot_acp_client.py` | 0 行 |
| 其它 skills/ 目录改名 | `find skills/ -iname "*hermes*" -not -path "skills/autonomous-ai-agents/zhenguo-agent*"` | 0 行 |
| `_hermes_home.py` 改名 | `find skills/ -name "_hermes_home*"` | 0 行 |
| `hermes_tools_mcp_server.py` 改名 | `find . -name "hermes_tools_mcp_server*" -not -path "./source/*" -not -path "./.git/*"` | 0 行 |
| `hermes_xai_user_agent` / `hermes_lsp_bin_dir` 标识符归零 | `grep -RIn "\\bhermes_\\(xai_user_agent\\|lsp_bin_dir\\)\\b" --include="*.py" . \| grep -v "^./source/\|^./.git/\|^./optional-skills/"` | 0 行 |
| README 非 attribution 字眼复核 | `grep -nE "[Hh]ermes" README.md README.zh-CN.md \| grep -v "fork of \[hermes-agent\|upstream hermes-agent baseline"` | 0 行 |
| `uv run zhenguo --version` smoke | dashboard 启动 + `/api/status` HTTP 200 | ✅ |
| Always-on skill 注入 smoke | 启动一轮 LLM 对话，`--debug-prompt`（或 latency trace）能看到 `zhenguo-agent` skill 内容 | ✅ |
| Step A 两步法相对 Z6 基线净新增 failure | `diff` 同 H1/H3 基线 | ≤ 0（H4 应继承 H3 的 10 行水位，不允许新增可复现的 H4 引入失败） |
| Step B 两步法 | `pytest-h4-stepB.log` | 1 failure（既有 flake） |

**剩余允许保留的 hermes 字眼**（H4 后 grep 仍会有但不算遗漏）：

1. fork attribution（README 顶部、UPSTREAM.md、LICENSE）
2. `hermes-agent.nousresearch.com` 上游 docs URL + TODO(Z8) 注释
3. systemd unit name `hermes-gateway` / launchd label `ai.hermes.gateway`（runtime artifact，Z8 处理）
4. 局部变量名 `hermes_home` / `hermes_test` / `hermes_main` 等（cosmetic，不影响功能）
5. `optional-skills/` 内字眼（H 系列显式排除）
6. 历史 phase 文档 / benchmarks log（git 历史，不动）
7. `source/` 上游参考仓库（H 系列全程不动）

---

## 4. 风险与缓解

| 风险 | 概率 | 影响 | 缓解 |
|---|---|---|---|
| Step 1.1 SKILL.md 全文重写质量不达预期 | 中 | 中 | 用 Z2-Z6 各 phase notes 作为内容素材；写完跑 `zhenguo --debug-prompt`（或抓 latency trace）确认 skill 内容能正常注入 |
| Kernel skill 改名后 `ALWAYS_ON_SKILLS` 与 `skill_view(name=...)` 指向不一致，system prompt 注入失败 | 低 | 高 | Step 1.2 一次性改完 4 处；改完后跑 dashboard smoke + 一轮对话；如失败立即整 commit revert |
| Step 4 `hermes_tools_mcp_server` 改名漏掉 MCP 注册侧动态引用 | 中 | 中 | 第二轮 sed 用 `\b...\b` 词边界；改完后 `pytest --collect-only` 与 `uv run zhenguo gateway run` smoke |
| README 改写过度，误删 attribution | 极低 | 中 | 改前对照 phase-h-plan.md §1 "保留 vs 删除" 决策表；只动 L5/L7，L1/L53 不动 |
| 上游 docs URL 改成 GitHub repo URL 后用户访问体验下降 | 低 | 低 | 选项 A 仅用于 Step 1.1 kernel skill SKILL.md；其它 12 个文件保留原 URL + TODO(Z8) 注释 |
| 单 commit 改动面较 H3 小但仍涉及 system prompt 注入路径 | 低 | 中 | 失败整 commit revert，仓库回到 H3 末态 (`a2b2eb780`) |

**回退**：单 commit 完成全部改动，失败 `git revert HEAD`，仓库回到 H3 末态。

---

## 5. 测试基线策略

- Step A 基线**继续用** `docs/benchmarks/pytest-z6-stepA.log`（保持 H 系列同基线）
- H3 把 Step A 失败数降到 10 行；H4 预期继承（不允许新增可复现 failure），xdist 类 flake 不算
- Step B 期望 1 failure（与 Z6 一致的 `test_real_interrupt_subagent`）

---

## 6. 上游 sync 约束

- H4 是 H 系列最后一个 phase，本 phase 仍 freeze 上游 sync
- **H4 merge 之后**整个 H 系列 close，**可以**做一次 `git fetch upstream && git merge upstream/main` 把上游近期改动拉下来
- 上游 sync 是独立动作，不属于 H4 范围；用户自行决定时机

---

## 7. 提交规约

- **分支**：`codex/phase-h4-cleanup`，基于 `main` 当前 HEAD (`a2b2eb780`)
- **commit 风格**：单一 feat commit，subject 形如 `feat(h4): rename kernel skill + clean up trailing hermes residue`
- **commit body**：列出 kernel skill rename / skills 目录改名 / 3 个 identifier rename / README 字眼 / TODO(Z8) URL 标记 + 验收结论 + 保留项说明
- **merge 风格**：`--no-ff merge: phase h4 tail cleanup of hermes residue`，沿用 H1/H2/H3 形式
- **不要 push 到 origin**，等用户指令

---

## 8. 交付物

- `feat(h4)` commit + `merge` commit on `main`
- `docs/development/phase-h4-notes.md`（模仿 `phase-h3-notes.md` 结构）
- `docs/benchmarks/pytest-h4-stepA.log` / `pytest-h4-stepB.log`
- 更新 `docs/development/phase-h-plan.md` 顶部进度表 H4 行 + 影响面盘点表
- 更新 `docs/development/zhenguo-立项大纲.md` 状态快照：H 系列 close，下一阶段 = Z8 部署形态
- 重写后的 `skills/autonomous-ai-agents/zhenguo-agent/SKILL.md`（可对照 Z2-Z6 实际能力清单）

---

## 9. 给 Codex 的执行入口提示

```
任务：实施 H4 — H 系列收尾（kernel skill 重命名 + 杂项清理）
依据：/home/asfos/zhenguo/docs/development/phase-h4-plan.md
分支：codex/phase-h4-cleanup（基于 main a2b2eb780）
核心：
  1. Step 1 kernel skill 改名是最敏感的一步（影响 always-on system prompt 注入），4 处锚点必须一次性改完
  2. Step 1.1 SKILL.md 全文重写按 Z2-Z6 实际能力，参考 phase-z{2,3,4,5,6}-notes.md
  3. Step 4-6 module/identifier 改名沿用 H3 两轮 sed 策略（import + 标识符级 \b...\b 词边界）
  4. Step 10 上游 docs URL 不改本体，只加 TODO(Z8) 注释；唯一例外是 Step 1.1 kernel skill SKILL.md 用 GitHub repo URL 替换
  5. 系统级 hermes-gateway systemd / launchd 保留（Z8 范围），局部变量名 hermes_home 等保留（cosmetic）
提交前必须：
  1. 完成 §2 全部 12 个 Step
  2. §3 验收 12 项全部通过
  3. 写 phase-h4-notes.md + 跑两步法日志
  4. 更新 phase-h-plan.md 顶部进度表 + §2 影响面盘点表 + zhenguo-立项大纲.md 状态快照（H 系列 close）
  5. 单 commit + --no-ff merge，不 push remote
```
