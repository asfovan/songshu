# Songshu 本机启动指南

> 适用于当前这台 Windows + WSL2 机器。日常使用方式是：在 Windows 上用 WindTerm 连接 WSL，进入 `/home/asfos/zhenguo` 后启动 songshu 服务，再在 Windows 浏览器打开 dashboard。
>
> 与上游 `hermes` baseline（`/home/asfos/hermes`）是两套独立环境，互不影响。本指南只覆盖 songshu（agent 产品名,父品牌 ZhenGuo.ai）。

## 这几个地址分别是什么

| 地址或端口 | 含义 |
|---|---|
| WindTerm `127.0.0.1:22` | 从 Windows 本机 SSH 进 WSL 的入口。 |
| `http://localhost:9119` | songshu dashboard 网页入口。必须先启动 `songshu dashboard` 才能打开。 |
| `http://localhost:8642` | songshu gateway 的 OpenAI 兼容 API 入口。默认未启用，需要 `API_SERVER_ENABLED=true` 才会监听。 |
| WSL 内 `127.0.0.1:9119` | dashboard 实际监听的位置。 |
| WSL 内 `127.0.0.1:8642` | gateway API 实际监听的位置。 |

`localhost:9119` 不是一个一直存在的网站。它只是本机端口，只有 dashboard 进程正在运行时才会通。

dashboard 与 gateway 是两个独立进程，互不依赖：

- 只看 sessions / 发消息：dashboard 一个就够
- 要让外部 IM 客户端（Telegram bot、企微等）真正收发消息：还要把 gateway 跑起来
- 要让 Open WebUI / LobeChat 这类前端直接走 OpenAI 兼容协议：gateway 启动时还要加 `API_SERVER_ENABLED=true`

## 重启电脑后从 0 启动

### 1. 启动 WSL

电脑重启后，WSL 不一定已经运行。先在 Windows 上打开一次 Ubuntu 终端，或在 PowerShell 执行：

```powershell
wsl -d Ubuntu-24.04 -u asfos
```

如果发行版名称不同，先看：

```powershell
wsl -l -v
```

### 2. 用 WindTerm 连接 WSL

WindTerm 会话配置：

| 字段 | 值 |
|---|---|
| Host | `127.0.0.1` |
| Port | `22` |
| User | `asfos` |
| Auth | Password |

如果 WindTerm 连不上，先在 WSL 里确认 sshd：

```bash
sudo systemctl status ssh
sudo systemctl restart ssh
```

### 3. 进入 songshu 工作目录

```bash
cd /home/asfos/zhenguo
```

`songshu` 命令当前装在项目 venv 里（`/home/asfos/zhenguo/.venv/bin/songshu`），全局 PATH 上没有同名命令，所以日常用 `uv run songshu ...` 调起，或先 `source .venv/bin/activate` 再直接敲 `songshu ...`。

### 4. 启动 dashboard

```bash
uv run songshu dashboard --no-open --host 127.0.0.1 --port 9119
```

这个命令需要保持运行。不要关闭这个终端，否则 dashboard 会停。开发态前台模式不强制 token，浏览器直接打开 `http://localhost:9119` 即可看到登录页。

如果不希望每次都靠一个常驻终端，按 §"让 dashboard 常驻"装成 systemd user service。

### 5. 启动 gateway（按需）

新开一个 WindTerm 终端，进入 songshu 工作目录：

```bash
cd /home/asfos/zhenguo
```

最小启动（只开 gateway，不开 API server，仅供 dashboard 内部使用与 IM 联通）：

```bash
uv run songshu gateway run --replace -v
```

要让 Open WebUI / LobeChat 这类前端走 OpenAI 协议接进来，加 API server：

```bash
API_SERVER_ENABLED=true API_SERVER_HOST=127.0.0.1 API_SERVER_PORT=8642 \
    uv run songshu gateway run --replace -v
```

也可以把 `API_SERVER_ENABLED=true` / `API_SERVER_HOST` / `API_SERVER_PORT` 写进 `~/.songshu/.env`，之后直接 `uv run songshu gateway run --replace -v`。

不要同时在多个终端里反复执行 `songshu gateway run --replace`。新的 `--replace` 进程会接管并停止旧 gateway；如果新终端没有代理环境，gateway 可能因为 Telegram 连接超时而退出，`8642` 也会随之不可用。

如果希望关闭 WindTerm 后 gateway 仍留在 WSL 会话里，可以用 tmux 启动：

```bash
tmux new-session -d -s zhenguo-gateway -c /home/asfos/zhenguo \
    'API_SERVER_ENABLED=true API_SERVER_HOST=127.0.0.1 API_SERVER_PORT=8642 uv run songshu gateway run --replace -v > /tmp/zhenguo-gateway.log 2>&1'
```

查看 gateway 日志：

```bash
tail -n 100 /tmp/zhenguo-gateway.log
```

进入 tmux 会话：

```bash
tmux attach -t zhenguo-gateway
```

停止 tmux 会话：

```bash
tmux kill-session -t zhenguo-gateway
```

更进一步把 gateway 装成 systemd user service（开机自启、崩溃自重启）见 §"让 dashboard / gateway 常驻"。

### 6. 打开网页

在 Windows 浏览器打开：

```text
http://localhost:9119
```

如果页面能打开，就说明 dashboard 已经正常。

## 让 dashboard / gateway 常驻（systemd user service）

Phase Z8 起，dashboard 与 gateway 都可以装成 systemd user service。终端关掉后服务继续跑，开机自启，崩溃自重启。

> 前提：WSL 用户 D-Bus 可用（`systemctl --user status` 不报 `Failed to connect to bus`）。如果 D-Bus 不可用，先 `sudo loginctl enable-linger asfos` 并重新登录 WSL。

安装：

```bash
cd /home/asfos/zhenguo
uv run songshu gateway install
uv run songshu dashboard install
uv run songshu gateway start
uv run songshu dashboard start
```

常用控制：

```bash
uv run songshu gateway status
uv run songshu dashboard status
uv run songshu gateway restart
uv run songshu dashboard restart
uv run songshu gateway stop
uv run songshu dashboard stop
uv run songshu gateway uninstall
uv run songshu dashboard uninstall
```

systemd 直查：

```bash
systemctl --user list-units 'zhenguo-*'
journalctl --user -u zhenguo-dashboard -n 100 --no-pager
journalctl --user -u zhenguo-gateway -n 100 --no-pager
```

### service 模式下的 token 鉴权

dashboard 跑成 systemd service 时，unit 默认带 `SONGSHU_DASHBOARD_REQUIRE_TOKEN=1`，前台 `uv run songshu dashboard` 不会带这条。开启后行为如下：

- 第一次访问必须带 token：`http://localhost:9119/?token=<token>`
- 验证通过会写 `songshu_dashboard_token` cookie，之后浏览器免 token 访问
- token 存放在 `~/.songshu/dashboard_token`（权限 `0600`），dashboard 首次启动自动生成

取 token：

```bash
cat ~/.songshu/dashboard_token
```

或从 service 日志里捞：

```bash
journalctl --user -u zhenguo-dashboard | grep -i token
```

如果 token 丢了 / 想换：

```bash
rm ~/.songshu/dashboard_token
uv run songshu dashboard restart
```

## 可选：WindTerm 端口转发

通常 Windows 本机可以直接打开 `http://localhost:9119`。如果浏览器打不开，但 WSL 内确认 `127.0.0.1:9119` 已监听，可以在 WindTerm 会话里加本地端口转发：

| Type | Local | Remote |
|---|---|---|
| Local | `127.0.0.1:9119` | `127.0.0.1:9119` |
| Local | `127.0.0.1:8642` | `127.0.0.1:8642` |

等价命令：

```bash
ssh -L 9119:127.0.0.1:9119 asfos@127.0.0.1
```

如果要同时转发 dashboard 和 gateway API：

```bash
ssh -L 9119:127.0.0.1:9119 -L 8642:127.0.0.1:8642 asfos@127.0.0.1
```

## 常用检查命令

在 WSL 里检查 dashboard / gateway 端口：

```bash
uv run songshu dashboard --status
ss -tlnp | grep -E '9119|8642'
```

在 WSL 里测试 dashboard：

```bash
curl --noproxy '*' -I http://127.0.0.1:9119
```

在 WSL 里测试 gateway API（需要 API server 已启用）：

```bash
curl --noproxy '*' http://127.0.0.1:8642/health
```

在 Windows 里测试 dashboard：

```powershell
curl.exe -I http://localhost:9119
```

在 Windows 里测试 gateway API：

```powershell
curl.exe http://localhost:8642/health
```

停止前台 dashboard：

```bash
uv run songshu dashboard --stop
```

停止 tmux 里的 gateway：

```bash
tmux kill-session -t zhenguo-gateway
```

songshu 自检：

```bash
uv run songshu doctor
```

## 常见问题

| 现象 | 原因和处理 |
|---|---|
| `localhost:9119` 打不开 | 通常是 dashboard 没启动。先跑 `uv run songshu dashboard --status` 和 `ss -tlnp \| grep 9119`。 |
| 浏览器进页面被要求填 token | dashboard 跑成了 systemd service（`SONGSHU_DASHBOARD_REQUIRE_TOKEN=1` 生效）。用 `cat ~/.songshu/dashboard_token` 取出 token，访问 `http://localhost:9119/?token=<token>` 即可设 cookie。 |
| 外部前端提示 `songshu 接口不可用` 或 8642 连不上 | gateway API server 没启用。重启 gateway 时加 `API_SERVER_ENABLED=true`，或写进 `~/.songshu/.env`。 |
| `uv run songshu dashboard --status` 显示没有进程 | 重新执行 `uv run songshu dashboard --no-open --host 127.0.0.1 --port 9119`，或用 `uv run songshu dashboard start`（service 模式）。 |
| dashboard 状态里 `gateway_running:false` | dashboard 在，但 gateway 没有起来。按 §5 启动 gateway，或 `uv run songshu gateway start`。 |
| gateway 日志出现 `telegram connect timed out after 30s` | Telegram 连接失败，API server 也可能起不来。先确认当前 WSL 终端里有可用代理：`env \| grep -i proxy`，再重新启动 gateway。 |
| 启动前台命令后关掉 WindTerm，网页也打不开了 | 前台模式下进程跟随终端。要常驻就装成 systemd user service（见 §"让 dashboard / gateway 常驻"）。 |
| 端口被占用 | 执行 `uv run songshu dashboard --stop` 或 `uv run songshu gateway stop`，再重新启动。 |
| WindTerm 连不上 `127.0.0.1:22` | WSL 没启动或 sshd 没运行。先打开 Ubuntu 终端，再 `sudo systemctl restart ssh`。 |
| `systemctl --user` 报 `Failed to connect to bus` | user D-Bus 没起。`sudo loginctl enable-linger asfos` 然后重新登录 WSL。 |

## 当前环境速查

| 项 | 值 |
|---|---|
| songshu 工作目录 | `/home/asfos/zhenguo`（本机仓库路径,GH rename 在 S4） |
| `songshu` 命令 | `/home/asfos/zhenguo/.venv/bin/songshu`（日常用 `uv run songshu ...` 调起） |
| Python 依赖管理 | `uv`（`uv sync` 安装 / 更新依赖） |
| 前端目录 | `/home/asfos/zhenguo/web/`（`npm install` 后会被 `songshu dashboard` 自动构建） |
| 数据目录 | `~/.songshu/`（profile、token、`.env`、日志等） |
| dashboard 默认端口 | `9119`（host `127.0.0.1`） |
| gateway API 默认端口 | `8642`（host `127.0.0.1`，需 `API_SERVER_ENABLED=true` 才监听） |
| WSL 用户 | `asfos` |

## 远程访问备注

如果以后要从另一台 LAN 设备访问这台机器，再考虑 LAN IP、Windows Firewall、Hyper-V Firewall 和路由器 DHCP 保留等问题。生产部署形态（VPS + nginx/caddy + HTTPS + token gate）见 `docs/deploy.md`。

当前日常用法是 Windows 本机通过 `127.0.0.1` 访问 WSL，不需要关心 LAN IP 是否变化。
