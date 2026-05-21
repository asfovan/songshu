# Songshu 单机部署指南

> 本文档必须与 `scripts/install.sh` 和 `deploy/` 下的 systemd / 反代模板同步维护。
> 改动安装流程、端口、token 路径或服务名时，需要同时更新这三处。

> **BREAKING CHANGE (Phase S2, 2026-05-21)**:本仓库不再读取旧
> `SONGSHU` 前缀环境变量或旧 dotdir 兼容路径。
>
> - 若你 `.bashrc` / `.zshrc` / systemd unit / 镜像里设置了旧 `SONGSHU` 前缀变量:
>   全部改成 `SONGSHU_*`,或删除(`SONGSHU_HOME` 缺省即 `~/.songshu/`)。
> - 若旧 dotdir 下有真实运行数据(config / sessions / kanban / logs / .env):
>   手动迁移到 `~/.songshu`,本仓库不再自动搬迁。
> - install.sh / install.ps1 的旧 home flag 已删除,改用 `--songshu-home`。
> - 前端 dashboard 通过 `window.__SONGSHU_*__` global 接收 session token / base path,若有第三方脚本读旧 dunder global 需同步切。
>
> 同上一次 H 系列 `HERMES_*` → `SONGSHU_*` 切换(Z1 / H2),本次也无兼容窗口。

## 1. 目标读者与前置条件

本文面向把 Songshu 部署到 Linux VPS / 裸机 / WSL2 的操作者。默认环境：

- Ubuntu 24.04 或等价 systemd Linux
- 当前用户有 `sudo` 权限
- 已有一个解析到服务器公网 IP 的域名，例如 `songshu.example.com`
- 服务器 80 / 443 端口可对外访问

WSL2 冒烟可先不用域名，用自签证书和 `https://localhost/` 验证。

### 1.1 GitHub SSH 私钥(必须 —— 仓库是 private)

Songshu 仓库是私有仓库，**不能匿名 clone**。VPS 上必须先配好可访问该仓库的 SSH 私钥，否则后面 install.sh 内部的 `git clone` 会失败（或 fallback 到 HTTPS 然后卡在交互式 username/password 提示）。

#### 1.1.1 在 VPS 上生成新的 SSH key

```bash
# 在 VPS 上以目标安装用户身份执行（不要 sudo）
ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519 -N "" -C "$(whoami)@$(hostname)"
chmod 700 ~/.ssh
chmod 600 ~/.ssh/id_ed25519
chmod 644 ~/.ssh/id_ed25519.pub
```

`-N ""` 表示不设密码（部署机器上的 daemon 不能交互输入 passphrase）。如果机器只跑 Songshu 这一个服务，这种 no-passphrase key 是常规做法。

#### 1.1.2 将公钥挂到 GitHub

打印公钥：

```bash
cat ~/.ssh/id_ed25519.pub
```

选其中一种方式挂上去：

| 方式 | 适用 | 操作 |
|---|---|---|
| **个人 SSH key** | 你自己的 VPS、长期使用 | https://github.com/settings/keys → New SSH key，粘贴公钥 |
| **仓库 deploy key**（推荐） | 多 VPS 部署、只授权这个仓库 | https://github.com/asfovan/songshu/settings/keys → Add deploy key，粘贴公钥；`Allow write access` **不要勾**（部署机只需读） |

#### 1.1.3 写 SSH config 并验证

```bash
# 追加到 ~/.ssh/config（首次没有就直接创建）
cat >> ~/.ssh/config <<'EOF'

Host github.com
  HostName github.com
  User git
  IdentityFile ~/.ssh/id_ed25519
  IdentitiesOnly yes
EOF
chmod 600 ~/.ssh/config
```

验证：

```bash
ssh -T git@github.com
```

成功应返回类似：

```
Hi asfovan! You've successfully authenticated, but GitHub does not provide shell access.
```

或者（如果用的是 deploy key）：

```
Hi asfovan/songshu! You've successfully authenticated, but GitHub does not provide shell access.
```

只有看到这一行，才能继续 §2。

#### 1.1.4 国内 VPS 的额外动作

国内云厂商（阿里云大陆 region、腾讯云大陆 region 等）直连 `github.com:22` 经常被限速到几十 KB/s，clone 会龟速 / 中断。在国内 VPS 上：

- 先在 VPS 装一个翻墙客户端（Clash / V2Ray / Hysteria 都行），监听本地 SOCKS5 端口（假设 `127.0.0.1:7890`）
- 给 `~/.ssh/config` 的 `Host github.com` 段追加一行 `ProxyCommand`：

```
  ProxyCommand nc -X 5 -x 127.0.0.1:7890 %h %p
```

需要 `nc`（OpenBSD netcat，Ubuntu 包名 `netcat-openbsd`）。

再次跑 `ssh -T git@github.com` 应该秒回。

**⚠ 海外 VPS 不需要 ProxyCommand**，加了反而会失败（VPS 本机没 7890 监听）。

### 1.2 网络代理（messaging 平台需要时）

如果要把 Songshu 接入 Telegram / Discord 等被墙的服务，gateway daemon 自身也需要 HTTPS 代理。这部分**不影响 git clone**，是后置步骤，看 §5。

## 2. 安装

Songshu 仓库私有，不支持 `curl ... | bash` 一行流（GitHub 对未认证请求返回 404）。标准两步：

```bash
# 1. clone（用 §1.1 配好的 SSH key）
git clone git@github.com:asfovan/songshu.git /tmp/songshu-bootstrap

# 2. 跑 install.sh
bash /tmp/songshu-bootstrap/scripts/install.sh

# 3. 清掉 bootstrap 目录（install.sh 会把代码 clone 到 ~/.songshu/songshu/，
#    bootstrap 副本无用了）
rm -rf /tmp/songshu-bootstrap
```

`install.sh` 会完成仓库重新拉取、Python / Node 依赖安装、配置初始化，并询问是否安装两个后台服务。

### 2.1 常用 flag

| flag | 默认 | 用途 |
|---|---|---|
| `--cn-mirror` | off | 国内 VPS apt 源换成清华 tuna（原配置备份到 `*.bak-pre-songshu-cn-mirror`）。仅在默认 `archive.ubuntu.com` / aliyun POP 连不通时加 |
| `--songshu-home <dir>` | `$HOME/.songshu` | 自定义 SONGSHU_HOME 路径（数据 + 代码副本都跟着走） |
| `--dir <path>` | 跟随 `--songshu-home` | 单独指定代码安装目录 |
| `--skip-browser` | off | 不下载 Playwright Chromium（浏览器工具不可用，但安装快） |

例：国内 VPS：

```bash
bash /tmp/songshu-bootstrap/scripts/install.sh --cn-mirror
```

### 2.2 服务安装

安装脚本默认会询问是否把 gateway 和 dashboard 装成 systemd user service。回答 yes 后会执行：

```bash
songshu gateway install
songshu dashboard install
```

默认服务名：

```bash
systemctl --user status songshu-gateway
systemctl --user status songshu-dashboard
```

如果要安装为开机级 system service：

```bash
sudo songshu gateway install --system --run-as-user "$USER"
sudo songshu dashboard install --system --run-as-user "$USER"
sudo songshu gateway start --system
sudo songshu dashboard start --system
```

User service 需要 linger（否则用户登出后服务停）：

```bash
sudo loginctl enable-linger $USER
```

## 3. Dashboard Token

Dashboard 默认监听本机回环地址：

```bash
http://127.0.0.1:9119
```

首次启动会生成 token 文件：

```bash
cat ~/.songshu/dashboard_token
```

systemd 日志也会打印 token 与 token 文件路径：

```bash
journalctl --user -u songshu-dashboard -n 50 --no-pager | grep -i token
```

浏览器第一次远程访问时，把 token 放到 URL 查询参数：

```text
https://songshu.example.com/?token=PASTE_TOKEN_HERE
```

服务端验证通过后会设置 `songshu_dashboard_token` cookie；之后可直接打开：

```text
https://songshu.example.com/
```

前端页面会把同一个 token 注入到 API 请求头 `X-Songshu-Session-Token`。不要把
`~/.songshu/dashboard_token` 发到公共聊天、issue 或日志系统里。

## 4. 配置 LLM Provider

运行交互式配置：

```bash
songshu setup
```

最短路径可以先配置一个 OpenAI-compatible 自定义 endpoint，例如 DeepSeek：

```bash
songshu config set model.provider custom
songshu config set model.base_url https://api.deepseek.com/v1
songshu config set model.default deepseek-chat
songshu config set model.api_key sk-REPLACE_WITH_YOUR_KEY
```

也可以重新进入向导切换 provider：

```bash
songshu setup
```

## 5. 配置 messaging 平台

### 5.1 网络代理（被墙服务必须）

Telegram / Discord 等在国内被墙，gateway daemon 需要 HTTPS 代理才能连上。**daemon 不继承 shell env**，必须把代理持久化到 `~/.songshu/.env`：

```bash
# 交互式（推荐）—— 检测到 shell 有 HTTPS_PROXY 时默认 yes 持久化
songshu setup network

# 或脚本式
songshu config set HTTPS_PROXY http://127.0.0.1:7890
songshu config set HTTP_PROXY  http://127.0.0.1:7890
# 取消
songshu config unset HTTPS_PROXY
```

海外 VPS 不需要这一步。

### 5.2 Telegram

1. 在 Telegram 找到 `@BotFather`
2. 发送 `/newbot` 创建 bot，保存 bot token
3. 运行：

```bash
songshu setup
```

在 IM 平台里选择 Telegram 并粘贴 bot token。完成后重启 gateway：

```bash
systemctl --user restart songshu-gateway
systemctl --user status songshu-gateway --no-pager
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
sudo certbot --nginx -d songshu.example.com
```

部署示例配置：

```bash
cd ~/.songshu/songshu
sudo cp deploy/nginx.conf.example /etc/nginx/conf.d/songshu.conf
sudo sed -i 's/songshu.example.com/YOUR_DOMAIN_HERE/g' /etc/nginx/conf.d/songshu.conf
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
cd ~/.songshu/songshu
sudo cp deploy/Caddyfile.example /etc/caddy/Caddyfile
sudo sed -i 's/songshu.example.com/YOUR_DOMAIN_HERE/g' /etc/caddy/Caddyfile
sudo systemctl reload caddy
```

## 7. 手机访问验证

手机连接外网或同一 Wi-Fi，打开：

```text
https://songshu.example.com/?token=PASTE_TOKEN_HERE
```

验证顺序：

```bash
systemctl --user status songshu-dashboard --no-pager
systemctl --user status songshu-gateway --no-pager
journalctl --user -u songshu-dashboard -n 50 --no-pager
journalctl --user -u songshu-gateway -n 50 --no-pager
```

页面能打开后，给 Telegram bot 发一条消息，dashboard sessions 应实时出现对话，并返回 LLM 回复。

## 8. 升级与回滚

升级：

```bash
songshu update
systemctl --user restart songshu-gateway songshu-dashboard
```

回滚到上一个 tag：

```bash
cd ~/.songshu/songshu
git fetch --tags
git tag --sort=-creatordate | head
git checkout TAG_NAME
uv sync
systemctl --user restart songshu-gateway songshu-dashboard
```

如果是 root FHS 安装，代码目录通常是：

```bash
cd /usr/local/lib/songshu
```

## 9. 常见问题

### git clone 失败

最常见两种：

| 表现 | 原因 | 修复 |
|---|---|---|
| `Permission denied (publickey)` | SSH 公钥没挂到 GitHub，或挂错账户 | 重新执行 §1.1.2 / §1.1.3 |
| `SSH failed, trying HTTPS...` 然后卡在 `Username for 'https://github.com':` | 私有仓库 HTTPS fallback 拿不到凭证 | Ctrl+C 中断，按 §1.1 重新配 SSH，再跑 install.sh |
| clone 很慢、`fatal: early EOF` | 国内 VPS 直连 GitHub 被限速 / 抖动 | 走 §1.1.4 的 SOCKS ProxyCommand 方案 |

### 从旧 hermes / H2 前环境升级

```bash
unset HERMES_HOME HERMES_HOME_MODE
export SONGSHU_HOME="${SONGSHU_HOME:-$HOME/.songshu}"
if [ -d ~/.hermes ] && [ ! -e ~/.songshu ]; then mv ~/.hermes ~/.songshu; fi
```

如果 shell profile、systemd unit、launchd service 或镜像里仍设置了
`HERMES_HOME` / `HERMES_HOME_MODE`，改成 `SONGSHU_HOME` / `SONGSHU_HOME_MODE`。

### token 丢了

```bash
rm ~/.songshu/dashboard_token
systemctl --user restart songshu-dashboard
cat ~/.songshu/dashboard_token
```

### gateway 起不来

```bash
journalctl --user -u songshu-gateway -n 100 --no-pager
songshu gateway status --deep
```

常见原因：messaging 平台连接超时 → 90% 是缺代理（§5.1）。

### dashboard 起不来

```bash
journalctl --user -u songshu-dashboard -n 100 --no-pager
songshu dashboard status --deep
```

### LLM 首 token 变慢

```bash
songshu dashboard --port 9119 --host 127.0.0.1
```

打开 `/status` 页面查看 latency；历史 Z5 benchmark 见
`docs/benchmarks/latency-z5.md`。

## 10. 端到端验收 Checklist

- `ssh -T git@github.com` 返回 `Hi asfovan!` 或 `Hi asfovan/songshu!`
- `songshu --version` 可执行
- `~/.songshu/config.yaml` 存在
- `~/.songshu/.env` 存在
- `~/.songshu/dashboard_token` 存在且权限不宽于用户可读写
- `systemctl --user status songshu-gateway` 为 active
- `systemctl --user status songshu-dashboard` 为 active
- 国内 VPS：`songshu config show | grep -i proxy` 能看到持久化的 HTTPS_PROXY
- `https://songshu.example.com/` 可在桌面浏览器打开
- 手机浏览器可打开同一 HTTPS 地址
- Telegram bot 发消息后 dashboard sessions 出现新会话
- LLM 回复能回到 Telegram
- `journalctl --user -u songshu-gateway` 无持续重启循环
- `journalctl --user -u songshu-dashboard` 无持续重启循环
