# Phase Z6 — Config Schema 收敛 完成记录

> 完成日：2026-05-17
> 大纲对应：`docs/development/zhenguo-立项大纲.md` §11
> 计划：`docs/development/phase-z6-plan.md`

## 1. 结论

Z6 完成。`DEFAULT_CONFIG` 删掉 Z3 遗留的死 `bedrock` 区块、IRC 平台 env
从硬编码列表迁移到 plugin manifest 注入器、`_config_version` 23 → 24
并补一段 migration 把用户 config.yaml 中残留的 `bedrock` 顶层 key 安全
删除。dashboard 设置页（`/api/config/schema`）随 `DEFAULT_CONFIG` 自动
收敛，不再出现 `bedrock.*` 死字段；setup / env 页面也不再展示
Bedrock 专用 `AWS_REGION` / `AWS_PROFILE`，生成的 fallback 注释不再
推荐已删除的 `bedrock` provider。

## 2. 落地动作（diff 概览）

| 项 | 改动 | 文件 |
|---|---|---|
| (a) | 删除 `DEFAULT_CONFIG.bedrock`（region / discovery / guardrail，共 16 行） | `zhenguo_cli/config.py` |
| (b) | `auxiliary.vision.provider` 注释去掉已删的 `nous`，改写为 "auto \| openrouter \| codex \| custom" | `zhenguo_cli/config.py` |
| (c) | 删除 `OPTIONAL_ENV_VARS` 中 5 个硬编码 `IRC_*` 条目；改由 `plugins/platforms/irc/plugin.yaml` 的 `_inject_platform_plugin_env_vars()` 注入 | `zhenguo_cli/config.py` |
| (d) | 删除 `_EXTRA_ENV_KEYS` 中 7 个 IRC_* key（`IRC_SERVER` / `IRC_PORT` / `IRC_NICKNAME` / `IRC_CHANNEL` / `IRC_USE_TLS` / `IRC_SERVER_PASSWORD` / `IRC_NICKSERV_PASSWORD`） | `zhenguo_cli/config.py` |
| (e) | `_config_version` 23 → 24 | `zhenguo_cli/config.py` |
| (f) | `migrate_config` 新增 23 → 24 段，幂等删除用户 config.yaml 中残留的 `bedrock` 顶层 key | `zhenguo_cli/config.py` |
| (g) | 删除 Bedrock 专用 `AWS_REGION` / `AWS_PROFILE` env 提示 | `zhenguo_cli/config.py` |
| (h) | fallback 注释删除已删 `bedrock` provider 示例 | `zhenguo_cli/config.py` |
| (i) | 补齐 `IRC_HOME_CHANNEL_NAME` plugin manifest 声明 | `plugins/platforms/irc/plugin.yaml` |
| (j) | 新增 11 个回归用例，覆盖 (a) ~ (i) | `tests/zhenguo_cli/test_phase_z6_config_pruning.py` |

净行数以 `git diff --stat` 为准。

## 3. 审计留痕（已查证保留的 vs 删除的）

### 3.1 DEFAULT_CONFIG 顶层 53 个 key 逐项验证

只有 `bedrock` 在 Z3 之后零生产引用：

- `agent/usage_pricing.py` 里出现的 `bedrock` 字符串是 hardcoded pricing
  catalog 数据（与 LLM provider 解耦），不读 config。
- `tests/agent/transports/test_codex_app_server_runtime.py:89` 仅以
  字符串 `"bedrock"` 作为 provider 名做路由测试，与配置无关。
- `tests/zhenguo_cli/test_doctor_dedicated_provider_skip.py` 已断言
  bedrock 不在 doctor 列表，与 Z6 删除方向一致。

其余 52 个 key 全部有生产代码消费点（`grep -r` 核实）。`openrouter`
区块虽然 plugin 已删，但 `agent/auxiliary_client.build_or_headers`
仍在 `custom` provider 命中 `openrouter.ai` host 时读取，保留。

### 3.2 OPTIONAL_ENV_VARS 复核

- IRC env 是仓库里唯一"plugin 自带 manifest 但同时被核心硬编码"的双源
  case，Z6 修正后剩余 plugin 平台（google_chat / line / simplex / teams）
  全部走 manifest 单源。删除前后行为对比：

  ```
  # 删除前（仅硬编码 5 个）
  IRC_SERVER, IRC_CHANNEL, IRC_NICKNAME,
  IRC_SERVER_PASSWORD, IRC_NICKSERV_PASSWORD
  # 删除后（plugin 注入 11 个，含 IRC_PORT / IRC_USE_TLS /
  # IRC_ALLOWED_USERS / IRC_ALLOW_ALL_USERS / IRC_HOME_CHANNEL /
  # IRC_HOME_CHANNEL_NAME 这些此前缺漏或隐式读取的 key）
  ```

  反而比之前更全。回归测试覆盖这点。

- Bedrock 专用 env（`AWS_REGION` / `AWS_PROFILE`）没有 zhenguo 生产代码
  消费点，且 Bedrock provider flow 已在 Z3 变成 removed stub；Z6 删除这
  两个 setup / dashboard 提示项，避免用户看到不可用 provider 的配置入口。

- LLM provider 系列 env（`OPENROUTER_API_KEY` / `XAI_API_KEY` /
  `GEMINI_API_KEY` / `NVIDIA_API_KEY` 等）在 Z3 删 plugin 之后仍被
  `agent/auxiliary_client`、`zhenguo_cli/models`、`zhenguo_cli/doctor`、
  `zhenguo_cli/status`、host-detection header 注入路径大量引用，**保留**。
  这些字段是 host-based routing 的关键，不属于"schema 死字段"。

### 3.3 skills.disabled / skills.platform_disabled

不在 `DEFAULT_CONFIG`（只暴露 `skills.enabled` 等），由
`agent/skill_utils._normalize_string_set` + `cfg_get` 用 `default=None`
fallback 读取，Z4 之后作为 deny-override 兜底保留。`/api/config/schema`
不会暴露这两个隐式字段——符合 Z4 决策（"checked = enabled"，deny 列表
是 escape hatch，不进设置页表单），无需 Z6 改动。

## 4. 验收数据

### 4.1 pytest 两步法（§3.5）

| 阶段 | 结果 | 日志 |
|---|---|---|
| Step A（主 baseline，忽略 4 个 slow file） | **18,663 passed / 27 failed / 163 skipped / 9 errors** (12 min 13 s) | `docs/benchmarks/pytest-z6-stepA.log` |
| Step B（4 个 slow file 单独跑） | **92 passed / 1 failed** (3 min 6 s) | `docs/benchmarks/pytest-z6-stepB.log` |

**Z6 净新增 failure = 0**。对比 Z5 baseline（`docs/benchmarks/pytest-z5.log`，33 failed）：

- Z6 比 Z5 少 5 个失败、多 15 个 passed。
- diff 出来的"15 个 Z6 net-new" 全部在
  `tests/zhenguo_cli/test_backup.py` (13) +
  `test_codex_cli_model_picker.py::test_normal_path_still_works` +
  `test_update_hangup_protection.py::TestInstallHangupProtection::test_wraps_stdout_and_stderr_with_mirror`。
  孤立跑这三个文件：`117 passed in 11.99s`，确认全部属 §3.5.4
  "profile / home 环境隔离 + parallel 调度" 历史 flake，**非 Z6 引入**。
- Z6 顺手"修好"的 20 个失败：`tests/zhenguo_cli/test_set_config_value.py`
  整组 + `test_streaming_call_recreates_closed_shared_client_before_request`，
  同样是 flake 当轮没复现，非 Z6 主动修复，不计入功劳。
- Step B 仍剩 `test_interrupt_child_during_api_call` 1 例（Z3 起 WSL 既有 flake，§3.5.4 已录）。

### 4.2 Z6 targeted 回归

`tests/zhenguo_cli/test_phase_z6_config_pruning.py`：**11 passed**。

`tests/zhenguo_cli/`（孤立跑）：3285 passed, 29 skipped, 10 failed —
全部属 §3.5.4 历史 parallel/env 噪声，已逐条孤立验证：

- `test_kanban_boards.py`（7 例）：单独跑 `pytest tests/zhenguo_cli/test_kanban_boards.py`
  全过（50 passed），WSL 并发噪声，非 Z6 引入。
- `test_set_config_value.py::TestExplicitAllowlist[3 keys]`：单独跑
  `pytest tests/zhenguo_cli/test_set_config_value.py::TestExplicitAllowlist`
  全过（13 passed），同上。

### 4.3 模块加载 / `/api/config/schema` 卫生

```
$ uv run python -c "from zhenguo_cli.config import DEFAULT_CONFIG; print(DEFAULT_CONFIG['_config_version'])"
24
$ uv run python -c "from zhenguo_cli.config import DEFAULT_CONFIG; print('bedrock' in DEFAULT_CONFIG)"
False
$ uv run python -c "from zhenguo_cli.config import _EXTRA_ENV_KEYS; print([k for k in _EXTRA_ENV_KEYS if k.startswith('IRC_')])"
[]
$ uv run python -c "from zhenguo_cli.config import OPTIONAL_ENV_VARS; print('IRC_SERVER' in OPTIONAL_ENV_VARS, 'IRC_PORT' in OPTIONAL_ENV_VARS)"
True True
$ uv run python -c "from zhenguo_cli.config import OPTIONAL_ENV_VARS; print('AWS_REGION' in OPTIONAL_ENV_VARS, 'AWS_PROFILE' in OPTIONAL_ENV_VARS, 'IRC_HOME_CHANNEL_NAME' in OPTIONAL_ENV_VARS)"
False False True
$ uv run python -c "from zhenguo_cli.web_server import CONFIG_SCHEMA; print([k for k in CONFIG_SCHEMA if k.startswith('bedrock.')])"
[]
```

## 5. 后续候选

- **OPTIONAL_ENV_VARS 二次瘦身**：21 个真正零代码引用的死 env（如
  `NOUS_BASE_URL`、`HF_BASE_URL`、`AZURE_FOUNDRY_BASE_URL`、
  `OPENCODE_*_BASE_URL`、`STEPFUN_BASE_URL`、`ARCEE_BASE_URL`、
  `GMI_BASE_URL`、`XIAOMI_*`）可在 Z6.1 / Z7 期间一次再剪。Z6 保守留下。
- **`/api/config/schema` 增加 deprecated 注解**：未来若引入 schema 字段
  drop，先在 schema 上加 `deprecated: true`，dashboard 灰显一版本再删，
  避免用户惊讶。当前 zhenguo 没有线上用户，不需要。
- **plugin manifest schema 校验**：当前 `_inject_platform_plugin_env_vars`
  容错过宽（任何 `Exception` 都吞），后期把 schema 合法性校验加进
  `hermes plugins` CLI 比较合适。

## 6. 命令快查

```bash
# 跑 Z6 targeted 回归
uv run pytest tests/zhenguo_cli/test_phase_z6_config_pruning.py -n auto

# 跑两步法（§3.5）
uv run pytest tests -n auto --tb=line -p no:cacheprovider \
  --ignore=tests/run_agent/test_provider_parity.py \
  --ignore=tests/run_agent/test_real_interrupt_subagent.py \
  --ignore=tests/run_agent/test_context_token_tracking.py \
  --ignore=tests/run_agent/test_codex_app_server_integration.py \
  2>&1 | tee docs/benchmarks/pytest-z6-stepA.log

uv run pytest -n auto --tb=line -p no:cacheprovider \
  tests/run_agent/test_provider_parity.py \
  tests/run_agent/test_real_interrupt_subagent.py \
  tests/run_agent/test_context_token_tracking.py \
  tests/run_agent/test_codex_app_server_integration.py \
  2>&1 | tee docs/benchmarks/pytest-z6-stepB.log
```
