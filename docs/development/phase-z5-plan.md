# Phase Z5 — 响应速度优化(关键 Phase)

状态:计划(2026-05-17 起草)。
前置:Phase Z0 / Z1 / Z1.5 / Z2 / Z3 / Z4 已完成。
项目状态:**zhenguo 为全新开发**,无线上老用户,无历史 `~/.zhenguo/config.yaml` 数据需要兼容。

**目标**:消息进入到首 token 输出的 **p50 端到端延迟 ≤ Z0 baseline 80%**(等价首 token 下降
≥ 20%);同时记录 p95 与全链路总时延作为副指标。

**核心方法**:**埋点先行**。Z5 的所有优化必须先在 Z5.0(下文)落地埋点 + 重跑 baseline,再依据
实测热点决定 5.1 ~ 5.5 各子项的最终范围。立项前(2026-05-16)在 hermes 原版上调研的 hotspot 仅
作启发,fork 之后(Z1 改名 + Z2 IM 精简 + Z3 provider 精简 + Z4 skill opt-in)版本已显著漂移,
**未重新 baseline 不得直接开工 5.1~5.5**。

**不做**:
- prompt cache 策略改造(归 Z6/Z7,本 Phase 不动 `agent/prompt_caching.py`)
- 工具调用并行化(归后续 Phase,本 Phase 不重排 tool loop)
- 流式协议本身切换(SSE → WebSocket 等,非本 Phase 范围)

---

## 1. 设计前提

### 1.1 当前现状(2026-05-17 抽查)

- **Z3/Z4 后的 prompt 体积**:`docs/benchmarks/prompt-token-z4.md` 记录 Z4 默认 prompt 仅 468
  tokens(Z3 等价 2647 tokens,下降 82.3%)。skill manifest 段已不是首 token 瓶颈
- **Z0 baseline**(`BENCHMARKS.md`):
  - `custom` provider:p50 首 token **4275.93 ms** / p95 **4544.97 ms**
  - `deepseek` provider:p50 首 token **1023.12 ms** / p95 **2335.46 ms**
- **基准脚本**:`docs/benchmarks/bench_first_token.py` 已存在,通过 OpenAI 兼容 API server 测
  首 token,10 轮/provider,结果写 JSONL
- **provider HTTP 客户端**(实测,与立项大纲 §10 调研有差异):
  - `plugins/model-providers/anthropic/__init__.py:5-30`:仍用 `urllib.request.urlopen`,但
    **仅用于插件侧 `/v1/models` 列表探测**,不是推理热路径
  - 推理热路径走 `agent/anthropic_adapter.py`:延迟导入 anthropic SDK(`__init__.py:25-50`
    注释解释这是为了省 220 ms 启动),`Anthropic(**kwargs)` 实例每次调用都新建
    (`anthropic_adapter.py:621`),SDK 内部 httpx client 也随实例销毁
  - 其它 OpenAI-兼容 provider(`custom` / `deepseek` / `openai-codex` / `kimi-coding` /
    `minimax` / `zai`):走 OpenAI SDK,需逐个核实 `OpenAI()` / `AsyncOpenAI()` 是否模块级单例
- **SQLite WAL**:**已实现**。`hermes_state.py:128-176` 的 `apply_wal_with_fallback` 在
  `SessionDB.__init__`(L354 附近 `PRAGMA foreign_keys=ON` 之前)统一开 WAL,NFS/SMB 不支持时
  fallback 到 DELETE 并 dedup 警告。`_execute_write`(L375)+ 启动期 `PRAGMA
  wal_checkpoint(PASSIVE)` 都在位
- **`AIAgent` 实例化**:`gateway/run.py:1225-1294` 维护 per-session LRU(`_aiagent_cache`,
  上限有界);实例化点位 L7222 / L10354 / L10826 / L14967。立项大纲 §10 给的 L8957 已漂移,
  需在 Z5.0 重新定位
- **消息入口**:`gateway/run.py::_handle_message` 在 L5493(大纲 §10 给的 L4645 漂移),
  `_handle_message_with_agent` 在 L6840

### 1.2 设计要点

- **埋点先于优化**:Z5.0 必须先合并,产出 Z5 自己的 baseline 数据(写
  `docs/benchmarks/latency-z5-pre.md`),再开 5.1 ~ 5.5。Z5 的整体验收对比的是 Z5-pre,不是
  Z0 baseline(Z0 跑的是 hermes 原版,版本差异已大)
- **小步快跑**:每个子项独立 commit,便于 `git revert`;每个子项落地后单跑一次 bench,把数据
  追加到 `docs/benchmarks/latency-z5.md`,看是否符合预期(避免后续叠加优化时无法归因)
- **provider 优先级**:Z5 验收用 `custom` + `deepseek` 两条线(Z0 baseline 已覆盖)。如果某
  优化只对一条线有效(例如 anthropic 专用),记录但不计入总验收
- **回滚成本**:所有改动停留在代码层,**不动 config schema、不动磁盘文件、不动 IM/provider
  插件接口**。`git revert` 即可

### 1.3 不在 Z5 范围

- prompt cache 策略改造(归后续 Phase,Z5 仅当 prompt cache 出现明显未命中时记录,不修)
- 工具调用并行化、tool loop 重排
- streaming 协议本身切换(SSE / WebSocket / HTTP2)
- 旧 hermes config 字段清理(归 Phase Z6)
- 多主机调度(归 Phase Z7)
- `agent/transports/` 内部 SDK 替换(只做 client 复用,不改 transport 抽象)

---

## 2. 子任务清单

### Z5.0 — 端到端 latency 埋点 + 重新 baseline(**前置,必须先做**)

**改动**:

| 文件 | 改动 |
|---|---|
| `gateway/run.py::_handle_message`(L5493) | 入口处记录 `t_msg_in`(单调时钟 `time.monotonic_ns()`),挂在 event 上下文/局部变量,后续传递到 agent 调用 |
| `gateway/run.py::_handle_message_with_agent`(L6840) | 在调用 LLM 前 / 收到首个 delta 时 / 流结束时分别打点 `t_llm_call_start` / `t_first_delta` / `t_stream_end` |
| `agent/run_agent.py` 流式回调 | 在第一次 yield/emit content delta 时回填 `t_first_delta`(具体钩子点在 Z5.0 实施时定位,grep `yield`/`emit`/`on_chunk` 找最早的 content delta 点) |
| 新建 `agent/latency_trace.py`(可选,约 80 行) | 提供 `LatencyTrace` 轻量类(append `(label, monotonic_ns)`),`finalize()` 输出 `{stage: ms}` dict,落 structured log(`logger.info("latency_trace %s", json.dumps(...))`)+ in-memory ring buffer(最近 256 条供 `/api/status` 暴露) |
| `gateway/run.py` `/api/status` 路由 | 新增 `latency` 段:`{"recent_p50_ms": ..., "recent_p95_ms": ..., "samples": N}`,数据源是 ring buffer |
| `docs/benchmarks/bench_first_token.py` | 不改;运行方式不变 |

**Z5-pre baseline 跑法**(`bench_first_token.py` 实际 CLI:`--base-url` / `--api-key` /
`--provider` / `--model` / `--rounds` / `--timeout`,无 `--out`/`--url`,JSONL 走 stdout):

```bash
# 1. 启动 gateway(临时 HERMES_HOME 隔离)
HERMES_HOME=/tmp/zhenguo-z5-pre uv run zhenguo gateway run --port 8662 &
# 2. 跑 custom 与 deepseek 各 10 轮(每轮 JSONL 行 + 末尾 summary 一起写文件;summary 在最后,
#    grep '^{"round"' 可拆出明细行)
uv run python docs/benchmarks/bench_first_token.py \
  --base-url http://127.0.0.1:8662/v1 \
  --api-key "$ZHENGUO_BENCH_KEY" \
  --provider custom --model gpt-5.5 --rounds 10 \
  > docs/benchmarks/bench-z5-pre-custom.jsonl
uv run python docs/benchmarks/bench_first_token.py \
  --base-url http://127.0.0.1:8662/v1 \
  --api-key "$ZHENGUO_BENCH_KEY" \
  --provider deepseek --model deepseek-chat --rounds 10 \
  > docs/benchmarks/bench-z5-pre-deepseek.jsonl
# 3. 同步抓 latency trace(Z5.0 新增 /api/status 字段)
curl -s http://127.0.0.1:8662/api/status | jq .latency > docs/benchmarks/latency-z5-pre-status.json
```

(`model` 名按 Z0 baseline 沿用 `custom=gpt-5.5` / `deepseek=deepseek-chat`,若 endpoint 已变需以
实际可用 model 为准。`ZHENGUO_BENCH_KEY` 是临时 home 里写入 config 的 token。)

数据汇总写 `docs/benchmarks/latency-z5-pre.md`,表格列:provider / model / p50 / p95 / total p50 /
total p95 / 与 Z0 baseline 差(占比)。**Z5-pre baseline 一旦落地,Z5 的整体验收用它而非 Z0**。

**Z5.0 验收**:
- `_handle_message` 调用 1 次 → ring buffer 多 1 条
- `/api/status` 返回 `latency` 段非空
- log 中出现 `latency_trace` 行 + JSON 字段齐全
- pytest 不引入新 failure(本步本身极轻量,主要是测试中需要 stub 时钟)

---

### Z5.1 — LLM 客户端复用(按 Z5-pre 数据决定深度)

**默认目标**:在 Z5-pre 数据显示 TLS handshake / TCP slow start 是显著贡献(≥ 100 ms / 调用)
时启用本子项;否则降级为只做 anthropic 推理热路径单点。

**改动**(候选清单,按 Z5-pre 实测命中再决定):

| 候选 | 文件 | 说明 |
|---|---|---|
| anthropic 推理路径 client 复用 | `agent/anthropic_adapter.py:621`(`_anthropic_sdk.Anthropic(**kwargs)`) | 把 client 实例化按 `(api_key_hash, base_url, headers_signature)` cache 到模块级 dict(LRU,上限 8 个 entry),session 销毁不立即关闭。**注意**:OAuth token 与普通 API key 路径要分桶 cache,避免身份串扰 |
| OpenAI-兼容 provider client 复用 | `plugins/model-providers/{custom,deepseek,openai-codex,kimi-coding,minimax,zai}/__init__.py` | 各自把 `OpenAI(...)` / `AsyncOpenAI(...)` 实例迁到模块级单例 + `(api_key_hash, base_url)` 缓存。OpenAI SDK 默认 httpx client 内部已带连接池,只要实例复用即可获 keep-alive |
| anthropic plugin `/v1/models` 探测 | `plugins/model-providers/anthropic/__init__.py:5-30` | 把 `urllib.request.urlopen` 换 `httpx.get` + 模块级 client。**优先级最低**:这是启动期一次性调用,与首 token 延迟无关,仅做收尾 |

**验证**:Z5.1 commit 完成后,跑 Z5.0 同样的 bench 命令,数据写
`docs/benchmarks/bench-z5-after-5.1-{provider}.jsonl`,在 `latency-z5.md` 加 "Z5.1 after" 行。
用 `ss -i sport = :443` 或 `tcpdump -n port 443 -c 50` 抽样确认 keep-alive 生效(相同
`(local_port, remote_port)` 跨多次 bench 请求复用)。

---

### Z5.2 — AIAgent 初始化优化(按 Z5-pre 数据决定深度)

**前提**:gateway 已经有 `_aiagent_cache` LRU(L1225-L1294),热路径其实复用得不错。本子项的
关键是确认**冷启动**(LRU miss / 首次 session)成本以及 LRU 满后 eviction 的成本。

**改动候选**:

| 候选 | 文件 | 说明 |
|---|---|---|
| Tool schema 编译模块级化 | `agent/run_agent.py` `AIAgent.__init__` 中 tool schema 构造代码段 | 把不依赖 session 的 schema 编译结果挂到模块级 `@lru_cache` |
| System prompt 模板预编译 | `agent/prompt_builder.py` | Z4 已经把 skill 段过滤进 cache(L832-834 LRU + 磁盘 snapshot),本步检查是否还有其它 prompt 段(`build_system_prompt` 主体)能预拼 |
| LRU 命中率埋点 | `gateway/run.py:1250-1294` | 在 `_aiagent_cache` get/put 处加 hit/miss 计数,`/api/status` 暴露,作为后续评估依据 |

**验证**:`/api/status` 中 LRU hit 比 ≥ 90%(连发 10 条同 session 消息后);若 < 50%,先排查
cache key 是否过粗。

---

### Z5.3 — SQLite WAL 复核(**原计划目标已上游实现,本子项重定位为审计**)

**重定位理由**:`hermes_state.py:128-176` 的 `apply_wal_with_fallback` 与 `_execute_write` 已经
覆盖 SessionDB 主路径,kanban_db 也复用同一函数。无需新增 WAL 切换代码。

**本子项实际做**:

1. **审计**:`grep -rn "sqlite3.connect\|.connect(" --include='*.py' . | grep -v "/source/\|/.venv/"`
   找出未走 `apply_wal_with_fallback` 的 sqlite 连接点
2. 对每个命中的连接点,判断是否需要 WAL(只读连接可跳过);如需,调用现有
   `apply_wal_with_fallback(conn, db_label="<label>")`
3. **指标**:开个简单的 sqlite 并发读写微基准(`tests/perf/test_sqlite_concurrency.py`,
   non-essential 不入 baseline pytest),确认 WAL 与 DELETE 模式下并发吞吐差异
4. **报告**:把审计结果与微基准数据写入 `docs/benchmarks/sqlite-wal-audit.md`

**预期**:大概率本子项是 zero-code-change,只产文档。如果发现遗漏连接点,改动落地后跑一次
Z5.0 bench 确认无回归。

---

### Z5.4 — Latency `/api/status` 持久化与可视化

**前提**:Z5.0 已经把 ring buffer + `/api/status` 暴露做好。本子项做"长跑下不丢"。

**改动**:

| 文件 | 改动 |
|---|---|
| `agent/latency_trace.py`(Z5.0 新建) | 新增 `flush_to_disk()`(每 100 条或每 60s),落 `~/.zhenguo/latency-trace.jsonl`(rotate 到 10 MB) |
| `web/src/pages/StatusPage.tsx`(若不存在则在 SkillsPage 同级新建) | 拉取 `/api/status` 的 latency 段,显示 p50/p95 + 最近 30 条 trace 折线 |
| i18n 三语言新增对应文案 | `web/src/i18n/{zh,en,zh-hant}.ts` |

**验证**:`cd web && npm run build` 通过;`uv run zhenguo dashboard --port 9119` 后访问
`/status` 页面看到 latency 图。

**降级路径**:如果 Z5 时间吃紧,本子项的 web 部分可推迟到 Phase Z7,只保留 `flush_to_disk`
后端能力。

---

### Z5.5 — 上下文裁剪策略复核(按 Z5-pre 数据决定是否做)

**前提**:Z3/Z4 之后 prompt 已显著瘦身,`agent/context_compressor.py` 与
`agent/context_engine.py` 已有现成的 trim/compress 逻辑。本子项需要先确认现有策略阈值是否过宽。

**改动候选**:

| 候选 | 文件 | 说明 |
|---|---|---|
| 阈值审计 | `agent/context_compressor.py` / `agent/context_engine.py` | grep `max_tokens` / `threshold` / `trim`,梳理触发条件 + 现有默认阈值,写入 `docs/development/context-trim-audit.md` |
| 阈值调参(若审计发现过宽) | 同上 | 默认阈值下调(具体数字按 Z5-pre baseline 数据反推 — 选一个超长 session 测一组首 token,看 trim 触发前后差异),`config.yaml` 暴露用户覆盖 |

**注意**:必须保留首条 system prompt + 最近 N 轮,只砍中间;否则 agent 会丢上下文。这一约束
已是现有 `context_compressor.py` 的不变量,本子项不破坏。

**验证**:构造一条 > 32k token 的 session(可用现有 fixture 拼接),触发 trim 前后跑 bench,
首 token p50 下降 ≥ 50 ms 才合并;否则只产审计文档,不改阈值。

---

## 3. 执行顺序

1. **Z5.0**(必做,1 天):埋点 + ring buffer + `/api/status` + Z5-pre baseline 数据
   → commit 1
2. **审视 Z5-pre 数据**:决定 5.1 / 5.2 / 5.5 的最终范围,在
   `docs/development/phase-z5-notes.md` 草稿里记"实际开工范围 vs 计划清单"
3. **Z5.1**(0.5 ~ 1 天,看范围):provider client 复用 → commit 2
4. **Z5.2**(0.5 ~ 1 天,看范围):AIAgent 初始化优化 + LRU 埋点 → commit 3
5. **Z5.3**(0.25 ~ 0.5 天):WAL 审计 + 文档 → commit 4(大概率无代码改动)
6. **Z5.5**(0.25 ~ 0.5 天):context trim 审计 ± 阈值调参 → commit 5(可能仅文档)
7. **Z5.4**(0.5 ~ 1 天,可选):latency 落盘 + web 页面 → commit 6
8. **Z5 整体验收**(0.5 天):Z5-after bench + 写 notes,大纲 §10 状态改"已完成"

**commit 拆分原则**:每个子项一个 commit,bench 数据与文档单独 commit,便于 `git revert` 单
个优化时不影响数据归档。

---

## 4. 验收

### 4.1 静态检查

- `uv run python -m compileall -q agent gateway zhenguo_cli tools plugins` 通过
- `cd web && npm run build` 通过(若 Z5.4 web 段落地)
- `grep -rn "urllib.request" plugins/model-providers/` 命中行数下降(或归零,看 Z5.1 范围)
- `grep -rn "OpenAI(" plugins/model-providers/` 命中行数等于"模块级单例工厂"行数(每个 provider
  一处)

### 4.2 运行时

- `uv run zhenguo --version` 通过
- `uv run zhenguo doctor` 无新 warning
- `uv run zhenguo gateway run` 启动后跑 `/api/status`,`latency` 段返回非空
- 单条消息测试:发一条 ping,gateway log 中 1 条 `latency_trace` 日志,字段齐全

### 4.3 Latency 对比(**关键验收**)

按 Z5.0 同套 bench 命令,跑 Z5-after 数据写
`docs/benchmarks/bench-z5-after-{custom,deepseek}.jsonl` + `docs/benchmarks/latency-z5.md`。

**目标**:
- 与 **Z5-pre baseline** 对比:p50 首 token 下降 ≥ 20%(等价 ≤ baseline 80%)
- 至少一个 provider 命中目标即视为 Z5 整体验收通过;两个 provider 都未命中需在 notes 说明原因
  并附后续 Phase 跟进项
- 与 Z0 baseline 对比作为副指标,数据列在表格但不作硬性卡点(因 Z1~Z4 已大幅改写代码,直接对比
  Z0 不公允)

### 4.4 pytest 对比

按大纲 §3.5 两步法(命令本节内联,与大纲一致):

- **Step A 主 baseline**:
  ```bash
  uv run pytest tests -n auto --tb=line -p no:cacheprovider \
    --ignore=tests/run_agent/test_provider_parity.py \
    --ignore=tests/run_agent/test_real_interrupt_subagent.py \
    --ignore=tests/run_agent/test_context_token_tracking.py \
    --ignore=tests/run_agent/test_codex_app_server_integration.py
  ```
- **Step B 慢文件**:
  ```bash
  uv run pytest -n auto --tb=line -p no:cacheprovider \
    tests/run_agent/test_provider_parity.py \
    tests/run_agent/test_real_interrupt_subagent.py \
    tests/run_agent/test_context_token_tracking.py \
    tests/run_agent/test_codex_app_server_integration.py
  ```
- 合并保存到 `docs/benchmarks/pytest-z5.log`,与 `pytest-z4.log` 对比 **净新增 failure = 0**

### 4.5 文档同步

新建 `docs/development/phase-z5-notes.md`,登记:

- **Scope Decision**:Z5-pre baseline 数据 + 据此决定的每个子项实际范围(vs 本计划清单)
- **Code Changes**:每个 commit 的改动文件清单 + 关键 diff 摘要(引用本计划 §2 子项编号即可)
- **Test Changes**:改动的测试文件清单
- **Verification**:compileall / npm build / pytest 两步结果 / **bench 对比表(Z5-pre vs Z5-after,
  分 provider)**
- **Followups**:未在本 Phase 完成的子项或发现的新热点(归到 Z6/Z7 或新立 Phase)

大纲 §10(Phase Z5)状态从"计划"改为"已完成(2026-05-XX),验收记录见
`docs/development/phase-z5-notes.md`"。

---

## 5. 风险与回滚

| 风险 | 兜底 |
|---|---|
| Z5.1 anthropic client 模块级 cache 在多账号场景串扰 | cache key 包含 `(api_key_hash, base_url, headers_signature)`;OAuth token 与 API key 分桶;LRU 上限 8 防内存膨胀;单元测试覆盖"同 base_url 不同 api_key 不复用"用例 |
| Z5.1 OpenAI SDK client 模块级化导致 httpx 连接池在 fork(multiprocessing)后失效 | gateway 当前是 asyncio 单进程,无 fork 需求;若未来引入 multiprocessing,需在 child 启动钩子里重置 cache(写入 `agent/run_agent.py` 注释提醒) |
| Z5.2 prompt 预编译误伤 Z4 已建立的 enabled-set cache | Z4 已有 cache key 包含 `tuple(sorted(enabled))`,Z5.2 不动 skill 段过滤路径,只针对 prompt 模板固定部分 |
| Z5 优化反而恶化某 provider | 每个子项独立 commit + 独立 bench 数据,数据回退则 `git revert <commit>` |
| latency 埋点本身成为额外开销 | 用 `time.monotonic_ns()`(纳秒级单调时钟,~30 ns/call),ring buffer 用 `collections.deque(maxlen=256)`,无锁(单线程 asyncio);开销 < 1 µs/请求 |
| `/api/status` 端点被外网访问探测 | 沿用现有 gateway auth(若已 auth-required);若是 `0.0.0.0` 监听需在 notes 提醒部署侧加防护(本 Phase 不改 auth 逻辑) |

---

## 6. 估时

| 子项 | 估时 | 备注 |
|---|---|---|
| Z5.0 埋点 + Z5-pre baseline | 1 天 | 必做前置 |
| Z5.1 client 复用 | 0.5 ~ 1 天 | 按 Z5-pre 数据收范围 |
| Z5.2 AIAgent 初始化 | 0.5 ~ 1 天 | 按 Z5-pre 数据收范围 |
| Z5.3 WAL 审计 | 0.25 ~ 0.5 天 | 大概率纯文档 |
| Z5.5 context trim 审计 | 0.25 ~ 0.5 天 | 大概率纯文档 ± 阈值微调 |
| Z5.4 latency 落盘 + UI | 0.5 ~ 1 天 | 可选,可推迟到 Z7 |
| Z5 整体验收 + 文档 | 0.5 天 | bench + notes + 大纲 |

合计:**3.5 ~ 5.5 天**(原立项大纲 §10 估时 1-2 周。因 WAL 已上游实现、Z3/Z4 prompt 已瘦身,
预计实际接近下限)。
