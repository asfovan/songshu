# Phase Z0 — Fork & 基线 落地计划

## Context

zhenguo 项目 2026-05-16 立项，方向是 fork hermes 做减法 + 响应优化 + 改名。当前 `/home/asfos/zhenguo/` 已完成规则文档迁移（CLAUDE.md / AGENTS.md / docs/zhenguo-立项大纲.md / .gitignore / resume.md），但**尚未 git init**，也没有 hermes 源码。

Phase Z0 的目标：把 hermes 上游源码合入本仓库（本地），跑通基础环境与全量测试，锁定上游基线 commit，并采集 baseline 延迟数据，为后续 Z1（改名）/ Z2-4（减法）/ Z5（提速）提供对照基准。本次 Z0 **不创建 / 推送 origin 远程**，origin 推送留到后续阶段。

依据：`docs/development/zhenguo-立项大纲.md` 第 5 节 (Phase Z0) + 第 4 节 (Phase 0 残留任务) + `AGENTS.md`。

---

## 决策摘要（来自用户回答）

| 项 | 决定 |
|---|---|
| origin 仓库 | Z0 不创建、不推送；只 add upstream + 本地 merge |
| Phase 0 残留任务 | 合并进 Z0 第一步（git init + commit 规则文档）|
| Baseline provider | deepseek + custom 两组都跑 |
| pytest 全套 | 完整跑一遍，结果存档到 `BENCHMARKS.md` 旁的 `pytest-baseline.log` |

---

## 关键事实（已查证）

- 上游：`https://github.com/NousResearch/hermes-agent.git`（hermes-agent v0.12.0）
- 本地 hermes 拷贝：`/home/asfos/hermes/`（非 git 仓库，仅作参考，不参与 Z0 合并）
- 工具链：`uv 0.11.9` / `npm 10.9.3` / `python 3.12.3`（pyproject 要求 3.13，由 `uv sync` 自动拉取）
- 已存在：`~/.hermes/.env`（含 LLM key 等）、`~/.claude/projects/-home-asfos-zhenguo/memory/`（Phase 0 step 4 已完成）
- 已安装：`~/.local/bin/hermes`（**Z0 baseline 不依赖此全局 binary，全部在新仓库内用 `uv run` 运行，确保锁定到 fork commit**）

---

## 落地步骤（Codex 执行顺序）

### Step 1 — 仓库初始化（合并自 Phase 0 残留）

在 `/home/asfos/zhenguo/`：

```bash
git init -b main
git add CLAUDE.md AGENTS.md docs/ resume.md .gitignore
git commit -m "chore: import rules from former E:\\zhenguo"
```

确认：`git log --oneline` 看到 1 条 commit；`git status` 干净。

### Step 2 — 合入 hermes 上游

```bash
git remote add upstream https://github.com/NousResearch/hermes-agent.git
git fetch upstream
git merge upstream/main --allow-unrelated-histories \
  -m "merge: import hermes-agent upstream as zhenguo baseline"
```

冲突预期为 0（本地只有规则文档，上游没有同名文件）。若 `.gitignore` 冲突，**以两边合并的并集**为准。

记录基线 commit hash：

```bash
UPSTREAM_SHA=$(git rev-parse upstream/main)
UPSTREAM_DATE=$(git log -1 --format=%ci upstream/main)
```

### Step 3 — 写入 `UPSTREAM.md`

新建 `/home/asfos/zhenguo/UPSTREAM.md`，内容：

```markdown
# Upstream Baseline

- Upstream: https://github.com/NousResearch/hermes-agent.git
- Branch: main
- Baseline commit: <UPSTREAM_SHA>
- Baseline date: <UPSTREAM_DATE>
- Fork date: 2026-05-16
- Hermes version (pyproject): 0.12.0

## Sync 策略

`git fetch upstream && git merge upstream/main`，冲突主要发生在 Z1 改名文件、Z2/Z3 已删 adapter / provider。
```

### Step 4 — README 顶部加 fork 标识

在 `README.md`（合入后来自 hermes）开头插入一行 banner：

```
> **zhenguo** — fork of [hermes-agent](https://github.com/NousResearch/hermes-agent)（基线 commit 见 [UPSTREAM.md](./UPSTREAM.md)）。中文长期主大纲：[`docs/development/zhenguo-立项大纲.md`](./docs/development/zhenguo-立项大纲.md)。
```

注意：**不改 README 其他内容**，改名 / 全文替换留给 Phase Z1。

### Step 5 — 基础环境

```bash
uv sync                 # python 3.13 自动拉取
cd web && npm install && cd ..
```

如 `uv sync` 因 atroposlib / tinker 等 git 依赖网络失败，记录到 `BENCHMARKS.md` 的 `## env-issues` 段，但不阻塞后续——这些是非核心依赖，hermes 安装时本来就可选。

### Step 6 — 全量测试 baseline

```bash
mkdir -p docs/benchmarks
uv run pytest -q 2>&1 | tee docs/benchmarks/pytest-baseline.log
```

把结果摘要（passed / failed / errors / 耗时）回写到 `BENCHMARKS.md` 的 `## pytest baseline` 段。失败用例**不强制修复**——记录下来作为 Z1+ 后退路对照。

### Step 7 — Dashboard / Gateway 烟测

两端各启一次，确认监听端口：

```bash
# 终端 A
uv run hermes dashboard --port 9119 &
DASH_PID=$!
sleep 5
curl -fsS http://127.0.0.1:9119/ -o /dev/null -w "%{http_code}\n"   # 期望 200/302
kill $DASH_PID

# 终端 B
uv run hermes gateway run &
GW_PID=$!
sleep 8
ps -p $GW_PID >/dev/null && echo "gateway alive" || echo "gateway dead"
kill $GW_PID
```

把 dashboard / gateway 启动是否 OK 写入 `BENCHMARKS.md` 的 `## smoke` 段。

### Step 8 — Baseline 延迟基准（deepseek + custom 两组）

新建 `docs/benchmarks/bench_first_token.py`，通过 hermes 自带的 **OpenAI 兼容 API server**（默认 `127.0.0.1:8642`）测首 token 延迟：

```python
# 关键路径：
# 1) 启 `uv run hermes gateway run`（同时拉起 api_server@8642）
# 2) 对每个 provider，跑 10 轮：
#    - POST /v1/chat/completions stream=true
#    - 记 t0 = 发请求前
#    - 记 t1 = 第一条 SSE delta 到达
#    - 记 t2 = stream 结束
#    - first_token = t1 - t0；total = t2 - t0
# 3) 计算 p50 / p95（用 statistics.quantiles），写 BENCHMARKS.md
```

Provider 切换：
- deepseek：`model: "deepseek-chat"`（或 hermes 的 deepseek alias，**Codex 现场对照 `/api/model/options` 选准**）
- custom：用户在 `~/.hermes/config.yaml` / `.env` 已有的 custom endpoint；**若 Codex 看到没配 custom，问用户要 base_url + key 再跑**

固定 prompt：`"用一句话总结快速排序的核心思想。"`（确定性 + 输出短，减少抖动）

跑完后写 `BENCHMARKS.md`：

```markdown
# Baseline (Phase Z0)

- 日期: 2026-05-16
- 基线 commit: <UPSTREAM_SHA>
- 环境: WSL2 / Ubuntu / python 3.13 (via uv)
- Prompt: 用一句话总结快速排序的核心思想。
- 轮次: 10/provider

| Provider | p50 first-token (ms) | p95 first-token (ms) | p50 total (ms) | p95 total (ms) |
|---|---|---|---|---|
| deepseek | … | … | … | … |
| custom | … | … | … | … |

## pytest baseline
…
## smoke
…
## env-issues
…
```

### Step 9 — 提交 Z0 工作

```bash
git add UPSTREAM.md README.md BENCHMARKS.md docs/benchmarks/
git commit -m "feat(z0): import hermes baseline, capture pytest + first-token benchmarks"
```

**不创建 origin、不 push**（用户决定）。`git log --oneline` 期望看到 3 条：rules import → upstream merge → Z0 baseline。

---

## 关键文件清单（Codex 会新建 / 修改）

新建：
- `/home/asfos/zhenguo/UPSTREAM.md`
- `/home/asfos/zhenguo/BENCHMARKS.md`
- `/home/asfos/zhenguo/docs/benchmarks/bench_first_token.py`
- `/home/asfos/zhenguo/docs/benchmarks/pytest-baseline.log`

修改（来自上游 merge 后）：
- `/home/asfos/zhenguo/README.md` — 顶部加 fork banner

不动（Z1 才动）：
- `pyproject.toml`、`hermes_cli/`、`web/`、`gateway/` 等所有 hermes 源码

---

## 验收清单（对照大纲 §5）

- [ ] `ls /home/asfos/zhenguo/` 同时看到规则（CLAUDE.md / AGENTS.md / docs/）+ hermes 源码（hermes_cli / web / gateway / plugins / agent 等）
- [ ] `cat UPSTREAM.md` 含 commit hash + 日期 + 上游 URL
- [ ] `README.md` 顶部含 "zhenguo - fork of hermes-agent" banner
- [ ] `uv sync` 成功；非核心 git 依赖失败已记录
- [ ] `cd web && npm install` 成功
- [ ] `uv run pytest` 完整跑过，日志在 `docs/benchmarks/pytest-baseline.log`
- [ ] `uv run hermes dashboard --port 9119` 启动 + curl 返回 2xx/3xx
- [ ] `uv run hermes gateway run` 启动后进程活着
- [ ] `BENCHMARKS.md` 含 deepseek + custom 各 10 轮的 p50/p95 first-token + total
- [ ] `git log --oneline` 3 条 commit（rules / merge / z0 baseline）

---

## 不在 Z0 范围

- 改名（hermes → zhenguo）→ Z1
- IM adapter 删除 → Z2
- LLM provider 删除 → Z3
- skill 减法 → Z4
- Latency 埋点（`_handle_message` / `_fire_stream_delta`）→ Z5（Z0 只用外部黑盒 SSE 计时拿 baseline，不动源码）
- 创建 / 推送 GitHub origin → 后续阶段

---

## 风险与备注

1. **uv sync 网络依赖**：hermes 的 atroposlib / tinker / yc-bench 是 git 直链，国内网络可能 fail；这些是 RL/benchmark 训练相关，不影响 Z0 后续 Phase 的核心改造。Codex 跑失败时记录到 `BENCHMARKS.md` 的 `## env-issues`，不阻塞。
2. **pytest 红用例**：hermes 全量测试本身可能有跳过 / 失败，Z0 只做"现状快照"，不修。Z1+ 引入回归时与此快照对照。
3. **custom endpoint key**：若 `~/.hermes/.env` 没配，Codex 应暂停一次问用户要，而不是跳过该 provider——大纲明确两组都要。
4. **python 3.13**：`uv sync` 会拉取，但若 WSL 网络受限，回退用 system python 3.12 + `UV_PYTHON=3.12` 可能导致依赖装不上。优先 3.13，失败再降级并记录。
5. **不要动改名**：Z0 任何文件里残留 "hermes" 字眼都保持原样，Z1 一次性处理。本计划里 banner 用 "fork of hermes-agent" 是事实陈述，不算改名。
