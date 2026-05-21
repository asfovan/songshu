# Phase S2 Notes — Songshu ENV / HOME BREAKING 切换

Date: 2026-05-21
Branch: `codex/phase-s2-env-home`
Base commit: `708f87770` (`docs(s2): plan phase s2 env + HOME rename + mark s1 merged`)

---

## 1. Scope recap

按 `phase-s2-plan.md` 范围,本期切换用户运行时环境层:

- `ZHENGUO_*` OS env 字面全部切为 `SONGSHU_*`,不保留旧 env fallback。
- `window.__ZHENGUO_*__` dashboard dunder global 全部切为 `window.__SONGSHU_*__`。
- 默认 HOME 从 `~/.zhenguo` 切为 `~/.songshu`,CLI flag 从 `--zhenguo-home` 切为 `--songshu-home`。
- `zhenguo_constants.py` ENV 中枢改为 `_songshu_env()` / `get_songshu_home()` / `display_songshu_home()`;删除 `sync_zhenguo_env_aliases()` 和 HERMES fallback mirror。
- Banner 常量 `ZHENGUO_HAZELNUT` 改为 `SONGSHU_BANNER`,删除 `HERMES_CADUCEUS` alias。
- `scripts/install.sh` / `scripts/install.ps1` 默认数据目录切到 `.songshu`,安装目录切到 `$SONGSHU_HOME/songshu` / `%LOCALAPPDATA%\songshu\songshu`。
- `docs/deploy.md` 顶部新增 S2 BREAKING 迁移提示。

S3/S4 边界保持不动:根 `zhenguo_*.py` 模块、`zhenguo_cli/` 包名、`agent/transports/zhenguo_tools_mcp_server.py`、`zhenguo-*` registry/toolset keys、`@zhenguo/ui` 前端包名、`skills/autonomous-ai-agents/zhenguo-agent/` 目录名仍保留。

---

## 2. Validation

### 2.1 Pytest

Step A baseline:

- 命令:`uv run pytest --maxfail=0 -q -p no:cacheprovider > docs/benchmarks/pytest-s2-stepA.log 2>&1`
- 结果:未完成;尾部在 98% 附近出现 localhost `1234` timeout / logging-on-closed-file 噪声后被人工终止。日志保留为 `docs/benchmarks/pytest-s2-stepA.log`。

Step B after S2:

```text
18859 passed, 159 skipped, 186 warnings in 1478.02s (0:24:38)
```

日志:`docs/benchmarks/pytest-s2-stepB.log`

中间修复记录:

- 清理本机空目录 `/tmp/.git`,避免 LSP workspace 测试把 `/tmp` 误判为 git worktree。
- 保持 S4 keys:恢复/保留 `zhenguo_tools_mcp_server.py`, `zhenguo-tools`, `zhenguo-mcp`。
- 保持 S4 frontend package:保留 `@zhenguo/ui`,并在 `web/vite.config.ts` 增加 alias 让 build 通过。
- API incomplete extras / provider User-Agent 断言同步到 `songshu`。

### 2.2 Static grep

```text
ZHENGUO_* unique count: 0
__ZHENGUO_*__ unique count: 0
~/.zhenguo HOME literal count: 0
--zhenguo-home: 0 lines
HERMES_ in zhenguo_constants.py: 0 lines
ZHENGUO_HAZELNUT / SONGSHU_HAZELNUT / HERMES_CADUCEUS: 0 lines
old helper names (_zhenguo_env/get_zhenguo_home/display_zhenguo_home/sync_*): 0 lines
```

Plan §4.1 G 的宽 `\bzhenguo\b` grep 在当前 whitelist 下仍会报非 S2 范围残留,主要是 S3/S4 名称、历史 lowercase wire/key/doc 字面、技能 metadata、Homebrew/optional package 文案等;本期未把它作为 env/HOME/flag/dunder gate。S2 硬目标 A-F 均为 0。

### 2.3 S3/S4 boundary check

用同一套命令对比 base commit `708f87770` 和当前工作区:

```text
Python import/module reference file count: 590 -> 590
quoted zhenguo-* registry/toolset unique count: 25 -> 25
root zhenguo_*.py files: 5
zhenguo_cli/: present
skills/autonomous-ai-agents/zhenguo-agent/: present
```

### 2.4 Smokes

```text
uv run python -m compileall -q zhenguo_constants.py zhenguo_cli cli.py agent tools gateway plugins cron acp_adapter
passed

bash -n scripts/install.sh
passed

uv run songshu --version
Songshu v0.13.0 (2026.5.7)
Project: /home/asfos/zhenguo
Python: 3.11.15
OpenAI SDK: 2.24.0
Up to date

SONGSHU_HOME=/tmp/test-songshu-s2 get_songshu_home()
/tmp/test-songshu-s2

HOME=$(mktemp -d) get_songshu_home()
<tmp>/.songshu

ZHENGUO_HOME=/tmp/oldfoo HOME=$(mktemp -d) get_songshu_home()
<tmp>/.songshu

(cd web && npm run build)
passed
```

PowerShell static check was skipped because `pwsh` is not installed in this WSL environment (`command -v pwsh` returned no path).

---

## 3. Notes for S3/S4

- `@zhenguo/ui` is intentionally still present. The Vite alias maps it to the local design system package; renaming the npm scope belongs to S4.
- `zhenguo-tools`, `zhenguo-mcp`, and `agent/transports/zhenguo_tools_mcp_server.py` are intentionally still present. Registry/tool/module names belong to S4/S3.
- `zhenguo_cli/` and root `zhenguo_*.py` modules still exist. Module/package rename belongs to S3.
- Some lowercase `zhenguo` and broader `HERMES_*` internal envs remain outside this S2 acceptance surface. This S2 pass removes the `ZHENGUO_*` public env layer, the HOME path/flag layer, JS dunders, and the HERMES compatibility shim in `zhenguo_constants.py`.
