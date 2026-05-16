# Phase Z2 — IM Adapter 减法完成记录

完成日：2026-05-16

## 1. 结论

Z2 已完成。`gateway/platforms/` 已收敛到保留集：

- 基础设施：`base.py`、`helpers.py`、`_http_client_limits.py`
- 平台：`api_server.py`、`webhook.py`、`email.py`、`telegram.py` / `telegram_network.py`、`feishu.py` / `feishu_comment.py` / `feishu_comment_rules.py`、`wecom.py` / `wecom_callback.py` / `wecom_crypto.py`

用户决策项：`msgraph_webhook.py` 按默认决策删除；Teams pipeline 不再尝试绑定 Graph webhook gateway ingress。

## 2. 删除范围

删除的 gateway adapter：

- `bluebubbles.py`
- `dingtalk.py`
- `discord.py`
- `homeassistant.py`
- `matrix.py`
- `mattermost.py`
- `msgraph_webhook.py`
- `qqbot/`
- `signal.py`、`signal_rate_limit.py`
- `slack.py`
- `sms.py`
- `weixin.py`
- `whatsapp.py`
- `yuanbao.py`、`yuanbao_media.py`、`yuanbao_proto.py`、`yuanbao_sticker.py`

删除的专用工具 / CLI：

- `tools/discord_tool.py`
- `tools/yuanbao_tools.py`
- `zhenguo_cli/dingtalk_auth.py`
- `zhenguo_cli/slack_cli.py`

测试侧同步删除了对应 adapter/e2e/integration/yuanbao 专用测试，并把仍有价值的通用测试样例迁移到保留平台语义（Telegram / Feishu / WeCom / Email / Webhook / API server）。

## 3. 关键修正

- `plugins/teams_pipeline/runtime.py` 不再引用已删除的 msgraph webhook platform enum。
- `plugins/teams_pipeline/cli.py` 的 validate 输出改为提示 Graph webhook gateway ingress 已删除，同时保留 JSON 兼容字段。
- `cron/scheduler.py` 的 delivery/home target allowlist 收敛到保留平台。
- `tools/send_message_tool.py` 删除已移除平台路由，仅保留 retained platform 发送路径。
- `tools/environments/local.py` 的子进程 env blocklist 删除 Slack/Discord/WhatsApp/Signal 等已删平台变量，并补齐 Feishu/WeCom 保留平台变量，避免 retained platform secrets 泄漏。
- `tests/zhenguo_cli/*` 多个 legacy `HERMES_HOME` 测试补充 `ZHENGUO_HOME` 隔离，避免本机 profile 环境污染。

## 4. Allowed Residuals

- `docs/development/phase-z2-plan.md` 中仍保留已删除平台 import 字符串作为风险示例，不是生产引用。
- `tools/homeassistant_tool.py` / `tests/tools/test_homeassistant_tool.py` 保留为工具能力，不是 `gateway/platforms/homeassistant.py` adapter。
- `tools/microsoft_graph_auth.py` / `tests/tools/test_microsoft_graph_auth.py` 保留为通用 Microsoft Graph auth 工具，不是 `msgraph_webhook` adapter。
- `plugins/teams_pipeline` 保留插件壳，但不再绑定 `msgraph_webhook` gateway runtime。

## 5. 验证记录

静态 / import：

- `find gateway/platforms -maxdepth 1 -name '*.py' | sort` 只剩保留集。
- `rg "Platform\\.(DISCORD|WHATSAPP|SLACK|SIGNAL|MATTERMOST|MATRIX|HOMEASSISTANT|SMS|DINGTALK|WEIXIN|BLUEBUBBLES|QQBOT|YUANBAO|MSGRAPH_WEBHOOK)"`：无命中。
- `rg "gateway\\.platforms\\.(bluebubbles|dingtalk|discord|homeassistant|matrix|mattermost|msgraph_webhook|qqbot|signal|slack|sms|weixin|whatsapp|yuanbao)"`：仅命中 `phase-z2-plan.md` 风险示例。
- `uv run python -c "import gateway, gateway.platforms, gateway.platforms.api_server; from gateway.platforms import BasePlatformAdapter, MessageEvent, SendResult; import gateway.run"`：通过。
- `uv run python -m compileall -q gateway zhenguo_cli tools agent plugins/teams_pipeline`：通过。
- `uv run zhenguo --version`：通过，输出 `ZhenGuo v0.13.0 (2026.5.7)`。
- `uv run zhenguo doctor`：退出码 0；本机仍有旧 `~/.local/bin/hermes` symlink 和可选 API/tool 配置告警。

pytest：

- `uv run pytest -q tests/gateway -x`：`3513 passed, 52 skipped`。
- `uv run pytest -q tests/zhenguo_cli -x`：`4310 passed, 12 skipped`。
- `uv run pytest -q tests/tools -x`：`4687 passed, 71 skipped`。
- `uv run pytest -q tests/cron/test_scheduler.py tests/plugins/test_teams_pipeline_plugin.py tests/zhenguo_cli/test_teams_pipeline_plugin_cli.py tests/test_project_metadata.py tests/test_toolsets.py tests/zhenguo_cli/test_tools_config.py -x`：`223 passed`。

未执行全仓库 `uv run pytest`；本轮以 Z2 直接相关的 gateway / CLI / tools / cron / teams pipeline / metadata 主切片验收。
