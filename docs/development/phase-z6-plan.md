# Phase Z6 — Config Schema 收敛 计划

> 起草日：2026-05-17
> 状态：完成
> 大纲对应：`docs/development/zhenguo-立项大纲.md` §11

## 1. 目标

清理 `DEFAULT_CONFIG` 与 `OPTIONAL_ENV_VARS` 里 Z2/Z3 已删 IM / provider
遗留的死字段，让 dashboard 设置页 (`/api/config/schema`) 与 `hermes setup`
env 提示流不再出现可配置但代码不消费的孤儿字段。

zhenguo 没有上游 hermes 老用户存量，无需写 hermes → zhenguo 数据迁移；
但仍需要给迁移过的 zhenguo 老 profile 留一个最小 migration 钩子。

## 2. 审计结论

### 2.1 DEFAULT_CONFIG 顶层 53 个 key 复核

绝大多数 key 都有代码消费点（grep verify）。死 / 半死区块只剩一处：

- **`bedrock` 区块** —— `bedrock.region` / `bedrock.discovery` / `bedrock.guardrail`
  全部零生产代码引用（pricing catalog `agent/usage_pricing.py` 是另一面：
  字典数据，不读 config）。Z3 已删除 `plugins/model-providers/bedrock/`
  以及 doctor 里的专用通道，但配置块漏删。**删除**。

`openrouter` 区块（`response_cache` / `response_cache_ttl` / `min_coding_score`）
**保留** —— 用户用 `custom` provider 指向 `openrouter.ai` 时，
`agent/auxiliary_client.build_or_headers` 仍按这个配置注入响应缓存 headers。
此通道并未跟随 openrouter plugin 一起被移除。

`auxiliary.vision.provider` 注释 `# auto | openrouter | nous | codex | custom`
里有已删的 `nous`，**更新注释**去掉 nous。
其余 `auxiliary.<task>.provider` 注释复用同一格式，统一一次。

### 2.2 OPTIONAL_ENV_VARS 106 个 key 复核

- 真正"代码已无引用 + 仅供 deleted plugin"的硬编码 IM 项：5 个 `IRC_*`
  （`IRC_SERVER` / `IRC_CHANNEL` / `IRC_NICKNAME` /
  `IRC_SERVER_PASSWORD` / `IRC_NICKSERV_PASSWORD`）。

  IRC 平台 plugin 已迁到 `plugins/platforms/irc/plugin.yaml`，并自带
  `requires_env` / `optional_env`，`_inject_platform_plugin_env_vars()`
  在模块加载时把这些条目灌进 `OPTIONAL_ENV_VARS`（line 4925 用
  "hardcoded entry wins" 兜底）。**删除硬编码**后，UI/setup 仍能看到
  IRC env，只是来源转成 plugin manifest，避免双源。

- Bedrock 专用 env（`AWS_REGION` / `AWS_PROFILE`）在 Z3 删除 provider 后
  已无 zhenguo 生产代码消费点，只会让 setup / dashboard 继续展示已删
  provider 的配置入口。**删除**。

- LLM provider 系列 env（OPENROUTER / GEMINI / XAI / NVIDIA …）
  生产代码侧仍大量引用（`build_or_headers`、`zhenguo_cli/models.py`、
  doctor 的 dedicated checks、custom provider host detection 等等），
  即使 Z3 已删 plugin，env 名本身仍是 host 路由 / header 注入的关键。
  **保留**，留待具体 host 拆解时再单独 sweep（超出 Z6 范围）。

### 2.3 生成 config 注释复核

`save_config()` 自动写出的 fallback 注释里仍列出已删的 `bedrock`
provider。该注释会落进用户 `config.yaml`，属于同一类 schema / setup
误导项。**删除 bedrock 注释行**；`nous` 仍有 OAuth provider 流程，保留。

### 2.4 `_EXTRA_ENV_KEYS` 复核

`zhenguo_cli/config.py:98` 的 `_EXTRA_ENV_KEYS` 同样硬编码了 5 个 `IRC_*`
+ `IRC_PORT` + `IRC_USE_TLS`（共 7 个）。这是 setup/list 流程视为"非
OPTIONAL_ENV_VARS 但合法"的扩展集合，IRC 转 plugin-owned 后无需在这里
再列。**删除 IRC_*** 7 个 key。

同时补齐 `plugins/platforms/irc/plugin.yaml` 中 adapter 已读取的
`IRC_HOME_CHANNEL_NAME`，保证 IRC env 展示/allowlist 来源完整落在 plugin
manifest。

### 2.5 skill schema

`skills.disabled` / `skills.platform_disabled` 不在 DEFAULT_CONFIG，但被
`agent/skill_utils.py:165` / `zhenguo_cli/skills_config.py` 用 `cfg_get`
读取，默认 fallback 空集，Z4 之后作为 deny-override 兜底。无 schema 改动
需求，**保持现状**，dashboard 设置页不会显示（因不在 DEFAULT_CONFIG）。

### 2.6 `_config_version`

Z6 引入一次结构性删除（`bedrock` 区块），需要一个 migration 钩子把用户
config.yaml 中残留的 `bedrock:` 顶层 key 删掉。**bump 23 → 24**，
`migrate_config` 增加 `current_ver < 24` 段。

## 3. 实施清单

| 项 | 文件 | 动作 |
|---|---|---|
| (a) | `zhenguo_cli/config.py` DEFAULT_CONFIG | 删除 `bedrock` 区块 |
| (b) | `zhenguo_cli/config.py` `auxiliary.vision.provider` 注释 | 去掉 `nous`，注释统一 |
| (c) | `zhenguo_cli/config.py` OPTIONAL_ENV_VARS | 删除 5 个硬编码 `IRC_*`，删除 Bedrock 专用 `AWS_REGION` / `AWS_PROFILE` |
| (d) | `zhenguo_cli/config.py` `_EXTRA_ENV_KEYS` | 删除 7 个 `IRC_*` |
| (e) | `zhenguo_cli/config.py` `_config_version` | 23 → 24 |
| (f) | `zhenguo_cli/config.py` `migrate_config` | 新增 `current_ver < 24` 段，删除用户 `bedrock` 顶层 key |
| (g) | `zhenguo_cli/config.py` fallback 注释 | 删除已删 `bedrock` provider 示例 |
| (h) | `plugins/platforms/irc/plugin.yaml` | 补齐 `IRC_HOME_CHANNEL_NAME` manifest 声明 |
| (i) | `tests/zhenguo_cli/test_phase_z6_config_pruning.py` | 新增回归：bedrock 不在 default、Bedrock AWS env 不在 OPTIONAL_ENV_VARS、IRC 不在硬编码 OPTIONAL_ENV_VARS 但通过 plugin 注入仍存在、`_config_version` 为 24、migration 24 删 bedrock、生成 config 注释不再出现 bedrock |

## 4. 风险

- IRC 测试（`tests/zhenguo_cli/test_setup_irc.py`、`tests/gateway/test_irc_adapter.py`）
  都通过 `platform_registry` 或直接 `monkeypatch.setenv` 进行，不依赖
  OPTIONAL_ENV_VARS 硬编码，**风险低**。
- `_EXTRA_ENV_KEYS` 是 sanitize / env 列表的 allowlist；IRC env 不在
  允许集合后，用户已有 `.env` 中的 `IRC_*` 行不会被代码清理（sanitize
  保持原值），plugin 注入仍把它们当作 `OPTIONAL_ENV_VARS` 成员，所以
  setup/UI 显示不变。
- migration 24 仅删除 `bedrock` 顶层 key；幂等、可重入。

## 5. 验收

- `pytest` §3.5 两步法，与 Z5 baseline 对比净新增 failure = 0
- `python -c "from zhenguo_cli.config import DEFAULT_CONFIG, OPTIONAL_ENV_VARS; assert 'bedrock' not in DEFAULT_CONFIG; assert 'IRC_SERVER' in OPTIONAL_ENV_VARS"`
  （IRC 通过 plugin 注入仍可见）
- `python -c "from zhenguo_cli.config import OPTIONAL_ENV_VARS; assert 'AWS_REGION' not in OPTIONAL_ENV_VARS and 'AWS_PROFILE' not in OPTIONAL_ENV_VARS"`
- `python -c "from zhenguo_cli.config import _EXTRA_ENV_KEYS; assert not any(k.startswith('IRC_') for k in _EXTRA_ENV_KEYS)"`
- `python -c "from zhenguo_cli.config import DEFAULT_CONFIG; print(DEFAULT_CONFIG['_config_version'])"`
  → `24`
- `/api/config/schema` 响应里不再出现 `bedrock.*` 字段
- `docs/development/phase-z6-notes.md` 完成
