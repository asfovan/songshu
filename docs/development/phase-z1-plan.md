# Phase Z1 — 全局改名 hermes → zhenguo 落地计划

## Context

zhenguo 是 hermes-agent v0.13.0 的 fork（Z0 已锁基线 commit `559c6ad94`）。

Z1 的核心目标：把所有用户可见与代码内可见的 `hermes` 字眼一次性改为 `zhenguo`，建立向后兼容入口，让后续 `git merge upstream/main` 的冲突可预测、可枚举（集中在改名文件 + 后续删除文件）。

经第二轮决策，Z1 范围扩张包含两类**删除**（与改名同属 fork 早期一次性动作，避免后续 sync upstream 反复同冲突）：
- **去 Docker 安装产物**：zhenguo 私有仓 + 仅 Unix 部署，不发布镜像
- **去对外文档**：CONTRIBUTING / SECURITY / website / .github 仅服务于公开开源场景

**Z1 是一次性 Phase**：改名与删除规则一旦定下来不能反悔，否则历次 sync upstream 会反复在同一批文件上冲突。这个计划要求 Codex 在单分支内一次性、原子地完成所有改名 + 删除 + 兼容入口 + 规则同步。

依据：`docs/development/zhenguo-立项大纲.md` §6 + 两轮用户决策（见下方"决策摘要"）。

---

## 决策摘要（来自用户回答）

| 项 | 决定 |
|---|---|
| 历史 `RELEASE_v0.2.0.md ~ v0.13.0.md` | **全部删除**（上游版本日志，与 zhenguo 无关）|
| `pyproject.toml` `name` | `hermes-agent` → `zhenguo`（pip install 名同步）|
| 脚本/文档里 `NousResearch/hermes-agent` URL | 一次性改为占位 `<your-org>/zhenguo`，留 `TODO(Z8): origin 创建后回填` |
| Docker 安装产物（`Dockerfile` / `docker-compose.yml` / `.dockerignore` / `docker/`） | **本期一并删除**（zhenguo 私有仓、仅 Unix 部署，不走容器） |
| Docker 在代码侧的检测逻辑（~18 个 Python 文件的 `is_in_docker()` / `/opt/data` 等） | **不在 Z1 范围**，新建独立 **Phase Z1.5** 专门拆除 |
| 对外文档 | 删除 `CONTRIBUTING.md` / `SECURITY.md` / `website/` 整目录 / `.github/`（PR/Issue 模板 + workflows + dependabot）|
| AGENTS.md + 立项大纲 | **本期同步更新**：去掉 Docker 部署口径，Z8 交付物去掉 Dockerfile / docker-compose，路线图加 Z1.5 占位 |
| Z0 未提交产物 | 由用户在 Z1 开工前自行决定（commit / rebase / discard），**不属于 Z1 范围** |

---

## 已查证的关键事实

- 改名涉及的核心代码热点：
  - **Python 包入口**：`hermes_cli/`（50+ 模块），20+ 文件 `from hermes_cli` 导入
  - **路径单点**：`hermes_constants.py:14 get_hermes_home()`、`:71 get_default_hermes_root()`、`:124 get_hermes_dir(new, old)`（已有 backward-compat 模式可借鉴）
  - **DB 文件**：`hermes_state.py:34 DEFAULT_DB_PATH = get_hermes_home() / "state.db"`（文件名不含 hermes，跟随 home 即可）
  - **pyproject entry**：`pyproject.toml:204-218`（scripts / packages.find / package-data）
  - **Web token 链路**：
    - 后端写入：`hermes_cli/web_server.py:87` (`_SESSION_HEADER_NAME = "X-Hermes-Session-Token"`)、`:3546`（注入 `window.__HERMES_SESSION_TOKEN__`）
    - 前端读取：`web/src/lib/api.ts:26,31,42,56`、`web/src/pages/ChatPage.tsx:119,271,870`、`web/src/components/ChatSidebar.tsx:154`、`web/src/lib/gatewayClient.ts:110,233`、`web/vite.config.ts:15,19,52`、`plugins/kanban/dashboard/plugin_api.py:21`
    - 测试：`tests/hermes_cli/test_web_oauth_dispatch.py:32`
  - **环境变量**：231 处 `HERMES_*`，核心 30+ 个，主要在 `agent/`、`acp_adapter/`、`gateway/`、`hermes_cli/`、`agent/file_safety.py`、`agent/auxiliary_client.py`
  - **前端品牌**：`web/index.html:7`（title）、`web/src/i18n/*.ts` 16 个语言文件（`brand` / `updateHermes` / `updatingHermes` / 社交分享文案）、`web/src/App.tsx:504,723-724`
  - **LLM 可见自我介绍**：`hermes_cli/kanban_specify.py:46`（"Hermes Agent board"）
  - **系统文件**：`Dockerfile`（用户 `hermes`、`/opt/hermes`）、`scripts/install.sh`、`setup-hermes.sh`、`website/docusaurus.config.ts:6,14`
- 兼容性模式可借鉴：
  - `plugins/memory/__init__.py:204-251` — `sys.modules` 动态包别名模式（用于 `hermes_cli` shim）
  - `hermes_constants.py:124-142 get_hermes_dir(new, old)` — 路径 backward-compat 模式（用于 `~/.hermes` → `~/.zhenguo` 自动发现）

---

## 落地步骤（Codex 执行顺序）

> **前置**：当前分支默认从 `main` 切出 `codex/z1-rename`。Z0 产物如果还躺在 `codex/z0-baseline` 未合，由用户决定是先合 Z0 再做 Z1，还是把 Z0 一并带入 Z1 分支。Codex 开工前 `git log --oneline` 必须看到 Z0 的 baseline commit。

### Step 1 — 清理历史发版日志

```bash
git rm RELEASE_v0.2.0.md RELEASE_v0.3.0.md RELEASE_v0.4.0.md RELEASE_v0.5.0.md \
       RELEASE_v0.6.0.md RELEASE_v0.7.0.md RELEASE_v0.8.0.md RELEASE_v0.9.0.md \
       RELEASE_v0.10.0.md RELEASE_v0.11.0.md RELEASE_v0.12.0.md RELEASE_v0.13.0.md
```

一次 commit：`chore(z1): remove upstream RELEASE notes (not applicable to zhenguo)`。这一步先做，能消掉 8000+ 处 hermes，后续 grep 干净。

### Step 1B — 删除 Docker 安装产物

zhenguo 为私有仓 + 仅 Unix 部署，不走容器分发。删除安装侧产物，**代码侧 `is_in_docker()` 等检测逻辑保留**（留给 Phase Z1.5 单独拆除，避免本期超出"改名"边界）。

```bash
git rm Dockerfile docker-compose.yml .dockerignore
git rm -r docker/
```

Commit：`chore(z1): remove docker installation artifacts (zhenguo is unix-only private deploy)`

**注意**：
- `.github/workflows/` 里若有 docker 构建任务，会在 Step 1C 一并随 `.github/` 删除
- `pyproject.toml` 没有 docker 相关依赖（已查证），无需改
- 代码里 `is_in_docker()` 等函数在本期保留为现状；Z1.5 完成前它们仍然能正常被调用（容器内运行时检测会失败，但 zhenguo 不会跑在容器里）

### Step 1C — 删除对外文档

zhenguo 私有仓，不需要面向公众的贡献指南、安全披露政策、Docusaurus 站点和 GitHub 模板/CI。

```bash
git rm CONTRIBUTING.md SECURITY.md
git rm -r website/ .github/
```

Commit：`chore(z1): remove outward-facing docs and github templates`

**注意**：
- `.github/workflows/` 一起删，意味着 Z1 之后**仓库没有 CI**。如果之后需要私有 CI，新建 `.github/workflows/` 自己加 — 不挪用上游公开版本的 workflow
- `website/` 删除后 Step 10 文档替换里不再涉及 docusaurus
- 现有的 `web/`（dashboard 前端）**不是** `website/`，**保留**

### Step 2 — Python 包改名 `hermes_cli/` → `zhenguo_cli/`

```bash
git mv hermes_cli zhenguo_cli
```

然后做三件事：

1. **内部 self-import 修复**：在 `zhenguo_cli/` 内部所有 `from hermes_cli...` / `import hermes_cli...` 改为 `from zhenguo_cli...`（用 `git grep -l 'hermes_cli' zhenguo_cli/ | xargs sed -i 's/\bhermes_cli\b/zhenguo_cli/g'`，但**只针对 import 语句**，注释里的历史 attribution 不动）
2. **仓库其他模块的 import 改名**：同样 sed 替换 `agent/`、`acp_adapter/`、`gateway/`、`tests/`、`cli.py`、`run_agent/`、`hermes_logging.py`、`model_tools.py`、`trajectory_compressor.py`、`plugins/` 里的 `from hermes_cli` / `import hermes_cli`
3. **保留 `hermes_cli` 兼容 shim**：新建 `hermes_cli/__init__.py`，内容：

```python
"""Backward-compat alias: hermes_cli is now zhenguo_cli."""
import sys
import warnings

import zhenguo_cli as _zhenguo_cli

warnings.warn(
    "`hermes_cli` has been renamed to `zhenguo_cli`. "
    "Update your imports — this alias will be removed in a future release.",
    DeprecationWarning,
    stacklevel=2,
)

# Mirror the package so `from hermes_cli.foo import bar` works
sys.modules[__name__] = _zhenguo_cli
```

不要新建 `hermes_cli/` 下的其他文件——`sys.modules` 别名后子模块自动 resolve 到 `zhenguo_cli` 下的同名模块。

Commit：`refactor(z1): rename Python package hermes_cli -> zhenguo_cli with shim`

### Step 3 — `pyproject.toml` 改名

变更点（行号是当前 fork 后位置，Codex 按字符串定位即可）：

| 字段 | from | to |
|---|---|---|
| `[project] name` | `"hermes-agent"` | `"zhenguo"` |
| `[project.scripts]` | `hermes = "hermes_cli.main:main"`<br>`hermes-agent = "run_agent:main"`<br>`hermes-acp = "acp_adapter.entry:main"` | `zhenguo = "zhenguo_cli.main:main"`<br>`hermes = "zhenguo_cli.main:main"` (兼容入口，main 函数检测 argv[0] 后发 DeprecationWarning)<br>`zhenguo-agent = "run_agent:main"`<br>`hermes-agent = "run_agent:main"` (兼容)<br>`zhenguo-acp = "acp_adapter.entry:main"`<br>`hermes-acp = "acp_adapter.entry:main"` (兼容) |
| `[tool.setuptools.package-data]` key | `hermes_cli = [...]` | `zhenguo_cli = [...]` |
| `[tool.setuptools.packages.find] include` | 包含 `"hermes_cli"` | 改为 `"zhenguo_cli"` |
| `[project.optional-dependencies]` 内 self-ref | `"hermes-agent[mcp]"` 等 | `"zhenguo[mcp]"` 等 |

**`hermes` 命令的弃用提示实现**：在 `zhenguo_cli/main.py` 顶部 `main()` 函数开头：

```python
import sys
if sys.argv[0].rsplit("/", 1)[-1] in ("hermes", "hermes-agent", "hermes-acp"):
    import warnings
    warnings.warn(
        f"`{sys.argv[0]}` is deprecated; use `zhenguo` instead.",
        DeprecationWarning,
    )
```

Commit：`refactor(z1): update pyproject entry points and add zhenguo CLI aliases`

### Step 4 — 路径与环境变量改名（`hermes_constants.py`）

把 `hermes_constants.py` 改为以 `zhenguo` 为新规范，`hermes` 为兼容回退。**保留旧函数名作为 alias 抛 DeprecationWarning**（30+ 模块在 import 时调它，不能直接破坏）。

新 API（**新增**，不替换）：

```python
def get_zhenguo_home() -> Path:
    """Return ~/.zhenguo (or ZHENGUO_HOME). Falls back to ~/.hermes / HERMES_HOME."""
    # 优先级：ZHENGUO_HOME > HERMES_HOME > ~/.zhenguo (若存在) > ~/.hermes (若存在) > ~/.zhenguo (新建)
    val = os.environ.get("ZHENGUO_HOME", "").strip() or os.environ.get("HERMES_HOME", "").strip()
    if val:
        return Path(val)
    new = Path.home() / ".zhenguo"
    if new.exists():
        return new
    old = Path.home() / ".hermes"
    if old.exists():
        return old   # 旧用户还没触发 auto-migrate 的回退路径
    return new       # 新用户

def get_zhenguo_dir(new_subpath: str, old_name: str) -> Path:
    """zhenguo 版的 get_hermes_dir，逻辑等价。"""

def display_zhenguo_home() -> str: ...
```

旧 API（**保留**，转调新 API）：

```python
def get_hermes_home() -> Path:
    return get_zhenguo_home()  # 不发 warning — 仍是热点函数

def get_hermes_dir(new_subpath: str, old_name: str) -> Path:
    return get_zhenguo_dir(new_subpath, old_name)

def display_hermes_home() -> str:
    return display_zhenguo_home()
```

**核心 `HERMES_*` env 变量**改造模式：在 `hermes_constants.py` 加 helper：

```python
def _zhenguo_env(suffix: str, default: str = "") -> str:
    """Read ZHENGUO_<suffix>, fallback to HERMES_<suffix>."""
    return os.environ.get(f"ZHENGUO_{suffix}", os.environ.get(f"HERMES_{suffix}", default))
```

然后批量改造 30 个核心调用点（Codex 用 grep `HERMES_[A-Z_]+` 列出，按调用点逐个改为 `_zhenguo_env("...")` 调用）：

- `agent/file_safety.py:11` `HERMES_HOME`、`:66` `HERMES_WRITE_SAFE_ROOT`
- `acp_adapter/server.py:1245` `HERMES_INTERACTIVE`、`:1220` `HERMES_SESSION_KEY`、`:75` `HERMES_VERSION`
- `agent/auxiliary_client.py:327-359` `HERMES_OPENROUTER_CACHE*`
- `agent/copilot_acp_client.py:36,43` `HERMES_COPILOT_ACP_*`
- 其余按 grep 顺序

**测试目标**：`ZHENGUO_HOME=/tmp/x uv run zhenguo --version` 与 `HERMES_HOME=/tmp/x uv run zhenguo --version` 都能正常读到自定义 home。

Commit：`refactor(z1): introduce zhenguo home/env API with hermes backward-compat`

### Step 5 — 首次启动 `~/.hermes` → `~/.zhenguo` 自动迁移

在 `cli.py main()` 的最早段（已查证：`cli.py:13850+`，setup UTF-8 stdio 之后、worktree 逻辑之前）插入：

```python
def _auto_migrate_legacy_home() -> None:
    """Copy ~/.hermes → ~/.zhenguo on first launch, if applicable."""
    import os
    import shutil
    from pathlib import Path

    if os.environ.get("ZHENGUO_HOME") or os.environ.get("HERMES_HOME"):
        return  # 用户已显式指定，不动
    new = Path.home() / ".zhenguo"
    old = Path.home() / ".hermes"
    if new.exists() or not old.exists():
        return  # 已迁过 / 没有旧目录
    try:
        shutil.copytree(old, new, symlinks=True, ignore_dangling_symlinks=True)
        print(f"[zhenguo] Migrated {old} → {new} (legacy directory preserved)", flush=True)
    except Exception as exc:
        print(f"[zhenguo] migration warning: {exc}", flush=True)

_auto_migrate_legacy_home()
```

注意：用 **copy 而不是 move**，保留 `~/.hermes/` 作回退；副作用低、风险可控。

Commit：`feat(z1): auto-migrate ~/.hermes -> ~/.zhenguo on first launch`

### Step 6 — Token 头与 window 变量改名（前后端原子）

| 文件 | 当前 | 改为 |
|---|---|---|
| `zhenguo_cli/web_server.py:87` | `"X-Hermes-Session-Token"` | `"X-Zhenguo-Session-Token"` |
| `zhenguo_cli/web_server.py:3546` | `window.__HERMES_SESSION_TOKEN__` | `window.__ZHENGUO_SESSION_TOKEN__` |
| `web/src/lib/api.ts:26,31,42,56` | 同上 | 同上 |
| `web/src/pages/ChatPage.tsx:119,271,870` | 同上 | 同上 |
| `web/src/components/ChatSidebar.tsx:154` | 同上 | 同上 |
| `web/src/lib/gatewayClient.ts:110,233` | 同上 | 同上 |
| `web/vite.config.ts:15,19,52` | 同上 | 同上 |
| `plugins/kanban/dashboard/plugin_api.py:21` | 同上（doc string） | 同上 |
| `tests/hermes_cli/test_web_oauth_dispatch.py:32` (在 step 2 后已经在 `tests/zhenguo_cli/`) | 同上 | 同上 |

**这是内部契约**（前后端同仓库），无需向后兼容——一次原子改完。

Commit：`refactor(z1): rename session token + header to zhenguo namespace`

### Step 7 — 前端品牌字符串

| 文件 | 变更 |
|---|---|
| `web/index.html:7` | `<title>Hermes Agent - Dashboard</title>` → `<title>ZhenGuo - Dashboard</title>` |
| `web/src/i18n/en.ts:53` | `brand: "Hermes Agent"` → `brand: "ZhenGuo"`，**其他 15 个语言文件同步改 `brand` 字段**（其余文本翻译留作 Z1 后续 i18n 工作） |
| `web/src/i18n/*.ts` | `updateHermes`/`updatingHermes` 键名重命名为 `updateZhenguo`/`updatingZhenguo`（**注意**：键名变更需要在 App.tsx 中同步） |
| `web/src/i18n/en.ts:533`（社交分享文案） | `"Just unlocked ... in Hermes Agent ☤"` → `"Just unlocked ... in ZhenGuo ☤"` |
| `web/src/App.tsx:504,723-724` | i18n 键引用同步重命名（如上）|
| `web/package.json` `name` | `"web"` 保持不变（内部包名，无品牌含义）|

**注意**：i18n 16 个文件批改要小心 JSON/TS 语法，建议 Codex 用 `node -e` 或脚本读出修改后写回，避免 sed 破坏引号。

Commit：`feat(z1): rebrand web dashboard hermes -> zhenguo`

### Step 8 — `kanban_specify.py` LLM 可见 prompt

`zhenguo_cli/kanban_specify.py:46`：`"You are the Kanban triage specifier for the Hermes Agent board"` → `"You are the Kanban triage specifier for the ZhenGuo board"`

Commit：`refactor(z1): update LLM-visible agent self-introduction`

### Step 9 — install.sh / systemd / 系统文件

**Dockerfile / docker-compose.yml**：Step 1B 已删，本步不涉及。

**`scripts/install.sh` + `setup-hermes.sh`**：
- 文件 `setup-hermes.sh` → `setup-zhenguo.sh`（`git mv`）
- 文件头注释 "# Hermes Agent Installer" → "# ZhenGuo Installer"
- `HERMES_HOME` 环境变量 export → `ZHENGUO_HOME`（脚本里同时保留对 `HERMES_HOME` 的读取作回退）
- 所有 `~/.hermes/` 路径 → `~/.zhenguo/`
- repo URL `https://github.com/NousResearch/hermes-agent.git` → `https://github.com/<your-org>/zhenguo.git` + 行内注释 `# TODO(Z8): 替换为实际 origin URL`

**systemd unit 模板**（在 `zhenguo_cli/gateway.py` 里）：`Hermes ...` 描述、`hermes` 命令调用、`HERMES_HOME` env 注入 → zhenguo 版（保留 `HERMES_HOME` 注入作为 backward-compat 行）。

Commit：`refactor(z1): rename hermes -> zhenguo in deployment scripts`

### Step 10 — 文档替换

**根目录保留文档**：
- `README.md`、`README.zh-CN.md` — sed 批量替换 `Hermes Agent` → `ZhenGuo`、`hermes-agent` → `zhenguo`；GitHub clone URL 改为占位 `<your-org>/zhenguo`（同 Step 9）
- `AGENTS.md`、`CLAUDE.md` — **只改示例命令**（`hermes` → `zhenguo`），**不动**规则正文里"fork hermes"、"hermes 上游"等历史陈述（注：Step 12 会单独处理 AGENTS.md 的部署口径修正）
- 已有的 Z0 `README.md` banner（fork 标识）保留
- 仓库根的 `BENCHMARKS.md` / `UPSTREAM.md` 内容不动（Z0 产物，里面 hermes 是事实陈述）

**已删除文档**（Step 1C）：`CONTRIBUTING.md`、`SECURITY.md`、`website/`、`.github/` — 本步无需改

**敏感场景**（**不要替换**）：
- 历史 attribution 注释（"originally from hermes-agent"）— 保留
- `@hermes/ink` NPM 包引用 — 保留
- `agentskills.io` / `Nous Research` 类合作伙伴名 — 保留

Commit：`docs(z1): rebrand README from hermes to zhenguo`

### Step 11 — 验收 smoke

**CLI**：
```bash
uv pip install -e .
zhenguo --version                      # 应正常输出
hermes --version 2>&1 | grep -i deprecat   # 应看到 DeprecationWarning
zhenguo --help | head -5                # 顶级 help 文本无 Hermes 字眼
```

**Python 兼容入口**：
```bash
uv run python -c "import warnings; warnings.simplefilter('error', DeprecationWarning); import hermes_cli" \
  2>&1 | grep -i "renamed to" \
  && echo "OK: hermes_cli shim raises DeprecationWarning"
uv run python -c "from zhenguo_cli import main"   # 不报错
```

**数据目录迁移**：在干净 WSL 环境模拟：
```bash
rm -rf ~/.zhenguo
mkdir -p ~/.hermes && echo "test" > ~/.hermes/marker
zhenguo --version
test -f ~/.zhenguo/marker && echo "OK: auto-migrate worked"
```

**Web 构建**：
```bash
cd web && npm run build
grep -r "__HERMES_SESSION_TOKEN__" dist/ && echo "FAIL: 残留旧 token 名" || echo "OK"
grep -r "Hermes Agent" dist/ | grep -v "@hermes/ink" && echo "FAIL: 残留旧品牌" || echo "OK"
```

**Dashboard / Gateway**：
```bash
uv run zhenguo dashboard --port 9120 &      # 不与原 hermes 端口冲突
sleep 5 && curl -s http://127.0.0.1:9120/ | grep -i "ZhenGuo" && echo "OK"
```

**Pytest 回归**：
```bash
uv run pytest -q 2>&1 | tee docs/benchmarks/pytest-z1.log
# 与 Z0 baseline 对比：failed/errors 数量不能新增；新增请记录到 BENCHMARKS.md
```

**已删文件确认**（Step 1B / 1C 落到位）：
```bash
for f in Dockerfile docker-compose.yml .dockerignore docker website CONTRIBUTING.md SECURITY.md .github; do
  test ! -e "$f" && echo "OK: $f gone" || echo "FAIL: $f still exists"
done
```

**Grep 残留**（最终大检查）：
```bash
# 排除：.venv / node_modules / .git / dist / @hermes/ink 包名 / git 历史 attribution
git grep -niE 'hermes' -- \
  ':!.venv' ':!node_modules' ':!docs/benchmarks/pytest-*.log' \
  | grep -viE '@hermes/ink|originally from hermes|fork of hermes|upstream.*hermes|baseline commit.*hermes'
```

期望残留集中在：`hermes_cli/__init__.py` shim、`hermes_constants.py` 兼容 alias、`_zhenguo_env` helper 里 `HERMES_` 字符串、AGENTS.md 里讲历史背景的段落、代码侧 `is_in_docker()` 等 Phase Z1.5 待拆除函数里的 docker 字串。这些是 **预期保留**，Codex 在 BENCHMARKS.md 或新增 `docs/development/phase-z1-notes.md` 里列清单。

Commit：`test(z1): record post-rename benchmarks and grep audit`

### Step 12 — 同步更新 AGENTS.md 与立项大纲

把 Z1 范围扩张（去 Docker + 去对外文档）回写到规则与大纲，避免后续 sync upstream 或开 Z2/Z8 时口径不一致。

**`AGENTS.md` 修改**：
- 第 95 行 "部署目标 = Linux VPS / Docker；本地 WSL 与 prod 环境等价" → "部署目标 = Linux VPS / 裸机；本地 WSL 与 prod 环境等价"
- 第 88 行 `## 开发命令` 段如果有 docker 相关命令，删除（当前查证无，跳过即可）
- 检查"项目范围"段落，确认无 docker / website 残留引用

**`docs/development/zhenguo-立项大纲.md` 修改**：
- §3 路线总图：在 `Z1` 与 `Z2` 之间插入新行 `Z1.5 Docker 代码侧拆除 (2 天)`，工时总估也更新（原 4-6 周不变，Z1.5 仍在余量内）
- §6 Phase Z1 章节末尾追加一段，说明 Z1 实际范围扩张到"去 Docker 安装产物 + 去对外文档（CONTRIBUTING.md / SECURITY.md / website/ / .github/）"
- 新建 §6.5 Phase Z1.5 — 占位章节，列出范围（拆 18 个 Python 文件里的 docker 检测逻辑、`/opt/data` 路径处理、Playwright Docker 适配）；详细计划放到 Z1 完成后另起 `phase-z1.5-plan.md`
- §13 Phase Z8 交付物清单：删除 `Dockerfile 单容器镜像` 与 `docker-compose.yml 示例` 两条；保留 systemd unit / install.sh / nginx 反代 / deploy.md
- §0.4 / §1 / §2 等历史背景段落不动

Commit：`docs(z1): sync AGENTS.md and outline with docker/outward-doc removal`

---

## 关键文件清单

**新建**：
- `hermes_cli/__init__.py`（shim）
- `docs/development/phase-z1-notes.md`（grep 残留清单 + 已知问题）

**改名**（git mv 保历史）：
- `hermes_cli/` → `zhenguo_cli/`
- `setup-hermes.sh` → `setup-zhenguo.sh`

**修改**（关键文件）：
- `pyproject.toml`
- `hermes_constants.py`（加 zhenguo_* 新 API，保留 hermes_* alias）
- `cli.py`（main 早期 hook 加 `_auto_migrate_legacy_home()`）
- `zhenguo_cli/main.py`（argv[0] 检测 + DeprecationWarning）
- `zhenguo_cli/web_server.py`（token / header / 注入脚本）
- `zhenguo_cli/kanban_specify.py:46`
- `zhenguo_cli/gateway.py`（systemd 模板）
- `web/src/lib/api.ts`、`web/src/pages/ChatPage.tsx`、`web/src/components/ChatSidebar.tsx`、`web/src/lib/gatewayClient.ts`、`web/vite.config.ts`、`web/index.html`、`web/src/App.tsx`
- `web/src/i18n/*.ts`（16 个文件）
- `plugins/kanban/dashboard/plugin_api.py:21`
- `scripts/install.sh`
- `README.md`、`README.zh-CN.md`
- `AGENTS.md`（部署口径修正，Step 12）
- `docs/development/zhenguo-立项大纲.md`（路线图加 Z1.5、Z8 交付物去 Docker，Step 12）
- 30+ `agent/`、`acp_adapter/` 文件里 `HERMES_*` env 调用点

**删除**：
- `RELEASE_v0.2.0.md ~ RELEASE_v0.13.0.md`（12 个文件，Step 1）
- `Dockerfile`、`docker-compose.yml`、`.dockerignore`、`docker/` 整目录（Step 1B）
- `CONTRIBUTING.md`、`SECURITY.md`、`website/` 整目录、`.github/` 整目录（Step 1C）

**不动**：
- API 路径 `/api/`、`/v1/`
- Config schema 顶层 key
- `@hermes/ink` NPM 包名
- `state.db` 文件名
- AGENTS.md 里描述 fork 来源的历史叙述
- `hermes_constants.py` 旧 API 的内部实现（仅转调新 API，**不发 DeprecationWarning**——30+ import 点会噪音爆炸）
- 代码侧 `is_in_docker()` 等 Docker 检测函数（→ Phase Z1.5 处理）

---

## 不在 Z1 范围

- **代码侧 Docker 检测逻辑拆除**（~18 个 Python 文件的 `is_in_docker()` / `/opt/data` 路径处理 / Playwright Docker 适配）→ **Phase Z1.5**（Z1 完成后单独规划 `phase-z1.5-plan.md`）
- IM adapter 减法 → Z2
- LLM provider 减法 → Z3
- skill 减法 → Z4
- 响应速度优化 + 埋点 → Z5
- Config schema 改造 + `zhenguo migrate-config` 工具 → Z6
- 创建 / 推送 GitHub origin（仅留占位 URL）→ Z8

---

## 风险与备注

1. **`sys.modules` 包别名 shim 的边界**：`hermes_cli.foo` 作为字符串传入 `importlib.import_module("hermes_cli.foo")` 也能 resolve（已查证 `plugins/memory/__init__.py:204-251` 模式）。Codex 在 Step 11 用 `import warnings; warnings.simplefilter('error', DeprecationWarning)` 校验 shim 工作。
2. **i18n 文件改键名**：`updateHermes` → `updateZhenguo` 是**键名重命名**，所有引用方都要改。Codex 在 `web/src/` 全局 `git grep updateHermes` 后批改。漏掉会运行时报缺 key。
3. **HERMES_* env 变量改造范围**：231 处出现里很多是字符串字面量、文档示例、注释。**核心要改的是 30+ 个 `os.environ.get("HERMES_...")` 实际调用点**，其他出现（注释、文档）跟 Step 10 一起处理。
4. **pyproject.toml 的 `[project.optional-dependencies]` self-reference**：`"hermes-agent[mcp]"` 这种自引依赖项在改 `name` 后必须同步改，否则 `uv sync` 找不到自身。
5. **DB 路径**：`hermes_state.py:34 DEFAULT_DB_PATH = get_hermes_home() / "state.db"` 不动——`get_hermes_home()` 已转调到 `get_zhenguo_home()`，路径自动从 `~/.zhenguo/state.db` 取，迁移后 sqlite 文件已被 copytree 复制过去。
6. **WAL 模式 / sqlite 并发**：与 Z1 改名无关，Z5 处理。
7. **pytest 红用例**：Z0 baseline 已知 145 failed + 18 errors。Z1 验收时与 Z0 数字对比，**不能新增**。如果新增（很可能是 `hermes_cli` import 路径变了导致），先排查。
8. **website/ sed 风险**：本期 website/ 整目录 Step 1C 删除，原 sed 风险消失。
9. **AGENTS.md / CLAUDE.md 改名度量**：这两个文件里 "hermes" 多数是历史背景叙述（"fork hermes 改名为 zhenguo"），**不要全替换**。Codex 只改其中作为命令示例的 `hermes` 字面量（如 `zhenguo dashboard --port 9119`），部署口径修正由 Step 12 单独处理。
10. **`.github/` 删除影响**：Z1 之后仓库没有 CI workflow、没有 PR/Issue 模板、没有 dependabot。私有仓初期可接受；后续需要私有 CI 时新建 `.github/workflows/`，不要 cherry-pick 上游公开版本。
11. **Docker 半态期**：Step 1B 删了安装产物但保留代码侧检测函数。这期间，代码里 `is_in_docker()` 会**返回 False**（没有 `/.dockerenv` 标识），所有 docker-only 分支变为死代码，但**不会引发 runtime 错误**。Phase Z1.5 再清理。

---

## 与 Z0 的衔接

Z0 产物（`UPSTREAM.md`、`BENCHMARKS.md`、`docs/benchmarks/`、`README.md` banner、Z0 commit）尚未合并到 main。**Codex 开工 Z1 前应**：

1. 与用户确认 Z0 分支处理方案（合 main / rebase / 重做）
2. 把当前工作分支基线确定后再 `git checkout -b codex/z1-rename`
3. 在 Z1 第一次 commit 之前 `git log --oneline` 给用户看一眼，确认起点正确

Z1 完成后 BENCHMARKS.md 应追加 `## post-z1` 段（pytest 结果对照 + 后续 Z5 baseline 准备）。
