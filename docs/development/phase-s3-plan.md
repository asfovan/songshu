# Phase S3: Python 根模块 + zhenguo_cli/ 包 mass rename

> 日期:2026-05-21
> 状态:**PLAN(待 Codex 执行)**
> 上游:S2 已合入 main(`849295485`),`docs/development/songshu-rebrand-outline.md` §3 S3 段
> 基线 commit:`849295485`(merge: phase s2 …)
> 风险等级:**★★★★★(全系列最高)** — 单 commit 设计,失败即整体 revert

---

## 1. Context / Why

S0–S2 已经把用户面 CLI、env、HOME、JS dunder 全部翻到 `songshu`,但 Python 模块层 — 5 个根 `zhenguo_*.py`、包 `zhenguo_cli/`、MCP server 模块 — **仍叫 `zhenguo_*`**,被 2,917 行 import 和 ~3,700 处运行时 dotted-string lookup 引用。

本阶段把这一层一次性翻完。**单 commit**(`git mv` + 全仓 import 重写 + 字符串重写 + pyproject 同步),便于失败时 `git revert <merge-commit>` 干净退到 S2 终态。

S3 不动的:`zhenguo-*` registry/toolset keys(S4)、`"zhenguo-agent"` 内核技能 slug + 3 处代码锚点(S4)、`@zhenguo/ui` 前端 npm scope(S4)、`packaging/homebrew/zhenguo.rb`(S4)、服务模板(S4)、文档/大纲文件名(S4)、`zhenguoFE`/`zhenguoDoc`/`zhenguoapi` 外部仓库名(白名单)。

`agent/skill_utils.py:296` / `agent/copilot_acp_client.py:53` 等处 `from zhenguo_constants import ...` 当然要改成 `from songshu_constants import ...`(模块 import 层就是 S3);但同文件里出现的字符串 `"zhenguo-agent"` 不动(S4)。

---

## 2. Impact

### 2.1 文件系统改名(`git mv`)

| 旧路径 | 新路径 |
|---|---|
| `zhenguo_bootstrap.py` | `songshu_bootstrap.py` |
| `zhenguo_constants.py` | `songshu_constants.py` |
| `zhenguo_logging.py` | `songshu_logging.py` |
| `zhenguo_state.py` | `songshu_state.py` |
| `zhenguo_time.py` | `songshu_time.py` |
| `zhenguo_cli/`(目录,83 个 .py) | `songshu_cli/` |
| `agent/transports/zhenguo_tools_mcp_server.py` | `agent/transports/songshu_tools_mcp_server.py` |
| `tests/zhenguo_cli/`(180 个 .py) | `tests/songshu_cli/` |
| `tests/zhenguo_state/`(1 个 .py) | `tests/songshu_state/` |
| `tests/test_zhenguo_bootstrap.py` | `tests/test_songshu_bootstrap.py` |
| `tests/test_zhenguo_constants.py` | `tests/test_songshu_constants.py` |
| `tests/test_zhenguo_home_profile_warning.py` | `tests/test_songshu_home_profile_warning.py` |
| `tests/test_zhenguo_logging.py` | `tests/test_songshu_logging.py` |
| `tests/test_zhenguo_state.py` | `tests/test_songshu_state.py` |
| `tests/test_zhenguo_state_wal_fallback.py` | `tests/test_songshu_state_wal_fallback.py` |
| `tests/agent/transports/test_zhenguo_tools_mcp_server.py` | `tests/agent/transports/test_songshu_tools_mcp_server.py` |
| `tests/plugins/model_providers/test_zhenguo_api_profile.py` | `tests/plugins/model_providers/test_songshu_api_profile.py` |
| `tests/zhenguo_cli/test_zhenguo_api_model_api_mode.py` | `tests/songshu_cli/test_songshu_api_model_api_mode.py` |

**Note**:`tests/zhenguo_cli/` 内还嵌一个名字含 `zhenguo` 的 .py(`test_zhenguo_api_model_api_mode.py`),`git mv` 后单独再改一次。

### 2.2 代码层重写

| 类别 | 命中文件 / 行数 | 命中范围 |
|---|---|---|
| `from zhenguo_X import …` / `import zhenguo_X` / `from zhenguo_cli.Y import …` | **511 files / 2,917 lines**(`rg '^\s*(from\|import)\s+zhenguo_' --type py`) | 全仓 .py |
| 字符串 dotted lookup:`"zhenguo_cli.X"` / `"zhenguo_cli/X"` / `'zhenguo_bootstrap'` 等 | **464 files / ~3,720 occurrences**(`rg -c '"zhenguo_cli\b\|zhenguo_cli\.' --type py`) | 全仓 .py,典型在 `monkeypatch.setattr(...)`, `importlib.import_module(...)`, 进程命令行字符串识别(参考 `tests/conftest.py:769-828`) |
| `pyproject.toml` 配置 | 5 行(L191 console script、L196 py-modules、L199 package-data、L204 packages.include、L119-120 注释) | `pyproject.toml` |

### 2.3 S4 边界明确不动

| 留在 S4 处理 | 位置 |
|---|---|
| `"zhenguo-agent"` registry key | `agent/skill_utils.py:28` |
| `"zhenguo-agent"` ACP identity | `agent/copilot_acp_client.py:524` |
| `zhenguo-agent` skill 字符串提示 | `agent/prompt_builder.py:148`, `:1215` |
| `github.com/asfovan/zhenguo` 文档 URL | `agent/prompt_builder.py:149` 等 |
| 其他 25 个 `zhenguo-*` registry/toolset keys | 见 `phase-s0-notes.md` §2.3 + `/tmp/songshu-s0-registry-keys-locations.txt` |
| `@zhenguo/ui` npm scope | `web/package.json`, `web/vite.config.ts` alias |
| `skills/autonomous-ai-agents/zhenguo-agent/` | 整目录 |
| `packaging/homebrew/zhenguo.rb` | 文件名 + 内容 |
| `deploy/zhenguo-*.service.template` | 文件名 + 内容 |
| `plugins/model-providers/zhenguo-api` | 目录名 |
| `docs/development/zhenguo-立项大纲.md` | 文件名 |

### 2.4 不在范围(白名单)

- 主品牌字符串 `ZhenGuo.ai` / `ZhenGuoAI` / `ZhenGuo[A-Z]` / `榛果` / `由 ZhenGuo.ai`
- 外部仓库名 `zhenguoFE` / `zhenguoDoc` / `zhenguoapi` / `zhenguolawyer`
- git 历史 commit message
- `CHANGELOG.md`、`docs/development/phase-{h,z,s}*-{plan,notes}.md`、`songshu-rebrand-outline.md`、`zhenguo-立项大纲.md`
- 历史遗留 H 系列内部标识符(如 `ensure_hermes_home` 函数名、`HERMES_QUIET` 等内部 env)— 不是 S 系列范围,挪给后续 H 系列 cleanup 或留着

---

## 3. Scope

### 3.1 做什么

1. 18 个文件系统改名(`git mv`)
2. 全仓 `from/import zhenguo_*` 重写为 `from/import songshu_*`
3. 全仓字符串 dotted lookup `"zhenguo_cli."` / `'zhenguo_cli/'` / `"zhenguo_bootstrap"` 等重写为 `songshu_cli` / `songshu_bootstrap` …
4. `pyproject.toml`:console script entry / py-modules / package-data / packages.include / 行 119-120 注释路径
5. `tests/conftest.py:769-828` 进程识别字符串里的 `"zhenguo_cli.main gateway"` / `"zhenguo_cli/main.py gateway"` / `"python -m zhenguo_cli.main"` 等
6. `.egg-info/` / `pip install -e .` 由 Codex 在改动后本地 `uv sync` 触发,**不入 commit**(`.gitignore` 已盖)

### 3.2 不做什么

- **registry/toolset key**:任何 `"zhenguo-XXX"` 字面常量(短横线连接的 slug)— **不动**,留 S4
- **`"zhenguo-agent"` 任何形式**(skill key、ACP identity、prompt 字符串)— **不动**,留 S4
- **github URL / 文档 URL**:留 S4 配合 GH repo rename
- **前端**:`@zhenguo/ui`、`web/` 下 npm scope — 留 S4
- **服务模板 / homebrew / deploy/**:文件名 + 内容均不动,留 S4
- **HERMES_* 内部 env / 内部函数名 `ensure_hermes_home` 等**:不在 S 系列范围,**不动**
- **`zhenguo-立项大纲.md`**:文件名不动,内文不动,留 S4

### 3.3 灰区裁决

| 灰区 | 决议 | 理由 |
|---|---|---|
| `from zhenguo_cli.config import ensure_hermes_home` | 只改 `zhenguo_cli.config` → `songshu_cli.config`,**保留** `ensure_hermes_home` 函数名 | S3 是模块路径层,不是函数名层。H 系列遗留 |
| `import zhenguo_state as state` `alias` 写法 | 改 `import songshu_state as state`,alias 名 `state` 不变 | 同上 |
| Logger 名 `"zhenguo_cli"`(在 `logging.getLogger(...)` 里) | **改** → `"songshu_cli"` | logger 名跟随包名,否则日志过滤规则错位 |
| `conftest.py:388` `("tools", "run_agent", "trajectory_compressor", "cron", "zhenguo_cli")` logger 列表 | **改** | 同上 |
| `tests/conftest.py:626` 注释 `tests/zhenguo_cli/` | **改** | 文件路径已改 |
| `pyproject.toml:8` URL `homepage = "https://github.com/asfovan/zhenguo"` | **不动**(若有) | S4 仓库 rename |
| `Songshu config` 里写死的字符串 `"zhenguo_cli"` 作为 daemon profile name | **改**(若有) | 包名跟着翻 |

### 3.4 与 S2 的语义区分

| 层 | S2(已完成) | S3(本阶段) |
|---|---|---|
| `ZHENGUO_HOME` 这种 OS env | 改 `SONGSHU_HOME` | — |
| `_zhenguo_env()` `get_zhenguo_home()` Python 函数名 | 改 `_songshu_env()` `get_songshu_home()`(因为是 S2 ENV 中枢层 helper) | — |
| `zhenguo_constants.py` 文件名 | — | **改** `songshu_constants.py` |
| `from zhenguo_constants import get_songshu_home` | — | **改** `from songshu_constants import get_songshu_home` |
| `zhenguo_cli/web_server.py` 文件路径 | — | **改** `songshu_cli/web_server.py` |
| `import zhenguo_cli.web_server` | — | **改** `import songshu_cli.web_server` |
| `monkeypatch.setattr("zhenguo_cli.web_server.X", ...)` 字符串 | — | **改** `"songshu_cli.web_server.X"` |

---

## 4. Steps

### 4.1 准备(在 `codex/phase-s3-rename` 分支)

```bash
git checkout -b codex/phase-s3-rename
git rev-parse HEAD  # 应为 849295485 或之后的同步 commit
```

### 4.2 Step A — `git mv` 18 项

```bash
# 5 个根模块
git mv zhenguo_bootstrap.py songshu_bootstrap.py
git mv zhenguo_constants.py songshu_constants.py
git mv zhenguo_logging.py   songshu_logging.py
git mv zhenguo_state.py     songshu_state.py
git mv zhenguo_time.py      songshu_time.py

# CLI 包(整目录)
git mv zhenguo_cli songshu_cli

# MCP server
git mv agent/transports/zhenguo_tools_mcp_server.py agent/transports/songshu_tools_mcp_server.py

# tests 顶层 6 + 2 嵌套
git mv tests/test_zhenguo_bootstrap.py              tests/test_songshu_bootstrap.py
git mv tests/test_zhenguo_constants.py              tests/test_songshu_constants.py
git mv tests/test_zhenguo_home_profile_warning.py   tests/test_songshu_home_profile_warning.py
git mv tests/test_zhenguo_logging.py                tests/test_songshu_logging.py
git mv tests/test_zhenguo_state.py                  tests/test_songshu_state.py
git mv tests/test_zhenguo_state_wal_fallback.py     tests/test_songshu_state_wal_fallback.py
git mv tests/agent/transports/test_zhenguo_tools_mcp_server.py \
       tests/agent/transports/test_songshu_tools_mcp_server.py
git mv tests/plugins/model_providers/test_zhenguo_api_profile.py \
       tests/plugins/model_providers/test_songshu_api_profile.py

# tests 子目录
git mv tests/zhenguo_cli   tests/songshu_cli
git mv tests/zhenguo_state tests/songshu_state

# 子目录内残留 zhenguo 文件名
git mv tests/songshu_cli/test_zhenguo_api_model_api_mode.py \
       tests/songshu_cli/test_songshu_api_model_api_mode.py
```

> Codex 执行后立刻 `git status` 确认 18 处 rename 全部以 `R100`(或近似)记录,**不是** `D + A`。如果出现 `D + A`,说明 git 没认到 rename — 该文件可能被 sed 同时改了内容,要先恢复后只 mv 再单独 sed。

### 4.3 Step B — Python `from/import` 全仓重写(2,917 行)

精确正则,**只**改 `from zhenguo_X import` / `import zhenguo_X` 这两种 Python 语法形式,避免误伤字符串。

```bash
# 5 个根模块 + zhenguo_cli + MCP server,逐个 sed
for old in zhenguo_bootstrap zhenguo_constants zhenguo_logging zhenguo_state zhenguo_time zhenguo_cli zhenguo_tools_mcp_server; do
  new=${old//zhenguo/songshu}
  # 用 rg 找文件,grep -l 不够精确(zhenguo_constants 会撞到 zhenguo_constants_xx 这种;实际仓内没有,但仍用边界匹配)
  rg -l --type py "^\s*(from|import)\s+${old}([.\s])" | xargs -r sed -i -E "s/^(\s*)(from|import)(\s+)${old}(\.|\s)/\1\2\3${new}\4/g"
done

# 验证:这两条命令应都为 0
rg '^\s*(from|import)\s+zhenguo_(bootstrap|constants|logging|state|time|cli|tools_mcp_server)\b' --type py | wc -l
rg '^\s*from\s+agent\.transports\.zhenguo_tools_mcp_server\b' --type py | wc -l
```

特殊形式:

```bash
# from agent.transports.zhenguo_tools_mcp_server import X
rg -l --type py 'from\s+agent\.transports\.zhenguo_tools_mcp_server' \
  | xargs -r sed -i 's/from\s\+agent\.transports\.zhenguo_tools_mcp_server/from agent.transports.songshu_tools_mcp_server/g'
```

### 4.4 Step C — 字符串 dotted lookup 重写(~3,720 处)

这一步是 **S3 最容易漏的地方**。`monkeypatch.setattr("zhenguo_cli.X", ...)` 之类的字符串引用 import 不到、不会编译失败,但 pytest 直接挂。

```bash
# 候选模式(用双引号 / 单引号都覆盖)
patterns=(
  'zhenguo_cli\.'      # "zhenguo_cli.X.Y"
  'zhenguo_cli/'       # "zhenguo_cli/main.py" 之类路径
  'zhenguo_cli\b'      # bare module name in 字符串(getLogger 等)
  'zhenguo_bootstrap'  # bare module name
  'zhenguo_constants'
  'zhenguo_logging'
  'zhenguo_state'
  'zhenguo_time'
  'zhenguo_tools_mcp_server'
)

# 用 sed 全仓替换,只对 .py / .toml / .md / .json / .yaml 文件
for p in zhenguo_cli zhenguo_bootstrap zhenguo_constants zhenguo_logging zhenguo_state zhenguo_time zhenguo_tools_mcp_server; do
  new=${p//zhenguo/songshu}
  rg -l --type py --type toml --type md --type json --type yaml \
     --glob '!docs/development/phase-*' \
     --glob '!docs/development/songshu-rebrand-outline.md' \
     --glob '!docs/development/zhenguo-立项大纲.md' \
     --glob '!CHANGELOG.md' \
     "\\b${p}\\b" \
    | xargs -r sed -i "s/\\b${p}\\b/${new}/g"
done
```

> **注意**:`\b` 边界匹配避免误伤 `zhenguo_cli_old` 这种名字(实际不存在,但保险);
> `--glob '!docs/development/phase-*'` 等避免 plan/notes 自指被改写;
> sed -i 在 macOS 与 GNU 上行为不同 — Codex 在 WSL/Linux 上跑,直接 `-i` 即可。

### 4.5 Step D — `pyproject.toml` 精修

```toml
# L191 console script
songshu = "songshu_cli.main:main"

# L196 py-modules
py-modules = ["run_agent", "model_tools", "toolsets", "batch_runner",
              "trajectory_compressor", "toolset_distributions", "cli",
              "songshu_bootstrap", "songshu_constants", "songshu_state",
              "songshu_time", "songshu_logging", "utils"]

# L199 package-data
songshu_cli = ["web_dist/**/*", "tui_dist/**/*", "scripts/install.sh"]

# L204 packages include
include = ["agent", "agent.*", "tools", "tools.*",
           "songshu_cli", "songshu_cli.*",
           "gateway", "gateway.*", "tui_gateway", "tui_gateway.*",
           "cron", "acp_adapter", "acp_adapter.*",
           "plugins", "plugins.*", "providers", "providers.*"]

# L119-120 注释路径
#        - songshu_cli/tools_config.py (un-hide from provider picker)
#        - songshu_cli/web_server.py (re-add to dashboard STT options)
```

Step C 的 sed 应该已经把上面这些自动覆盖了(`zhenguo_cli` → `songshu_cli` 的 `\b` 匹配命中 `.toml`);Codex 仍要 **目视确认** 这 5 行落点正确。

### 4.6 Step E — 关键人工 review 点

执行 sed 后,Codex 必须逐点确认下面这些位置正确:

| 文件 | 检查点 |
|---|---|
| `agent/skill_utils.py:15,296` | `from zhenguo_constants` → `from songshu_constants`;**但** L28 `"zhenguo-agent"` 不动 |
| `agent/copilot_acp_client.py:53` | `from zhenguo_constants import get_subprocess_home` → `songshu_constants`;**但** L524 `"name": "zhenguo-agent"` 不动 |
| `agent/prompt_builder.py:15,1263` | `from zhenguo_constants` / `from zhenguo_cli.config` 改;**但** L148, L149, L1215 字符串里的 `zhenguo-agent` / github URL 不动 |
| `tests/conftest.py:344` | `import zhenguo_cli.plugins as _plugins_mod` → `songshu_cli.plugins` |
| `tests/conftest.py:388` | logger 列表里 `"zhenguo_cli"` → `"songshu_cli"` |
| `tests/conftest.py:769,770,828` | 进程命令行匹配字符串 `"zhenguo_cli.main gateway"` / `"zhenguo_cli/main.py gateway"` / `"python -m zhenguo_cli.main"` 全改 |
| `tests/test_tui_gateway_server.py` | ~14 处 `monkeypatch.setattr("zhenguo_cli.X", ...)` 全改 |
| `pyproject.toml` | 见 §4.5 |

### 4.7 Step F — 重生成虚拟环境 / `.egg-info`

```bash
# .egg-info 不入 commit,但本地必须重建,否则 console script 还指向老入口
rm -rf zhenguo.egg-info songshu.egg-info build dist
uv sync --reinstall  # 或 pip install -e . --force-reinstall
# 验证
which songshu
uv run songshu --version
uv run python -c "import songshu_cli; import songshu_constants; import songshu_bootstrap"
uv run python -c "import zhenguo_cli" 2>&1 | grep -q ImportError && echo "old module gone: OK" || echo "FAIL: zhenguo_cli still importable"
```

### 4.8 Step G — 单 commit

```bash
git add -A
git status --short  # 期望:18 个 R rename + ~511 个 M modified
git commit -m "refactor(s3): rename root zhenguo_*.py + zhenguo_cli/ → songshu_* (mass import rewrite)"
```

> **单 commit 是 S3 的硬约束**。如果 Codex 在 sed 过程中要分步,可以本地 squash 后再 commit,但 push 上来的 commit 必须是 1 个,便于 `git revert <merge-commit>` 干净退回。

---

## 5. Verification

### 5.0 Pre-run 环境清扫(必须先做,S2 实测固化)

S2 跑全量 pytest 时,本机环境污染浪费了大量时间。S3 同样要跑全量,**必须** 先做这些 pre-flight:

```bash
# 1. /tmp/.git 空目录会让 LSP workspace 一类用例误判 /tmp 是 git worktree。
#    只在确认是空目录时删除,不确定就改用干净 TMPDIR。
if find /tmp -maxdepth 1 -name .git -type d -empty -print | grep -q .; then
    rmdir /tmp/.git && echo "rmdir /tmp/.git OK"
fi

# 2. 清掉 S2 终态留下的 .pyc / __pycache__,避免 import 老模块名的缓存命中
find . -name __pycache__ -type d -prune -exec rm -rf {} + 2>/dev/null
find . -name '*.pyc' -delete 2>/dev/null

# 3. 老的 egg-info / build / dist 一并清,否则 console script 指向旧入口
rm -rf zhenguo.egg-info songshu.egg-info build dist *.egg-info

# 4. uv sync --reinstall 重建虚拟环境(Step F 会再跑一次,这里先做为基线)
uv sync --reinstall
```

> **注**:不要用 `pwsh`(WSL 没装,S2 实测已确认);PowerShell 静态检查在 phase notes 里明确写 skipped/unavailable,不要静默当作通过。

### 5.1 Static grep(必须全 0,Codex 自跑后写进 notes)

```bash
# A. 模块文件名:旧名应不再存在
ls zhenguo_*.py 2>/dev/null | wc -l                          # 期望 0
ls zhenguo_cli 2>/dev/null | wc -l                            # 期望 0
ls agent/transports/zhenguo_*.py 2>/dev/null | wc -l         # 期望 0
ls tests/zhenguo_cli tests/zhenguo_state 2>/dev/null | wc -l # 期望 0
ls tests/test_zhenguo_*.py 2>/dev/null | wc -l               # 期望 0

# B. Python import 残留
rg '^\s*(from|import)\s+zhenguo_(bootstrap|constants|logging|state|time|cli|tools_mcp_server)\b' --type py | wc -l  # 期望 0
rg '^\s*from\s+agent\.transports\.zhenguo_tools_mcp_server\b' --type py | wc -l  # 期望 0

# C. 字符串 dotted lookup 残留
rg '"zhenguo_(cli|bootstrap|constants|logging|state|time|tools_mcp_server)\b' --type py | wc -l   # 期望 0
rg "'zhenguo_(cli|bootstrap|constants|logging|state|time|tools_mcp_server)\b" --type py | wc -l   # 期望 0
rg 'zhenguo_cli/' --type py | wc -l   # 期望 0(除 phase 文档外)

# D. pyproject.toml 残留
rg 'zhenguo_(cli|bootstrap|constants|logging|state|time|tools_mcp_server)' pyproject.toml | wc -l  # 期望 0
```

### 5.2 S4 边界保持(必须保留,Codex 验证)

```bash
# E. "zhenguo-agent" skill key 应保留
rg '"zhenguo-agent"' --type py | wc -l   # 期望 >= 2(skill_utils.py + copilot_acp_client.py + prompt_builder strings)

# F. 25 个 zhenguo-* registry keys 应保留
rg '"zhenguo-(acp|agent|api|cli|dashboard|gateway|mcp|tools|update|webhook|wecom)' --type py --type toml --type json | wc -l   # 期望 25

# G. @zhenguo/ui npm scope 应保留
rg '@zhenguo/ui' web/ | wc -l   # 期望 >= 1

# H. skills/autonomous-ai-agents/zhenguo-agent/ 应仍在
ls -d skills/autonomous-ai-agents/zhenguo-agent | wc -l   # 期望 1

# I. packaging/homebrew/zhenguo.rb 应仍在
ls packaging/homebrew/zhenguo.rb | wc -l   # 期望 1

# J. plugins/model-providers/zhenguo-api/ 应仍在
ls -d plugins/model-providers/zhenguo-api | wc -l   # 期望 1
```

### 5.3 Smoke(关键命令)

```bash
# 1. 包导入
uv run python -c "import songshu_cli; import songshu_constants; import songshu_bootstrap; import songshu_logging; import songshu_state; import songshu_time; print('ok')"

# 2. 旧包应不可导入
uv run python -c "import zhenguo_cli" 2>&1 | grep -q "No module" && echo "PASS: zhenguo_cli gone" || echo "FAIL"
uv run python -c "import zhenguo_constants" 2>&1 | grep -q "No module" && echo "PASS: zhenguo_constants gone" || echo "FAIL"

# 3. console script
uv run songshu --version
uv run songshu-agent --help
uv run songshu-acp --help

# 4. dashboard daemon 起停
SONGSHU_HOME=/tmp/songshu-s3-smoke uv run songshu dashboard --no-browser --port 0 &
DPID=$!
sleep 5
kill $DPID

# 5. compileall
uv run python -m compileall -q songshu_constants.py songshu_cli agent tools gateway plugins cron acp_adapter

# 6. install.sh syntax
bash -n scripts/install.sh

# 7. Web build 独立 gate(S2 实测:大面 rename 后必跑)
#    本期 S3 不动 @zhenguo/ui,但 Vite resolver / Python web_dist 路径都依赖
#    songshu_cli/web_dist/,所以 build 是收尾验证。
(cd web && npm run build)
```

### 5.4 两步 Pytest

#### Step A — base commit(S2 终态)— **推荐直接复用 S2 Step B**

S2 验收 Step B `docs/benchmarks/pytest-s2-stepB.log` 已给出 `18,859 passed, 0 failed, 159 skipped`,这就是 S3 的 K_base。Codex **默认复用**,不再单独跑一次基线,省 24 分钟。

> 仅在以下情况重跑:base commit 不是 `849295485`(S2 merge);或本机环境改了(uv 版本、Python 版本、关键依赖升级);或 §5.0 pre-flight 提示有重大污染。

#### Step B1 — Targeted subset 先跑(S2 实测:**先靶向再全量**)

S2 教训:24 分钟全量等不起,先用 S3 高危子集快速暴露机械漏改,把它们清绿再跑全量。

```bash
# B1.1 — songshu_cli 包自身(原 tests/zhenguo_cli/ → tests/songshu_cli/,180 文件)
uv run pytest tests/songshu_cli -x --maxfail=5 -q 2>&1 | tail -40

# B1.2 — 5 个根模块的顶层单测
uv run pytest tests/test_songshu_bootstrap.py tests/test_songshu_constants.py \
  tests/test_songshu_logging.py tests/test_songshu_state.py \
  tests/test_songshu_state_wal_fallback.py tests/test_songshu_home_profile_warning.py \
  -x --maxfail=5 -q 2>&1 | tail -40

# B1.3 — MCP server 模块
uv run pytest tests/agent/transports/test_songshu_tools_mcp_server.py -x -q 2>&1 | tail -40

# B1.4 — Provider 插件(@songshu_api_profile,涉及 zhenguo-api 字符串字面 + S3 模块路径)
uv run pytest tests/plugins/model_providers/test_songshu_api_profile.py -x -q 2>&1 | tail -40

# B1.5 — TUI gateway server(conftest.py + monkeypatch 字符串重写的高密度区)
uv run pytest tests/test_tui_gateway_server.py -x -q 2>&1 | tail -40

# B1.6 — Dashboard token + web_server(__SONGSHU_*__ dunder + session token 路径)
uv run pytest tests/songshu_cli/test_dashboard_token.py -x -q 2>&1 | tail -40
```

任一子集挂了就立刻 fix(典型原因:`monkeypatch.setattr("zhenguo_cli.X", ...)` 字符串没翻 / logger 名 `"zhenguo_cli"` 没翻 / `conftest.py:769-828` 进程命令行匹配字符串没翻),改完单独再跑一次该子集确认绿,**再** 进 Step B2 全量。

#### Step B2 — 全量 pytest

```bash
git checkout codex/phase-s3-rename

# 后台跑全量,日志写文件(注意:*.log 在 .gitignore 里,不会污染 commit)
uv run pytest --maxfail=0 -q -p no:cacheprovider > docs/benchmarks/pytest-s3-stepB.log 2>&1 &
PYTEST_PID=$!

# 在另一个终端 / 隔几分钟看进度:
tail -n 20 docs/benchmarks/pytest-s3-stepB.log
stat -c '%s %y' docs/benchmarks/pytest-s3-stepB.log   # 日志还在增长 → worker 还活着
ps -p $PYTEST_PID -o pid,stat,etime,cmd               # pytest 主进程是否还在

# 等待
wait $PYTEST_PID
echo "pytest exit code: $?"

grep -E '^(FAILED|ERROR)' docs/benchmarks/pytest-s3-stepB.log > /tmp/s3-K_after.txt
```

> **末尾 96–99% 慢 / 看似卡住 ≠ 失败**(S2 实测):常见噪声 —
> - `localhost:1234/v1` connection timeout / OpenAI client retry
> - `ValueError: I/O operation on closed file` 来自 logging 流
> - LSP 子进程清理
>
> 看到这类日志 **不要中断**,先用上面的 `tail` / `stat` / `ps` 三联确认 worker 还活着、日志仍在增长。最终以 pytest 的 exit code 和 summary 行(`X passed, Y failed, Z skipped`)为准。

#### Delta

```bash
# K_base 取 S2 Step B(默认)或本期 Step A
# S2 Step B 的 K_base 集合是空集(0 failed),所以 K_after 应该也为 0
sort -u /tmp/s3-K_after.txt
# 期望:空文件
```

如果 K_after 非空,逐条分类:
- **机械 rename 漏改**(典型:某处字符串 dotted lookup 漏改 / pyproject.toml 漏改 / `conftest.py` 进程命令行字符串漏改):补 sed → 在 S3 分支上 `git commit --amend`(因为 S3 是硬单 commit 约束,**绝不** 拆 commit)。`amend` 前先 `git diff HEAD` 确认改动只是 mass rename 范围,没有把 S4 边界拖进来。
- **真回归**:停下,人工 review,决定继续修还是 `git reset --hard 849295485` 整体重做。

#### Pytest 全量耗时预算

| 阶段 | S2 实测 | S3 预算 |
|---|---|---|
| Step A 基线复用 | — | 0 min(复用 S2 Step B) |
| Step B1 targeted | — | 5–10 min(6 个子集顺序跑) |
| Step B2 全量 | ~24 min | ~24 min(±5) |
| Delta 分类 + fix | — | 0–60 min(看漏改密度) |

如果 Step B2 跑到 60 分钟还没退出,先用 `tail/stat/ps` 确认状态;**确认死锁** 才能 kill。kill 后 attach 一个 `py-spy dump --pid $PYTEST_PID` 或 `pyflame` 抓栈,**不要** 直接重跑。

---

## 6. Risk + Mitigation

### 6.1 风险源

| 风险 | 后果 | 缓解 |
|---|---|---|
| Python import 漏改 | ImportError 大范围爆炸,pytest 起不来 | 单 commit + 全量 pytest 二步法兜底,出问题立刻 `git revert` |
| 字符串 dotted lookup 漏改 | mock / monkeypatch / importlib 局部失败,pytest **部分**挂 | Step C 用大范围 sed + Step E 关键点人工 review |
| sed 误伤(白名单内容被改) | 文档 / phase notes 自指被翻 | `--glob '!docs/development/phase-*'` 等 exclude |
| `git mv` 没认到 rename(变成 D+A) | git log 失去文件历史追溯 | sed **晚于** mv;mv 之后立刻 status 确认 R 标记 |
| `.egg-info` 没重建,console script 仍指老入口 | `songshu` 命令找不到 / 找错 | Step F 强制 `rm + uv sync --reinstall` |
| Always-on 技能 skill key `"zhenguo-agent"` 被 sed 误伤(变 `"songshu-agent"`) | S4 范围被提前破坏,内核技能 load 失败 | 关键边界:`\bzhenguo_(cli\|bootstrap\|...)` 用下划线锚定,**不能** 匹配短横线 `zhenguo-agent` |
| 全量 pytest 看似卡死(96-99% 慢段 + localhost timeout 噪声) | Codex 误判失败,直接 kill / 重跑,浪费 24 min | §5.4 Step B2 的三联监控(`tail` / `stat` / `ps`);只看 exit code 和 summary 行 |
| 字符串 dotted lookup 漏改导致 monkeypatch 静默挂 | targeted 子集 + 全量都可能不暴露(只命中某一条用例) | §5.4 Step B1 先把 `test_tui_gateway_server.py` / `test_dashboard_token.py` / conftest 密集区 targeted 清掉 |
| `/tmp/.git` LSP workspace 污染(S2 实测命中) | 全量 pytest 失败 ≥ 1 用例,但与 S3 改动无关 | §5.0 pre-flight 强制清扫 |

### 6.2 Revert 协议

```bash
# 失败 → 退回 S2 终态
git checkout main
git revert -m 1 <s3-merge-commit>
# 或者 merge 前发现问题
git checkout codex/phase-s3-rename
git reset --hard 849295485   # S2 终态
```

### 6.3 单 commit 设计

S3 是全系列唯一**严格**单 commit 阶段。不允许:
- 拆 commit(模块 mv 一个 commit + import 重写另一个 commit)
- amend 之前的 commit
- merge 时用 squash(必须 `--no-ff` 但 source branch 也只能有 1 个 commit)

理由:S3 跨 511 文件,如果拆 commit,中间任一 commit 不可独立编译/运行,bisect 失效;revert 也变成多步。

---

## 7. Test Plan(两步 pytest)

见 §5.4。关键交付:
- `docs/benchmarks/pytest-s3-stepA.log`(或注明复用 S2 Step B)
- `docs/benchmarks/pytest-s3-stepB.log`
- 新失败 = ∅ 的对账证明(`comm -23` 输出)

---

## 8. Commit / Merge Notes

### 8.1 commit message 模板

```
refactor(s3): rename root zhenguo_*.py + zhenguo_cli/ → songshu_* (mass import rewrite)

- 5 个根模块:zhenguo_{bootstrap,constants,logging,state,time}.py → songshu_*
- 包:zhenguo_cli/ → songshu_cli/(83 个 .py)
- MCP server:agent/transports/zhenguo_tools_mcp_server.py → songshu_*
- 测试:tests/zhenguo_cli/ → tests/songshu_cli/(180 个 .py)、
        tests/zhenguo_state/ → tests/songshu_state/、
        tests/test_zhenguo_*.py × 6 → test_songshu_*.py、
        嵌套测试 2 处同步
- 全仓 from/import zhenguo_* 重写为 songshu_*(~2,917 行)
- 字符串 dotted lookup "zhenguo_cli." / "zhenguo_bootstrap" 等重写
- pyproject.toml:console script / py-modules / package-data / packages
- .egg-info 由 uv sync 重生成,不入 commit

S4 边界保持:zhenguo-* registry keys / "zhenguo-agent" skill /
@zhenguo/ui / skills/autonomous-ai-agents/zhenguo-agent/ /
packaging/homebrew/zhenguo.rb / deploy templates / 文档/大纲文件名
全部保留,留给 S4。

H 系列遗留(HERMES_* 内部 env、ensure_hermes_home 函数名等)不在 S
系列范围,保留。
```

### 8.2 merge 风格

```bash
git checkout main
git merge --no-ff codex/phase-s3-rename -m "merge: phase s3 Python module mass rename → songshu_*"
git branch -d codex/phase-s3-rename
```

`--no-ff` 保留 phase 边界,后续若需要回退,`git revert <merge-commit>` 一步到位。

### 8.3 用户审核触发

S3 提交后 **必须** 等 Claude 跑 §5 acceptance 全套通过 + 用户确认,**才** merge。

---

## 9. 给 Codex 的备注

1. **不要试图扫全仓 `zhenguo`**。S3 是 Python 模块层,只看下划线形式 `zhenguo_X` 和点路径 `zhenguo_X.Y`。短横线形式 `zhenguo-agent` / `zhenguo-cli` 等是 S4。
2. **`tests/conftest.py` 是最高风险文件**。L344, L388, L626, L769-828, L1263 都要点检。
3. **`sed -i` 在 sed 之间用 `\b` 边界匹配**,不要用 `g` 全替换没有边界的 token,避免把 `zhenguo_cli_legacy` 这种名字误伤(虽实际不存在)。
4. **WSL 环境注意**:`uv sync --reinstall` 可能要 1–3 分钟,跑前清掉 `~/.cache/uv` 也无妨。
5. **Step C sed 之后立刻跑一次 `python -c "import songshu_cli"`**,如果连这一行都失败,说明 `__init__.py` 内部有 self-import 没改干净,先修这个再继续。
6. **不要碰** `agent/prompt_builder.py:148` / `:149` / `:1215` 的字符串内容,它们是 S4 范围;只动 L15 / L1263 的 import 行。
7. 如果 `git status` 显示 `D + A`(而非 `R`)某个文件,先 `git checkout HEAD -- <file>` 复位,**只** `git mv`,**之后** 再 sed 改内容,这样 git 才会记录 rename。
8. **不要先跑全量** pytest 验证 — 严格按 §5.4 顺序:`5.0 pre-flight → 5.1 grep → 5.2 边界 → 5.3 smoke → 5.4 Step B1 targeted → 5.4 Step B2 全量`。一次跑全量发现 5 处漏改就要等 5 × 24 min;先 targeted 子集 5–10 min 把高密度区清绿,再全量一次跑过。
9. **24 min 慢段不等于失败**(S2 实测固化教训):全量 pytest 在 96–99% 阶段会出现 `localhost:1234` connection timeout / `ValueError: I/O operation on closed file` / OpenAI retry 等噪声日志,这些 **不是** pytest failure。三联确认状态:`tail -n 20 <log>` / `stat -c '%s %y' <log>` / `ps -p <pid>`,日志仍在增长 + 进程仍活 → 等。
10. **必跑 S4 边界对账**(S2 实测教训):机械替换非常容易跨边界。S3 完工后 **必须** 跑 §5.2 的 J 项全套,任一不通过都 revert。
11. **pwsh / 浏览器 / 外部服务等本机缺失项**:phase notes 明确写 "skipped: pwsh unavailable in WSL" 之类,**不要静默当作通过**。
12. **测试日志 `*.log` 默认 .gitignore**:`docs/benchmarks/pytest-s3-step*.log` 不会进 commit。Codex 在 notes 里贴 **关键摘要**(`X passed, Y failed, Z skipped, T seconds`),不要假设日志文件本身能被后续阶段 review 到。
13. **不要碰** `agent/prompt_builder.py:148` / `:149` / `:1215` 的字符串内容,它们是 S4 范围;只动 L15 / L1263 的 import 行。(注 7 重复强调)

---

## 10. Acceptance 责任划分

| 步骤 | 谁 |
|---|---|
| §5.0 pre-flight 环境清扫 | Codex(必做,在 notes 里贴清扫前后输出) |
| 18 处 `git mv` | Codex |
| sed 批量重写 + pyproject 精修 | Codex |
| §5.1 § 5.2 grep 验收数据 | Codex(写进 notes)+ Claude(独立复跑) |
| §5.3 smoke(含 web build) | Codex 跑一遍,Claude 复跑 |
| §5.4 Step B1 targeted | Codex(必做,先于 Step B2) |
| §5.4 Step B2 全量 + 三联监控 | Codex 跑 + 报 delta(在 notes 里贴 summary 行) |
| K_after \ K_base 分类 | Codex 初分类,Claude 终审 |
| Merge / revert 决定 | 用户 |

---

## 11. S2 实测教训汇总(对 S3 的影响)

本节固化 outline §3 S2 段 "S2 实测补充" + §5.3.1 "全量 pytest 防坑清单" 对 S3 的具体落地。Codex **执行前必读**。

### 11.1 环境污染先清(已落 §5.0)

S2 时本机 `/tmp/.git` 空 git marker 让 LSP workspace 测试误判 `/tmp` 是 git worktree,浪费了排查时间。S3 在 §5.0 强制 pre-flight 清扫 `/tmp/.git` + `__pycache__` + `egg-info` + `uv sync --reinstall`。

### 11.2 先靶向再全量(已落 §5.4 Step B1)

S2 全量 pytest 跑了 24 min,如果 S3 一次跑出 5 处机械漏改就是 2 小时无效迭代。§5.4 Step B1 列出 6 个高危子集(5–10 min),把字符串 dotted lookup / conftest / monkeypatch 高密度区先清绿,再跑全量一次过。

### 11.3 末尾慢段不等于失败(已落 §5.4 Step B2)

S2 实测:Step A 在 98% 附近被人工误终止,后续才确认那不是死锁。S3 在 §5.4 Step B2 + §9 备注 #9 反复强调三联监控(`tail/stat/ps`)+ "只看 exit code 和 summary 行",`localhost:1234` timeout / `ValueError: I/O operation on closed file` / OpenAI retry 这些是噪声,不要中断。

### 11.4 S4 边界必须对账(已落 §5.2)

S2 教训:机械替换非常容易跨阶段边界。S3 改 `zhenguo_X` 时,`zhenguo-X`(短横线)绝对不能动 — §5.2 列了 6 个 S4 边界 grep,任一不通过都 revert。

### 11.5 Web build 是独立 gate(已落 §5.3 smoke #7)

S2 实测:即使本期 S3 不动 `@zhenguo/ui`,Vite resolver / Python `web_dist/` 路径都跟 `songshu_cli/` 联动。`(cd web && npm run build)` 在 S3 smoke 必跑。

### 11.6 本机缺失项明确记录(已落 §9 备注 #11)

S2 notes §2.4 里写了 "PowerShell static check was skipped because pwsh is not installed in this WSL environment" — 这是 **正确的态度**。S3 遇到类似情况(浏览器 e2e、外部服务依赖等)同样在 notes 里明确写 skipped 原因,不要静默当作通过。

### 11.7 测试日志不会自动入 commit(已落 §9 备注 #12)

`.gitignore` 排除了 `*.log`,`docs/benchmarks/pytest-s3-step*.log` 是 Codex 本地工作产物。phase notes 里 **必须** 贴关键摘要(summary 行 + 耗时 + 任何 FAILED 用例名),不要假设日志文件可被后续 review。
