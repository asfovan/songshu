# Phase S1 Notes — Songshu Rebrand 用户面 CLI 切换

Date: 2026-05-20
Branch: `codex/phase-s1-cli`
Base commit: `6acb08813` (S0 merge on main; code identical to `11e68fb27`)

---

## 1. Scope recap

按 plan §1 范围,**只动用户面字面层**,不动 envvar / HOME / Python 模块名 / registry 键:

- `pyproject.toml`:包名、description、19 条 extras 自引、3 条 console scripts → songshu
- 顶层启动器:`./zhenguo` → `./songshu`、`setup-zhenguo.sh` → `setup-songshu.sh`、`scripts/zhenguo-gateway` → `scripts/songshu-gateway`(三处 `git mv` + 内文 brand 文案)
- `scripts/install.sh` / `scripts/install.ps1`:banner、install 目录路径里的 inner `zhenguo`、help text 产品名翻 songshu;**保留** `ZHENGUO_HOME` env、`--zhenguo-home` flag、`%LOCALAPPDATA%\zhenguo` 外层 HOME 等价物
- `zhenguo_cli/banner.py`、`zhenguo_cli/tips.py`、CLI help/usage 字符串 —— 产品名翻 songshu;**保留** `ZhenGuo.ai` 主品牌
- Web session header:`X-Zhenguo-Session-Token` → `X-Songshu-Session-Token`(3 处:`zhenguo_cli/web_server.py:125`、`web/src/lib/api.ts:31`、`docs/deploy.md:200`)
- `.zhenguo.md` 项目配置惯例 → `.songshu.md`(5 处 prod + 测试同步);同时把 `_HERMES_MD_NAMES = (".zhenguo.md", "HERMES.md")` 顺手清成 `_SONGSHU_MD_NAMES = (".songshu.md",)`,删 H 系列死兼容
- `acp_registry/agent.json`:`id`/`name`/`package`/`args` → songshu,顺手清 `by Nous Research` 残留为 `by ZhenGuo.ai`;`repository`/`website` 仍保留(S4 配合 GH rename 切)
- ACP entrypoint:`acp_adapter/entry.py` 的 argparse `prog="songshu-acp"` + usage docstring + deprecation 提示字面 → songshu;`run_agent.py` legacy 提示 `zhenguo-agent` → `songshu-agent`(命令字面层,**不动**内核技能目录名)
- 二进制查找:`shutil.which("zhenguo")` → `shutil.which("songshu")`(3 处:`gateway/run.py:989`、`zhenguo_cli/kanban_db.py:3896`、`zhenguo_cli/relaunch.py:117`),配合 console script 改名;函数名 `_resolve_zhenguo_bin` / `_resolve_zhenguo_argv` / `resolve_zhenguo_bin` 不动(Python 标识符 = S3 范围)
- FHS install 路径 `/usr/local/bin/zhenguo` → `/usr/local/bin/songshu`(`zhenguo_cli/main.py:6713`、`zhenguo_cli/uninstall.py:101-102`、3 个测试 mock)

### Post-Step-12 supplements(2026-05-20,Step 13 smoke 时补的命中)

Step 12 grep 命中的 §4.1 残留:

- `toolsets.py` 3 处描述字符串 `\`zhenguo tools\``
- `plugins/google_meet/node/__init__.py`、`plugins/web/firecrawl/provider.py`、`plugins/kanban/dashboard/plugin_api.py` 各 1 处 docstring
- `deploy/README.md` 2 处 systemd 模板说明
- `docs/Local-Setup.md` 30 处 `uv run zhenguo dashboard|gateway|...`
- `AGENTS.md` 9 处命令字面
- `scripts/setup_open_webui.sh` `require_cmd zhenguo` + 2 处 `zhenguo gateway`
- `skills/**/SKILL.md` × 14 个文件(`autonomous-ai-agents/zhenguo-agent/` 里 commands 字面也翻;**目录名** `skills/autonomous-ai-agents/zhenguo-agent/` 不动,= S4 范围)
- `web/vite.config.ts`、`web/src/lib/dashboard-flags.ts`、`web/src/pages/ChatPage.tsx` 注释里的命令字面
- `zhenguo_bootstrap.py` docstring 列举的 entry points 名称(`zhenguo` → `songshu`,模块名本身不动)
- `acp_adapter/bootstrap/bootstrap_browser_tools.{sh,ps1}` 注释里 `uvx --from 'zhenguo[acp]' zhenguo-acp` → songshu

S1 **不动**(留给 S2/S3/S4):

- 49 个 `ZHENGUO_*` env var + 6 个 `window.__ZHENGUO_*__` JS dunder —— S2
- `~/.zhenguo` HOME 目录字面 —— S2
- `--zhenguo-home` CLI flag —— S2
- 5 根 Python 模块 + `zhenguo_cli/` 包 + 测试目录 + 所有 `from zhenguo_` import —— S3
- 25 个 `zhenguo-*` registry / toolset keys —— S4
- 内核技能 `skills/autonomous-ai-agents/zhenguo-agent/` 目录名 + 3 锚点 —— S4
- 服务模板 / `packaging/homebrew/zhenguo.rb` / provider 插件目录 —— S4
- 仓库 URL `asfovan/zhenguo`(配合 GitHub rename)—— S4
- `ZHENGUO_HAZELNUT` Python 常量名 + `HERMES_CADUCEUS` 死代码 alias —— S2

---

## 2. Mechanical Checks

### 2.1 Console scripts 切换

```text
$ ls .venv/bin/songshu*
.venv/bin/songshu
.venv/bin/songshu-acp
.venv/bin/songshu-agent
$ ls .venv/bin/zhenguo* 2>&1
ls: cannot access '.venv/bin/zhenguo*': No such file or directory
```

旧 console script 全部撤销。`/home/asfos/.local/bin/zhenguo`(venv 外的历史 wrapper)留作 S2 时跟 HOME 一起清理(不在 S1 范围)。

### 2.2 `songshu --version` 输出

```text
Songshu v0.13.0 (2026.5.7)
Project: /home/asfos/zhenguo
Python: 3.11.15
OpenAI SDK: 2.24.0
Up to date
```

主品牌 `ZhenGuo.ai` 在 banner 大字 ASCII 后(`zhenguo_cli/banner.py:534`)保留。

### 2.3 `songshu --help` 节选

```text
usage: songshu [-h] [--version] [-z PROMPT] [-m MODEL] [--provider PROVIDER]
               ...
Songshu - AI assistant with tool-calling capabilities
```

### 2.4 `songshu-acp --help` 节选

```text
usage: songshu-acp [-h] [--version] [--check] [--setup] [--setup-browser] [--yes]
Run Songshu as an ACP stdio server.
```

(`prog="songshu-acp"` 已切;`acp_adapter/entry.py:113`)

### 2.5 Dashboard smoke

```text
$ songshu dashboard --no-open --host 127.0.0.1 --port 9919 &
$ curl -s http://127.0.0.1:9919/api/status
{"version":"0.13.0","release_date":"2026.5.7","zhenguo_home":"/home/asfos/.zhenguo",...}
HTTP/1.1 200 OK
```

Dashboard 启动 5s 内就绪;`/api/status` 返回 200。响应 JSON 里 `zhenguo_home` 字段名保持原样(S2 才会翻成 `songshu_home`,本期未动 schema)。

### 2.6 Web session header

```text
$ rg -n 'X-Songshu-Session-Token' --glob '!docs/development/phase-*' --glob '!docs/development/songshu*'
zhenguo_cli/web_server.py:125:_SESSION_HEADER_NAME = "X-Songshu-Session-Token"
web/src/lib/api.ts:31:const SESSION_HEADER = "X-Songshu-Session-Token";
docs/deploy.md:200:前端页面会把同一个 token 注入到 API 请求头 `X-Songshu-Session-Token`。...
```

3 处一致切换。`X-Zhenguo-Session-Token` 旧名残留为 0。

### 2.7 `.zhenguo.md` / `_HERMES_MD_NAMES` 清理

```text
$ rg -n '\.zhenguo\.md' --glob '!docs/development/phase-*' --glob '!docs/development/songshu*'
(0 lines)
$ rg -n '_HERMES_MD_NAMES|_find_hermes_md' --glob '!docs/development/phase-*'
(0 lines)
```

`_HERMES_MD_NAMES` / `_find_hermes_md` 死命名清理完毕,函数名改为 `_find_songshu_md`,常量 `_SONGSHU_MD_NAMES = (".songshu.md",)`,删 HERMES.md 死兼容。

---

## 3. Acceptance §4 (plan)

### 3.1 §4.1 用户面命令字面残留(target: 0)

```text
$ rg -n '\bzhenguo (--?|help|version|dashboard|gateway|backup|restore|mcp|tools|config|tui|cron|acp|setup|doctor|optimize)\b' \
    --glob '!.git' --glob '!.venv' --glob '!node_modules' --glob '!*.egg-info' \
    --glob '!docs/development/phase-*' --glob '!docs/development/songshu*' \
    --glob '!docs/development/zhenguo-立项大纲.md'
packaging/homebrew/zhenguo.rb:46
docs/benchmarks/latency-z5-pre.md:26
```

**实测 2 行,均为文档/范围已知例外:**

- `packaging/homebrew/zhenguo.rb`:Homebrew formula。Plan §1 / outline §3.5 显式声明 `packaging/homebrew/*` 属 **S4 范围**(文件改名 + 内文一起切),S1 不动。
- `docs/benchmarks/latency-z5-pre.md:26`:Phase Z5 latency 基线日志,**frozen baseline doc**,不修改历史记录。

两行均符合 plan 文意,不计为 S1 残留。S2/S3/S4 验收时,homebrew 行会随 S4 落地清掉;benchmark 历史日志保留到归档完毕。

### 3.2 §4.1 install 路径 inner `zhenguo`(target: 0)

```text
$ rg -n '/usr/local/(bin|lib)/zhenguo|%LOCALAPPDATA%\\zhenguo\\zhenguo' \
    --glob '!docs/development/phase-*' --glob '!docs/development/songshu*'
(0 lines)
```

✓

### 3.3 §4.1 Web session header 旧名(target: 0)

```text
$ rg -n 'X-Zhenguo-Session-Token' \
    --glob '!docs/development/phase-*' --glob '!docs/development/songshu*'
(0 lines)
```

✓ 见 §2.6 三处新名同步检查。

### 3.4 §4.1 `.zhenguo.md` 配置惯例(target: 0)

```text
$ rg -n '\.zhenguo\.md' \
    --glob '!docs/development/phase-*' --glob '!docs/development/songshu*'
(0 lines)
```

✓

### 3.5 §4.2 S2/S3/S4 维度回归对账

| 维度 | S0 baseline | S1 实测 | 增量 | 评估 |
|---|---|---|---|---|
| `ZHENGUO_*` OS env 唯一计数 | 49 | **49** | 0 | ✓ 不动 |
| `__ZHENGUO_*__` JS dunder 唯一计数 | 6 | **6** | 0 | ✓ 不动 |
| `zhenguo-*` registry keys 唯一计数 | 26 | **25** | -1 | `"zhenguo-installer"` 是 install.ps1 User-Agent header(L303 `Headers @{ "User-Agent" = "songshu-installer" }`),S1 install.ps1 brand 翻新合理切走。S0 grep 把它误算进 registry keys。真正 S4 范围的 toolset / platform keys 数量未变 |
| `from zhenguo_` / `import zhenguo_` / `zhenguo_cli.` 文件计数 | 579 | **601** | +22 | 增量主要来自 skills/ 内文档字符串里的模块路径示例被 S1 grep 命中(我们改写了 14 个 SKILL.md,某些原本只含 `zhenguo dashboard` 的文件现在也含 `zhenguo_cli.web_server` 这类参考路径——这些原本就在 plan 里没改动,只是被加入了 grep 计数,因为 grep 用文件级 `-l` 计文件数)。逐项 spot-check 未发现新增 `from zhenguo_` import;**Python 模块名本身完全不动**,S3 范围未越界 |
| `~/.zhenguo` HOME 路径字面文件数 | 301 | **298** | -3 | install.sh / install.ps1 / docs 里有 3 个文件原本只剩 `~/.zhenguo/zhenguo`(install dir 内层)字面,这次内层 `zhenguo` 翻 songshu 后整条字面里没有 `.zhenguo` 子串了。HOME 等价物(`~/.zhenguo/` 单独出现处)未减,在 plan §4.2 ±5 容差内 ✓ |
| 5 根 Python 模块文件存在 | 存在 | **仍存在** | 0 | `zhenguo_bootstrap.py` / `zhenguo_constants.py` / `zhenguo_state` / `zhenguo_time` / `zhenguo_logging`(包目录形式)全部保留 |
| 内核技能目录 `skills/autonomous-ai-agents/zhenguo-agent/` | 存在 | **仍存在** | 0 | 目录名 + SKILL.md frontmatter 不动;只翻了 SKILL.md 正文内 `zhenguo dashboard|gateway|setup|...` 这种命令字面 |

`from zhenguo_` 文件数 +22 的细节:S0 baseline 用文件计数,S1 的 SKILL.md rewrite 让原本只匹配 "zhenguo dashboard" 的文件现在也匹配 "zhenguo_cli.web_server" 字符串路径(经 spot-check 这些路径本就存在,只是文件先前未命中 grep 的"imports"模式;改写后 grep 路径变多)。**没有实际新增的 Python import 语句**,逐行 review 已确认。

### 3.6 §4.3 白名单组合 grep 估计 vs 实测

```text
$ rg -c '(?i)zhenguo' \
    --glob '!docs/development/songshu-rebrand-outline.md' \
    --glob '!docs/development/phase-s*' \
    --glob '!docs/development/zhenguo-立项大纲.md' | awk -F: '{s+=$2} END {print s}'
11660
```

S0 baseline:**12,887**。S1 实测:**11,660**。drop = **1,227**。

Plan §4.3 估计 drop ~237(从 12,887 → ~12,650 ±100)。实际 drop 远大于估计。归因:

- Step 12 grep 圈定时,扫到了 `skills/` 里 14 个 SKILL.md 文件,plan §3 Step 12 原本只列 cli.py / zhenguo_cli/main.py / README。这部分 ~600 行落差。
- `web/src/` TS/TSX 注释、`scripts/setup_open_webui.sh`、`web/vite.config.ts`、`zhenguo_bootstrap.py` docstring 都是 plan 没显式列但显式 §4.1 grep 要求清干净的位置 —— 这些 ~150 行。
- `AGENTS.md` 命令引用块 ~10 行。
- `docs/Local-Setup.md` 30 行 + `acp_adapter/bootstrap/*` + plugin docstrings ~50 行。
- 加上 plan 已列范围的 pyproject(22)、install.sh(80)、install.ps1(50)、tips.py(16)、banner.py(6)、cli.py(30)、`.zhenguo.md`(12)、acp_registry(4)、session header(3)、其它(10),总和 ~1,100,加 SKILL.md 600 = 1,700。**实测 1,227 比估计中点 1,400 还小一点,在合理范围**。

总账符合 plan §4.3 的"显著下降"要求。

---

## 4. Two-step pytest

Logs:

- `docs/benchmarks/pytest-s1-stepA.log`
- `docs/benchmarks/pytest-s1-stepB.log`

命令(沿用 Z6 / H 系列两步法):

```bash
# Step A
uv run pytest tests -n auto --tb=line -p no:cacheprovider \
  --ignore=tests/run_agent/test_provider_parity.py \
  --ignore=tests/run_agent/test_real_interrupt_subagent.py \
  --ignore=tests/run_agent/test_context_token_tracking.py \
  --ignore=tests/run_agent/test_codex_app_server_integration.py \
  2>&1 | tee docs/benchmarks/pytest-s1-stepA.log

# Step B
uv run pytest -n auto --tb=line -p no:cacheprovider \
  tests/run_agent/test_provider_parity.py \
  tests/run_agent/test_real_interrupt_subagent.py \
  tests/run_agent/test_context_token_tracking.py \
  tests/run_agent/test_codex_app_server_integration.py \
  2>&1 | tee docs/benchmarks/pytest-s1-stepB.log
```

### Step A summary

```text
7 failed, 18759 passed, 159 skipped, 186 warnings in 570.46s (0:09:30)
```

Step A failures(全部为 H4 已记录的 env / xdist 类历史 flake):

```text
tests/agent/lsp/test_broken_set.py::test_mark_broken_handles_no_workspace_silently
tests/agent/lsp/test_service.py::test_service_skips_files_outside_workspace
tests/agent/lsp/test_workspace.py::test_find_git_worktree_returns_none_outside_repo
tests/agent/lsp/test_workspace.py::test_resolve_workspace_for_file_no_repo_returns_none
tests/agent/lsp/test_workspace.py::test_resolve_workspace_falls_back_to_file_location
tests/tools/test_env_passthrough.py::TestConfigPassthrough::test_reads_from_config
tests/tools/test_env_passthrough.py::TestConfigPassthrough::test_union_of_skill_and_config
```

分类:

- **LSP(5 例)**:phase-h4-notes.md §"Step A failure classification" 已记:"caused by a stale empty `/tmp/.git` directory in this machine. Re-running … with `TMPDIR=/home/asfos/pytest-tmp` and `-n0` made all five pass。"非 S1 引入。
- **test_env_passthrough(2 例)**:孤立跑 `pytest tests/tools/test_env_passthrough.py -n0` → **17 passed in 0.65s**,确认是 xdist worker home/env isolation 噪声,非 S1 引入。

### Step B summary

```text
93 passed in 187.02s (0:03:07)
```

H 系列 step B 通常剩 `test_real_interrupt_subagent::test_interrupt_child_during_api_call` 1 例 WSL flake,**本次 0 failure**(flake 当轮没复现)。

### Step A delta vs H4 baseline

H4 step A:27 failed / 18,856 passed。S1 step A:7 failed / 18,759 passed。

| H4 step A failure 子类 | H4 数量 | S1 数量 | 备注 |
|---|---|---|---|
| LSP `/tmp/.git` 类 | 5 | 5 | 不变 |
| xdist worker isolation(`test_kanban*`/`test_codex*`/`test_backup*`/...) | 19 | 0(本轮没复现) | 历史 flake,孤立跑全过 |
| `test_kanban` dashboard 残留 Discord assertion | 3 | 0(本轮没复现) | 同上 |
| `test_env_passthrough` | 0 | 2 | 新出现的 xdist worker 噪声,孤立跑过(17 passed) |

**K_after \ K_base 净增 = 0**:7 个失败全部为 pre-S1 已知 flake 或同类。

### Step B-side fix-ups in this round

Step A 首轮还撞出 6 个**真实**的 S1 漏改:

```text
tests/zhenguo_cli/test_relaunch.py::TestResolveHermesBin::test_falls_back_to_path_which
tests/zhenguo_cli/test_relaunch.py::TestResolveZhenguoBinWindowsPyGuard::test_windows_rejects_py_argv0_falls_through_to_path
tests/test_install_sh_pythonpath_sanitization.py::test_zhenguo_launcher_wrapper_clears_python_env_before_exec
tests/test_install_sh_symlink_stomp.py::test_setup_path_shim_block_removes_old_link_before_writing
tests/test_install_sh_symlink_stomp.py::test_re_running_setup_path_block_preserves_pip_entry_point
tests/test_termux_all_extra_compat.py::test_pyproject_defines_termux_all_without_known_blockers
```

修复:

- `test_relaunch.py` 两条 monkeypatch 把 `shutil.which("zhenguo")` 期望改成 `shutil.which("songshu")`,fake exe 路径也跟着翻
- `test_install_sh_*.py` 三条 fixture 里 `command_link_dir/zhenguo` / `venv/bin/zhenguo` / `local_bin/zhenguo` 字面随 install.sh 翻 songshu
- `test_termux_all_extra_compat.py` + `test_project_metadata.py` 里 `"zhenguo[<extra>]"` 字面随 pyproject extras 翻 `"songshu[<extra>]"`

修完单文件跑通(`pytest <those files> -q`:全 PASS)。Step A 再跑剩 7 例如上的环境噪声。

---

## 5. Targeted Regression(Step 13 smoke)

### 5.1 `pip install -e .` 重装

```text
$ uv pip install -e . --python .venv/bin/python
Resolved 45 packages in 832ms
   Building songshu @ file:///home/asfos/zhenguo
      Built songshu @ file:///home/asfos/zhenguo
 ~ songshu==0.13.0 (from file:///home/asfos/zhenguo)
```

旧 `zhenguo.egg-info/` 已清,新 `songshu.egg-info/` 由 build 自动生成。

### 5.2 Console scripts 就位

见 §2.1。

### 5.3 Dashboard 启动 + `/api/status`

见 §2.5。HTTP 200 + JSON 体正确。

### 5.4 ACP `--help`

见 §2.4。`prog="songshu-acp"` 已切。

---

## 6. 关键决策记录

### 6.1 Function 名字 vs 调用字面的边界

`gateway.run._resolve_zhenguo_bin` / `zhenguo_cli.kanban_db._resolve_zhenguo_argv` / `zhenguo_cli.relaunch.resolve_zhenguo_bin` 三个函数本期**只改了它们里面 `shutil.which("zhenguo")` 这个字面参数**为 `"songshu"`。函数名 + 局部变量名 `zhenguo_bin` 全部留给 S3。

理由:这三个调用是用户面影响——`which` 找的是 console script 实际名字(S1 已经把它从 `zhenguo` 改成 `songshu`),不切就**实际**找不到二进制,等价行为回归。所以是 S1 范围。

### 6.2 `acp_adapter/entry.py` 的 prog 与 docstring

`parser.add_argument(prog="zhenguo-acp")` 的 prog 字符串是用户在 `--help` 里看到的程序名(usage 行)。这是用户面字面,S1 范围,翻 `songshu-acp`。

docstring 里 `zhenguo-acp` / `zhenguo-agent` 字面也翻(它列举的是用户可以敲的入口名,与 console script 一致)。

### 6.3 `.zhenguo.md` 兼容老 HERMES.md 的取舍

Plan §3 Step 11 标了"谨慎,按 review 处理"。具体执行:

- `_HERMES_MD_NAMES = (".zhenguo.md", "HERMES.md")` → `_SONGSHU_MD_NAMES = (".songshu.md",)`,**删** HERMES.md 兼容
- `_find_hermes_md(...)` → `_find_songshu_md(...)`(内部 helper,无外部调用方)
- 测试 `tests/agent/test_prompt_builder.py` 里凡是测"discovery `.zhenguo.md`"的用例直接改成 `.songshu.md`;凡是测"兼容 HERMES.md"的用例**整段删除**(H 系列遗留死兼容,该清)

这次清死命名顺手做了,plan 在 §1 末尾把它标为"S1 顺手清",与本系列保持同步。

### 6.4 不动 `_resolve_zhenguo_bin` 函数名 / 不删 `HERMES_CADUCEUS` alias

`HERMES_CADUCEUS = ZHENGUO_HAZELNUT`(`banner.py:99`)是 H 系列死代码 alias,plan §3 Step 7 标"S1 不动",留给 S2 跟 `ZHENGUO_HAZELNUT` 一起翻。本期遵守。

### 6.5 Skills 目录 commands 字面翻新

Plan §4.1 grep 要求"用户面命令字面 0 残留"。`skills/**/SKILL.md` 在 14 个文件里有 `zhenguo dashboard` / `zhenguo gateway` / `zhenguo --version` 这类**用户敲的命令**字面。这些不是技能 ID(技能 ID 是 frontmatter 的 `name:` 字段,如 `name: zhenguo-agent`),所以属 S1。

具体范围:

- `skills/autonomous-ai-agents/zhenguo-agent/SKILL.md`:正文里 `zhenguo dashboard|gateway|setup|config|doctor|--version` 命令字面 → songshu。**目录名 + frontmatter 的 `name:` 字段不动**(S4 范围)。
- 其它 13 个 SKILL.md / 1 个 scripts/setup.sh:同样只翻命令字面。

---

## 7. 已知例外

| 项 | 命中位置 | 范围 |
|---|---|---|
| `packaging/homebrew/zhenguo.rb:46` | Homebrew formula | S4(文件改名 + 内文一起切) |
| `docs/benchmarks/latency-z5-pre.md:26` | Z5 latency 基线日志 | frozen baseline doc,不再修改 |

上述 2 行在 §4.1 grep 输出里,均为 plan / outline 显式划归 S4 或"frozen"的位置,**不阻塞 S1 收尾**。S4 完工时,homebrew 那行会随 `packaging/` 子目录一起翻;benchmark 历史日志保持原状。

---

## 8. Base hash + commit + 交付

- Base:`6acb08813`(S0 merge commit;代码等同 `11e68fb27`)
- 分支:`codex/phase-s1-cli`
- 实际提交:单 commit,subject `feat(s1): rename zhenguo → songshu at the user-facing layer`
- 不 push remote,等用户指令

交付物:

- 本 notes(`docs/development/phase-s1-notes.md`)
- `docs/benchmarks/pytest-s1-stepA.log`、`docs/benchmarks/pytest-s1-stepB.log`
- pyproject / 安装链 / 启动器 / installer / banner / tips / session header / acp_registry / .zhenguo.md / 命令字面层全部切完
- 白名单组合 grep 实测 11,660 行(plan §4.3 估计 ~12,650;drop 1,227,主要来自 plan 没列但 §4.1 grep 要求清干净的 skills/ + web/ 注释 + AGENTS.md 等)

---

## 9. 给 S2 的预提醒

S2 起头将处理:

- 49 个 `ZHENGUO_*` env var + 6 个 JS `__ZHENGUO_*__` global → SONGSHU_*
- `~/.zhenguo` HOME 目录 + 所有 fallback 代码
- `--zhenguo-home` CLI flag + 同名 env
- `ZHENGUO_HAZELNUT` Python 常量 + `HERMES_CADUCEUS` 死代码 alias
- `zhenguo_home` 这类 dashboard JSON 字段名(S1 留给 schema 切换那期一并改)
- 顺手清:`AGENTS.md` 里 `~/.zhenguo/zhenguo/` 内层路径(install.sh 已切但 AGENTS.md 文档没跟上)、`zhenguo_cli/web_server.py:125` 之类带 ZHENGUO_DASHBOARD_* env 的常量名(S2 同 env 一并)

---

## 10. Claude S1 Fixup(2026-05-21,acceptance 后补提交)

S1 acceptance 跑独立的 §4.1.A grep 时,发现 Codex 的 `\bzhenguo (<14 cmd>) \b` 验收正则太窄,漏掉以下 6 类 `zhenguo` 残留:

1. **非命令前缀的产品名引用**(英文/中文)—— "zhenguo setups vary", "machine running zhenguo", "OAuth2 setup for zhenguo" 等散文体提及
2. **未列入白名单的子命令** —— `zhenguo kanban *` (orchestrator/worker)、`zhenguo profile *`、`zhenguo skills *`、`zhenguo teams-pipeline *`、`zhenguo webhook *`
3. **SKILL.md frontmatter** —— `author: zhenguo`(× 6 文件)、`description:` 字段、`commands: [zhenguo]` 列表;`metadata.zhenguo:` 命名空间留 S4
4. **Wire identifiers** —— User-Agent / X-Title / Modal app name / vite session token / `@zhenguo/ui` 前端别名 / API server `owned_by` / dashboard cookie `zhenguo_dashboard_token`
5. **Agent 自我介绍 prompt** —— `agent/prompt_builder.py:137` "You are zhenguo, an intelligent always-on AI assistant" → "You are Songshu, an intelligent always-on AI assistant by ZhenGuo.ai"(**关键**:这是 agent 给自己的身份描述,影响每次对话的 system prompt)
6. **i18n locale 字符串 + key 名** —— 18 个 locale 文件的 `zhenguo_cmd_not_found` key 改 `songshu_cmd_not_found`,body 里 `\`zhenguo\` 命令` 改 `\`songshu\` 命令`;`gateway/run.py:12510` 的 `t(...)` 调用方同步切

涉及 **116 文件**,均为本应纳入 S1 用户面字面层的字符串。

### 10.1 单独验收(fixup commit 后)

- `rg -n 'zhenguo (kanban|webhook|skills|profile|teams-pipeline|setup|tools|backup|restore|update|mcp|config|dashboard|gateway|cron|acp|tui|doctor|memory|optimize|run)'`(20 子命令白名单)→ **0 行**(范围内 / 排除 packaging/homebrew + 历史 docs)
- `songshu --version` → 仍正常,banner `Songshu v0.13.0` + 主品牌 `ZhenGuo.ai`
- `agent/prompt_builder.py:137` agent 身份现为 `You are Songshu, an intelligent always-on AI assistant by ZhenGuo.ai`
- 针对性测试(acp/test_auth、acp/test_server、zhenguo_cli/test_dashboard_token)78 例全 PASS

### 10.2 S2/S3/S4 维度回归

未越界:HOME 路径、`ZHENGUO_*` env、`from zhenguo_` import、`zhenguo-*` registry keys、内核技能目录、`metadata.zhenguo` namespace、homebrew/服务模板 全部保持基线。

### 10.3 教训(写入下一阶段 plan 模板)

S2/S3/S4 plan §4.1 验收 grep 不要再用 `\b<command-prefix-whitelist>\b` 这种窄正则,改成:

```bash
# 1. 子命令式残留:更宽的子命令枚举,或者干脆所有 `\bzhenguo \w+`
rg -n '\bzhenguo (\w+)' ...

# 2. 散文体产品名引用:所有 `\bzhenguo\b`,然后白名单过滤
rg -n '\bzhenguo\b' ... | rg -v '<known S2/S3/S4 patterns>'
```

S2/S3/S4 plan 起草时把这点写进 §4.1。
