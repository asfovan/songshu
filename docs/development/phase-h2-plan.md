# Phase H2 — `HERMES_HOME` / `~/.hermes/` Fallback 清理

> 起草日：2026-05-17
> 上一阶段：H1 已 merge（`ad20995e0`），用户面 CLI 入口已无 hermes
> 本阶段目标：删除 `HERMES_HOME` / `HERMES_HOME_MODE` 环境变量与 `~/.hermes/` 数据目录的所有兼容回退，使 `ZHENGUO_HOME` / `ZHENGUO_HOME_MODE` 与 `~/.zhenguo/` 成为唯一来源
> 风险：中
> 工时预估：1-2 天
> 关联文档：`docs/development/phase-h-plan.md` §3 Phase H2、`docs/development/zhenguo-立项大纲.md` §11

---

## 1. 立项动因

H1 完成后，仓库内 hermes 字眼仍主要分布在三类边界面：

1. `HERMES_HOME` / `HERMES_HOME_MODE` 环境变量被当作 `ZHENGUO_*` 的 fallback 读取（336 个文件命中，含 prod / tests / scripts，剔除 docs / source / optional-skills 后核心代码约 80 个）
2. `~/.hermes/` 数据目录路径字符串散布在 prod 代码（agent / gateway / cron / tools / plugins / zhenguo_cli）和测试用例中（约 200 个文件）
3. `install.ps1` 的 `$HermesHome` 参数（40 个引用）与 `install.sh` 的 fallback 链各占一处入口

这些 fallback 让用户依然可以在 `.bashrc` 里 `export HERMES_HOME=...` 或者把数据放在 `~/.hermes/`，仓库内部就被迫保留两套命名。立项大纲已明确：zhenguo 无 hermes 老用户存量，无需保留这层兼容；H2 一次性把 fallback 删干净。

H2 不动 H3 范围内的根 `hermes_*.py` 模块文件名（但要改这些模块**内部**的 `HERMES_HOME` 字符串与 `get_hermes_home()` 别名）。

---

## 2. 现状盘点（2026-05-17 grep）

| 维度 | 现状 | H2 操作 |
|---|---|---|
| `hermes_constants.py` `get_zhenguo_home()` (L35-78) | 已先读 `ZHENGUO_HOME`，再读 `HERMES_HOME` 作 fallback | 删 `HERMES_HOME` 分支 |
| `hermes_constants.py` `get_hermes_home()` (L106-108) | 是 `get_zhenguo_home()` 的 backward-compat 别名 | 删函数本体，所有调用方改用 `get_zhenguo_home()` |
| `hermes_constants.py` `get_config_path()` / `get_skills_dir()` / `get_env_file()` 等 (L309-325) | 内部调用 `get_hermes_home()` | 改为 `get_zhenguo_home()` |
| `HERMES_HOME_MODE` env var (`zhenguo_cli/config.py:284`) | 用于覆盖 home 目录权限 | 改名 `ZHENGUO_HOME_MODE`，无 fallback |
| `os.environ.get("HERMES_HOME", ...)` 直接读取 | `zhenguo_cli/config.py:2870`、可能还有其它 | 全删，由 `get_zhenguo_home()` 统一 |
| `~/.hermes/` 路径字面量 | prod 代码 80+ 文件、测试 100+ 文件 | 全改 `~/.zhenguo/`；测试通过 `tmp_path` + `ZHENGUO_HOME` env 隔离 |
| `~/.hermes/` → `~/.zhenguo/` 首次启动自动迁移代码 | 立项大纲 §H 提及，需在 `zhenguo_cli/config.py` / `zhenguo_cli/relaunch.py` / 启动路径定位确认是否存在 | 若存在则整段删除；若已不存在则在 notes 里记录"不存在，无需处理" |
| `install.ps1 $HermesHome` 参数 + 40 处引用 | 参数默认值 `"$env:LOCALAPPDATA\hermes"` | param 重命名 `$ZhenGuoHome`，默认值 `"$env:LOCALAPPDATA\zhenguo"`；全文 find-replace；`setx HERMES_HOME` → `setx ZHENGUO_HOME` |
| `install.sh` fallback 链 (L48) | `ZHENGUO_HOME="${ZHENGUO_HOME:-${HERMES_HOME:-$HOME/.zhenguo}}"` | 改为 `ZHENGUO_HOME="${ZHENGUO_HOME:-$HOME/.zhenguo}"` |
| `install.sh --hermes-home` 参数别名 (L110) | `--zhenguo-home\|--hermes-home` | 删 `--hermes-home` 别名 |
| `setup_open_webui.sh` 环境文件路径 | `HERMES_ENV_FILE="${HERMES_ENV_FILE:-$HOME/.hermes/.env}"` 等 | 改为 `ZHENGUO_ENV_FILE` / `~/.zhenguo/.env` |
| `bootstrap_browser_tools.{sh,ps1}` | acp_adapter bootstrap 读 `HERMES_HOME` | 改 `ZHENGUO_HOME` |
| `tests/test_hermes_home_profile_warning.py` 等专测 HERMES_HOME fallback 的用例 | 测的是兼容行为本身 | 改测 ZHENGUO_HOME，或整体删除（按测的语义判断） |

---

## 3. 实施步骤

> 单 commit 完成，便于失败整体 revert。**分支名建议** `codex/phase-h2-cleanup`，基于当前 `main` (`2c673ecb4`)。

### Step 1 — 核心常量层（`hermes_constants.py`）

文件名暂留（H3 改），但内容大改。

1. `get_zhenguo_home()` 删 `HERMES_HOME` fallback：
   ```python
   def get_zhenguo_home() -> Path:
       env = os.environ.get("ZHENGUO_HOME")
       if env:
           return Path(env).expanduser()
       return Path.home() / ".zhenguo"
   ```
   保留原 docstring 中"为什么 `~/.zhenguo/` 是默认"的解释，删 hermes 兼容那段。
2. 删 `get_hermes_home()` 函数（L106-108）。
3. 同文件内 `get_config_path()` / `get_skills_dir()` / `get_env_file()` 等所有调用 `get_hermes_home()` 的 helper 改用 `get_zhenguo_home()`。
4. 注释里 `HERMES_HOME` 字眼改为 `ZHENGUO_HOME`。

### Step 2 — 全仓 `get_hermes_home` 调用方批量切换

```bash
grep -RIl "get_hermes_home" --include="*.py" . | \
  grep -v "^./source/\|^./optional-skills/\|^./.git/" | \
  xargs sed -i 's/get_hermes_home/get_zhenguo_home/g'
```

涉及的 import 行同步：

```bash
grep -RIl "from hermes_constants import.*get_hermes_home" --include="*.py" . | \
  grep -v "^./source/\|^./.git/" | \
  xargs sed -i 's/from hermes_constants import \(.*\)get_hermes_home/from hermes_constants import \1get_zhenguo_home/g'
```

`optional-skills/` 是 H4 决定保留范围之外的可选 skill 集，不在 H2 范围；如确认某个 optional-skill 是 always-on / production 必需，再单独处理。

### Step 3 — `HERMES_HOME` / `HERMES_HOME_MODE` 直接 env 读取

全仓 grep 并改写：

```bash
grep -RIln 'os\.environ\.get("HERMES_HOME"\|os\.environ\["HERMES_HOME"\]\|os\.environ\.get("HERMES_HOME_MODE"' \
  --include="*.py" . | grep -v "^./source/\|^./optional-skills/"
```

逐文件处理。如 `zhenguo_cli/config.py:284` 的 `HERMES_HOME_MODE`：
- 改 `os.environ.get("HERMES_HOME_MODE", "")` → `os.environ.get("ZHENGUO_HOME_MODE", "")`
- docstring 与 warning 文案同步 `HERMES_HOME` → `ZHENGUO_HOME`
- `zhenguo_cli/config.py:2870` 的 `hint_path = os.environ.get("HERMES_HOME", "~/.hermes")` 改为 `ZHENGUO_HOME` / `~/.zhenguo`

### Step 4 — `~/.hermes/` 路径字面量

```bash
grep -RIln '\.hermes/\|\.hermes\\' --include="*.py" --include="*.sh" --include="*.ps1" . | \
  grep -v "^./source/\|^./optional-skills/\|^./.git/\|^./docs/"
```

逐文件改 `~/.hermes/` → `~/.zhenguo/`、`.hermes\` → `.zhenguo\`（Windows 路径）。注意：

- `hermes_logging.py` / `hermes_time.py` 等根模块**内部**的字符串改，但文件名留给 H3
- 测试用例里如果是 `tmp_path / ".hermes"` 风格的隔离命名，按测试语义选择改名或保留（这种命名只是测临时目录，与 prod 行为解耦；保留也无害，但建议同步改为 `.zhenguo` 维持读者一致性）

### Step 5 — 首次启动迁移代码

定位是否存在 `~/.hermes/` → `~/.zhenguo/` 自动迁移逻辑。建议起点：

```bash
grep -RIln "shutil\.copy\|shutil\.move\|migrate" --include="*.py" zhenguo_cli/ | \
  xargs grep -lE '"\.hermes"|/\.hermes/' 2>/dev/null
```

- 若存在：整段删除，commit message 写明 "remove ~/.hermes → ~/.zhenguo first-run migration; deploy.md gains BREAKING CHANGE notice for any operator with real data in ~/.hermes/"
- 若不存在：在 H2 notes 里写一行"未发现首次启动迁移代码，仅 fallback 链需要清理"

### Step 6 — `install.ps1` （Windows installer，重灾区）

`scripts/install.ps1` 40 个 `$HermesHome` / `%LOCALAPPDATA%\hermes\` 引用：

1. param 重命名：
   ```powershell
   [string]$ZhenGuoHome = "$env:LOCALAPPDATA\zhenguo",
   [string]$InstallDir  = "$env:LOCALAPPDATA\zhenguo\zhenguo"
   ```
2. `setx HERMES_HOME` / `$env:HERMES_HOME` → `setx ZHENGUO_HOME` / `$env:ZHENGUO_HOME`
3. 全文 find-replace：`$HermesHome` → `$ZhenGuoHome`，`%LOCALAPPDATA%\hermes` → `%LOCALAPPDATA%\zhenguo`，`~/.hermes` → `~/.zhenguo`
4. 字符串与注释里"Hermes" / "hermes" 改为 "ZhenGuo" / "zhenguo"（除上游 attribution 段外）
5. 改完 `bash -n` 类静态检查不适用 PowerShell；至少跑 `pwsh -Command "Get-Content scripts/install.ps1 | Out-Null"` 或 `PSScriptAnalyzer` 看语法

### Step 7 — `install.sh` / `setup-zhenguo.sh` / `setup_open_webui.sh`

- `scripts/install.sh:48` fallback：`ZHENGUO_HOME="${ZHENGUO_HOME:-${HERMES_HOME:-$HOME/.zhenguo}}"` → `ZHENGUO_HOME="${ZHENGUO_HOME:-$HOME/.zhenguo}"`
- `scripts/install.sh:110` 参数别名：`--zhenguo-home|--hermes-home)` → 仅 `--zhenguo-home)`
- `setup-zhenguo.sh` 同样检查 `HERMES_HOME` 引用，全删
- `scripts/setup_open_webui.sh` `HERMES_ENV_FILE` 改 `ZHENGUO_ENV_FILE`，`$HOME/.hermes/.env` → `$HOME/.zhenguo/.env`，`start-open-webui-hermes.sh` 启动器文件名改 `start-open-webui-zhenguo.sh`，launchd label `ai.openwebui.hermes` → `ai.openwebui.zhenguo`
- 改完跑 `bash -n` 三个 shell 脚本

### Step 8 — `acp_adapter/bootstrap/bootstrap_browser_tools.{sh,ps1}`

读 `HERMES_HOME` 的两个 bootstrap 脚本同步改 `ZHENGUO_HOME` 与 `~/.zhenguo/`。

### Step 9 — `docs/deploy.md` BREAKING CHANGE 提示

文件顶部加一段（与 commit message 呼应）：

```markdown
> **BREAKING CHANGE (Phase H2, 2026-05-XX)**：本仓库不再读取
> `HERMES_HOME` 环境变量或 `~/.hermes/` 兼容路径。
>
> - 若你 `.bashrc` / `.zshrc` / systemd unit / 镜像里设置了 `HERMES_HOME`：
>   改成 `ZHENGUO_HOME`，或删除（默认 `~/.zhenguo/` 即可）。
> - 若 `~/.hermes/` 下有真实运行数据（config / sessions / kanban / logs）：
>   `mv ~/.hermes ~/.zhenguo`，仓库不再自动搬迁。
> - `HERMES_HOME_MODE` 同步重命名为 `ZHENGUO_HOME_MODE`。
```

若 `docs/deploy.md` 不存在或还没写（Z8 范围），在 README 末尾的 deploy 段加，或新建 `docs/migration-h2.md` 链接到 README。

### Step 10 — 测试同步切

按文件类别处理：

1. **专测 HERMES_HOME fallback 行为的用例**：如 `tests/test_hermes_home_profile_warning.py`、`tests/zhenguo_cli/test_config.py` 中相关用例
   - 若测的是"HERMES_HOME 不被读取"这种新合约：改写为 monkeypatch HERMES_HOME 后断言被忽略
   - 若测的是 fallback 本身：整段删除
2. **使用 HERMES_HOME 做 home 隔离的用例**（多见于 conftest / fixture）：改用 `ZHENGUO_HOME`
3. **测试用例里 `tmp_path / ".hermes"` 临时目录命名**：同步改 `.zhenguo` 以保持读者一致；这类命名是测试本地隔离，行为上无差异
4. **`tests/test_hermes_constants.py`**：函数 / 属性引用同步切（注意：模块文件名 `hermes_constants.py` 留给 H3）

### Step 11 — 跑两步法 + 写 notes

- `docs/benchmarks/pytest-h2-stepA.log` / `pytest-h2-stepB.log`
- `docs/development/phase-h2-notes.md` 模仿 `phase-h1-notes.md` 结构

---

## 4. 验收

| 项 | 命令 | 期望 |
|---|---|---|
| HERMES_HOME / HERMES_HOME_MODE 在生产代码中完全消失 | `grep -RIn "HERMES_HOME\|HERMES_HOME_MODE" --include="*.py" --include="*.sh" --include="*.ps1" --include="*.toml" . \| grep -v "^./source/\|^./docs/\|^./optional-skills/\|^./.git/"` | 0 行 |
| `~/.hermes/` 路径在生产代码中完全消失 | `grep -RIn "\\.hermes/\|\\.hermes\\\\" --include="*.py" --include="*.sh" --include="*.ps1" . \| grep -v "^./source/\|^./docs/\|^./optional-skills/\|^./.git/"` | 0 行 |
| `get_hermes_home` 函数与所有调用全部消失 | `grep -RIn "get_hermes_home" --include="*.py" . \| grep -v "^./source/\|^./.git/"` | 0 行 |
| 行为等价：未设 vs 误设 HERMES_HOME 一致 | `unset HERMES_HOME; uv run zhenguo --version` 与 `HERMES_HOME=/tmp/foo uv run zhenguo --version` 都指向 `~/.zhenguo/` | 输出 / 启动路径一致 |
| Step A 两步法相对 Z6 基线净新增 failure = 0 | `comm -13 <(sort /tmp/z6.txt) <(sort /tmp/h2.txt)` 仅含 H1 已暴露的 xdist 类 13 项 | ≤ 13 行，且全部能单跑通过 |
| Step B 两步法 | `pytest-h2-stepB.log` | 1 failure（与 Z6 一致的 `test_real_interrupt_subagent`） |
| install 脚本静态检查 | `bash -n scripts/install.sh setup-zhenguo.sh scripts/setup_open_webui.sh scripts/install_*.sh` | 退出码 0 |
| install.ps1 静态检查 | `pwsh -NoProfile -Command "Invoke-ScriptAnalyzer -Path scripts/install.ps1"` 或至少语法解析通过 | 无 Error 级别报告 |
| dashboard 启动 smoke | `uv run zhenguo dashboard --port 9119` → 浏览器 `/api/status` | HTTP 200，无报错 |
| gateway 启动 smoke | `uv run zhenguo gateway run --dry-run`（若支持）或正常 `gateway run` 启动后 SIGTERM | 启动 + 优雅退出 |

---

## 5. 风险与缓解

| 风险 | 概率 | 影响 | 缓解 |
|---|---|---|---|
| `get_hermes_home` 调用方批量 sed 漏掉间接引用（动态 import / `getattr` / 字符串拼接）| 低 | 中 | Step 2 完成后跑 `python -c "from hermes_constants import get_zhenguo_home; print(get_zhenguo_home())"` smoke；pytest collect-only 看是否能完整 collect |
| install.ps1 40 个引用 IDE find-replace 误伤 attribution 段 | 低 | 低 | 改完跑 `git diff scripts/install.ps1`，按段位人工 review；保留 "fork of hermes-agent" 字串 |
| 用户 `.bashrc` 里设了 `HERMES_HOME`，H2 后无声切回默认 | 低 | 低 | commit message + `docs/deploy.md` BREAKING CHANGE；zhenguo 无 hermes 老用户存量 |
| 用户 `~/.hermes/` 里有真实数据，H2 后被忽略 | 低 | 中 | 同上；BREAKING CHANGE 提示给出 `mv ~/.hermes ~/.zhenguo` 一行指令即可 |
| 测试用例改 `.hermes` → `.zhenguo` 时混入了真业务测试（不是单纯命名）| 中 | 中 | 不要无脑 sed 测试目录；按文件 review；只改测试的 home / config / env 隔离部分 |
| 上游 sync 期间触发巨量冲突 | 中 | 高 | H 系列期间 freeze `git fetch upstream`；H2 完成后再考虑 |

**回退**：单 commit 完成全部改动，失败整体 `git revert`，main 回到 H1 末态（`2c673ecb4`）。

---

## 6. 测试基线策略

- Step A 基线**仍用** `docs/benchmarks/pytest-z6-stepA.log`（保持 H 系列同基线，便于跨 phase 对照）
- 预期净新增 failure 列表里继承 H1 已暴露的 13 个 xdist worker 隔离老问题，单跑全过；这部分在 `phase-h2-notes.md` 里说明并复用 H1 的归因结论
- H2 真正需要警觉的是除这 13 个以外的任何**新增**失败 —— 那才是 H2 改动引入的回归
- Step B 期望 1 个失败（与 Z6 一致）

---

## 7. 上游 sync 约束

- H 系列期间不要 `git fetch upstream && git merge upstream/main`
- H2 完成后仍不开放（H3 改根模块名才是冲突重灾区，按 plan 系列收尾后一次 sync）

---

## 8. 提交规约

- **分支**：`codex/phase-h2-cleanup`，基于 `main` 当前 HEAD（`2c673ecb4`）
- **commit 风格**：单一 feat commit，subject 形如 `feat(h2): drop HERMES_HOME / ~/.hermes fallback`
- **commit body**：包含 BREAKING CHANGE 段（GitHub PR 模板与 deploy.md 会引用）
- **merge 风格**：`--no-ff merge: phase h2 ...`，沿用 Z5/Z6/H1 形式
- **不要 push 到 origin**，等用户指令

---

## 9. 交付物

- `feat(h2)` commit + `merge` commit on `main`
- `docs/development/phase-h2-notes.md`（模仿 `phase-h1-notes.md` 结构）
- `docs/benchmarks/pytest-h2-stepA.log` / `pytest-h2-stepB.log`
- `docs/deploy.md`（或 README 末尾）BREAKING CHANGE 段
- 更新 `docs/development/phase-h-plan.md` 顶部进度表与 §3 H2 段尾的"实际完成范围"小节
- 更新 `docs/development/zhenguo-立项大纲.md` 状态快照（最新合并 commit / 最新完成项 / 下一阶段）

---

## 10. 给 Codex 的执行入口提示

```
任务：实施 H2 — HERMES_HOME / ~/.hermes/ fallback 清理
依据：/home/asfos/zhenguo/docs/development/phase-h2-plan.md
分支：codex/phase-h2-cleanup（基于 main 2c673ecb4）
提交前必须：
  1. 完成 §3 全部 11 个 Step
  2. §4 验收项全部通过（或在 notes 里说明例外）
  3. 写 phase-h2-notes.md + 跑两步法日志
  4. 更新 phase-h-plan.md 与 zhenguo-立项大纲.md 状态
  5. 单 commit + --no-ff merge，不 push remote
```
