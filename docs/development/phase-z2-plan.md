# Phase Z2 — IM Adapter 减法

立项日：2026-05-16
前置：Phase Z1 / Z1.5 已完成；Docker 代码侧拆除 notes 已验收。
目标：把 `gateway/platforms/` 从 28 个 adapter 砍到 7 个保留集，删除对应 `tests/gateway/` 测试与跨模块引用，让 `zhenguo gateway run` 在删后仍能启动且测试无新增 failure。

> 与立项大纲 §7（Phase Z2）保持一致；本文细化到具体文件、引用清理顺序与验收 grep。

---

## 1. 设计前提与边界

- **保留集严格按大纲 §6.1**：7 个生产 adapter + 3 个基础设施模块。任何不在保留集中的 adapter 都视为删除目标。
- **Schema 不收敛**：`~/.zhenguo/config.yaml` 中已删 adapter 的 YAML 字段在 Z2 范围内**保持容忍**——读取时不应抛异常，但相关 env-bridge / handler 代码必须删除（Z6 再做完整 schema 收敛，对照大纲 §11）。
- **`gateway/config.py::Platform` 枚举**：保留集对应的枚举成员保留；删除集对应的枚举成员**删除**。删除会让旧 `~/.zhenguo/sessions/*.json` 中 `platform: "discord"` 这类反序列化分支不命中——保留 base.py 默认分支即可，不构造兼容层。
- **`tools/yuanbao_tools.py`**：作为面向 yuanbao 协议的专用工具整体删除；`tools/send_message_tool.py` 的 yuanbao/discord/slack/whatsapp/qqbot/matrix/signal 分支按"切片删除"处理，保留集相关分支保留。
- **`zhenguo_cli/commands.py`**：`discord_skill_commands*` / `slack_*` / `_SLACK_RESERVED_COMMANDS` 等 discord/slack 专用 helper 整段删除。
- **CLI side effect**：`zhenguo gateway run` 启动时按 `gateway/run.py::start_*` 顺序触发 adapter 注册；删除 import 后必须确保 `start` 路径上没有残留 `try: from gateway.platforms.discord import ...` 这种"尝试性 import"的失败路径漏写。
- **公网文档 `website/docs/user-guide/messaging/`**：本仓库已在 Z0 删除上游 public website，无需再处理（大纲 §6.2 该步骤已隐式失效，notes 中显式登记）。

### 1.1 待用户决策项

- **`gateway/platforms/msgraph_webhook.py`** 不在大纲 §6.1 保留列表，也不在删除列表中。本计划默认将其与 `webhook.py` 区分对待——`msgraph_webhook.py` 属于"特定厂商绑定的 webhook 适配器"，倾向**删除**。如用户回复保留，则将其加入保留集（仅需恢复 import）。

---

## 2. 范围清单

### 2.1 IM Adapter 文件（必删）

| 路径 | 处理 |
|---|---|
| `gateway/platforms/bluebubbles.py` | 整文件删除 |
| `gateway/platforms/dingtalk.py` | 整文件删除 |
| `gateway/platforms/discord.py` | 整文件删除 |
| `gateway/platforms/homeassistant.py` | 整文件删除 |
| `gateway/platforms/matrix.py` | 整文件删除 |
| `gateway/platforms/mattermost.py` | 整文件删除 |
| `gateway/platforms/qqbot/` | 整目录删除（`__init__.py` / `adapter.py` / `chunked_upload.py` / `constants.py` / `crypto.py` / `keyboards.py` / `onboard.py` / `utils.py`）|
| `gateway/platforms/signal.py` + `signal_rate_limit.py` | 整文件删除 |
| `gateway/platforms/slack.py` | 整文件删除 |
| `gateway/platforms/sms.py` | 整文件删除 |
| `gateway/platforms/weixin.py` | 整文件删除 |
| `gateway/platforms/whatsapp.py` | 整文件删除 |
| `gateway/platforms/yuanbao.py` + `yuanbao_media.py` + `yuanbao_proto.py` + `yuanbao_sticker.py` | 整文件删除 |
| `gateway/platforms/msgraph_webhook.py` | **待用户决策**（默认删除） |

### 2.2 平台保留集（不动）

| 路径 | 类型 |
|---|---|
| `gateway/platforms/base.py`、`helpers.py`、`_http_client_limits.py` | 基础设施 |
| `gateway/platforms/api_server.py` | OpenAI 兼容 API |
| `gateway/platforms/webhook.py` | 通用 webhook |
| `gateway/platforms/email.py` | 邮件 |
| `gateway/platforms/telegram.py` + `telegram_network.py` | Telegram |
| `gateway/platforms/feishu.py` + `feishu_comment.py` + `feishu_comment_rules.py` | 飞书 |
| `gateway/platforms/wecom.py` + `wecom_callback.py` + `wecom_crypto.py` | 企微 |
| `gateway/platforms/ADDING_A_PLATFORM.md` | 开发指南，删除示例中已不存在的 adapter 引用即可 |

### 2.3 中央注册 / 启动路径（必改）

| 文件 | 处理 |
|---|---|
| `gateway/platforms/__init__.py` | 删除 `QQAdapter` / `YuanbaoAdapter` 的 `__all__` 条目与 `__getattr__` 分支；保留 base/MessageEvent/SendResult。同步删除整段说明性注释中已失效的部分 |
| `gateway/run.py` | 删除所有指向 2.1 中文件的 `import` / `start_*` 注册分支；`platform_registry`、`channel_directory`、`session_context` 的 import 链不动 |
| `gateway/platform_registry.py` | grep 命中后逐个清理（注册表、显示名映射、capability 表）|
| `gateway/config.py::Platform` 枚举 | 删除：`DISCORD` / `WHATSAPP` / `SLACK` / `SIGNAL` / `MATTERMOST` / `MATRIX` / `HOMEASSISTANT` / `SMS` / `DINGTALK` / `WEIXIN` / `BLUEBUBBLES` / `QQBOT` / `YUANBAO` |
| `gateway/config.py` slack/discord/whatsapp/matrix/signal/dingtalk/mattermost/wecom-外的 YAML 加载段（约 §888-1100 之间几百行） | 删除分支；保留集 slack/discord-外的 IM 段全删；wecom/feishu/telegram/email/api/webhook 段保留 |
| `gateway/channel_directory.py` | 删除 `_build_discord` / `_build_slack` / `_build_from_sessions("discord")` / `_build_from_sessions("slack")` / discord-channel 显示分支等；保留 telegram/feishu/wecom 通道扫描 |

### 2.4 CLI 与工具层（必改）

| 文件 | 处理 |
|---|---|
| `zhenguo_cli/commands.py` | 删除 `discord_skill_commands` / `discord_skill_commands_by_category` / `_sanitize_slack_name` / `slack_native_slashes` / `slack_app_manifest` / `slack_subcommand_map` / `_SLACK_RESERVED_COMMANDS` 等 discord/slack 专用 slash 指令注册 helper（含其调用方），其余通用 helper 不动 |
| `zhenguo_cli/gateway.py` | 删除被删 adapter 的健康检查 / 启动信息打印分支（grep 命中后逐处） |
| `tools/yuanbao_tools.py` | 整文件删除 |
| `tools/send_message_tool.py` | 删除 yuanbao / discord / slack / whatsapp / qqbot / matrix / signal / mattermost / sms / dingtalk / homeassistant / weixin / bluebubbles 路由分支；保留 telegram / feishu / wecom / email / api 分支 |

### 2.5 测试文件（必删）

`tests/gateway/` 目录下，全部 49 个被删 adapter 的测试文件按文件名前缀整文件删除：

```
test_bluebubbles.py
test_dingtalk.py
test_discord_*.py            (24 个，按当前 ls 命中)
test_homeassistant.py
test_matrix*.py              (4 个)
test_mattermost.py
test_qqbot.py
test_reload_skills_discord_resync.py
test_signal*.py              (3 个)
test_slack*.py               (4 个)
test_sms.py
test_weixin.py
test_whatsapp_*.py           (4 个)
```

其它涉及被删 adapter 的测试（**仅删除涉及部分**）：

| 文件 | 处理 |
|---|---|
| `tests/test_yuanbao_*.py` | 4 个 yuanbao 顶层测试整文件删除（`test_yuanbao_integration.py` / `test_yuanbao_markdown.py` / `test_yuanbao_pipeline.py` / `test_yuanbao_proto.py`） |
| `tests/gateway/test_voice_command.py` | 仅删除 matrix-voice 子用例 |
| `tests/gateway/test_ws_auth_retry.py` | 仅删除被删 adapter 相关用例 |
| `tests/gateway/test_platform_http_client_limits.py` | 仅删除被删 adapter 相关用例 |
| `tests/gateway/conftest.py` | 删除被删 adapter 相关 fixture |
| `tests/gateway/_plugin_adapter_loader.py` | grep 命中后处理 |

### 2.6 文档与配置 schema 残留（仅做提示）

- `~/.zhenguo/config.yaml` 中如果用户已配置 `discord:` / `slack:` 等段落：Z2 范围内**不动**；保证读取时不抛异常即可。Z6 完整 schema 收敛时再删除字段。
- `gateway/platforms/ADDING_A_PLATFORM.md`：仅删除 example 中引用到已删 adapter 的代码片段，不重写整篇文档。
- `docs/development/zhenguo-立项大纲.md` §7 状态：本文档落地后 Z2 完成时改写为"已完成"。

---

## 3. 执行顺序（建议）

1. **Step 1 — 删 adapter 文件本体**：按 2.1 整文件删除；msgraph_webhook 等用户决策。`git rm` 一气完成。
2. **Step 2 — 删中央注册**：`gateway/platforms/__init__.py`、`gateway/platform_registry.py`、`gateway/run.py` 中所有 import 与注册分支。完成后立即 `uv run python -c "import gateway, gateway.platforms, gateway.platforms.api_server"` 做 sanity check。
3. **Step 3 — 删 channel/config/yaml-bridge**：`gateway/channel_directory.py`、`gateway/config.py`（`Platform` 枚举 + slack/discord/... YAML 加载段）。
4. **Step 4 — 删 CLI 与工具层**：`zhenguo_cli/commands.py`、`zhenguo_cli/gateway.py`、`tools/yuanbao_tools.py`、`tools/send_message_tool.py`。
5. **Step 5 — 删/改测试**：按 2.5 逐文件处理。
6. **Step 6 — 文档扫尾**：`gateway/platforms/ADDING_A_PLATFORM.md`、大纲 §7 状态、`phase-z2-notes.md` 落地。

---

## 4. 验收

### 4.1 静态检查

- `find gateway/platforms -maxdepth 1 -name '*.py' | sort` 输出仅包含保留集（base / helpers / _http_client_limits / api_server / webhook / email / telegram / telegram_network / feishu / feishu_comment / feishu_comment_rules / wecom / wecom_callback / wecom_crypto + `__init__.py`）。
- `grep -rln --include='*.py' 'gateway\.platforms\.\(bluebubbles\|dingtalk\|discord\|homeassistant\|matrix\|mattermost\|qqbot\|signal\|slack\|sms\|weixin\|whatsapp\|yuanbao\)' .` 必须只剩允许的尾巴：
  - `optional-skills/migration/openclaw-migration/scripts/openclaw_to_hermes.py`（一次性历史脚本，允许保留）
  - 测试中"防再现"用 grep 校验（若有，登记为 allowed residual）
- `uv run python -m compileall -q gateway zhenguo_cli tools agent` 通过。
- `uv run python -c "from gateway.platforms import BasePlatformAdapter, MessageEvent, SendResult"` 通过。

### 4.2 运行时

- `uv run zhenguo --version` 通过。
- `uv run zhenguo gateway run --dry-run`（或等价命令）启动到注册阶段后退出，无 `ImportError` / `AttributeError`。如无 dry-run 等价路径，则跑实际启动并人工 Ctrl-C，校验日志中只有保留集 adapter。
- `uv run zhenguo doctor` 不再列出已删 adapter 的状态行。
- 喂一份带 `discord: { ... }` 段落的 `~/.zhenguo/config.yaml` 给 `gateway run`，启动**不报错**（YAML 字段被静默忽略，符合大纲 §6.4 第 3 条）。

### 4.3 pytest 对比

- `uv run pytest -q tests/gateway tests/test_yuanbao_*.py` 全绿（删除后剩下的部分）。
- `uv run pytest -q` 全量运行，结果存为 `docs/benchmarks/pytest-z2.log`。
- 与 `docs/benchmarks/pytest-z1.5.log` 做对比：
  - 已删测试列在 `phase-z2-notes.md` 的 "Deleted Files" 章节；
  - 净新增 failure 应为 0（剩下的 failure 均为 Z1.5 时已存在的污染类型，例如 ACP optional dependency / Discord 无关的 provider/plugin 失败已经随 Z2 删除而归零）。

### 4.4 文档同步

- 新建 `docs/development/phase-z2-notes.md`，登记：
  - Deleted Files（adapter 文件 + 测试文件 + 工具文件 完整清单）
  - Allowed Residuals（OpenClaw 迁移脚本、测试防再现 grep 用例）
  - Verification（grep 结果、compileall 结果、pytest 结果摘要）
  - User Decisions（`msgraph_webhook` 取舍）
- 大纲 §7（Phase Z2）状态从"计划"改写为"已完成（2026-05-XX），验收记录见 `docs/development/phase-z2-notes.md`"。
- `phase-z1-notes.md` / `phase-z1.5-notes.md` 不需更新（Z2 范围与其无交集）。

---

## 5. 风险与回滚

- **风险点 1**：`gateway/config.py::Platform` 枚举删除可能让旧 session 文件 `platform: "discord"` 反序列化抛异常。
  - 兜底：保留 `Platform` 枚举的"未知值容错"——`Platform(value)` 抛 `ValueError` 时退化为 `Platform.UNKNOWN`（如已有该成员）或在 base.py 解析层 `try/except` 走 noop session。Step 3 改完后立即写一个 mock 旧 session JSON 跑一次 `gateway/session.py` 反序列化校验。
- **风险点 2**：`gateway/run.py` 中存在条件 import（例如 `if config.discord.enabled: from gateway.platforms.discord import ...`），grep `gateway.platforms.discord` 可能漏命中。
  - 兜底：Step 2 后跑 `uv run python -c "import gateway.run"` + `uv run pytest -q tests/gateway -x` 短跑一轮。
- **风险点 3**：`tools/send_message_tool.py` 的路由表是 dict 字面量，删除分支后默认路由必须落到 `error: unknown platform`。
  - 兜底：Step 4 中给 send_message_tool 增加一条针对 `unknown platform` 的单元测试（如该测试已存在则补全断言）。
- **风险点 4**：用户的 `config.yaml` 仍配置了 discord/slack 段，gateway 启动时若 config-loader 在保留集之外没有"忽略"路径，会触发 KeyError。
  - 兜底：Step 3 改 `gateway/config.py` 时，把"被删 adapter 的 yaml 顶级 key"加入显式 `_DEPRECATED_PLATFORM_KEYS` 集合（仅做白名单忽略），DEBUG 日志一行提示，避免 schema 校验阶段直接抛错；Z6 schema 收敛时把这层兼容删掉。
- **回滚**：本 Phase 全部改动局限在 `gateway/` / `zhenguo_cli/commands.py` / `zhenguo_cli/gateway.py` / `tools/yuanbao_tools.py` / `tools/send_message_tool.py` / `tests/gateway/` / `tests/test_yuanbao_*.py` 几个目录，若验收阶段发现破坏性问题，`git revert` 单 Phase commit 即可恢复。

---

## 6. 估时

- Step 1：0.25 天（纯 git rm + 整目录删 + sanity import）
- Step 2-3：1 天（中央注册 + config.py YAML 加载段裁剪 + 启动校验）
- Step 4：0.5 天（CLI / send_message_tool / yuanbao_tools）
- Step 5：0.75 天（49 个测试整删 + 部分用例切片删）
- Step 6 + 验收：0.5 天

合计：**3 天**，与立项大纲 §7 估时一致。
