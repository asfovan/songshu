# zhenguo 立项大纲

> **本文档是 zhenguo 项目当前唯一权威开发大纲**。
> 立项日:2026-05-16。
> 最近更新:2026-05-19。当前 `main` 最新进度仍为 `a2b2eb780`
> (`merge: phase h3 root hermes_*.py module rename`),Z0 ~ Z6 与 H0 ~ H3 已完成并合并；
> H4 已在 `codex/phase-h4-cleanup` 完成分支验证。Phase Z7 cleanup 已在
> `phase-z7-cleanup` 完成分支验证，等待用户决定是否提交/合并。

---

## 0. 重大方向变更说明(必读)

### 0.1 项目历史背景

本仓库(`E:\zhenguo`)原是基于 `source/zhenguo-lawyer` 改造的 **Tauri v2 + React 19 桌面 GUI**,代号"榛果 / ZhenGuoAI",目标是给 hermes 写一个本地远控管理界面。

截至 2026-05-15,该路线已累计:
- **31,450 行 Rust** (96 个 Tauri 命令 + 17 个 API 模块)
- **18 个 Phase 移植**(phase 1 ~ phase 18 文档在本目录,后续作废)
- 强耦合 hermes API,基本上是 hermes dashboard 的桌面版重写

### 0.2 方向变更的触发

2026-05-16 与 Claude 复盘项目时,发现三个事实彻底改变了路线判断:

1. **hermes 自带 web dashboard**:`/home/asfos/hermes/web/` 是 React + TypeScript + Vite 前端,后端 `hermes_cli/web_server.py` 是 FastAPI + uvicorn,默认运行在 `127.0.0.1:9119`,功能覆盖 sessions / config / model / env / providers/oauth / logs / cron/jobs / profiles / gateway 控制 — **此前没意识到 hermes 自带 UI,导致 Tauri app 的 95% 工作是在重复造轮子**。
2. **核心使用场景是手机/异地访问**:用户明确表态"常常不在电脑旁,手机访问重要"。Tauri 桌面端无法满足,而浏览器版 hermes dashboard 天然胜任。
3. **hermes 的"笨重"是广度膨胀,不是核心复杂**:697k 行 Python 里,内置了 28 个 IM adapter + 29 个 LLM provider + 27 类 skill 分类。用户实际只需要 3 个 IM + ~7 个 provider + 几个 skill,即砍掉 80% 后的核心约 ~150k 行,完全可读可控。

### 0.3 最终决策

| 项目 | 旧方向 | 新方向 |
|---|---|---|
| **后端** | 用 hermes 不动 | **Fork hermes → 改名 zhenguo,做减法 + 响应优化** |
| **前端** | 自写 Tauri 桌面 GUI | **使用 hermes 自带的 React web dashboard(改名)** |
| **Fork 粒度** | — | **单仓库**(后端 + `web/` 前端在同一仓库) |
| **本地 app 仓库** | 持续开发 | **整体废弃,所有现有代码删除,从 0 开始** |
| **多主机管理** | Tauri host-store | 后期作为 dashboard 内置功能(Phase Z7) |
| **项目位置** | Windows `E:\zhenguo` | **WSL `/home/asfos/zhenguo/`**(Linux 一等公民,本地开发即 prod 预演) |

### 0.4 本仓库当前清理动作(位置迁移)

**项目位置从 Windows 侧 `E:\zhenguo` 迁移到 WSL `/home/asfos/zhenguo/`。**

迁移规则:
- 把 `E:\zhenguo` 下以下文件复制到 `/home/asfos/zhenguo/`:
  - `CLAUDE.md` / `AGENTS.md` / `rules/`(若存在)
  - 本文件 `docs/development/zhenguo-立项大纲.md`
- 其余文件(`app/`、`source/`、旧 `docs/development/phase-1` ~ `phase-18.md`、`zhenguo修复开发大纲.md` 等)**不迁移**,Tauri 路线相关产物全部废弃
- 迁移完成后,用户手动删除整个 `E:\zhenguo` 目录
- 同时把 `~/.claude/projects/-mnt-e-zhenguo/memory/` 复制到 `~/.claude/projects/-home-asfos-zhenguo/memory/`(Claude Code project key 跟随 cwd 变化)
- 后续所有 Phase 操作均在 `/home/asfos/zhenguo/` 进行

迁移后,本仓库将通过 `git fetch upstream + git merge upstream/main --allow-unrelated-histories` 把 hermes 源码合入规则仓库,作为起点,逐步执行下述 Phase 完成改造。

---

## 1. 项目目标

打造 **zhenguo**:一个可以部署在远程 VPS 或本地 NAS 上的 always-on LLM agent 平台,核心特性:

- **始终在线**:基于 hermes 的 asyncio gateway,常驻进程接收 IM 消息触发 agent
- **多 IM 接入**:Telegram + 飞书 + 企业微信 + Webhook + Email + OpenAI 兼容 API server
- **Skill 标准**:符合 Anthropic SKILL.md + YAML frontmatter 规范,用户可自定义/引入第三方 skill
- **国产 LLM 友好**:支持 deepseek / qwen / GLM 等国产模型 + 自定义 endpoint(OpenAI 兼容协议)
- **极致响应**:从消息进入到首 token 输出 p50 ≤ baseline 80%(具体 4 个 hotspot 见 Phase Z5)
- **浏览器/手机管理**:沿用 hermes 自带的 React dashboard(改名 zhenguo),HTTPS + token 认证

**主要应用场景**:Crypto / 股票量化 / 爬虫 — 全部需要 7x24 在线,且经常在外不便开电脑。

---

## 2. 上游版本与许可证

- **Fork 基线**:hermes 截至 2026-05-16 的最新 main(具体 commit 在 Phase Z0 锁定并写入 `UPSTREAM.md`)
- **远程**:`origin = github.com/<user>/zhenguo`,`upstream = github.com/<hermes-org>/hermes`
- **同步策略**:`git fetch upstream && git merge upstream/main`(预计 Z1 改名 + Z2/Z3 减法之后,冲突主要集中在已删 adapter / provider 与改名文件)
- **许可证**:沿用 hermes 上游许可证

---

## 3. 路线总图

```
hermes (upstream)
   │
   └── fork → zhenguo (单仓库:后端 + web/ 前端)
          ├── Z0 Fork & 基线               (3-5 天)  [✓ 已完成]
          ├── Z1 全局改名 hermes → zhenguo  (3-5 天)  [✓ 已完成]  ★必须一次性做完
          ├── Z1.5 Docker 代码侧拆除        (2 天)    [✓ 已完成]
          ├── Z2 IM Adapter 减法 (28 → 7)   (3 天)    [✓ 已完成]
          ├── Z3 LLM Provider 减法 (29 → 7) (2-3 天)  [✓ 已完成]
          ├── Z4 Skills 默认 opt-in         (2 天)    [✓ 已完成]
          ├── Z5 响应速度优化               (3.5-5.5 天) [✓ 已完成] ★关键 Phase
          ├── Z6 Config schema 收敛         (3 天)    [✓ 已完成]
          ├── H0~H4 Hermes 残留清理         (5-9 天)  ★Z8 前置
          │     ├── H0 基线锁定              (0.5 天)  [✓ 已完成]
          │     ├── H1 CLI / 用户入口清理   (1-2 天)  [✓ 已完成]
          │     ├── H2 env / 数据目录       (1-2 天)  [✓ 已完成]
          │     ├── H3 根 hermes_*.py 改名  (2-3 天)  [✓ 已完成]
          │     └── H4 文档 / skills 收尾    (1-1.5 天) [✓ 分支验证完成]
          ├── Phase Z7 cleanup: Hermes/Nous 残留清理 [✓ 分支验证完成]
          ├── Z7 多主机能力                 (后期可选)
          └── Z8 部署形态                    (3-5 天)  ★启动条件:H 系列完成
```

总工时预估:**5-7 周**(单人,不含 Z7 多主机能力;含 H 系列)。截至 2026-05-19,`main` 已合并 Z0 ~ Z6、H0、H1、H2、H3；H4 与 Phase Z7 cleanup 已在分支完成验证,等待用户决定是否提交/合并。

**当前状态快照**:
- 最新合并:`a2b2eb780 merge: phase h3 root hermes_*.py module rename`
- 最新功能提交:`01a9e6d43 feat(h3): rename root hermes_*.py modules to zhenguo_*`
- 已完成范围:Z0 Fork 基线、Z1 全局改名、Z1.5 Docker 拆除、Z2 IM adapter 减法、
  Z3 LLM provider 减法、Z4 Skills opt-in、Z5 响应速度优化、Z6 Config schema 收敛、
  H0 baseline 锁定、H1 用户面 CLI 清理、H2 env / 数据目录 fallback、H3 根模块改名；H4
  文档 / skills / 杂项收尾已完成分支验证
- 最新完成项:**H4 文档 / skills / 杂项收尾分支验证**(`hermes-agent` always-on
  skill 重命名为 `zhenguo-agent`,system prompt / ACP / run_agent 锚点同步切;
  `hermes_tools_mcp_server`、`hermes_xai_user_agent`、`hermes_lsp_bin_dir`、
  `_HERMES_USER_AGENT` 等 H4 标识符完成 zhenguo 化;API server 默认模型/平台名与
  Email IMAP ID 改为 `zhenguo-agent`;gateway update/restart 二进制解析改查
  `zhenguo`;skills/ 非 optional 内容完成非 attribution
  文案清理;`docs/hermes-local-setup.md` 当前不存在/无需处理;dashboard
  `/api/status` HTTP 200;Step A 剩余失败归类为 `/tmp/.git` 本机污染、xdist
  home/env 隔离、Z2 后 Discord kanban 历史断言或既有外部环境分支,不是 H4 引入的回归;
  Step B 仍为既有 `test_interrupt_child_during_api_call` flaky)
- Phase Z7 cleanup:Hermes/Nous 残留清理已在 `phase-z7-cleanup` 完成分支验证:
  Nous active refs 与 legacy `hermes.service` 检测 grep 清零;toolset 注册表改为
  `zhenguo-*` 并覆盖旧 key migration;target suite 270 passed;全量串行
  `18851 passed,159 skipped,9 deselected`。Z7 多主机能力仍保持后期可选,未标完成。
- 下一阶段:**Z8 部署形态**。H 系列主线目标已完成,待用户确认 H4 / Z7 cleanup 提交/合并后即可启动
  deployment docs、service artifact、远程访问和发布形态收敛；Z7 多主机仍保持后期可选。

Z5 KPI 在 warm 真实对话场景下双 provider 达成:custom `gpt-5.5` p50 首 token
**−52.0%**,deepseek `deepseek-chat` **−39.7%**。Z6 详见
`docs/development/phase-z6-notes.md`,Z5 详见 `docs/development/phase-z5-notes.md`
与 `docs/benchmarks/latency-z5.md`。

---

## 3.5 测试方法论 — pytest 两步法 + 净新增 failure 锚定

> 历史背景:本节在 Z4 之前未明文落地,但 Z3/Z4 plan 与 notes 已多次引用"大纲 §3.5 两步法",
> 实际是 Codex 在 Z3 实操中固化下来的隐式约定。Z5 起作为大纲正式条文使用,后续所有 Phase 的
> pytest 验收均按本节执行。

### 3.5.1 背景

zhenguo 测试套件(~22 k 用例)中有 4 个文件涉及真实超时/子进程/provider parity/Codex
app-server,在 `pytest-xdist` 并发下偶发被 worker 杀掉,导致整套数据噪声极大,无法横向对比
Phase 之间的回归情况。两步法把"主 baseline" 与"慢文件" 物理分跑,**慢文件单独串行 / 隔离**,
保证主 baseline 数字稳定可比。

### 3.5.2 两步法命令

**Step A — 主 baseline**(忽略下列 4 个慢文件):

```bash
uv run pytest tests -n auto --tb=line -p no:cacheprovider \
  --ignore=tests/run_agent/test_provider_parity.py \
  --ignore=tests/run_agent/test_real_interrupt_subagent.py \
  --ignore=tests/run_agent/test_context_token_tracking.py \
  --ignore=tests/run_agent/test_codex_app_server_integration.py
```

**Step B — 慢文件单独跑**:

```bash
uv run pytest -n auto --tb=line -p no:cacheprovider \
  tests/run_agent/test_provider_parity.py \
  tests/run_agent/test_real_interrupt_subagent.py \
  tests/run_agent/test_context_token_tracking.py \
  tests/run_agent/test_codex_app_server_integration.py
```

两步法结果合并 tee 到 `docs/benchmarks/pytest-z<N>.log`(N = 当前 Phase 编号),例如
`pytest-z4.log` / `pytest-z5.log`。日志保留:Step A 摘要 + Step B 摘要 + 失败用例名单。

### 3.5.3 验收准则

**净新增 failure = 0**(与上一 Phase 的 `pytest-z<N-1>.log` 对比)。"净新增" 含义:

- 当前 Phase 引入的 failure 应为 0
- 历史既有 failure(下面 §3.5.4 列表)允许继续存在,但**数量不允许增加**
- 若本 Phase 修复了历史 failure,允许 failure 总数下降,在 notes 显式记录

对比方法:`diff <(awk '/FAILED/{print $2}' pytest-z<N-1>.log | sort) <(awk '/FAILED/{print $2}' pytest-z<N>.log | sort)`,
新增行需逐条复盘并在 notes 里给出归因(是当前 Phase 引入,还是历史既有但未在 N-1 锁中)。

**注意**:Step A 主 baseline 中可能出现 ACP 缺失依赖、profile/home 环境隔离、kanban / plugin /
profile 等历史遗留 failure。这些不属于当前 Phase 引入,记录在 notes 但不阻塞 Phase 验收;
是否在本 Phase 修复由 Phase 范围决定。

### 3.5.4 已知历史遗留 failure 类别(截至 Z6)

- **ACP 可选依赖缺失**:`tests/acp/` 相关 ImportError(`acp` extras 默认未装)
- **profile / home 环境隔离**:测试期望干净 `~/.zhenguo/`,但本机 `~/.zhenguo/` 有真实用户数据
  污染
- **kanban / plugin / profile** 既有失败:zhenguo 全新开发但继承自 hermes 上游,部分用例与本机
  环境耦合度高
- **Step B 时序类残留**:`tests/run_agent/test_real_interrupt_subagent.py::TestRealSubagentInterrupt::test_interrupt_child_during_api_call`
  在 WSL 上偶发(Z3/Z4 一致存在,非当前 Phase 引入)

这些类别在后续 Phase 会被陆续清理或显式 skip,但不在 Z6 范围内。

**Z5 验收快照(2026-05-17)**:
- Step A:18,648 passed / 32 failed / 9 errors。失败归类为历史并行隔离 / cwd 环境噪声,
  孤立跑可通过,未发现 Z5 净新增 failure。
- Step B:92 passed / 1 failed(`test_interrupt_child_during_api_call`,Z3 起既有 flaky)。
- Z5 后续定向回归:491 passed,覆盖 latency trace、OpenAI client cache、API server agent cache、
  streaming/codex responses、dashboard status API 与 provider model switch。

**Z6 验收快照(2026-05-17)**:
- Step A:18,663 passed / 27 failed / 9 errors。相对 Z5 baseline 净新增 failure = 0,
  失败仍归类为 ACP 可选依赖、profile/home 隔离、kanban/plugin/profile 环境耦合等历史项。
- Step B:92 passed / 1 failed(`test_interrupt_child_during_api_call`,Z3 起既有 WSL flaky)。
- Z6 定向回归:`tests/zhenguo_cli/test_phase_z6_config_pruning.py` 11 passed。
- Z6 邻近回归:config/env 79 passed,web server 145 passed,IRC setup + adapter 52 passed,
  doctor dedicated provider skip 2 passed。

### 3.5.5 何时跑全量 pytest

每个 Phase 结束做最终验收前必须按两步法跑一次,日志落 `docs/benchmarks/pytest-z<N>.log`。

开发期间(单 commit 验证)可只跑改动相关 sub-suite(如 Z4 只跑 `tests/agent/test_skill*` +
`tests/tools/test_skills_tool.py` + `tests/zhenguo_cli/test_skills_*`)。

---

## 4. Phase 0 — 项目位置 + 文档迁移 (1 天,前置)

**目标**:把项目从 Windows 侧搬到 WSL,所有后续 Phase 均在 WSL 进行。

**步骤**:
1. `mkdir -p /home/asfos/zhenguo`
2. 把 `E:\zhenguo` 下 `CLAUDE.md`、`AGENTS.md`、`rules/`(若存在)、本文件 `docs/development/zhenguo-立项大纲.md` 复制到 `/home/asfos/zhenguo/`
3. 在 `/home/asfos/zhenguo/` 初始化 git:`git init && git add . && git commit -m "chore: import rules from former E:\\zhenguo"`
4. 复制 memory 目录:`cp -r ~/.claude/projects/-mnt-e-zhenguo/memory ~/.claude/projects/-home-asfos-zhenguo/memory`(注意 project key 跟随 cwd 自动变化)
5. 用户手动 `rm -rf E:\zhenguo` 清理 Windows 侧
6. 用户下次开 Claude Code / Codex 会话时,把 working directory 切到 `/home/asfos/zhenguo`

**验收**:
- `ls /home/asfos/zhenguo/` 看到 `CLAUDE.md`、`AGENTS.md`、`docs/development/zhenguo-立项大纲.md`
- `cat /home/asfos/zhenguo/AGENTS.md` 无任何 `E:\` / Tauri / Windows 构建残留
- 新会话能正常读到 `project_zhenguo.md` memory

---

## 5. Phase Z0 — Fork & 基线 (3-5 天)

**目标**:把 hermes 切到独立仓库(WSL 侧),跑通基线测试,锁定上游 commit。

**前置**:Phase 0 完成,`/home/asfos/zhenguo/` 已有规则文档但无代码。

**操作**:
1. 在 GitHub 新建 `zhenguo` 仓库(私有 / 公开由用户决定)
2. 在 WSL `/home/asfos/zhenguo/` 执行:
   - `git remote add upstream https://github.com/<hermes-org>/hermes.git`
   - `git fetch upstream`
   - `git merge upstream/main --allow-unrelated-histories`(把 hermes 代码合入规则仓库;冲突应为空)
   - `git remote add origin <zhenguo 仓库 URL>`
   - `git push -u origin main`
3. 创建 `UPSTREAM.md` 记录基线 commit hash + fork 日期 + 上游 URL
4. 验证基础环境(全部在 WSL):
   - `uv sync`(hermes 用 uv 管理 Python 依赖)
   - `cd web && npm install`
   - `pytest`(全套测试,作为 baseline 基准)
   - `hermes dashboard --port 9119` 启动 + 浏览器访问 OK
   - `hermes gateway run` 启动 + 看到 daemon 进程

**验收**:
- `BENCHMARKS.md` 初版写入 baseline 数据(下面 Z5 用):跑 10 轮基准对话,记录 p50 首 token 延迟、p95 首 token 延迟、总往返 LLM 时间
- 仓库 README 顶部加 "zhenguo - fork of hermes" 标识
- `ls /home/asfos/zhenguo/` 同时看到规则(CLAUDE.md / AGENTS.md / docs/)+ hermes 源码(`hermes_cli/`、`web/`、`gateway/` 等)

---

## 6. Phase Z1 — 全局改名 hermes → zhenguo (3-5 天)

**目标**:把所有用户可见的 hermes 字眼改为 zhenguo,保留向后兼容别名。

### 5.1 改名清单

| 改名项 | from | to | 兼容策略 |
|---|---|---|---|
| Python 包 | `hermes_cli` | `zhenguo_cli` | 旧路径 import 保留,加 DeprecationWarning |
| CLI 二进制 | `hermes` | `zhenguo` | 同时安装 `hermes` symlink |
| 数据目录 | `~/.hermes/` | `~/.zhenguo/` | 首次启动检测旧目录 → 自动复制 |
| 环境变量 | `HERMES_*` | `ZHENGUO_*` | 旧变量保留生效 |
| Web title / brand | "Hermes Agent" | "ZhenGuo" | 一次性改 |
| API 路径前缀 | `/api/`, `/v1/` | **保持不动** | 不改 — 避免破坏前后端契约 |
| Config schema 顶层 key | 保留 | 保留 | 不改 |
| 文档 | hermes | zhenguo | 全替换 |

### 5.2 关键文件

- `hermes_cli/main.py` — CLI 入口
- `hermes_cli/web_server.py:194-224` — 中间件 token 注入(`window.__HERMES_SESSION_TOKEN__`)
- `pyproject.toml` — 包名 + entrypoint
- `web/package.json`、`web/index.html`、`web/src/main.tsx` — 前端
- `website/` — 文档站(可选保留旧名作 attribution)

### 5.3 风险

此 Phase 之后跟 upstream sync 会出现大量 diff。**Z1 必须一次性做完且改名规则稳定**,后续 Phase 不能再调改名细节,否则历次合并 upstream 会一直冲突。

### 5.4 验收

- `zhenguo dashboard` 启动,浏览器访问 9119,UI 显示 "ZhenGuo" 而非 "Hermes"
- 旧 `~/.hermes/` 自动迁移到 `~/.zhenguo/` 成功(用真实环境的旧 hermes 配置验证)
- `hermes` 命令仍可用(symlink),会输出"建议使用 zhenguo"的提示

### 5.5 Z1 实际范围扩张

Z1 同步处理以下一次性 fork 清理,避免后续同步 upstream 时反复冲突:

- 删除上游历史 release notes:`RELEASE_v0.2.0.md` ~ `RELEASE_v0.13.0.md`
- 删除 Docker 安装产物:`Dockerfile`、`docker-compose.yml`、`.dockerignore`、`docker/`
- 删除对外开源文档与 GitHub 模板:`CONTRIBUTING.md`、`SECURITY.md`、`website/`、`.github/`
- 代码侧 Docker 检测逻辑不在 Z1 拆除,已在 Phase Z1.5 完成清理

## 6.5 Phase Z1.5 — Docker 代码侧拆除 (2 天)

**目标**:删除 Z1 保留下来的 Docker runtime 兼容逻辑,让 zhenguo 明确以 Linux 裸机 / WSL / VPS 为部署形态。

**状态**:已完成(2026-05-16),验收记录见 `docs/development/phase-z1.5-notes.md`。

**范围**:
- 拆除 Python 代码中的 `is_in_docker()`、`/.dockerenv`、`/opt/data` 等容器路径处理
- 清理 Playwright / browser / terminal backend 中的 Docker 适配分支
- 删除测试里仅验证 Docker 容器运行的用例或改为裸机语义
- 详细计划:`docs/development/phase-z1.5-plan.md`
- 完成记录:`docs/development/phase-z1.5-notes.md`

---

## 7. Phase Z2 — IM Adapter 减法 (已完成, 2026-05-16)

验收记录见 `docs/development/phase-z2-notes.md`。

**目标**:`gateway/platforms/` 从 28 个 adapter 砍到 7 个。

### 6.1 保留 / 删除清单

**保留**:
- `base.py`、`helpers.py`、`_http_client_limits.py`(基础设施)
- `api_server.py`(OpenAI 兼容 API server,跑在 8642)
- `webhook.py`(通用 webhook 入站)
- `email.py`(邮件入站/出站)
- `telegram.py` + `telegram_network.py`
- `feishu.py` + `feishu_comment.py` + `feishu_comment_rules.py`
- `wecom.py` + `wecom_callback.py` + `wecom_crypto.py`

**删除**:
- `bluebubbles.py`, `dingtalk.py`, `discord.py`, `homeassistant.py`, `matrix.py`, `mattermost.py`
- `qqbot/`, `signal.py` + `signal_rate_limit.py`, `slack.py`, `sms.py`
- `weixin.py`(个人微信,逆向方案不稳定,放弃)
- `whatsapp.py`, `yuanbao.py` + `yuanbao_media.py` + `yuanbao_proto.py` + `yuanbao_sticker.py`
- `msgraph_webhook.py`(Teams 专用 Graph webhook ingress,按 Z2 默认决策删除)

### 6.2 操作

- 删除上述目录/文件
- 删除 `tests/platforms/` 对应测试
- 删除 `website/docs/user-guide/messaging/` 对应文档
- 检查 `gateway/platforms/base.py` 无被删 adapter 的反向引用

### 6.3 已查证安全删除

所有 adapter 独立继承 `BasePlatformAdapter`(`gateway/platforms/base.py`),无 cross-adapter import。

### 6.4 验收

- `zhenguo gateway run` 启动不报 ImportError
- `pytest tests/platforms/` 全绿
- `~/.zhenguo/config.yaml` 中已删 adapter 的字段配置不会让代码崩(Z6 统一清理 schema)

---

## 8. Phase Z3 — LLM Provider 减法 (已完成, 2026-05-17)

**目标**:`plugins/model-providers/` 从 29 个砍到 7 个。

### 7.1 实际保留清单(7 个,落地后)

- `anthropic/` — 开发调试用
- `custom/` — 自定义 endpoint(用户主力)
- `deepseek/` — 国产首选
- `kimi-coding/` — Moonshot Kimi
- `minimax/` — MiniMax
- `openai-codex/` — Codex / OpenAI 兼容
- `zai/` — 智谱(原计划列的 zhipu,实际仓库目录名为 `zai`)

原计划提到的 `openai_compat/`、`qwen/`(alibaba)、`ollama/` 并未在仓库内单独建目录;`custom/`
通过用户自填 endpoint 兼顾上游通用 OpenAI 协议场景。其余 ~22 个 provider 已删除。

### 7.2 验收

- commit `fa896dec9 feat(z3): prune LLM provider plugins` 已合入 main。
- `/api/model/options` 返回的 provider 列表已只剩保留项。
- 自定义 endpoint + deepseek 推理通过 `docs/benchmarks/bench_first_token.py` 验证。

---

## 9. Phase Z4 — Skills 默认禁用 / opt-in (已完成, 2026-05-17)

**目标**:默认不把未启用 skill 拼进 system prompt, 通过 `skills.enabled` 白名单控制可见性。

本 Phase 实际按 `docs/development/phase-z4-plan.md` 的 Step B only 执行: **不删除**仓库内
`skills/` 物理目录, 85 个 skill 继续保留; 仅反转 system prompt / slash command / CLI / Web
可见性语义。

### 8.1 已完成操作

- `skills.enabled: []` 作为默认配置, 空白名单下仅 always-on 内核 skill 注入 prompt。
- `hermes-agent` 设为 always-on, 不能被 `skills.enabled` 或 `skills.disabled` 关闭。
- `skills.disabled` / `skills.platform_disabled` 保留为 deny override 兜底。
- prompt builder cache key 加入 enabled 集合, 磁盘 snapshot 结构不变。
- CLI/Web Skills 页面语义改为 checked = enabled; list 默认仅显示 enabled, `--all` 显示全部。

### 8.2 验收

- Z4 targeted suite: `629 passed, 5 warnings`。
- prompt token: Z3 等价 `2647` tokens → Z4 默认 `468` tokens, 下降 `82.3%`。
- 验收记录见 `docs/development/phase-z4-notes.md`。

---

## 10. Phase Z5 — 响应速度优化(关键 Phase)

**状态**:已完成(2026-05-17)。验收记录见 `docs/development/phase-z5-notes.md`。
KPI 双 provider 达成 —— custom −52 %,deepseek −40 %(warm 模式,真实对话场景)。
cold 模式(每轮新 session)与 baseline 相当,因 Z5 未重构 AIAgent constructor 内部
(留作 Z6 候选)。bench decomposition 与 `/status` 仪表盘已建立,后续 Phase 可直接基于数据继续。

**目标**:消息进入到首 token 输出的 **p50 端到端延迟 ≤ Z5-pre baseline 80%**(等价首 token 下降
≥ 20%)。详细计划见 `docs/development/phase-z5-plan.md`。

**核心方法**:埋点先行。Z5.0 必须先合并并产出 Z5-pre baseline 数据,再依据实测热点决定 5.1 ~
5.5 各子项的最终范围。立项前(2026-05-16)在 hermes 原版上调研的 hotspot 仅作启发,**不直接照
搬**(Z1 改名 + Z2 IM 精简 + Z3 provider 精简 + Z4 skill opt-in 之后版本已显著漂移)。

### 10.1 已对齐的现状(2026-05-17 复核)

- **WAL 已上游实现**:`hermes_state.py::apply_wal_with_fallback`(L128-L176)在 `SessionDB.__init__`
  统一开 WAL,NFS/SMB 不支持时 fallback 到 DELETE 并 dedup 警告;kanban_db 同样复用。原大纲
  Z5.3 "开 WAL" 已无效,重定位为审计未走该函数的 sqlite 连接点
- **anthropic urllib 不在热路径**:`plugins/model-providers/anthropic/__init__.py` 的
  `urllib.request.urlopen` 仅用于插件侧 `/v1/models` 列表探测,不是推理热路径;推理热路径是
  `agent/anthropic_adapter.py:621` 每次 `_anthropic_sdk.Anthropic(**kwargs)` 新建实例
- **prompt 已显著瘦身**:`docs/benchmarks/prompt-token-z4.md` 记录 Z4 默认 prompt 仅 468
  tokens,首 token 的 prompt 段贡献已不是主瓶颈
- **关键行号漂移**:`gateway/run.py::_handle_message` 现位于 **L5493**(原大纲给的 L4645 失
  效);`_handle_message_with_agent` 在 **L6840**;`AIAgent(...)` 实例化点位 L7222 / L10354 /
  L10826 / L14967
- **`AIAgent` LRU 已存在**:`gateway/run.py:1225-1294` 已有 `_aiagent_cache`,热路径其实复用得
  不错;Z5.2 重点是 LRU 冷启动 / miss / eviction 成本

### 10.2 已落地子项

| 子项 | 实际落地 |
|---|---|
| Z5.0 | `agent/latency_trace.py` 端到端 latency trace:contextvar mark、ring buffer、JSONL flush/rotation、p50/p95 summary;API server/gateway 打点;`/health/detailed.latency`、dashboard `/api/status.latency`、Web `/status` 页面接入 |
| Z5.0 bug fix | 修复 streaming/non-streaming worker thread 不继承 `ContextVar` 导致 server-side `first_delta` 永远为 null 的问题;用 `copy_context().run()` 包住线程入口,并加正/反两条回归测试 |
| Z5.1 | OpenAI-兼容 shared client cache:按 `(provider, base_url, api_key_hash, headers_sig)` keyed,LRU 8,命中时检查 dead client;`copilot` / `copilot-acp` / Gemini 特殊生命周期 provider 进入 blacklist |
| Z5.2 | API server per-session `AIAgent` cache:按 `session_id` keyed,签名覆盖 provider/model/base_url/api_key hash、api_mode、command/args、enabled_toolsets、ephemeral prompt、`gateway_session_key`、max_iterations、reasoning/fallback config;命中时只重绑定 request callback |
| Z5.3 | SQLite WAL 审计 + `plugins/memory/retaindb` 一处持久化 queue 接入 `apply_wal_with_fallback` |
| Z5.4 | `/status` dashboard:latency p50/p95、recent trace bars、agent cache hit/miss/eviction,三语 i18n |
| Z5.5 | context trim 阈值审计,无策略改动;待长 session 数据驱动 |

### 10.3 验收(已完成)

| provider | model | Z5-pre p50 | Z5-after warm p50 | 变化 | gate |
|---|---|---:|---:|---:|---|
| custom | gpt-5.5 | 4439.4 ms | 2129 ms | −52.0% | 通过 |
| deepseek | deepseek-chat | 924.6 ms | 557 ms | −39.7% | 通过 |

- cold 模式(每轮新 session)与 Z5-pre baseline 大体相当,这是预期内结果:Z5 未重构
  `AIAgent` constructor 内部,冷路径优化留作 Z6/Z6.x 候选。
- 10 轮/provider/mode bench 数据与解释见 `docs/benchmarks/latency-z5.md`。
- `pytest` 两步法净新增 Z5 failure = 0;定向回归 `491 passed`。
- 真实 provider smoke:custom `gpt-5.5` 3 轮 warm p50 `2011 ms`;deepseek `deepseek-chat`
  3 轮 warm p50 `725 ms`。该 smoke 只验证当前凭据与 warm cache 链路,不替代 10 轮 KPI 表。

---

## 11. Phase Z6 — Config Schema 收敛 (已完成, 2026-05-17)

**状态**:已完成。验收记录见 `docs/development/phase-z6-notes.md`。
功能提交 `da94c281f`,已通过 `91cf5a13b merge: phase z6 config schema pruning`
合并到 `main`。
两步法净新增 failure = 0;Step A 18,663 passed / 27 failed (历史 flake) /
9 errors,Step B 92 passed / 1 failed (`test_interrupt_child_during_api_call`
Z3 起既有 WSL flake)。

**落地范围**:
- `DEFAULT_CONFIG.bedrock` 区块整体删除(Z3 已删 plugin,配置 schema 漏删)
- `OPTIONAL_ENV_VARS` 内 5 个硬编码 `IRC_*` 改由 `plugins/platforms/irc/plugin.yaml`
  的 `_inject_platform_plugin_env_vars()` 注入,IRC manifest 覆盖 11 个 env
  (新覆盖 `IRC_PORT` / `IRC_USE_TLS` / `IRC_ALLOWED_USERS` / `IRC_ALLOW_ALL_USERS`
  / `IRC_HOME_CHANNEL` / `IRC_HOME_CHANNEL_NAME`)
- 删除 Bedrock 专用 `AWS_REGION` / `AWS_PROFILE` env 提示与 fallback 注释中的
  `bedrock` provider 示例
- `_EXTRA_ENV_KEYS` 删 7 个 IRC_* 残留
- `auxiliary.vision.provider` 注释去掉已删的 `nous` provider
- `_config_version` 23 → 24,`migrate_config` 新增 23→24 段幂等删除用户
  `bedrock` 顶层 key
- `tests/zhenguo_cli/test_phase_z6_config_pruning.py` 新增 11 个回归用例

**未在 Z6 范围内的候选**(留 Z6.1 / Z7 / Z8 前整理):
- 21 个真正零生产引用的 LLM provider env(如 `NOUS_BASE_URL` / `HF_BASE_URL`
  / `AZURE_FOUNDRY_*` / `OPENCODE_*_BASE_URL` / `STEPFUN_BASE_URL` /
  `ARCEE_BASE_URL` / `GMI_BASE_URL` / `XIAOMI_*`)二次瘦身;保守留下
- `skills.disabled` / `skills.platform_disabled` 当前不在 DEFAULT_CONFIG,
  通过 `cfg_get` 兜底访问,Z4 决策(checked = enabled,deny 列表是 escape
  hatch)保持,无需 Z6 改动

**复核结论**:hermes 全代码用 `.get(key, default)` 模式,删字段不会 KeyError,
两步法回归确认。dashboard 设置页(`/api/config/schema`)随 `DEFAULT_CONFIG`
自动收敛,不再出现 `bedrock.*` dead field。

---

## 11.5 Phase H 系列 — Hermes 残留清理 (5-9 天, Z8 前置)

**状态**:待 Codex 实施。详细 plan 见 `docs/development/phase-h-plan.md`。

**立项动因**:Z1 改名为了上游同步顺滑保留了一批 hermes 向后兼容层 —— CLI 同时
安装 `hermes` / `hermes-agent` / `hermes-acp` 别名;`HERMES_HOME` /
`HERMES_HOME_MODE` 环境变量当 `ZHENGUO_*` 的 fallback 继续读;`~/.hermes/` 数据
目录自动迁移;根目录 5 个 `hermes_*.py` 模块(`hermes_bootstrap` /
`hermes_constants` / `hermes_state` / `hermes_time` / `hermes_logging`)被 211
个文件 import;install.ps1 仍向用户展示 `hermes setup` 等过期命令。

立项大纲 §11 (Z6) 已明确 **zhenguo 无 hermes 老用户存量**,继续保留兼容层意味着
仓库内长期存在两套命名、上游 sync 反复在 hermes 字眼上冲突、Z8 部署文档与 install
输出持续暴露 hermes,用户认知负担高。本系列目标:**仓库内不再出现任何 hermes 的
命令 / 别名 / 用户可见入口;内部模块名一并归零**。完成后 grep `hermes` 只剩两类:
上游 attribution(README / UPSTREAM.md / LICENSE)与历史 Phase 文档。

**子 Phase 拆分**(按风险递增 + 验收边界清晰排序):

| 子 Phase | 范围 | 风险 | 工时 | 状态 |
|---|---|---|---|---|
| **H0** | 锁基线数字,出维度计数表,不改代码 | 无 | 0.5 天 | ✅ 已完成 (2026-05-17) |
| **H1** | CLI 命令 / 别名 / install 输出 / banner / completion / `web/src/lib/api.ts`;实际范围还吸收了 `scripts/hermes-gateway` 重命名、`hermes_cli/` 别名删除、`hermes_agent.egg-info/` 构建产物清理、`hermes-already-has-routines.md` 删除 | 低 | 1-2 天 | ✅ 已完成 (2026-05-17,merge `ad20995e0`) |
| **H2** | `HERMES_HOME` / `HERMES_HOME_MODE` env、`~/.hermes/` 数据目录 fallback、install.ps1 `$HermesHome` 重命名 | 中 | 1-2 天 | 待启动 |
| **H3** | 根目录 5 个 `hermes_*.py` 模块改名,211 个 import 同步切(`hermes_cli/` / `hermes_agent.egg-info/` 已在 H1 完成,不再属 H3 范围) | **高** | 2-3 天 | 待启动 |
| **H4** | 删 `docs/hermes-local-setup.md`(`hermes-already-has-routines.md` 已在 H1 完成);`hermes-agent` skill 重命名为 `zhenguo-agent`(目录 + SKILL.md frontmatter + 正文重写 + `agent/skill_utils.py` `ALWAYS_ON_SKILLS` + `prompt_builder.py` / `copilot_acp_client.py` 字面量同步切);README 非 attribution hermes 字眼复核 | 低-中 | 1-1.5 天 | 待启动 |

**关键决策**(已与用户对齐):

- H2 删 `HERMES_HOME` fallback 是 BREAKING CHANGE,但 zhenguo 无 hermes 老用户
  存量,在 commit message + `docs/deploy.md` 顶部加提示即可
- H3 改 5 个根模块、211 文件 import 用单 commit all-in-one 完成,中间状态半
  hermes 半 zhenguo 反而难修;失败整 commit revert,回到 Z6 末态
- H4 `skills/autonomous-ai-agents/hermes-agent/` **重命名 + 改内容**(选项 B):
  该 skill 是 Z4 锁定的 always-on 内核 skill(`agent/skill_utils.py:28`
  `ALWAYS_ON_SKILLS = frozenset({"hermes-agent"})`),会注入每一条 system prompt,
  删除会让 `prompt_builder.py` 的 `skill_view(name='hermes-agent')` 立刻指向不
  存在的 skill。重命名为 `zhenguo-agent` 并按 Z2/Z3/Z4/Z5 实际能力重写 SKILL.md
  正文,3 个代码锚点(`skill_utils.py` / `prompt_builder.py` L148+L1215 /
  `copilot_acp_client.py:524`)同步切

**与 Z7/Z8 的关系**:

- Z7(多主机能力)原本就是后期可选,本系列不冲突
- Z8(部署形态)依赖一份干净的 install 流程 —— H1 完成 install.sh / install.ps1
  字符串清理后,Z8 才不会在 deploy 文档里继续展示 hermes 命令。**Z8 启动条件
  改为"H 系列完成"**
- H 系列期间 freeze 上游 sync;系列完成后再做一次 `git fetch upstream && git merge`

**验收**:遵循立项大纲 §3.5 两步法,每个 H 子 Phase 末尾跑一次完整两步法,日志落
`docs/benchmarks/pytest-h<N>.log`,净新增 failure = 0(基线 `pytest-z6.log`)。
H3 完成后额外做 smoke:`import` 5 个新模块名不报错、`zhenguo dashboard` 启动
浏览器对话、`zhenguo gateway run` Telegram 消息回路。

---

## 12. Phase Z7 — 多主机能力 (后期可选,首版不做)

**目标**:Dashboard 内置主机切换,从一个界面管多个 zhenguo 实例。

**预期实现**:
- `~/.zhenguo/hosts.yaml` 描述其他 zhenguo 实例:
  ```yaml
  hosts:
    - name: vps-crypto
      url: https://crypto.zhenguo.example.com
      token: xxx
    - name: home-nas
      url: http://192.168.1.10:9119
      token: yyy
  ```
- Dashboard 右上角"主机切换"下拉,前端把 `/api/*` 调用按选中 host 重定向(或前端拦截 fetch base URL)
- **不做 SSH 隧道**,纯 HTTPS + token(简化原 app 仓库 host-store 的 SSH 隧道方案)

**为什么后期**:首版用户多主机数量有限(2-3 台),浏览器开多个标签页足够。本 Phase 是当用户实例数 > 5 时再做。

---

## 13. Phase Z8 — 部署形态 (3-5 天)

**目标**:远程 VPS 一键部署 zhenguo。

**交付物**:
- `zhenguo.service` — systemd unit
- `deploy/install.sh` — 远程安装脚本(`curl ... | bash`):拉 release tarball 或 git checkout,初始化 config + 生成 token
- `deploy/nginx.conf.example` — HTTPS 反代示例(可换 caddy)
- `docs/deploy.md` — 部署文档

**验收**:在一台空 VPS(Ubuntu 24.04)上从零部署成功,浏览器(手机也试)访问 `https://your-host/` 看到 dashboard 登录页。

---

## 14. 关键文件清单(改造时优先关注)

> 路径基于 fork 时的 hermes 当前版本,可能因上游更新而漂移,以实际仓库内搜索为准。

**减法相关**:
- `gateway/platforms/` — IM adapter 目录
- `plugins/model-providers/` — LLM provider 目录
- `skills/` — Skills 目录

**改名相关**:
- `hermes_cli/main.py`
- `hermes_cli/web_server.py:194-224`(API routes + 中间件 token 注入)
- `web/package.json`、`web/index.html`、`web/src/main.tsx`
- `pyproject.toml`

**响应速度优化相关**(Z5 已落地,具体定位以 grep 为准):
- `agent/latency_trace.py` — Z5 latency trace 核心模块。
- `run_agent.py` — OpenAI-兼容 shared client cache、streaming/non-streaming `ContextVar` 传播修复、
  LLM call / first-delta 打点。
- `gateway/platforms/api_server.py` — `/v1/chat/completions` latency trace、per-session `AIAgent`
  cache、`/health/detailed` latency/cache 状态。
- `gateway/run.py` / `gateway/status.py` — gateway runtime status 中的 latency/cache 摘要。
- `zhenguo_cli/web_server.py` + `web/src/pages/StatusPage.tsx` — dashboard `/status` 状态页。
- `plugins/memory/retaindb/__init__.py` — Z5.3 WAL fallback 补漏点。
- `docs/benchmarks/latency-z5.md` / `docs/development/phase-z5-notes.md` — Z5 验收与后续 Z6
  冷路径候选(AIAgent constructor 拆解)的主要数据来源。

**Config schema 收敛相关**(Z6 已落地):
- `zhenguo_cli/config.py` — `DEFAULT_CONFIG`、`OPTIONAL_ENV_VARS`、`_EXTRA_ENV_KEYS`、
  `_config_version` 与 `migrate_config()`。
- `plugins/platforms/irc/plugin.yaml` — IRC env 由 plugin manifest 单源声明。
- `tests/zhenguo_cli/test_phase_z6_config_pruning.py` — Z6 回归测试。
- `docs/development/phase-z6-plan.md` / `docs/development/phase-z6-notes.md` — Z6 决策与验收记录。

---

## 15. 端到端验收(每个 Phase 结束 + 最终)

### 15.1 每个 Phase 结束跑

1. `pytest` 全套
2. `zhenguo dashboard` 启动,浏览器访问 9119,登录、看 sessions、改 config 都通
3. `zhenguo gateway run` 启动,从 telegram 发消息 → agent 回复 → 流式输出正常
4. 若当前 Phase 涉及响应速度:跑 latency 基准脚本,p50/p95 写入 `docs/benchmarks/` 对应报告

### 15.2 整体最终验收

- 一台远程 VPS 部署 zhenguo
- 手机浏览器登录 dashboard 看 chat
- Telegram 给 bot 发消息,在 dashboard 实时看到对话 + 收到 LLM 回复
- 首 token 延迟相对 **Z5-pre baseline** p50 下降 ≥ 20%(Z5 已在 warm 模式达成:custom −52.0%,
  deepseek −39.7%;冷路径优化留给后续 Phase)
- 代码行数较 hermes baseline 显著下降(Z1.5 + Z2 + Z3 已完成大头减法,具体净减行数在最终发布前
  用 `git diff --stat upstream/main..main` 出报告)
- `git fetch upstream && git merge upstream/main` 可以合上游大部分补丁(冲突主要集中在改名 + 已删 adapter / provider)

---
