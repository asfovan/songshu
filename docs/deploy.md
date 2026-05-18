# zhenguo 单机部署指南

> 本文档必须与 `scripts/install.sh` 和 `deploy/` 下的 systemd / 反代模板同步维护。
> 改动安装流程、端口、token 路径或服务名时，需要同时更新这三处。

## 1. 目标读者与前置条件

本文面向把 zhenguo 部署到 Linux VPS / 裸机 / WSL2 的操作者。默认环境：

- Ubuntu 24.04 或等价 systemd Linux
- 当前用户有 `sudo` 权限
- 已有一个解析到服务器公网 IP 的域名，例如 `zhenguo.example.com`
- 服务器 80 / 443 端口可对外访问

WSL2 冒烟可先不用域名，用自签证书和 `https://localhost/` 验证。

## 2. 一行安装

```bash
curl -fsSL https://raw.githubusercontent.com/asfovan/zhenguo/main/scripts/install.sh | bash
```

中国大陆 VPS 如果默认 apt 源（archive.ubuntu.com 或某些 aliyun POP）连不通,加 `--cn-mirror` 把 apt 源换成清华 tuna,原配置自动备份到 `*.bak-pre-zhenguo-cn-mirror`：

```bash
curl -fsSL https://raw.githubusercontent.com/asfovan/zhenguo/main/scripts/install.sh | bash -s -- --cn-mirror
```

安装脚本会完成仓库拉取、Python / Node 依赖安装、配置初始化，并询问是否安装两个后台服务：

```bash
zhenguo gateway install
zhenguo dashboard install
```

默认服务名：

```bash
systemctl --user status zhenguo-gateway
systemctl --user status zhenguo-dashboard
```

如果要安装为开机级 system service：

```bash
sudo zhenguo gateway install --system --run-as-user "$USER"
sudo zhenguo dashboard install --system --run-as-user "$USER"
sudo zhenguo gateway start --system
sudo zhenguo dashboard start --system
```

## 3. Dashboard Token

Dashboard 默认监听本机回环地址：

```bash
http://127.0.0.1:9119
```

首次启动会生成 token 文件：

```bash
cat ~/.zhenguo/dashboard_token
```

systemd 日志也会打印 token 与 token 文件路径：

```bash
journalctl --user -u zhenguo-dashboard -n 50 --no-pager | grep -i token
```

浏览器第一次远程访问时，把 token 放到 URL 查询参数：

```text
https://zhenguo.example.com/?token=PASTE_TOKEN_HERE
```

服务端验证通过后会设置 `zhenguo_dashboard_token` cookie；之后可直接打开：

```text
https://zhenguo.example.com/
```

前端页面会把同一个 token 注入到 API 请求头 `X-Zhenguo-Session-Token`。不要把
`~/.zhenguo/dashboard_token` 发到公共聊天、issue 或日志系统里。

## 4. 配置 LLM Provider

运行交互式配置：

```bash
zhenguo setup
```

最短路径可以先配置一个 OpenAI-compatible 自定义 endpoint，例如 DeepSeek：

```bash
zhenguo config set model.provider custom
zhenguo config set model.base_url https://api.deepseek.com/v1
zhenguo config set model.default deepseek-chat
zhenguo config set model.api_key sk-REPLACE_WITH_YOUR_KEY
```

也可以重新进入向导切换 provider：

```bash
zhenguo setup
```

## 5. 配置 Telegram

1. 在 Telegram 找到 `@BotFather`
2. 发送 `/newbot` 创建 bot，保存 bot token
3. 运行：

```bash
zhenguo setup
```

在 IM 平台里选择 Telegram 并粘贴 bot token。完成后重启 gateway：

```bash
systemctl --user restart zhenguo-gateway
systemctl --user status zhenguo-gateway --no-pager
```

手机 Telegram 给 bot 发消息，dashboard 的 sessions 页面应能看到新会话。

## 6. HTTPS 反代

### 选项 A：nginx + certbot

安装 nginx 与 certbot：

```bash
sudo apt update
sudo apt install -y nginx certbot python3-certbot-nginx
sudo ufw allow 80,443/tcp
```

签发证书：

```bash
sudo certbot --nginx -d zhenguo.example.com
```

部署示例配置：

```bash
cd ~/.zhenguo/zhenguo
sudo cp deploy/nginx.conf.example /etc/nginx/conf.d/zhenguo.conf
sudo sed -i 's/zhenguo.example.com/YOUR_DOMAIN_HERE/g' /etc/nginx/conf.d/zhenguo.conf
sudo nginx -t
sudo systemctl reload nginx
```

把 `YOUR_DOMAIN_HERE` 换成真实域名。`deploy/nginx.conf.example` 已包含：

- `proxy_pass http://127.0.0.1:9119`
- SSE / WebSocket 需要的 `Upgrade` / `Connection` 头
- `proxy_buffering off`
- `proxy_read_timeout 600s`
- `client_max_body_size 25M`

### 选项 B：Caddy 自动 ACME

```bash
sudo apt install -y debian-keyring debian-archive-keyring apt-transport-https curl
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | sudo gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' | sudo tee /etc/apt/sources.list.d/caddy-stable.list
sudo apt update
sudo apt install -y caddy
cd ~/.zhenguo/zhenguo
sudo cp deploy/Caddyfile.example /etc/caddy/Caddyfile
sudo sed -i 's/zhenguo.example.com/YOUR_DOMAIN_HERE/g' /etc/caddy/Caddyfile
sudo systemctl reload caddy
```

## 7. 手机访问验证

手机连接外网或同一 Wi-Fi，打开：

```text
https://zhenguo.example.com/?token=PASTE_TOKEN_HERE
```

验证顺序：

```bash
systemctl --user status zhenguo-dashboard --no-pager
systemctl --user status zhenguo-gateway --no-pager
journalctl --user -u zhenguo-dashboard -n 50 --no-pager
journalctl --user -u zhenguo-gateway -n 50 --no-pager
```

页面能打开后，给 Telegram bot 发一条消息，dashboard sessions 应实时出现对话，并返回 LLM 回复。

## 8. 升级与回滚

升级：

```bash
zhenguo update
systemctl --user restart zhenguo-gateway zhenguo-dashboard
```

回滚到上一个 tag：

```bash
cd ~/.zhenguo/zhenguo
git fetch --tags
git tag --sort=-creatordate | head
git checkout TAG_NAME
uv sync
systemctl --user restart zhenguo-gateway zhenguo-dashboard
```

如果是 root FHS 安装，代码目录通常是：

```bash
cd /usr/local/lib/zhenguo
```

## 9. 常见问题

从旧 hermes / H2 前环境升级：

```bash
unset HERMES_HOME HERMES_HOME_MODE
export ZHENGUO_HOME="${ZHENGUO_HOME:-$HOME/.zhenguo}"
if [ -d ~/.hermes ] && [ ! -e ~/.zhenguo ]; then mv ~/.hermes ~/.zhenguo; fi
```

如果 shell profile、systemd unit、launchd service 或镜像里仍设置了
`HERMES_HOME` / `HERMES_HOME_MODE`，改成 `ZHENGUO_HOME` / `ZHENGUO_HOME_MODE`。

token 丢了：

```bash
rm ~/.zhenguo/dashboard_token
systemctl --user restart zhenguo-dashboard
cat ~/.zhenguo/dashboard_token
```

gateway 起不来：

```bash
journalctl --user -u zhenguo-gateway -n 100 --no-pager
zhenguo gateway status --deep
```

dashboard 起不来：

```bash
journalctl --user -u zhenguo-dashboard -n 100 --no-pager
zhenguo dashboard status --deep
```

LLM 首 token 变慢：

```bash
zhenguo dashboard --port 9119 --host 127.0.0.1
```

打开 `/status` 页面查看 latency；历史 Z5 benchmark 见
`docs/benchmarks/latency-z5.md`。

## 10. 端到端验收 Checklist

- `zhenguo --version` 可执行
- `~/.zhenguo/config.yaml` 存在
- `~/.zhenguo/.env` 存在
- `~/.zhenguo/dashboard_token` 存在且权限不宽于用户可读写
- `systemctl --user status zhenguo-gateway` 为 active
- `systemctl --user status zhenguo-dashboard` 为 active
- `https://zhenguo.example.com/` 可在桌面浏览器打开
- 手机浏览器可打开同一 HTTPS 地址
- Telegram bot 发消息后 dashboard sessions 出现新会话
- LLM 回复能回到 Telegram
- `journalctl --user -u zhenguo-gateway` 无持续重启循环
- `journalctl --user -u zhenguo-dashboard` 无持续重启循环
