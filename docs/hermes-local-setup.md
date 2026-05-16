# Hermes 本机启动指南

> 适用于当前这台 Windows + WSL2 机器。日常使用方式是：在 Windows 上用 WindTerm 连接 WSL，进入 `/home/asfos/hermes` 后启动 Hermes 服务，再在 Windows 浏览器打开 dashboard。

## 这几个地址分别是什么

| 地址或端口 | 含义 |
|---|---|
| WindTerm `127.0.0.1:22` | 从 Windows 本机 SSH 进 WSL 的入口。 |
| `http://localhost:9119` | Hermes dashboard 网页入口。必须先启动 `hermes dashboard` 才能打开。 |
| `http://localhost:8642` | Hermes gateway API 入口。榛果客户端调用 Hermes 接口需要它可用。 |
| WSL 内 `127.0.0.1:9119` | Hermes dashboard 实际监听的位置。 |
| WSL 内 `127.0.0.1:8642` | Hermes gateway API 实际监听的位置。 |

`localhost:9119` 不是一个一直存在的网站。它只是本机端口，只有 dashboard 进程正在运行时才会通。

榛果客户端需要同时能访问 dashboard `9119` 和 gateway API `8642`。只启动 dashboard 时，浏览器页面可能能打开，但客户端仍会提示 `Hermes 接口不可用`。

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

### 3. 启动 Hermes dashboard

进入 Hermes 工作目录：

```bash
cd /home/asfos/hermes
```

启动 dashboard：

```bash
hermes dashboard --no-open --host 127.0.0.1 --port 9119
```

这个命令需要保持运行。不要关闭这个终端，否则 dashboard 会停。

### 4. 启动 Hermes gateway API

新开一个 WindTerm 终端，继续进入 Hermes 工作目录：

```bash
cd /home/asfos/hermes
```

启动 gateway，并显式开启本机 API server：

```bash
API_SERVER_ENABLED=true API_SERVER_HOST=127.0.0.1 API_SERVER_PORT=8642 hermes gateway run --replace -v
```

这个命令也需要保持运行。不要关闭这个终端，否则 gateway API 会停。

不要同时在多个终端里反复执行 `hermes gateway run --replace`。新的 `--replace` 进程会接管并停止旧 gateway；如果新终端没有代理环境，gateway 会因为 Telegram 连接超时而退出，`8642` 也会随之不可用。

如果希望关闭 WindTerm 后 gateway 仍留在 WSL 会话里，可以用 tmux 启动：

```bash
tmux new-session -d -s hermes-gateway -c /home/asfos/hermes 'API_SERVER_ENABLED=true API_SERVER_HOST=127.0.0.1 API_SERVER_PORT=8642 hermes gateway run --replace -v > /tmp/hermes-gateway.log 2>&1'
```

查看 gateway 日志：

```bash
tail -n 100 /tmp/hermes-gateway.log
```

进入 tmux 会话：

```bash
tmux attach -t hermes-gateway
```

停止 tmux 会话：

```bash
tmux kill-session -t hermes-gateway
```

### 5. 打开网页

在 Windows 浏览器打开：

```text
http://localhost:9119
```

如果页面能打开，就说明 dashboard 已经正常。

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

在 WSL 里检查 dashboard 是否在跑：

```bash
hermes dashboard --status
ss -tlnp | grep -E '9119|8642'
```

在 WSL 里测试 dashboard：

```bash
curl --noproxy '*' -I http://127.0.0.1:9119
```

在 WSL 里测试 gateway API：

```bash
curl --noproxy '*' http://127.0.0.1:8642/v1/health
```

在 Windows 里测试 dashboard：

```powershell
curl.exe -I http://localhost:9119
```

在 Windows 里测试 gateway API：

```powershell
curl.exe http://localhost:8642/v1/health
```

停止 dashboard：

```bash
hermes dashboard --stop
```

停止 tmux 里的 gateway：

```bash
tmux kill-session -t hermes-gateway
```

Hermes 自检：

```bash
hermes doctor
```

## 常见问题

| 现象 | 原因和处理 |
|---|---|
| `localhost:9119` 打不开 | 通常是 dashboard 没启动。先跑 `hermes dashboard --status` 和 `ss -tlnp \| grep 9119`。 |
| 榛果客户端提示 `Hermes 接口不可用` | 通常是 gateway API `8642` 没启动。先跑 `curl --noproxy '*' http://127.0.0.1:8642/v1/health`。 |
| `hermes dashboard --status` 显示没有进程 | 重新执行 `hermes dashboard --no-open --host 127.0.0.1 --port 9119`。 |
| dashboard 状态里 `gateway_running:false` | dashboard 在，但 gateway 没有起来。按上面的第 4 步启动 gateway。 |
| gateway 日志出现 `telegram connect timed out after 30s` | Telegram 连接失败，API server 也可能起不来。先确认当前 WSL 终端里有可用代理：`env \| grep -i proxy`，再重新启动 gateway。 |
| 启动后关掉 WindTerm，网页也打不开了 | dashboard 是前台进程，终端关掉进程就停。重新连接 WindTerm 再启动。 |
| 端口被占用 | 执行 `hermes dashboard --stop`，再重新启动。 |
| WindTerm 连不上 `127.0.0.1:22` | WSL 没启动或 sshd 没运行。先打开 Ubuntu 终端，再 `sudo systemctl restart ssh`。 |

## 当前环境速查

| 项 | 值 |
|---|---|
| Hermes 工作目录 | `/home/asfos/hermes` |
| `hermes` 命令 | `~/.local/bin/hermes` |
| Python venv | `/home/asfos/hermes/venv` |
| WSL 用户 | `asfos` |
| dashboard 默认端口 | `9119` |
| gateway API 默认端口 | `8642` |

## 远程访问备注

如果以后要从另一台 LAN 设备访问这台机器，再考虑 LAN IP、Windows Firewall、Hyper-V Firewall 和路由器 DHCP 保留等问题。

当前日常用法是 Windows 本机通过 `127.0.0.1` 访问 WSL，不需要关心 LAN IP 是否变化。
