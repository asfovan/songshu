# Phase H3 — 根 `hermes_*.py` 模块改名

> 起草日：2026-05-17
> 上一阶段：H2 已 merge（`f6b99855f`），`HERMES_HOME` / `~/.hermes` fallback 已归零
> 本阶段目标：根目录 5 个 `hermes_*.py` 模块改名为 `zhenguo_*.py`，所有 import / `importlib.reload` / `sys.modules` 引用同步切，`pyproject.toml` py-modules 列表归零 hermes
> 风险：**高**（H 系列单 phase 最大）
> 工时预估：2-3 天
> 关联文档：`docs/development/phase-h-plan.md` §3 Phase H3、`docs/development/zhenguo-立项大纲.md` §11

---

## 1. 立项动因

H2 完成后，仓库内 prod 代码 grep `hermes` 主要剩这一类残留：

- 根目录 5 个文件名：`hermes_bootstrap.py` / `hermes_constants.py` / `hermes_state.py` / `hermes_time.py` / `hermes_logging.py`
- 来自 217 个文件的 404 处 `from hermes_X import ...` / `import hermes_X`
- 9+ 个测试通过 `importlib.reload(hermes_constants)` 持有模块对象的标识符引用

立项大纲已明确：zhenguo 无 hermes 老用户存量，没有 import 兼容负担。继续保留 `hermes_*` 文件名意味着：

1. 拉 upstream 时这 5 个文件是冲突重灾区，每次 sync 都要逐行决策
2. 新人 `grep hermes` 仍能看到密集命中，认知负担高
3. 测试套件中 `tests/test_hermes_*.py` 5 个文件名仍带 hermes，与 `~/.zhenguo/` 已统一的命名风格不一致
4. `pyproject.toml [tool.setuptools] py-modules` 5 条 hermes 入口是构建 manifest 级别的污染

H3 是整个 H 系列单 phase 改动面最大、风险最高的一步，**必须单 commit all-in-one** 完成，中间状态半 hermes 半 zhenguo 反而难修；失败整 commit revert，仓库回到 H2 末态。

---

## 2. 现状盘点（grep 2026-05-17，基于 main `f6b99855f`）

### 2.1 5 个模块的影响面

| 原文件 | 新文件 | 引用文件数 | 引用 import 行数 | 模块内 hermes 字眼数 |
|---|---|---|---|---|
| `hermes_bootstrap.py` | `zhenguo_bootstrap.py` | 8 | 13 | 5 |
| `hermes_constants.py` | `zhenguo_constants.py` | 157 | 262 | 6 |
| `hermes_state.py` | `zhenguo_state.py` | 41 | 117 | 8 |
| `hermes_time.py` | `zhenguo_time.py` | 4 | 4 | 4 |
| `hermes_logging.py` | `zhenguo_logging.py` | 7 | 8 | 13 |
| **合计** | — | **217 个文件** | **404 行** | **36 行** |

> 文件数与行数不严格相加（多个模块在同一文件被 import 时算一个文件），但 `hermes_constants` 一家就吃掉 65% 的影响面，是 sed 重点。

### 2.2 间接引用（动态加载 / 字符串字面量 / reload）

| 类型 | 出现位置 | H3 处理 |
|---|---|---|
| `importlib.reload(hermes_constants)` | 至少 9 个 test 文件（`tests/test_ipv4_preference.py`、`tests/test_zhenguo_home_profile_warning.py`、`tests/zhenguo_cli/test_curator_*.py`、`tests/agent/test_curator_*.py`、`tests/cron/test_cron_no_agent.py` 等）| sed 时同步换标识符（不只换 import 行） |
| `sys.modules["hermes_X"]` / `__import__("hermes_X")` | 当前 grep 无命中（H1 已确认） | 改完后再 grep 一次确认 |
| `zhenguo_cli/gateway.py:1577-1578` 的 `"hermes_cli.main gateway"` ExecStart 字面量 | systemd 单位检测标记（H1 留下） | **不动** —— 这是检测旧 hermes 安装的字面量字符串，与 Python import 无关 |
| `pyproject.toml [tool.setuptools] py-modules` | L196 含 5 个 `hermes_*` | 全替换为 `zhenguo_*` |
| 模块自身 docstring / 注释 / 错误消息内的 `Hermes` / `hermes` 字眼 | 36 行 | 改完文件名后顺手清掉非 attribution 字眼 |

### 2.3 测试文件

5 个专测模块的文件需重命名（`git mv` 保留历史）：

```
tests/test_hermes_bootstrap.py        → tests/test_zhenguo_bootstrap.py
tests/test_hermes_constants.py        → tests/test_zhenguo_constants.py
tests/test_hermes_state.py            → tests/test_zhenguo_state.py
tests/test_hermes_state_wal_fallback.py → tests/test_zhenguo_state_wal_fallback.py
tests/test_hermes_logging.py          → tests/test_zhenguo_logging.py
```

`tests/test_hermes_time.py` 不存在（hermes_time 没专测文件），跳过。

### 2.4 构建产物

- `*.egg-info/` 当前不存在（H1 已清，且后续未 `uv sync`）
- `uv sync` 改完会按 `pyproject.toml` `name = "zhenguo"` 重生 `zhenguo.egg-info/`
- `__pycache__/` 散布全仓，sed 后**必须清理**避免老 `.pyc` 文件指向旧模块路径

---

## 3. 实施步骤

> **强制单 commit**。失败整体 `git revert`，回到 H2 末态 (`f6b99855f`)。
> **分支名建议** `codex/phase-h3-cleanup`，基于 `main` 当前 HEAD (`f6b99855f`)。

### Step 1 — 用 `git mv` 重命名 5 个模块文件

```bash
git mv hermes_bootstrap.py zhenguo_bootstrap.py
git mv hermes_constants.py zhenguo_constants.py
git mv hermes_state.py    zhenguo_state.py
git mv hermes_time.py     zhenguo_time.py
git mv hermes_logging.py  zhenguo_logging.py
```

`git mv` 保留 rename 历史，后续 `git log --follow` 仍可追到老文件。

### Step 2 — 重命名 5 个 test 文件

```bash
git mv tests/test_hermes_bootstrap.py         tests/test_zhenguo_bootstrap.py
git mv tests/test_hermes_constants.py         tests/test_zhenguo_constants.py
git mv tests/test_hermes_state.py             tests/test_zhenguo_state.py
git mv tests/test_hermes_state_wal_fallback.py tests/test_zhenguo_state_wal_fallback.py
git mv tests/test_hermes_logging.py           tests/test_zhenguo_logging.py
```

### Step 3 — 批量 sed 切换 import 与所有标识符引用

按模块逐个跑，每次跑两个 pattern（import 行 + 标识符行）。`optional-skills/` / `source/` / `.git/` / `*.egg-info/` 排除。

#### 3.1 第一轮：覆盖 `from X import` / `import X` / `import X as Y`

```bash
for m in bootstrap constants state time logging; do
  # 收集涉及文件清单（排除 source / optional-skills / docs / .git）
  files=$(grep -RIl "from hermes_$m\b\|import hermes_$m\b" --include="*.py" . \
    | grep -v "^./source/\|^./optional-skills/\|^./.git/\|^./docs/")
  # 一次性替换
  for f in $files; do
    sed -i "s/from hermes_$m\b/from zhenguo_$m/g; s/import hermes_$m\b/import zhenguo_$m/g" "$f"
  done
done
```

#### 3.2 第二轮：覆盖标识符级引用（`hermes_constants.X`、`importlib.reload(hermes_constants)`、`sys.modules["hermes_constants"]`）

```bash
for m in bootstrap constants state time logging; do
  files=$(grep -RIl "\bhermes_$m\b" --include="*.py" . \
    | grep -v "^./source/\|^./optional-skills/\|^./.git/\|^./docs/")
  for f in $files; do
    sed -i "s/\bhermes_$m\b/zhenguo_$m/g" "$f"
  done
done
```

> **重要**：第二轮用了 `\b` 词边界。这会同时命中：
> - `importlib.reload(hermes_constants)` ✅
> - `sys.modules["hermes_constants"]` ✅
> - `hermes_constants.SOME_CONST` ✅
> - 注释里的 "the hermes_constants module" ✅
>
> 但**不会**命中：
> - `hermes_constants_v2`（带后缀）
> - `_hermes_constants`（带前缀）—— 仓库内目前无此情况

### Step 4 — 更新 `pyproject.toml`

`[tool.setuptools] py-modules` 列表 L196：

```toml
# before
py-modules = ["run_agent", "model_tools", "toolsets", "batch_runner", "trajectory_compressor", "toolset_distributions", "cli", "hermes_bootstrap", "hermes_constants", "hermes_state", "hermes_time", "hermes_logging", "utils"]

# after
py-modules = ["run_agent", "model_tools", "toolsets", "batch_runner", "trajectory_compressor", "toolset_distributions", "cli", "zhenguo_bootstrap", "zhenguo_constants", "zhenguo_state", "zhenguo_time", "zhenguo_logging", "utils"]
```

### Step 5 — 清掉 5 个模块**内部**的 hermes 字眼

模块改名后，docstring / 注释 / 错误消息里仍可能有 "Hermes" / "hermes" 旧名字（H2 已清了部分，但模块名一改，残留更明显）。逐文件 review：

```bash
for f in zhenguo_bootstrap.py zhenguo_constants.py zhenguo_state.py zhenguo_time.py zhenguo_logging.py; do
  grep -nE "[Hh]ermes" "$f"
done
```

按上下文清理：

- 是 fork attribution / upstream 引用 → 保留（一般这 5 个模块内不会有）
- 是描述自身功能的 docstring → 改 ZhenGuo
- 是注释里指代老 hermes 行为 → 改 ZhenGuo 或视情况删
- 是字符串字面量 / 日志信息 → 改 ZhenGuo（除非是 systemd 单位名 `hermes-gateway` 这种 H1 留下的 runtime identifier）

### Step 6 — 清理 `__pycache__` 与可能的 stale egg-info

```bash
find . -type d -name __pycache__ -not -path "./source/*" -not -path "./.git/*" -exec rm -rf {} +
rm -rf hermes_agent.egg-info zhenguo.egg-info 2>/dev/null
```

### Step 7 — `uv sync` 重生 `zhenguo.egg-info/`

```bash
uv sync
ls -la zhenguo.egg-info/
```

确认新 egg-info 顶层 (`top_level.txt`) 列出的是 `zhenguo_*`，不是 `hermes_*`。

### Step 8 — Smoke import 测试

```bash
uv run python -c "
import zhenguo_bootstrap
import zhenguo_constants
import zhenguo_state
import zhenguo_time
import zhenguo_logging
print('all 5 modules import OK')
print('home =', zhenguo_constants.get_zhenguo_home())
"
```

### Step 9 — `pytest --collect-only` 全集合验证

```bash
uv run pytest tests --collect-only -q 2>&1 | tail -20
```

预期：~22k 用例正常 collect，无 ImportError。如有 collect-time ImportError，回 Step 3 用 grep 复核漏掉的引用。

### Step 10 — 启动 smoke

```bash
# dashboard
uv run zhenguo dashboard --port 9119 --no-open &
sleep 5
curl -fsS http://127.0.0.1:9119/api/status | head -20
kill %1
wait

# gateway 启动 + 优雅退出
timeout --signal=SIGTERM 10 uv run zhenguo gateway run
echo "exit=$?"   # 0 或 124（timeout 标记）属正常
```

### Step 11 — 跑两步法 + 写 notes

- `docs/benchmarks/pytest-h3-stepA.log` / `pytest-h3-stepB.log`
- `docs/development/phase-h3-notes.md` 模仿 `phase-h2-notes.md` 结构

---

## 4. 验收

| 项 | 命令 | 期望 |
|---|---|---|
| 5 个旧模块文件名消失 | `ls hermes_*.py 2>&1` | `No such file or directory` |
| 5 个新模块文件名存在 | `ls zhenguo_*.py` | 5 行 |
| import 引用归零 | `grep -RIn "from hermes_\|import hermes_" --include="*.py" . \| grep -v "^./source/\|^./.git/\|^./docs/"` | 0 行 |
| 标识符引用归零 | `grep -RIn "\\bhermes_\\(bootstrap\\|constants\\|state\\|time\\|logging\\)\\b" --include="*.py" . \| grep -v "^./source/\|^./.git/\|^./docs/"` | 0 行 |
| `pyproject.toml` py-modules 清理 | `grep "py-modules" pyproject.toml \| grep -c hermes` | 0 |
| egg-info 重生为 zhenguo | `ls -d zhenguo.egg-info && cat zhenguo.egg-info/top_level.txt \| grep -c hermes` | 目录存在 + `0` |
| 5 个新模块 smoke import | `uv run python -c "import zhenguo_bootstrap, zhenguo_constants, zhenguo_state, zhenguo_time, zhenguo_logging"` | 退出码 0 |
| pytest collect-only | `uv run pytest tests --collect-only -q 2>&1 \| tail -3` | "no errors" / 22k 用例正常 collect |
| dashboard smoke | `curl -fsS http://127.0.0.1:9119/api/status` | HTTP 200 + JSON |
| gateway smoke | `timeout 10 uv run zhenguo gateway run` → 优雅 SIGTERM 退出 | 0 或 124 |
| Step A 两步法相对 Z6 基线净新增 failure = 0 | 与 H1/H2 同 baseline | net diff ≤ 0 |
| Step B 两步法 | `pytest-h3-stepB.log` | 1 failure（`test_real_interrupt_subagent` 既有 flake） |

---

## 5. 风险与缓解

| 风险 | 概率 | 影响 | 缓解 |
|---|---|---|---|
| `\b` sed 漏掉特殊命名（如多行字符串里拼接、`f"...hermes_constants..."`）| 低 | 中 | Step 9 `pytest --collect-only` 是 import-time fail 的最强 trap；任何 ImportError 都会被 collect 阶段抓到 |
| `__pycache__` 未清，老 `.pyc` 导致测试时仍加载 `hermes_X` 模块对象 | 中 | 中 | Step 6 `find -name __pycache__ -exec rm -rf` 强制清理；Step 7 后 `python -c "import zhenguo_constants; print(zhenguo_constants.__file__)"` 验证加载的是新路径 |
| `importlib.reload(hermes_X)` 9+ 处遗漏（第二轮 sed 是关键防线）| 中 | 高 | 第二轮 sed 用 `\bhermes_$m\b`，会同时命中 import 行 + reload + sys.modules + 属性访问；改完后 grep 验证 0 行；pytest collect 会暴露漏网 |
| 单 commit 491+ 文件改动过大，pytest 跑不通 | 中 | 高 | 改前在干净 branch 起飞；失败时单一 commit `git revert`，main 回到 H2 末态 (`f6b99855f`)；不要拆 5 个子 commit（中间状态半 hermes 半 zhenguo 反而难修） |
| H2 已知失败的 13 个老 case 在 H3 后变多 | 低 | 中 | Step A baseline 仍用 `pytest-z6-stepA.log`；H3 期望与 H2 持平或继续下降；任何**新增**条目必须能用 `git log -S "<symbol>"` 关联到 H3 改动并修复，不允许放行 |
| 上游 sync 在 H3 进行中触发，5 个改名文件全部冲突 | 中 | 高 | H 系列期间 freeze `git fetch upstream && git merge`；H3 是上游 sync 重灾点，**必须**在 H3 完成后才考虑下一次 sync |
| Step 5 清理模块内 hermes 字眼时误删 fork attribution | 极低 | 低 | 5 个根模块本身一般不含 fork attribution（README / UPSTREAM.md / LICENSE 才是 attribution 位置），但 Step 5 sed 前肉眼过一遍 36 行 grep 输出 |
| `pyproject.toml` py-modules 写错导致 `uv sync` 失败 | 低 | 中 | Step 7 `uv sync` 是兜底校验；失败 → Step 4 改回 |

**回退**：单 commit 完成全部改动，失败 `git revert HEAD`，仓库回到 H2 末态 (`f6b99855f`)。

---

## 6. 测试基线策略

- Step A 基线**继续用** `docs/benchmarks/pytest-z6-stepA.log`（保持 H 系列同基线）
- H2 把 Step A 失败数从 38 降到 24（修复了 H1 的 13 个 xdist 类 + `test_backup` 系列）；H3 预期与 H2 持平（24 行）或继续下降
- 真正需要警觉的：任何**新增**条目（H2 之后才出现的），必须能用 `git log -S "<symbol>"` 关联到 H3 改动并修复
- Step B 期望 1 个 failure（与 Z6 一致的 `test_real_interrupt_subagent`）

---

## 7. 上游 sync 约束

- H 系列期间不要 `git fetch upstream && git merge upstream/main`
- **H3 是 hermes 系列里上游冲突最大的 Phase**（5 个文件名 + 217 个文件 import 全改），按 plan H3 应该是**最后一次 H 阶段之前的上游 sync 不允许进行**
- H3 完成后仍不开放（H4 改 skills / docs，冲突小，但等系列收尾再统一 sync）

---

## 8. 提交规约

- **分支**：`codex/phase-h3-cleanup`，基于 `main` 当前 HEAD (`f6b99855f`)
- **commit 风格**：单一 feat commit，subject 形如 `feat(h3): rename root hermes_*.py modules to zhenguo_*`
- **commit body**：列出 5 个 rename + 影响面（217 文件 / 404 行 import）+ 验收结论
- **merge 风格**：`--no-ff merge: phase h3 rename root hermes_*.py modules`，沿用 H1/H2 形式
- **不要 push 到 origin**，等用户指令

---

## 9. 交付物

- `feat(h3)` commit + `merge` commit on `main`
- `docs/development/phase-h3-notes.md`（模仿 `phase-h2-notes.md` 结构）
- `docs/benchmarks/pytest-h3-stepA.log` / `pytest-h3-stepB.log`
- 更新 `docs/development/phase-h-plan.md` 顶部进度表与 §3 H3 段尾的"实际完成范围"小节
- 更新 `docs/development/zhenguo-立项大纲.md` 状态快照（最新合并 commit / 最新完成项 / 下一阶段 = H4）

---

## 10. 给 Codex 的执行入口提示

```
任务：实施 H3 — 根 hermes_*.py 模块改名
依据：/home/asfos/zhenguo/docs/development/phase-h3-plan.md
分支：codex/phase-h3-cleanup（基于 main f6b99855f）
要点：
  1. 单 commit all-in-one 完成 5 个 git mv + 217 文件 sed + pyproject 改 + egg-info 重生
  2. 中间状态半 hermes 半 zhenguo 不允许 commit；失败整体 revert 回 H2 末态
  3. Step 9 pytest --collect-only 是 import-time 漏网测；过了再跑两步法
  4. Step 10 dashboard / gateway smoke 必须做（H3 改动很容易在启动期早失败）
  5. 上游 sync 在 H3 期间全程 freeze
提交前必须：
  1. 完成 §3 全部 11 个 Step
  2. §4 验收 12 项全部通过
  3. 写 phase-h3-notes.md + 跑两步法日志
  4. 更新 phase-h-plan.md 与 zhenguo-立项大纲.md 状态
  5. 单 commit + --no-ff merge，不 push remote
```
