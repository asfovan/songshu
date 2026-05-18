# Phase Z8 Notes

> 分支：`codex/phase-z8-deployment`
> 开始时间：2026-05-18

## 当前实施记录

- 已确认用户给出的 `phase-h8-plan.md` 在当前仓库不存在；按大纲和目录实际文件执行 `phase-z8-plan.md`。
- 已从 `main` 创建 `codex/phase-z8-deployment`。
- 已新增 dashboard systemd service 管理模块：
  - `zhenguo dashboard install`
  - `zhenguo dashboard start`
  - `zhenguo dashboard stop`
  - `zhenguo dashboard restart`
  - `zhenguo dashboard status`
  - `zhenguo dashboard uninstall`
- 已新增 `deploy/` 模板与 nginx/caddy 示例。
- 已让 dashboard token 持久化到 `~/.zhenguo/dashboard_token`，并在 dashboard 启动日志打印 token 与 token 文件路径。
- dashboard systemd unit 会设置 `ZHENGUO_DASHBOARD_REQUIRE_TOKEN=1`；service 模式下访问 `/` 必须先携带 `?token=<dashboard_token>`，验证通过后写入 `zhenguo_dashboard_token` cookie。
- 已更新 `scripts/install.sh`，安装流程会在 gateway 后追加 dashboard service 安装/启动提示。

## 定向验证

```bash
uv run pytest -q tests/zhenguo_cli/test_dashboard_service.py \
  tests/zhenguo_cli/test_systemd_templates.py \
  tests/zhenguo_cli/test_gateway_service.py::TestGeneratedSystemdUnits \
  tests/zhenguo_cli/test_gateway_service.py::TestSystemUnitZhenGuoHome \
  tests/zhenguo_cli/test_gateway_service.py::TestSystemctlGateway
```

结果：20 passed。

```bash
uv run pytest -q tests/zhenguo_cli/test_gateway_service.py \
  tests/zhenguo_cli/test_gateway.py \
  tests/zhenguo_cli/test_gateway_linger.py \
  tests/zhenguo_cli/test_gateway_wsl.py \
  tests/zhenguo_cli/test_dashboard_lifecycle_flags.py \
  tests/zhenguo_cli/test_dashboard_token.py \
  tests/zhenguo_cli/test_dashboard_service.py \
  tests/zhenguo_cli/test_systemd_templates.py
```

结果：198 passed。

```bash
uv run pytest -q tests/zhenguo_cli/test_web_server.py \
  tests/zhenguo_cli/test_web_server_host_header.py
```

结果：153 passed。

```bash
uv run pytest -q tests/zhenguo_cli/test_update_gateway_restart.py \
  tests/zhenguo_cli/test_gateway_runtime_health.py \
  tests/zhenguo_cli/test_gateway_proc_fallback.py \
  tests/zhenguo_cli/test_gateway_service_paths.py
```

结果：54 passed, 1 skipped。

```bash
bash -n scripts/install.sh
uv run python -m py_compile zhenguo_cli/_systemd.py \
  zhenguo_cli/dashboard_service.py \
  zhenguo_cli/gateway.py \
  zhenguo_cli/main.py \
  zhenguo_cli/web_server.py
```

结果：通过。

```bash
uv run pytest -q tests/zhenguo_cli/test_dashboard_token.py \
  tests/zhenguo_cli/test_dashboard_service.py \
  tests/zhenguo_cli/test_systemd_templates.py
```

结果：11 passed。

## WSL 冒烟

- `systemctl is-system-running`：running
- `systemctl --user is-system-running`：失败，`Failed to connect to bus: No such file or directory`
- 9119 端口预检查：未被占用
- `uv run zhenguo dashboard --port 9119 --host 127.0.0.1 --no-open --skip-build`：启动成功
- `curl http://127.0.0.1:9119/api/status`：HTTP 200
- `curl http://127.0.0.1:9119/`：HTTP 200
- `~/.zhenguo/dashboard_token`：权限 600
- service-mode auth 模拟：
  - `ZHENGUO_DASHBOARD_REQUIRE_TOKEN=1 uv run zhenguo dashboard --port 9120 ...`：启动成功
  - `curl http://127.0.0.1:9120/`：HTTP 401
  - `curl "http://127.0.0.1:9120/?token=$(cat ~/.zhenguo/dashboard_token)"`：HTTP 200
  - 响应包含 `Set-Cookie: zhenguo_dashboard_token=...` 与 `window.__ZHENGUO_SESSION_TOKEN__`

本轮没有在当前用户下执行真实 `zhenguo dashboard install/start`，原因是 user systemd bus 不可达；
也没有执行 system-scope service 冒烟，避免在开发机上引入 sudo 级常驻服务变更。

## 收尾修复

- 删除 `deploy/zhenguo-gateway.service.template` 与 `zhenguo_cli/gateway.py::_GATEWAY_SYSTEMD_TEMPLATE` 内重复的 `Environment="ZHENGUO_HOME=..."` 行（H 系列残留）。
- 同步删除 `gateway.py` macOS launchd plist 内重复的 `<key>ZHENGUO_HOME</key>` 项。
- 影响测试：`test_systemd_templates.py` / `test_gateway*.py` / `test_dashboard*.py` / `test_update_gateway_restart.py` 共 298 passed, 2 skipped，模板与运行时仍 bit-identical。

## 待补验证

- `zhenguo dashboard install/start/status` user-scope WSL 冒烟（需要 user D-Bus / linger 可用）
- nginx self-signed 反代冒烟
- 两步法 pytest 日志 `docs/benchmarks/pytest-z8.log`
