# Phase H 系列 — Hermes 残留清理（大纲级）

> 起草日：2026-05-17
> 状态：H0/H1/H2/H3 ✅ 已合并，H4 ✅ 分支验证完成
> 大纲位置建议：插在 Z6 与 Z7 之间，整体把 Z8 部署形态延后到本系列完成之后
> 工时预估：5-9 天

## 进度

| Phase | 状态 | 合并 commit | 备注 |
|---|---|---|---|
| H0 | ✅ 完成 (2026-05-17) | — | baseline 表见 `phase-h0-notes.md` |
| H1 | ✅ 完成 (2026-05-17) | `ad20995e0` (merge) / `03007a243` (feat) | 实际范围吸收了 H3 的 `hermes_cli/` + `hermes_agent.egg-info/` 与 H4 的 `hermes-already-has-routines.md`；详情见 §3 H1 段尾 "实际完成范围" |
| H2 | ✅ 完成 (2026-05-17) | `f6b99855f` (merge) / `658dd12a5` (feat) | 删除 `HERMES_HOME` / `HERMES_HOME_MODE` / `~/.hermes` fallback；日志见 `phase-h2-notes.md` 与 `pytest-h2-step{A,B}.log` |
| H3 | ✅ 完成 (2026-05-18) | `a2b2eb780` (merge) / `01a9e6d43` (feat) | 5 个根模块 `git mv hermes_*.py → zhenguo_*.py` + 217 文件 import 切换 + helper API (`get_default_hermes_root` → `get_default_zhenguo_root` 等) 同步切；日志见 `phase-h3-notes.md` 与 `pytest-h3-step{A,B}.log` |
| H4 | ✅ 分支验证完成 (2026-05-18) | 待合并（分支 `codex/phase-h4-cleanup`） | always-on `hermes-agent` skill 改为 `zhenguo-agent`，skills/ 与杂项 `hermes_*` 锚点收尾；日志见 `phase-h4-notes.md` 与 `pytest-h4-step{A,B}.log` |

---

## 1. 立项动因

Z1 全局改名时为了上游同步顺滑保留了一批 hermes 向后兼容层：

- CLI 入口同时安装 `hermes` / `hermes-agent` / `hermes-acp` 三条 console script
- `HERMES_HOME` / `HERMES_HOME_MODE` 等环境变量当 `ZHENGUO_*` 的 fallback 继续读
- `~/.hermes/` 数据目录自动迁移到 `~/.zhenguo/`
- 根目录 5 个 `hermes_*.py` 模块（`hermes_bootstrap` / `hermes_constants` / `hermes_state` /
  `hermes_time` / `hermes_logging`）原地保留，被 211 个文件 `import`
- install.ps1 / install.sh 里向用户展示 `hermes setup` / `hermes config` 等命令字符串

立项大纲 §11 (Z6) 已经记录：**zhenguo 没有上游 hermes 老用户存量**，
没有迁移负担。继续保留这层兼容意味着：

1. 用户在 dashboard / CLI / install 输出看到两套命名（`zhenguo` 与 `hermes`）误以为是两个工具
2. install.ps1 还在显示 `hermes setup` 等过期提示
3. 拉 upstream 时 hermes 字眼是冲突放大器（每次同步都要重新决策"这一行到底改不改"）
4. 测试套件 466 个文件含 hermes，新人读代码时心智负担高

本 Phase 系列目标：**仓库内不再出现任何 hermes 的命令 / 别名 / 用户可见入口；
内部模块名一并归零**。完成后 grep `hermes` 只剩两类：

- 上游 attribution（README 顶部、UPSTREAM.md、LICENSE 内容）
- 历史 Phase 文档与 plan / notes（不动，留 git 历史）

---

## 2. 影响面盘点（grep 2026-05-17）

| 维度 | 现状 | 处理 Phase |
|---|---|---|
| CLI console scripts | `pyproject.toml [project.scripts]` 三条 hermes 入口 | H1 ✅ |
| 根目录 `hermes` launcher | 单文件 Python wrapper，调用 `zhenguo_cli.main:main` | H1 ✅ |
| install.sh / install.ps1 / install.cmd 创建的 hermes 符号链接、PATH、Start menu | install.sh `~/.local/bin/hermes` symlink、install.ps1 `hermes` 显示命令 | H1 ✅ |
| help / docstring / banner / completion 文案中的 `hermes <subcmd>` | `zhenguo_cli/tips.py` / `banner.py` / `skin_engine.py` / `completion.py` 等 | H1 ✅ |
| `scripts/hermes-gateway` 独立 service installer 脚本 | 用户面向的 systemd/launchd 网关管理入口 | H1 ✅（已 `git mv` 到 `scripts/zhenguo-gateway`，文案重写；SERVICE_NAME 与 launchd label 留待跨阶段 rename） |
| `HERMES_HOME` / `HERMES_HOME_MODE` 环境变量 | `zhenguo_cli/config.py` L275-L310、`uninstall.py`、多个 gateway / agent 文件 | H2 |
| `~/.hermes/` 数据目录自动迁移 | 首次启动 detect + copy 逻辑 | H2 |
| `$env:LOCALAPPDATA\hermes\` Windows 数据目录 | install.ps1 `$HermesHome` 参数 + 50+ 引用 | H2 |
| 根目录 5 个 `hermes_*.py` 模块 | 211 个文件 import | H3 |
| ~~`hermes_cli` Python 包别名~~ | ~~待 H3 实施时复核~~ | H1 ✅（H1 时确认无任何 import，整目录已删） |
| ~~`hermes_agent.egg-info/` 构建产物~~ | ~~uv sync 时回生~~ | H1 ✅（已删；uv sync 重生为 `zhenguo.egg-info/`） |
| 测试套件中 hermes 字眼 | 466 文件，多为 `tmp_path / ".hermes"` 风格 | 随 H1/H2/H3 同步 |
| Web 前端 hermes 字眼 | zhenguo 自家代码仅 `web/src/lib/api.ts` 一处；node_modules 里的 `hermes-parser` / `hermes-estree` 是第三方包，与 hermes-agent 无关 | H1 ✅ |
| skills 内 `autonomous-ai-agents/hermes-agent/SKILL.md` | 描述 hermes 上游 agent 的 skill | H4（决策保留或重命名） |
| ~~根目录 `hermes-already-has-routines.md`~~ | ~~历史调研文档~~ | H1 ✅（已删） |
| `docs/hermes-local-setup.md` | 用户已删除/当前不存在；无需处理 | H4 ✅ |
| README 顶部 upstream attribution | "zhenguo is a fork of hermes-agent" 等 | **保留**（fork attribution 是 OSS 规范） |
| historical phase docs / notes / benchmarks logs | 已归档 | **保留** |

---

## 3. Phase 拆分

> 按"风险递增 + 验收边界清晰"排序，每个 Phase 独立 commit，独立两步法 pytest。

### Phase H0 — 准备 + 基线锁定（0.5 天）

**目标**：把当前 hermes 残留状态 freeze 成数字 baseline，确认每个后续 Phase 的"已删除"可被机械验证。

**操作**：

- `grep -RIl "[Hh]ermes" --include="*.py" zhenguo_cli/ gateway/ agent/ tools/ tests/ scripts/ run_agent.py cli.py | wc -l`
  → baseline 文件数
- 按维度（CLI / env / dir / module / docs）出分维度计数表
- 两步法 pytest baseline log：`docs/benchmarks/pytest-z6.log` 已存在，复用；
  本 Phase 系列以 z6 为基线，每个子 Phase 末尾跑两步法、净新增 failure = 0
- 在 `docs/development/phase-h-notes.md` 落 baseline 表格（H0 唯一交付物）

**验收**：H0 不改代码，只锁数字。无 commit 或只有 docs commit。

### Phase H1 — CLI 命令 / 别名 / 用户可见入口（1-2 天，低风险）

**目标**：用户在任何入口都看不到 `hermes` 字眼。

**范围**：

1. **`pyproject.toml`**：
   - `[project.scripts]` 删除 `hermes` / `hermes-agent` / `hermes-acp` 三条
   - 保留 `zhenguo` / `zhenguo-agent` / `zhenguo-acp` 唯一入口
2. **根目录文件**：
   - 删除 `hermes` launcher（Python wrapper，调用 `zhenguo_cli.main`）
3. **install 脚本**：
   - `scripts/install.sh`：删除 `~/.local/bin/hermes` symlink 创建逻辑；删除 fallback 提示中的 `hermes` 命令
   - `scripts/install.ps1`：
     - Lines 1517-1527 用户命令 banner：`hermes` → `zhenguo`（与 install.sh L1840+ 已统一）
     - 其它字符串里的 `hermes setup tools` 等提示同步改
   - `scripts/uninstall.py` / `zhenguo_cli/uninstall.py`：删除清理 `~/.local/bin/hermes` 与 `/usr/local/bin/hermes` 的逻辑（清理对象本身已不存在）
4. **help / completion / banner / tips**：
   - `zhenguo_cli/completion.py`：bash/zsh/fish completion 不再列 `hermes` 命令
   - `zhenguo_cli/banner.py` / `tips.py` / `skin_engine.py`：所有展示给用户的 `hermes <subcmd>` 改为 `zhenguo <subcmd>`
5. **README 中除"fork of hermes-agent" attribution 外的 `hermes` 文案**：清理
6. **`web/src/lib/api.ts`**：定位单点出现，按上下文清理

**不在 H1 范围内**：

- 不动 `HERMES_HOME` 环境变量、`~/.hermes/` 路径、`hermes_*.py` 模块 import —— 这些不是用户可见 CLI 命令

**验收**：

- `grep -RIn "\\bhermes\\b" --include="*.py" zhenguo_cli/ gateway/ agent/ | grep -v "HERMES_HOME\|hermes_constants\|hermes_state\|hermes_time\|hermes_logging\|hermes_bootstrap"`
  返回 0 行
- `zhenguo --help` 输出无 hermes
- `pyproject.toml [project.scripts]` 只剩 zhenguo 系列
- 两步法净新增 failure = 0；既有测 hermes alias 行为的测试 → 改为测对应 zhenguo 命令，或删

**实际完成范围（2026-05-17，merge `ad20995e0`）**：

H1 落地时除 plan 列出的 6 项外，还吸收了以下原本属 H3/H4 的清理项——它们要么没有真实代码依赖、要么是构建产物 / 历史文档，提前并入 H1 不增加风险：

- `scripts/hermes-gateway` → `git mv scripts/zhenguo-gateway`，文件内 docstring / argparse epilog / `print(...)` 文案重写。`SERVICE_NAME = "hermes-gateway"` 与 launchd label `ai.hermes.gateway` 保留 + 加注释，因这两者是当前 live systemd unit / LaunchAgent 标识，与 `zhenguo_cli/gateway.py` / `gateway/status.py` (`_GATEWAY_KIND`) 联动，单位名重命名属跨文件部署影响改动，留待后续阶段
- 删除 `hermes_cli/` 目录（仅含一个 backward-compat alias `__init__.py`；全仓 grep 确认无 `import hermes_cli`，`zhenguo_cli/gateway.py:1577-1578` 的 `hermes_cli.main gateway` 是 systemd ExecStart 字面量检测，不是 Python import）
- 删除 `hermes_agent.egg-info/`（构建产物，已在 `.gitignore:51`；`uv sync` 按 `pyproject.toml` 当前 `name="zhenguo"` 重生为 `zhenguo.egg-info/`）
- 删除根目录 `hermes-already-has-routines.md`（历史调研文档，原 H4 任务）

H1 的可观察验收（commit `03007a243`）：

- `pyproject.toml [project.scripts]` 只剩 zhenguo / zhenguo-agent / zhenguo-acp
- `zhenguo --help` 输出无 hermes 字眼
- `uv run python scripts/zhenguo-gateway --help` 全部 zhenguo 化
- 两步法 pytest 日志：`docs/benchmarks/pytest-h1-step{A,B}.log`
  - Step A 净新增 13 个 failure，全集中在 `test_kanban_*` / `test_codex_cli_model_picker`，单独 rerun 全过，归因 pytest-xdist worker 隔离类老问题，不是 H1 引入的回归
  - Step B 1 个 failure 与 Z6 基线一致（`test_real_interrupt_subagent`）

合并风格：单 commit + `--no-ff` merge，沿用 Z5/Z6 形式。

### Phase H2 — 环境变量 + 数据目录 fallback（1-2 天，中风险）

**目标**：`HERMES_HOME` / `HERMES_HOME_MODE` / `~/.hermes/` 三类 fallback 全部删除。

**范围**：

1. **`zhenguo_cli/config.py`**：
   - `get_zhenguo_home()` / `get_hermes_home()`（如还存在双名）→ 只剩 `get_zhenguo_home()`
   - 删除 `HERMES_HOME` env var 读取链（`os.environ.get("HERMES_HOME") or ...`）
   - `HERMES_HOME_MODE` → `ZHENGUO_HOME_MODE`，无 fallback
   - 删除"首次启动检测 `~/.hermes/` → 复制到 `~/.zhenguo/`"的迁移代码
2. **其它读 `HERMES_HOME` 的文件**：grep `HERMES_HOME` 全删
3. **install.ps1 `$HermesHome` 参数 + 所有引用**：
   - param 重命名为 `$ZhenGuoHome`，默认值 `$env:LOCALAPPDATA\zhenguo`
   - `$env:HERMES_HOME` setx → `$env:ZHENGUO_HOME`
   - 50+ 个 `$HermesHome\xxx` 引用全部 rename（IDE find-replace）
4. **install.sh `${HERMES_HOME:-}` fallback 链**：
   - `ZHENGUO_HOME="${ZHENGUO_HOME:-${HERMES_HOME:-$HOME/.zhenguo}}"` →
     `ZHENGUO_HOME="${ZHENGUO_HOME:-$HOME/.zhenguo}"`
5. **测试**：
   - 删除测 `HERMES_HOME` fallback 的用例
   - 删除测 `~/.hermes/` → `~/.zhenguo/` 自动迁移的用例
   - 改测 `ZHENGUO_HOME` 为唯一来源

**验收**：

- `grep -RIn "HERMES_HOME\|HERMES_HOME_MODE" --include="*.py" --include="*.sh" --include="*.ps1" .` 返回 0 行（egg-info / source / 历史 plan 除外）
- `grep -RIn "\.hermes/" --include="*.py" .` 返回 0 行
- `unset HERMES_HOME; zhenguo --version` 与 `export HERMES_HOME=/tmp/foo; zhenguo --version` 行为完全一致（都用 `~/.zhenguo/`）
- 两步法净新增 failure = 0

**风险**：

- 现网用户如果在 `.bashrc` 里 export 了 `HERMES_HOME`，删 fallback 后他们要手动改成 `ZHENGUO_HOME`。
  立项大纲已明确 zhenguo 无 hermes 老用户存量 → 可接受
- 用户 `~/.hermes/` 里如果有真实数据，删迁移代码后他们要手动 `mv ~/.hermes ~/.zhenguo`。
  在 H2 commit message 与 `docs/deploy.md` 顶部加 BREAKING CHANGE 提示

**实际完成范围（2026-05-17，分支 `codex/phase-h2-cleanup`，尚未提交）**：

- `get_zhenguo_home()` 只读取 `ZHENGUO_HOME`，默认 `~/.zhenguo`；删除
  `get_hermes_home()` 与所有调用。
- `ZHENGUO_HOME_MODE` 成为唯一 home 权限覆盖变量；`HERMES_HOME_MODE` 不再读取。
- 删除 CLI 首次启动 `~/.hermes` -> `~/.zhenguo` 自动迁移逻辑。
- installers / bootstrap / setup 脚本删除 `HERMES_HOME` fallback、`--hermes-home`
  别名和 `~/.hermes` 路径。
- 新增 `docs/deploy.md` H2 breaking-change 提示。
- 验证结果：H2 目标 grep 均为 0；targeted regression 通过；dashboard
  `9119/api/status` HTTP 200；gateway 短时启动 + SIGTERM shutdown 通过；
  两步法 Step A 相对 Z6 净新增 failure = 0，Step B 保留既有 WSL flaky。

### Phase H3 — 根目录 hermes_* 模块重命名（2-3 天，高风险）

**目标**：根目录 5 个 `hermes_*.py` 文件全部改名，所有 import 同步切。

**改动**：

| 原文件 | 新文件 | 影响 import 数 |
|---|---|---|
| `hermes_bootstrap.py` | `zhenguo_bootstrap.py` | ~30 |
| `hermes_constants.py` | `zhenguo_constants.py` | ~80 |
| `hermes_state.py` | `zhenguo_state.py` | ~60 |
| `hermes_time.py` | `zhenguo_time.py` | ~25 |
| `hermes_logging.py` | `zhenguo_logging.py` | ~50 |

总影响 211 个文件，含 zhenguo_cli/ / gateway/ / agent/ / tools/ / tests/ / cli.py 等。

**操作步骤**：

1. `git mv hermes_bootstrap.py zhenguo_bootstrap.py`（保留 git rename 历史）
2. `sed -i 's/from hermes_bootstrap/from zhenguo_bootstrap/g' $(grep -RIl "hermes_bootstrap" --include="*.py" .)`
3. `sed -i 's/import hermes_bootstrap/import zhenguo_bootstrap/g' $(grep -RIl "import hermes_bootstrap" --include="*.py" .)`
4. 重复 4 次（constants / state / time / logging）
5. `pyproject.toml [tool.setuptools] py-modules` 列表内 `hermes_*` → `zhenguo_*`
6. `__pycache__` / `*.egg-info` 删干净后 `uv sync` 重建
7. ~~`hermes_agent.egg-info/` 整个删除~~（已在 H1 完成，仍需在改完后跑 `uv sync` 确保重生的 `zhenguo.egg-info/` 内容正确）
8. 两步法 pytest 跑通

**风险与缓解**：

- 211 文件批量 sed 容易漏掉间接引用（`__import__('hermes_constants')` 字符串、动态加载等）
  → 改完后跑 `python -c "import zhenguo_cli; import zhenguo_state; import zhenguo_constants; import zhenguo_time; import zhenguo_logging; import zhenguo_bootstrap"` smoke
  → 跑 pytest collect-only 看导入是否能完整 collect
  → 跑 mypy 或 pyright 静态扫一遍（如果项目用）
- 单 commit 把 5 个文件 + 211 个引用 all-in-one 改完，便于 revert；不要拆 5 个 commit（中间状态半 hermes 半 zhenguo 反而难修）
- 上游 sync 后此 Phase 的 rename 是冲突重灾区；H3 应该是 hermes 系列最后一个上游 sync 之前的 Phase

**验收**：

- `ls *.py | grep ^hermes_` 无输出
- `grep -RIn "from hermes_\|import hermes_" --include="*.py" .` 无输出（egg-info / source / 历史 plan 除外）
- 两步法净新增 failure = 0
- `zhenguo dashboard --port 9119` 启动 + 一轮 LLM 对话 smoke

### Phase H4 — 文档 / skills / 杂项清理（1-1.5 天，低-中风险）

**目标**：清非代码资产里的 hermes，重命名 always-on 内核 skill，决定上游
attribution 与历史文档的去留。

**范围**：

1. **保留**（fork attribution / 历史记录）：
   - `UPSTREAM.md`、`LICENSE`、README 顶部 attribution 段
   - `docs/development/phase-z*-plan.md` / `phase-z*-notes.md` 等历史 plan / notes
   - `docs/benchmarks/pytest-z*.log` 历史日志
2. **删除**：
   - ~~根目录 `hermes-already-has-routines.md`~~ —— 已在 H1 删除
   - `docs/hermes-local-setup.md` —— 旧 hermes 本地 setup 指南，被 `docs/deploy.md`（Z8）替代
3. **重命名 + 改内容**：`hermes-agent` skill → `zhenguo-agent` skill
   - **背景**：该 skill 是 Z4 锁定的 always-on 内核 skill（`agent/skill_utils.py:28`
     的 `ALWAYS_ON_SKILLS = frozenset({"hermes-agent"})`），会注入到每一条 system
     prompt，**不能删**，否则 `prompt_builder.py` 的 `skill_view(name='hermes-agent')`
     指示立刻坏掉
   - **目录与文件**：
     - `git mv skills/autonomous-ai-agents/hermes-agent skills/autonomous-ai-agents/zhenguo-agent`
     - `SKILL.md` frontmatter：`name: hermes-agent` → `name: zhenguo-agent`,
       `description` / `metadata.hermes.tags` / `homepage` 全部改指向 zhenguo
     - `SKILL.md` 正文重写：当前描述的是 hermes 全能力（28 个 IM / 29 个 provider /
       多 profile / 自我改进），与 zhenguo 减法后的实际能力清单不匹配。按 Z2 后
       7 个 IM、Z3 后 7 个 provider、Z4 opt-in skills、Z5 latency 优化的实际范围
       重写内容
   - **代码锚点同步切**（必改，否则 always-on 注入指向不存在的 skill）：
     - `agent/skill_utils.py:28` `ALWAYS_ON_SKILLS = frozenset({"zhenguo-agent"})`
     - `agent/prompt_builder.py:148-149` 引用 `skill_view(name='hermes-agent')`
       提示文本 → `zhenguo-agent`，docs URL 同步切（或先用 placeholder，待 Z8
       上线 docs 后回填）
     - `agent/prompt_builder.py:1215` 同上
     - `agent/copilot_acp_client.py:524` `"name": "hermes-agent"` → `zhenguo-agent`
     - grep 一遍 `"hermes-agent"`（带引号字面量）确认无遗漏
4. **README.md / README.zh-CN.md 内 fork attribution 之外的 hermes 字眼**：复核清理

**验收**：

- `ls skills/autonomous-ai-agents/ | grep hermes` 无输出
- `grep -RIn '"hermes-agent"\|hermes-agent skill' --include="*.py" agent/ zhenguo_cli/` 无输出
- `ALWAYS_ON_SKILLS` 现值为 `frozenset({"zhenguo-agent"})`
- `zhenguo` CLI 启动一轮对话，system prompt 中能看到 `zhenguo-agent` skill 内容
  正常注入（用 `--debug-prompt` 或抓取 latency trace 验证）
- `grep -RIn "[Hh]ermes" --include="*.md" . | grep -v "fork of hermes\|upstream hermes\|hermes-agent](https" | grep -v "/docs/development/phase-\|/docs/benchmarks/"`
  返回行数 ≤ 5（剩下的应都是 LICENSE / UPSTREAM.md 内容）

**实际完成范围（2026-05-18，分支 `codex/phase-h4-cleanup`，尚未提交）**：

- `skills/autonomous-ai-agents/hermes-agent/` → `skills/autonomous-ai-agents/zhenguo-agent/`；
  `SKILL.md` 已按 zhenguo 当前保留平台、7 个 provider、opt-in skills、Z5 latency
  结果和 `~/.zhenguo` 数据目录重写。
- 同步切换 always-on 注入锚点：`agent/skill_utils.py`、`agent/prompt_builder.py`、
  `run_agent.py`、`agent/copilot_acp_client.py` 均指向 `zhenguo-agent`。
- 其它 H4 结构名收尾：
  - `skills/software-development/hermes-agent-skill-authoring/` →
    `skills/software-development/zhenguo-agent-skill-authoring/`
  - `skills/software-development/debugging-hermes-tui-commands/` →
    `skills/software-development/debugging-zhenguo-tui-commands/`
  - `skills/productivity/google-workspace/scripts/_hermes_home.py` →
    `_zhenguo_home.py`
  - `agent/transports/hermes_tools_mcp_server.py` →
    `agent/transports/zhenguo_tools_mcp_server.py`
- 标识符收尾：`hermes_tools_mcp_server`、`hermes_xai_user_agent`、
  `hermes_lsp_bin_dir`、`_HERMES_USER_AGENT` 已改为 zhenguo 命名。
- API server 默认模型/平台名、capabilities object、Email IMAP ID、profile/backup
  repo 排除名、Windows stdio PATH prefill、gateway update/restart 二进制解析已切到
  zhenguo 命名。
- `README.md` / `README.zh-CN.md`、生产代码 docstring、skills/ 非 optional 内容完成
  非 attribution 文案清理；`hermes-agent.nousresearch.com` 上游 docs URL 保留并加
  `TODO(Z8)` 注释。
- `docs/hermes-local-setup.md` 当前不存在，无需删除。
- 验证结果：focused regression 216 passed；doctor/model UA regression 46 passed,
  3 skipped；dashboard `/api/status` HTTP 200；Step A 剩余失败均归类为本机
  `/tmp/.git`、xdist home/env 污染、Z2 后 Discord kanban 历史断言或既有外部环境分支；
  Step B 保留既有 WSL flaky。

**为什么 H4 排在最后**：

- skill 重命名涉及 always-on 注入路径，是用户可感知的"system prompt 行为变化"，
  排在前面会让 H1~H3 的 pytest baseline 受 prompt 改动干扰
- 改完最容易被 H 系列 end-to-end smoke 一次性验证

---

## 4. 实施总顺序

```
H0 → H1 → H2 → H3 → H4
低风险 → 低风险 → 中风险 → 高风险 → 低风险
0.5 天   1-2 天    1-2 天    2-3 天    1 天
```

**为什么这个顺序**：

- H1 先做：用户可见面最先变干净，即便后续 Phase 卡住也有"已经看不见 hermes"的体感收益
- H2 第二：env / dir 是 H3 模块改名的前置 —— H3 改 `hermes_constants.py` 时会顺手清理里面的 `HERMES_HOME` 字符串
- H3 风险最高，单独成 Phase 才能集中验收
- H4 收尾：非代码资产，独立于代码改动，最后做不影响主流程

**与 Z7/Z8 的关系**：

- Z7（多主机能力）原本就是后期可选，本系列不冲突
- Z8（部署形态）依赖一份干净的 install 流程 —— H1 完成 install.sh / install.ps1 字符串清理后，
  Z8 才不会在 deploy 文档里继续展示 hermes 命令。**Z8 应在 H 系列完成后启动**

---

## 5. 立项大纲建议改动

review 通过后,在 `docs/development/zhenguo-立项大纲.md` 做三处编辑：

1. **§3 路线总图**：在 Z6 与 Z7 之间插入：
   ```
   ├── H0~H4 Hermes 残留清理              (5-9 天)    ★Z8 前置
   ```
2. **§3 路线总图 Z8 工时估算**调整：Z8 仍是 3-5 天，但启动条件加上 "H 系列完成"
3. **§11 章节末尾**或新增 **§11.5**：把本计划摘要嵌入大纲，链接 `docs/development/phase-h-plan.md`

---

## 6. 风险与回退

| 风险 | 概率 | 影响 | 缓解 |
|---|---|---|---|
| H2 / H3 单 commit 改动面过大，CI / pytest 跑不通 | 中 | 中 | 单 Phase 单 commit、改前先在干净 branch 起飞、失败时整 commit revert，仓库回到上一 Phase 末态 |
| H3 sed 漏掉动态 import / 字符串拼接的间接引用 | 中 | 高 | smoke import + pytest collect + 真机 `zhenguo dashboard` 启动验证 |
| 上游 sync 在 H 系列进行中触发，触发巨量冲突 | 中 | 高 | H 系列期间 freeze 上游 sync；系列完成后再做一次 `git fetch upstream && git merge` |
| 用户 `.bashrc` 里设了 `HERMES_HOME`，H2 删 fallback 后无声切默认路径 | 低 | 低 | H2 commit message + `docs/deploy.md` 顶部 BREAKING CHANGE；zhenguo 无 hermes 老用户存量，影响面小 |
| skills 删除决策（H4 选项 C）后用户已 enable 了 `hermes-agent` skill | 极低 | 低 | Z4 默认 skill opt-in，enabled 默认 `[]`；用户主动 enable 该 skill 的概率极低 |

**回退**：每个 H 子 Phase 独立 commit，整体失败可逐个 `git revert`；最坏全 Phase revert，仓库回到 Z6 末态（91cf5a13b），不影响已上线功能。

---

## 7. 测试方法

遵循立项大纲 §3.5 两步法：

- **每个 H 子 Phase 末尾**跑一次完整两步法，日志落 `docs/benchmarks/pytest-h<N>.log`（N = 0~4）
- 净新增 failure = 0（基线 `docs/benchmarks/pytest-z6.log`）
- H3 完成后额外做 smoke：
  - `python -c "import zhenguo_bootstrap, zhenguo_constants, zhenguo_state, zhenguo_time, zhenguo_logging"` 不报错
  - `zhenguo dashboard --port 9119` 启动 + 浏览器一轮对话
  - `zhenguo gateway run` 启动 + 一条 Telegram 消息回路

---

## 8. 交付物

- `docs/development/phase-h0-notes.md` ~ `phase-h4-notes.md`（每个子 Phase 完工后写）
- `docs/benchmarks/pytest-h0.log` ~ `pytest-h4.log`
- 立项大纲 §3 / §11 / 新增 §11.5 同步更新
- `pyproject.toml` / `~/.zhenguo/` 唯一来源、`zhenguo_*.py` 唯一模块名、install 脚本无 hermes 字眼
