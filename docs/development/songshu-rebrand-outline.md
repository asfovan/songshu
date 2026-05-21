# Songshu Rebrand 项目大纲(songshu agent → songshu)

> 立项日:2026-05-20
> 状态:**OUTLINE / 待 Codex 出 phase 文件**
> 基线 commit:见 §3 S0 阶段第一动作冻结
> 上游参考:`phase-h-plan.md`(总体打法)、`phase-h0~h4-{plan,notes}.md`(单阶段模板)、`phase-z7-{plan,notes}.md`(注册表键 + in-memory migration 范式)

---

## 1. 背景与目标

### 1.1 品牌层级

- **主品牌(保留不动)**:榛果 / **ZhenGuo.ai** —— 公司与平台层名称
- **子品牌(本次重命名)**:agent 产品(原 `hermes`,Z1 时全量改名为 `songshu`)
  → 改为 **`songshu`(松鼠)**,作为 ZhenGuo.ai 旗下子品牌产品

### 1.2 为什么要做

- 让品牌结构更清晰:平台(ZhenGuo.ai / 榛果)与具体 agent 产品(松鼠)在命名上分离,避免和上层平台同名造成歧义
- 当前 banner/icon 已是松鼠 ASCII + 🐿️(见 `11e68fb27`),文字层 catch up

### 1.3 与上次 H 系列(hermes → songshu)的关系

镜像。范围、文件、风险等级几乎一比一对应,**直接复用 H 系列打法**:

1. 按风险分阶段(S0 基线 → S1 用户面 → S2 env/HOME → S3 Python 模块 → S4 收尾)
2. 单阶段单 commit,失败即 revert
3. 两步 pytest(rename 前 / rename 后)对账,新失败 = 0
4. grep 计数从基线降到 0(白名单见 §2.3)

### 1.4 已确认的边界决议(2026-05-20)

| 项 | 决议 |
|---|---|
| A. PyPI 包名 `songshu` | 改为 `songshu`,旧包停更(extras 同步:`songshu[cron]` 等) |
| B. `~/.songshu` HOME | **BREAKING**,沿用 H2 模式:删除所有 `~/.songshu` / `SONGSHU_HOME` fallback,不写迁移代码 |
| C. `X-Songshu-Session-Token` | 改为 `X-Songshu-Session-Token`(S1 范围) |
| D. Git 仓库 `asfovan/songshu` | 本轮在 S4 一并 rename 到 `asfovan/songshu`(GH rename 由用户手动执行,phase 给精确指令) |
| E. Homebrew `songshu.rb` / 服务模板 | 文件名 + 内容全切 `songshu`,旧 cask 删除(BREAKING) |
| F. 主品牌保留白名单 | `ZhenGuo.ai` / `榛果` / `由 ZhenGuo.ai 出品` 全部保留;`songshu` 作为 agent slug 时一律翻 |

---

## 2. 范围地图

### 2.1 影响面矩阵

| 层级 | 数量 | 代表文件 | 风险 | 落到哪个 phase |
|---|---|---|---|---|
| 总命中(字面 `songshu`,大小写不敏感) | **14,118 / 1,142 文件**(S0 实测) | 全仓 | — | 全程对账 |
| CLI / console scripts | 3 | `pyproject.toml:191-193` (`songshu` / `songshu-agent` / `songshu-acp`) | 中 | S1 |
| 用户面 wrapper / installer | 2 | `scripts/install.sh`、`scripts/install.ps1` | 中 | S1 |
| Web 会话头 | 1 | `X-Songshu-Session-Token`(前后端各一处) | 低 | S1 |
| Banner / ASCII / help text | ~10 | `songshu_cli/tips.py`、CLI 启动 banner | 低 | S1 |
| OS ENV 变量 | **49**(S0 实测) | `SONGSHU_HOME`、`SONGSHU_AGENT_API_KEY` 等(完整清单见 §2.2) | **高** | S2 |
| 前端 JS dunder global `window.__SONGSHU_*__` | **6**(S0 实测) | `__SONGSHU_BASE_PATH__` / `__SONGSHU_SESSION_TOKEN__` / `__SONGSHU_PLUGINS__` 等(完整清单见 §2.2) | 中 | S2(与 OS env 同 phase 处理) |
| HOME 目录 | 1 + 多处引用(299 文件命中字面路径) | `~/.songshu` → `~/.songshu`,所有 fallback 代码删除 | **高** | S2 |
| 根 Python 模块 | 5 + 1 包 | `songshu_bootstrap.py` / `songshu_constants.py` / `songshu_logging.py` / `songshu_state.py` / `songshu_time.py` + `songshu_cli/` | **高** | S3 |
| MCP 服务模块 | 1 | `agent/transports/songshu_tools_mcp_server.py` | 中 | S3 |
| Python import 引用 | 579 文件 / 4,409 命中 | `from songshu_*` / `import songshu_*` / `songshu_cli.*` | **高** | S3 |
| 测试目录 + 文件 | 2 目录 + 9 文件 | `tests/songshu_cli/`、`tests/songshu_state/`、`tests/test_songshu_*.py` × 9 | 中 | S3(随模块改名) |
| Always-on 内核技能 | 1 + 3 锚点 | `skills/autonomous-ai-agents/songshu-agent/` + `agent/skill_utils.py:28`、`agent/prompt_builder.py:148,1215`、`agent/copilot_acp_client.py:524` | **高** | S4 |
| 注册表 / 工具集键 | **26**(S0 实测) | `"songshu-acp"` / `"songshu-agent"` / `"songshu-api"` / `"songshu-cli"` / `"songshu-dashboard"` / `"songshu-gateway"` / `"songshu-mcp"` / `"songshu-tools"` / `"songshu-update"` / `"songshu-webhook"` / `"songshu-wecom"` 等(完整清单见 phase-s0-notes §2.3) | 中 | S4 |
| Provider 插件目录 | 1 | `plugins/model-providers/songshu-api` | 中 | S4 |
| 服务模板 / scripts | 3 | `deploy/songshu-gateway.service.template`、`deploy/songshu-dashboard.service.template`、`scripts/songshu-gateway` | 中 | S4 |
| Homebrew | 1 | `packaging/homebrew/songshu.rb` | 低 | S4 |
| 文档 + 立项大纲 | ~40 文件名 + 多处文本 | `docs/development/songshu-立项大纲.md` 等 | 低 | S4 |
| `AGENTS.md` / `CLAUDE.md` 入口指针 | 2 | 仓库根 | 低 | S4 |
| 安装 URL / repo refs | 多处 | `SONGSHU_REPO_URL` 默认值、README 链接、installer URL | 低 | S4(配合 GH rename) |

### 2.2 `SONGSHU_*` 全量清单(S0 实测)

S2 阶段全部翻成 `SONGSHU_*`,无兼容。S0 实测口径 `rg -o 'SONGSHU_[A-Z_]+[A-Z0-9]'`(排除 `docs/development/songshu*`、`docs/development/phase-s*`)。

#### 2.2.1 OS 环境变量(49 个)

```
SONGSHU_AGENT_API_KEY            SONGSHU_AGENT_HELP_GUIDANCE      SONGSHU_API_BASE_URL
SONGSHU_API_CONNECT_HOST         SONGSHU_API_HOST                 SONGSHU_API_KEY
SONGSHU_API_MODEL_NAME           SONGSHU_API_PORT                 SONGSHU_BASE_PATH
SONGSHU_BENCH_KEY                SONGSHU_BIN                      SONGSHU_BUNDLED_SKILLS
SONGSHU_CMD                      SONGSHU_DASHBOARD_EMBEDDED_CHAT   SONGSHU_DASHBOARD_REQUIRE_TOKEN
SONGSHU_DASHBOARD_TOKEN          SONGSHU_DASHBOARD_TUI            SONGSHU_DASHBOARD_URL
SONGSHU_DEBUG_PROMPT             SONGSHU_ENABLE_PROJECT_PLUGINS    SONGSHU_ENV_FILE
SONGSHU_GIT_BASH_PATH            SONGSHU_HAZELNUT                 SONGSHU_HOME
SONGSHU_HOME_CACHE               SONGSHU_HOME_DIR                 SONGSHU_HOME_EXPLICIT
SONGSHU_HOME_MODE                SONGSHU_INFERENCE_MODEL          SONGSHU_INFERENCE_PROVIDER
SONGSHU_INSTALL_DIR              SONGSHU_LATENCY_TRACE_FLUSH_EACH  SONGSHU_MANAGED
SONGSHU_MODEL                    SONGSHU_NONINTERACTIVE           SONGSHU_OPTIONAL_SKILLS
SONGSHU_OVERLAYS                 SONGSHU_PLUGINS                  SONGSHU_PLUGIN_SDK
SONGSHU_REDACT_SECRETS           SONGSHU_REPO_URL                 SONGSHU_SESSION_TOKEN
SONGSHU_SKILLS_DIR               SONGSHU_TUI_DISABLE_MOUSE        SONGSHU_TUI_RESUME
SONGSHU_TUI_SIDECAR_URL          SONGSHU_USER_AGENT               SONGSHU_VERSION
SONGSHU_WEB_DIST
```

> 注 1:S0 起草时 outline 误把 `SONGSHU_GATEWAY_*` 通配当作具体 env 列入,实际仓库内不存在(已删除)。
>
> 注 2:`SONGSHU_HAZELNUT`(榛果 ASCII)是品牌彩蛋,改名 `SONGSHU_*` 后语义会变形 —— 由 Codex 在 S2 决定要么改 var 名要么改彩蛋名(banner 已是松鼠,这变量更像 hazelnut 字符串占位)。建议直接 `SONGSHU_BANNER` 或类似中性命名,本 outline 不强行约束。

#### 2.2.2 前端 JS `window.__SONGSHU_*__` dunder global(6 个)

```
__SONGSHU_BASE_PATH__
__SONGSHU_DASHBOARD_EMBEDDED_CHAT__
__SONGSHU_DASHBOARD_TUI__
__SONGSHU_PLUGINS__
__SONGSHU_PLUGIN_SDK__
__SONGSHU_SESSION_TOKEN__
```

载体不同(OS env vs JS global),但语义同源。S2 与 OS env 一起处理,翻成 `__SONGSHU_*__`,涉及 15 文件,见 `phase-s0-notes.md` §2.2 末尾(`web/vite.config.ts`、`songshu_cli/web_server.py:3458-3460`、`plugins/kanban/dashboard/*`、`tests/songshu_cli/test_dashboard_token.py` 等)。

### 2.3 grep 验收白名单(主品牌字符串,不应被翻)

S0 基线脚本需要把以下模式从 grep 命中里剔除,作为允许保留的"主品牌引用":

- `Songshu\.ai` / `ZhenGuoAI` / `Songshu[A-Z]`(主品牌大小写写法)
- `榛果`(中文主品牌)
- `由 ZhenGuo.ai`、`Powered by ZhenGuo.ai` 类版权/出品归属表述
- git 历史 commit message 里的 `songshu`(只读历史)
- `CHANGELOG`、`docs/development/phase-{h,z}*-{plan,notes}.md` 里的历史引用(谈论"上次 hermes→songshu")
- 同级仓库名 `__KEEP_SONGSHU_FE__` / `__KEEP_SONGSHU_DOC__` / `__KEEP_SONGSHU_API__` / `__KEEP_SONGSHU_LAWYER__`(若仅作为外部仓库 URL 出现)

> 白名单的具体 `rg --invert-match` 正则由 S0 phase 文件给出。

---

## 3. 阶段拆分(S0 – S4)

### S0 — 基线冻结(0.5d,无代码改动)— ✅ 已完成

**目标**:产出"songshu 命中数 by dimension"的基线快照,后续每阶段对账。

动作:
1. 在当前 main 上跑 `rg -i songshu` 各维度的精确计数,写进 `phase-s0-notes.md`
2. 起 `codex/phase-s0-baseline` 分支(只放笔记,无代码)
3. 落 `phase-s1-plan.md` ~ `phase-s4-plan.md` 的初稿框架(可选)

提交:`docs(s0): freeze songshu grep baseline before songshu rebrand`(`d3bdd66a1`)

风险:**无**

**实际产出**:`phase-s0-plan.md` + `phase-s0-notes.md`;outline §2.1 / §2.2 / §5.1 已按 S0 实测同步(详见 `phase-s0-notes.md` §5.1 偏差表)。已 `--no-ff` 合入 main(`6acb08813`)。

### S1 — 用户面 CLI(1–2d)— ✅ 已完成

**目标**:把所有用户能直接看到 / 直接敲的字面 `songshu` 切到 `songshu`。

范围:
- `pyproject.toml` console scripts:`songshu` → `songshu`,`songshu-agent` → `songshu-agent`,`songshu-acp` → `songshu-acp`
- `pyproject.toml` 包名 `name = "songshu"` → `"songshu"`,extras `songshu[cron]/[cli]/...` → `songshu[...]`
- `scripts/install.sh`、`scripts/install.ps1`:符号链接、PATH 注入、wrapper 名
- `scripts/songshu-gateway` wrapper → `scripts/songshu-gateway`
- CLI help text、banner ASCII 文字层(松鼠图形已就位,改"SONGSHU" → "SONGSHU"+ 副标 "ZhenGuo.ai 旗下")
- `X-Songshu-Session-Token` → `X-Songshu-Session-Token`(前后端各一处)
- `songshu_cli/tips.py` 的命令提示文案

不做:env var、HOME、Python 模块名、注册表键(后续阶段)

提交:**单 commit** `feat(s1): rename songshu CLI / console scripts / banner / session header → songshu`

风险:中。重点测 `songshu --version`、`songshu dashboard` 启停、`songshu-agent` 启动、Web 端 session token 协议一致性。

### S2 — ENV + HOME(1–2d,BREAKING)

**目标**:50 个 `SONGSHU_*` env 全量翻 `SONGSHU_*`;`~/.songshu` HOME 全量翻 `~/.songshu`;**删除**任何 `SONGSHU_*` / `~/.songshu` 兼容回退代码。

范围:
- 全仓 `SONGSHU_*` → `SONGSHU_*` mass rewrite(sed 一把梭 + 人工 review)
- `~/.songshu` → `~/.songshu` 字面替换 + 默认值更新
- 删除 H2 留下的所有 fallback chain(读 `~/.songshu` 然后 fallback 等代码)
- `docs/deploy.md` 顶部加 **BREAKING CHANGE** 公告:`SONGSHU_*` env 不向后兼容,老用户需手动迁移 `mv ~/.songshu ~/.songshu` + 重命名所有 `SONGSHU_*` 引用

不做:Python 模块名、注册表键(后续阶段)

提交:**单 commit** `feat(s2): rename SONGSHU_* env + ~/.songshu HOME → SONGSHU_* / ~/.songshu (BREAKING)`

风险:**高**。env 漏改可能导致 daemon 启动失败或读不到配置。重点跑:
- `songshu dashboard` / `songshu-gateway` daemon 起 + 命中 `~/.songshu`
- `songshu config get/set/unset KEY`
- `rg SONGSHU_` 应为 0(白名单除外)

**S2 实测补充(2026-05-21)**:

- 全量 pytest 最终通过:`18859 passed, 159 skipped, 186 warnings in 0:24:38`。S2 这种 env/HOME 大面替换必须跑全量,不能只靠 grep + targeted tests 收尾。
- Step A baseline 曾在 98% 附近被人工终止,不是确定死锁;尾部慢段会反复出现 `localhost:1234` timeout 和 `ValueError: I/O operation on closed file` logging 噪声。后续不要看到这类日志就中断,先用 `tail` / `stat` / `ps` 确认日志是否还在增长、worker 是否还活着。
- 本机 `/tmp/.git` 空目录会污染 LSP workspace 测试,导致 `test_find_git_worktree_returns_none_outside_repo` 一类用例误判 `/tmp` 是 git worktree。跑全量前先检查 `find /tmp -maxdepth 1 -name .git -type d -empty -print`,若只是空目录则 `rmdir /tmp/.git`;更稳的是给测试设置干净 `TMPDIR`。
- 机械替换容易越过 S2 边界。S2 后必须用 base commit 同一套命令对账 S3/S4 维度,尤其是 `agent/transports/songshu_tools_mcp_server.py`、`songshu-tools` / `songshu-mcp` registry keys、`@songshu/ui` 前端包名。S2 只改 env/HOME/dunder/flag,不要顺手改模块名、工具键或 npm scope。
- Web build 是独立 gate。S2 期间 `@songshu/ui` 保留为 S4 范围,但 Vite 仍需要 alias 才能 resolve design system;后续大面 rename 后必须跑 `(cd web && npm run build)`。
- 测试日志是 `*.log`,默认被 `.gitignore` 排除。phase notes 里记录摘要和关键命令即可,不要以为写到 `docs/benchmarks/*.log` 就会自动进入 commit。

### S3 — Python 根模块 mass rename(2–3d,**最高风险**)

**目标**:5 个根模块 + `songshu_cli/` 包 + MCP 服务模块,**一次性**重命名 + 全仓 import 重写,单 commit 提交,失败即整体 revert。

范围:
- `git mv songshu_bootstrap.py songshu_bootstrap.py`
- `git mv songshu_constants.py songshu_constants.py`
- `git mv songshu_logging.py songshu_logging.py`
- `git mv songshu_state.py songshu_state.py`
- `git mv songshu_time.py songshu_time.py`
- `git mv songshu_cli/ songshu_cli/`(整目录)
- `git mv agent/transports/songshu_tools_mcp_server.py agent/transports/songshu_tools_mcp_server.py`
- 全仓 `from songshu_X` / `import songshu_X` / `songshu_cli.Y` 重写(参考 H3 笔记里 211 条 import 的统计法)
- 测试目录同步:`tests/songshu_cli/` → `tests/songshu_cli/`,`tests/test_songshu_*.py` → `tests/test_songshu_*.py`
- 重生成 `.egg-info`(由 `pip install -e .` 触发,不入 commit)

提交:**单 commit** `refactor(s3): rename root songshu_*.py + songshu_cli/ → songshu_* (mass import rewrite)`

风险:**极高**。整个 commit 应能干净 revert。验收:
- `python -c "import songshu_cli"` 成功,`python -c "import songshu_cli"` 报 ImportError
- 全仓 `from songshu_` / `import songshu_` 命中应为 0
- 两步 pytest 新失败 = 0

### S4 — 收尾(技能 + 注册表键 + 文档 + 仓库 URL,1.5d)

**目标**:把所有非热路径上的 `songshu` 字面残留清掉。

范围:
- **Always-on 内核技能**:`skills/autonomous-ai-agents/songshu-agent/` → `skills/autonomous-ai-agents/songshu-agent/`(整目录改名)
  + 3 处代码锚点同步:
    - `agent/skill_utils.py:28` —— `ALWAYS_ON_SKILLS = frozenset({"songshu-agent"})` → `frozenset({"songshu-agent"})`
    - `agent/prompt_builder.py:148`、`:1215` —— skill_view 字符串里的 `songshu-agent`
    - `agent/copilot_acp_client.py:524` —— ACP identity 字段
- **其他技能 / 调试技能**:
  - `skills/software-development/songshu-agent-skill-authoring/`
  - `skills/software-development/debugging-songshu-tui-commands/`
  - `skills/productivity/google-workspace/scripts/_songshu_home.py`
- **注册表 / 工具集 / 插件键**(26,S0 实测):上述 20 个 + `"songshu-tools"` / `"songshu-update"` / `"songshu-webhook"` / `"songshu-wecom"` / `"songshu-wecom-callback"` / 一个 `"songshu-update-"` 前缀残留;完整位置见 `phase-s0-notes.md` §2.3 关联的 `/tmp/songshu-s0-registry-keys-locations.txt`。全量 → `songshu-*`。**沿用 Z7 的 in-memory config migration 模式**:在 `load_config` 里把旧 `songshu-*` 键透明改写到新 `songshu-*`,一个版本后移除
- **Provider 插件**:`plugins/model-providers/songshu-api` → `plugins/model-providers/songshu-api`
- **服务模板**:`deploy/songshu-{gateway,dashboard}.service.template` → `deploy/songshu-{gateway,dashboard}.service.template`;模板内的 `SERVICE_NAME = "songshu-gateway"` 等改 `songshu-gateway`
- **Homebrew**:`packaging/homebrew/songshu.rb` → `songshu.rb`,内容全切
- **前端 brand 文案**(由 build/web 重新打,具体落点由 Codex grep 给出)
- **文档**:
  - `docs/development/songshu-立项大纲.md` → `songshu-立项大纲.md`(整文件改名 + 内文 songshu agent 字样翻新)
  - `AGENTS.md` 和 `CLAUDE.md` 入口指针更新(`songshu-立项大纲.md` → `songshu-立项大纲.md`)
  - `README.md` / `README.zh-CN.md` 品牌段
  - `docs/deploy.md`、`docs/installation.md` 等指南类文档
  - 在新大纲里补一节 §11.6 总结 S0–S4 经过(对账 H 系列 §11.5)
- **仓库 URL / Repo refs**:
  - 用户先手动执行 GitHub repo rename:`asfovan/songshu` → `asfovan/songshu`(GH 自动维持旧 URL 301)
  - 仓库内所有写死的 `github.com/asfovan/songshu` 切到 `asfovan/songshu`(README、installer、`SONGSHU_REPO_URL` 默认值 —— 注意此项会被 S2 改成 `SONGSHU_REPO_URL`)

提交:可拆 1–3 个 commit(技能+锚点 / 注册表+config migration / 文档+URL),每个 commit 自洽可独立 review

风险:中。注册表键 migration 路径要写测试,确保老用户的本地 config 仍能加载。

---

## 4. 单阶段文档模板(给 Codex)

每个 `phase-s{N}-plan.md` 都应包含:

```
# Phase S<N>: <Title>

## Header
- 日期 / 状态 / base commit
- 上游依赖(前一阶段的提交 hash)

## 1. Context / Why
为什么这个阶段、它在 outline 里对应哪一段

## 2. Impact
grep / find 计数,代表文件清单

## 3. Scope
明确做什么、不做什么、为什么这阶段不做某事

## 4. Steps
精确到 git mv / sed / 手编辑的命令清单

## 5. Verification
- rg 残留命中 = 0(白名单见 outline §2.3)
- smoke 列表(具体命令)
- 两步 pytest 流程

## 6. Risk + Mitigation
单 commit 风格、可 revert、关键边界

## 7. Test Plan
两步 pytest:rename 前跑一次记基线,rename 后跑同一组,新失败 = 0

## 8. Commit / Merge Notes
commit message 风格、是否 --no-ff merge、是否触发用户审核
```

每个 `phase-s{N}-notes.md` 对应记录:scope recap、diff summary、grep 验收实际输出、smoke 实际输出、两步 pytest delta、commit hash、备注。

---

## 5. Acceptance(验收口径)

### 5.1 机械检查(每 phase 必跑)

```bash
# 1. 残留 grep(白名单见 §2.3)
# 注意:必须排除 docs/development/phase-s*(S0 起的 plan/notes 自己谈论 songshu 字符串,
# 否则会产生持续假阳性 —— S0 acceptance 已实测验证此结论)
rg -i 'songshu' \
  --glob '!.git' --glob '!.venv' --glob '!node_modules' \
  --glob '!__pycache__' --glob '!*.egg-info' --glob '!build' --glob '!dist' \
  --glob '!CHANGELOG.md' \
  --glob '!docs/development/phase-h*' \
  --glob '!docs/development/phase-z*' \
  --glob '!docs/development/phase-s*' \
  --glob '!docs/development/songshu-rebrand-outline.md' \
  --glob '!docs/development/songshu-立项大纲.md' \
  | rg -v 'Songshu\.ai|ZhenGuoAI|Songshu[A-Z]|榛果|由\s*Songshu|Powered\s+by\s+Songshu|__KEEP_SONGSHU_FE__|__KEEP_SONGSHU_DOC__|__KEEP_SONGSHU_API__|__KEEP_SONGSHU_LAWYER__'
# 期望:阶段对应范围内为 0;全系列 S4 完工后该命令整体为 0
```

**当前 main(S0 基线)输出**:12,887 行(`phase-s0-notes.md` §3.4 记录;含 S0 自指 = 13,058 行)。

### 5.2 Smoke(关键命令)

- `songshu --version` 返回版本号
- `songshu dashboard` 启动,落到 `~/.songshu`,dashboard 端 LLM Providers 卡片显示 `SONGSHU_AGENT_API_KEY`
- `songshu-agent` 起一个 run,Claude/GPT provider 经 `songshu-api` 网关正常返回
- `songshu config get/set/unset` 三件套正常
- gateway daemon 重启:`scripts/songshu-gateway` 起停
- ACP:`songshu-acp` 客户端握手成功

### 5.3 两步 Pytest

完全沿用 H 系列做法:
- Step A:rename 前在 base commit 跑 `pytest --maxfail=0 -q`,记基线(已知失败集合 K_base)
- Step B:rename 后跑同一组,新失败集合 = K_after \ K_base 应为 ∅
- 任何 K_after \ K_base 中的失败,要分类为"机械 rename 漏改"或"无关回归",前者必须修

#### 5.3.1 全量 pytest 防坑清单(S2 实测固化)

- 跑全量前先清本机环境污染:`/tmp/.git` 这类空 git marker 会让 LSP workspace 测试失败。只在确认为空目录时删除;不确定就改用干净 `TMPDIR`。
- 全量命令建议写日志:`uv run pytest --maxfail=0 -q -p no:cacheprovider > docs/benchmarks/pytest-sN-stepB.log 2>&1`。执行中用 `tail -n 20` 看进度,用 `stat -c '%s %y'` 看日志是否增长,用 `ps` 看 pytest / xdist worker 是否仍在。
- 末尾 96%–99% 可能持续很久,常见噪声包括本地 `http://localhost:1234/v1` timeout、OpenAI client retry、logging stream 已关闭后的 `ValueError`。这些不等价于 pytest 失败;以 pytest 最终退出码和 summary 为准。
- 先跑失败子集修机械漏改,再跑全量。S2 中先把 LSP、API extras、provider User-Agent、MCP registry key 相关 targeted tests 清绿,再跑 24 分钟全量,避免每次都用全量定位一个旧断言。
- 任何 mass rename 后都要补 S3/S4 边界对账,不要只看 S2 grep。推荐同时跑 current 和 base commit 的计数,确认 Python import/module ref、registry key、核心技能目录、前端 npm scope 没有漂。
- `pwsh`、浏览器、外部服务等本机缺失项要在 phase notes 明确记录为 skipped/unavailable,不要静默当作通过。

### 5.4 端到端(全阶段完成后跑一次)

- Fresh install:`bash scripts/install.sh` → `songshu --version` → `songshu dashboard` → 完整跑一个 agent run
- BREAKING 公告:`docs/deploy.md` 顶部能看到 `SONGSHU_*` env / `~/.songshu` 不兼容老安装的明确说明
- 文档:`docs/development/songshu-立项大纲.md` 取代 `songshu-立项大纲.md`,`AGENTS.md` / `CLAUDE.md` 指针更新

---

## 6. 风险与回滚

| 阶段 | 风险源 | 回滚方式 |
|---|---|---|
| S1 | console script 名漏改 → 老命令不可用 | revert S1 commit |
| S2 | env 漏改 → daemon 起不来 | revert S2 commit;BREAKING 风险已通过文档公告吸收 |
| S3 | import 漏改 → 大范围 ImportError | revert S3 commit(单 commit 设计正是为此) |
| S4 | 老用户本地 config 无法迁移 | 通过 in-memory config migration(沿用 Z7 模式)兜底,一个版本后清理 |

每阶段单 commit,merge 用 `--no-ff` 保留 phase 边界,后续 `git revert <merge-commit>` 即可干净退到上一阶段终态。

---

## 7. Codex / Claude 分工

| 环节 | Codex(执行) | Claude(把关) |
|---|---|---|
| 出 phase plan 文件 | — | ✅ 按本 outline 产出 S0–S4 五份 plan |
| 代码改动 / git mv / sed | ✅ 按 plan 执行 | — |
| 写 phase notes | ✅ 记 diff / grep / 两步 pytest 实际结果 | — |
| 两步 pytest 跑数 | ✅ 跑、记 delta | review notes |
| grep 残留验收 | — | ✅ 跑 §5.1 命令,核对白名单 |
| Smoke | Codex 跑过一次后给输出 | ✅ Claude 起 daemon、跑 dashboard、跑 agent run 复测 |
| 文档同步 | ✅ 大纲改名、AGENTS.md / CLAUDE.md 指针、deploy.md BREAKING 公告 | ✅ review |
| GH repo rename | — | 用户手动(S4 前置动作) |

---

## 8. 时间预算(参考 H 系列实绩)

| 阶段 | 预算 |
|---|---|
| S0 | 0.5d |
| S1 | 1–2d |
| S2 | 1–2d |
| S3 | 2–3d(最高风险,留缓冲) |
| S4 | 1.5d |
| **合计** | **6–9d** |

---

## 9. 执行入口

由 Claude 同步落地 `docs/development/phase-s0-plan.md` ~ `phase-s4-plan.md` 五份计划文件(本 outline 同批产出),用户 review 后交给 Codex 按 S0 → S4 顺序执行,每完成一阶段:

1. Codex 在对应分支落 `phase-s{N}-notes.md`,推分支
2. Claude 跑 §5 acceptance(grep + smoke + 两步 pytest review)
3. 用户决定 merge / revert
4. 进入下一阶段
