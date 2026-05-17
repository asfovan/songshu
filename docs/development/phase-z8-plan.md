# Phase Z8 — 部署形态 计划

> 起草日：2026-05-17
> 状态：待 Codex 实施
> 大纲对应：`docs/development/zhenguo-立项大纲.md` §13
> 工时预估：3-5 天（单人）

---

## 1. 目标

让 zhenguo 能在一台干净的 Linux 环境上做到：

1. 从一条 `curl … | bash` 命令开始，完成代码拉取 + 依赖安装 + 配置初始化 + 服务启动。
2. dashboard（9119）与 gateway 都作为 systemd unit 常驻，开机自启，崩溃自重启。
3. 通过 nginx（默认）或 caddy（可选）做 HTTPS 反代，把 dashboard 暴露到对外端口，token 鉴权。
4. 浏览器（含手机）从 LAN 访问反代域名 / IP 看到 zhenguo dashboard 登录页，能发消息、看 sessions。

**冒烟环境**：本 Phase 真机冒烟直接在 WSL（`/home/asfos/zhenguo/`）内完成，
Windows 侧通过 SSH（`asfos@<wsl-ip>`）连入操作。VPS / 公网域名 / 真证书的
端到端验证留待 Z8 后用户实际部署时确认，本 Phase 不做。

立项大纲 §13 列的 4 件交付物在本 Phase 全部落地：

- `zhenguo-gateway.service` / `zhenguo-dashboard.service` — systemd unit 模板
- `scripts/install.sh` — 远程安装脚本（**已存在，本 Phase 完成 Z8 收尾，不重写**）
- `deploy/nginx.conf.example` — HTTPS 反代示例
- `docs/deploy.md` — 端到端部署文档

---

## 2. 当前现状审计（2026-05-17 复核）

### 2.1 已存在能直接复用的

| 项 | 位置 | 状态 |
|---|---|---|
| 一键安装脚本 | `scripts/install.sh` (~2017 行) | 已覆盖 OS 探测、uv / npm / Python 3.11 安装、git clone、`uv sync`、web build、`hermes`→`zhenguo` 数据迁移、root FHS 布局 (`/usr/local/lib/zhenguo` + `/usr/local/bin/zhenguo`)、`zhenguo setup` 触发、`zhenguo gateway install` 调用 |
| gateway systemd 安装 | `zhenguo_cli/gateway.py` 内 `gateway install/start/stop/status/uninstall` 子命令 | 已能动态写 user / system scope 的 `zhenguo-gateway.service`，含 `Restart=always`、`ZHENGUO_HOME=` env 注入、SIGUSR1 重启协议、unit 文件路径探测 |
| CLI 入口 | `pyproject.toml [project.scripts]` | `zhenguo` / `hermes`（兼容）/ `zhenguo-agent` / `zhenguo-acp` 已就绪 |
| 数据目录约定 | `~/.zhenguo/`（root 用户也是 `/root/.zhenguo/`） | Z1 已统一 |

**结论：本 Phase 不需要再写一个 `deploy/install.sh`，`scripts/install.sh` 即官方安装入口。**

### 2.2 缺口（本 Phase 要补的）

1. **dashboard 没有 systemd unit**：`zhenguo dashboard --port 9119` 当前要前台或用户手动 `nohup`，VPS 重启就丢。
2. **install.sh 顶部 repo URL 是占位符**：
   - `REPO_URL_SSH="git@github.com:<your-org>/zhenguo.git"` （脚本注释里写明 `TODO(Z8)`）
   - `REPO_URL_HTTPS="https://github.com/<your-org>/zhenguo.git"`
3. **`deploy/` 目录尚未建立**，nginx / caddy 示例、checked-in 的 service 模板都没有。
4. **没有部署文档**：`docs/` 下只有 `development/`、`benchmarks/`、`hermes-local-setup.md`，缺 `deploy.md`。
5. **首次启动的 token 引导未文档化**：dashboard `__ZHENGUO_SESSION_TOKEN__` 中间件依赖 `~/.zhenguo/` 里的 token 文件，但安装脚本没显式提示用户去哪查 / 怎么发给手机。
6. **install.sh 的 `zhenguo gateway install` 路径只装 gateway，不装 dashboard**（L1789 附近）。需要在 install.sh 末尾追加 `zhenguo dashboard install` 的对称分支。

---

## 3. Scope

### 3.1 在 Z8 范围内

- 给 dashboard 加 systemd 安装能力（在 CLI 与 install.sh 两处对称）
- 把 install.sh 的 repo URL 占位符替换为真实 `origin`（用户给定后写入；若 review 时仍未定，先用 `ZHENGUO_REPO_URL` 环境变量 + 默认值 + WARN，可后续无痛切）
- 新建 `deploy/` 目录，落地 nginx 反代示例、可选 caddy 示例、checked-in service unit 模板（与运行时动态写出的 unit 一致，便于运维直接看到 / 复用）
- 写 `docs/deploy.md` 端到端文档
- VPS 真机冒烟：在一台干净 Ubuntu 24.04（或等价容器 / VM）上跑完整流程

### 3.2 不在 Z8 范围内

- **不做 Z7 多主机能力**：保持大纲既定排期
- **不重写 install.sh 主体逻辑**：仅做"末尾追加 dashboard 服务挂载 + URL 占位"两处定点改动
- **不引入 Docker 部署形态**：Z1.5 已明确 zhenguo = 裸机 / WSL / VPS
- **不引入容器编排 / Ansible / Terraform**：本 Phase 是单机部署，多机由 Z7 处理
- **不强制 HTTPS 证书自动化**：文档里给 certbot one-liner 与 caddy 替代方案，由部署者选；脚本不直接接管 certbot
- **不动 OpenAI 兼容 API server (8642)**：默认仍只监听 127.0.0.1，反代示例只给 dashboard。要暴露 8642 由用户自行加 server block（在 `deploy/nginx.conf.example` 内写注释样例）
- **不做 Termux / macOS 部署文档**：install.sh 自身保留多平台支持，但 `docs/deploy.md` 只覆盖 Linux VPS 目标

---

## 4. 落地子任务

> 每个子任务给出：要改 / 新增的文件、关键改动、单项验收。
> 排列顺序即建议的实施顺序（前后有依赖时显式标出）。

### Z8.1 dashboard systemd 服务能力（前置，其它子任务依赖此处）

**目标**：在 `zhenguo_cli/` 内增加 `dashboard install / start / stop / status / uninstall` 子命令，行为镜像 gateway。

**改动**：

- 新建 `zhenguo_cli/dashboard_service.py`（或并入 `zhenguo_cli/web_server.py` 的 service helper 段）：
  - 单元文件名 `zhenguo-dashboard.service`
  - `ExecStart=<install_prefix>/zhenguo dashboard --port 9119 --host 127.0.0.1`
  - `Environment="ZHENGUO_HOME=<resolved>"`、`Environment="UV_NO_CONFIG=1"`
  - `Restart=always`、`RestartSec=3`、`WorkingDirectory=<install_dir>`
  - user / system scope 路径探测复用 `zhenguo_cli/gateway.py` 里 `get_systemd_unit_path()` / `supports_systemd_services()` / `_select_systemd_scope()` —— **抽公共 helper** 到 `zhenguo_cli/_systemd.py`，gateway 与 dashboard 同时切过去（避免代码二份分叉）
- 在 `zhenguo_cli/main.py` 注册 `cmd_dashboard_install / start / stop / status / uninstall` 与 `zhenguo dashboard install` 等 subparser
- `zhenguo gateway` 现有 docstring & help 同步追加 dashboard 服务说明（main.py 头注释 L7-L13）

**验收**：

- `zhenguo dashboard install && zhenguo dashboard start` 在 user scope 下生效，`systemctl --user status zhenguo-dashboard` 看到 active(running)
- root 安装时落到 system scope `/etc/systemd/system/zhenguo-dashboard.service`
- `zhenguo dashboard status` 输出与 `zhenguo gateway status` 风格一致
- 新增 unit test：`tests/zhenguo_cli/test_dashboard_service.py` 覆盖 unit 文件渲染（用临时目录 mock `Path.home()`），不依赖真实 systemd
- 与 gateway 共享的 systemd helper 不破坏现有 `tests/zhenguo_cli/test_gateway*.py`

### Z8.2 install.sh 末尾追加 dashboard 服务挂载分支

**目标**：让 `curl … | bash` 同时挂上 gateway + dashboard 两个 service，不再要求用户手动 `zhenguo dashboard install`。

**改动**：

- `scripts/install.sh` ~L1780-L1820 段（"Would you like to install the gateway as a background service?"）复制一份对称分支，prompt 文案改为 dashboard，逻辑：
  ```
  prompt_yes_no "Would you like to expose the web dashboard as a background service?" "yes"
    → systemctl 可用 → zhenguo dashboard install && zhenguo dashboard start
    → 否则 → nohup zhenguo dashboard --port 9119 > $ZHENGUO_HOME/logs/dashboard.log 2>&1 &
  ```
- 安装成功页（`print_success` 内 `🚀 Commands` 段）追加：
  - `zhenguo dashboard install   Install dashboard service (web UI)`
  - 提示 `Dashboard URL: http://127.0.0.1:9119`
  - 提示 token 来源文件路径
- 修复 `REPO_URL_SSH` / `REPO_URL_HTTPS` 的 `<your-org>` 占位：**用户会在 Codex 接手前给出真实 origin URL，直接硬编码写入**（不走 env var fallback，避免运行时分支），同步移除脚本里 `TODO(Z8)` 注释行

**验收**：

- 在干净 Ubuntu 24.04 容器中 `curl -fsSL .../install.sh | bash`，过程不报错，末尾两个 systemd service 都 active
- `systemctl --user list-units 'zhenguo-*'` 列出 gateway + dashboard 两个 unit
- 浏览器本机 `http://127.0.0.1:9119` 通

### Z8.3 deploy/ 目录与 checked-in 模板

**目标**：把"运行时动态写出的 unit 内容"显式 checked-in，便于运维 audit、CI lint、镜像分发。

**新建文件**：

```
deploy/
├── README.md                          # 简介 + 与 scripts/install.sh 的关系
├── zhenguo-gateway.service.template   # systemd unit 模板（含 @VAR@ 占位）
├── zhenguo-dashboard.service.template
├── nginx.conf.example                 # HTTPS 反代，dashboard 9119 → :443
└── Caddyfile.example                  # 可选 caddy 等价配置
```

**模板规则**：

- 占位符用 `@ZHENGUO_HOME@` / `@INSTALL_DIR@` / `@USER@` / `@CMD_PATH@`，与运行时 `gateway.py::_render_unit_file()` 字符串一致
- 在 `zhenguo_cli/gateway.py` / `_systemd.py` 内增加测试钩子：渲染逻辑读取仓库 `deploy/*.service.template`，找不到时回退到当前硬编码字符串。**仓库内模板与运行时输出必须 bit-identical**，加 `tests/zhenguo_cli/test_systemd_templates.py` 锚定
- `deploy/README.md` 写清：
  - `deploy/*.template` 是仓库内单一真相
  - 运行时 `zhenguo gateway install` 会读取这些模板并 substitute 后写到 `/etc/systemd/system/` 或 `~/.config/systemd/user/`
  - 运维想直接看 prod 上生效的 unit，用 `systemctl cat zhenguo-gateway`

**nginx 反代要点**（落到 `nginx.conf.example`）：

- `server_name <your-domain>;`
- `listen 443 ssl http2;` + certbot 证书路径
- `proxy_pass http://127.0.0.1:9119;`
- `proxy_http_version 1.1;` + `Upgrade` / `Connection` header（SSE / WebSocket 流式输出必需）
- `proxy_read_timeout 600s;`（长连接 LLM stream）
- `client_max_body_size 25M;`（dashboard 上传附件）
- HTTP→HTTPS 301 重定向 server block
- **注释段**给出 8642 API server 反代示例（默认注释掉），并显式提示：暴露 8642 = 让 OpenAI 兼容 API 对公网开放，必须确认认证已开
- 头部加 `# Generated by Phase Z8 — keep in sync with docs/deploy.md`

**Caddyfile 等价配置**：用 Caddy 自动 ACME 一并示例，更适合初学者。

**验收**：

- `nginx -t -c deploy/nginx.conf.example`（用 stub `server_name` / 证书路径）能通过 syntax 检查；不通过则用 dummy 证书路径 + `# REPLACE: …` 注释让运维自填
- `tests/zhenguo_cli/test_systemd_templates.py` 验证模板与运行时渲染一致

### Z8.4 docs/deploy.md 部署文档

**目标**：一份能让"从没用过 zhenguo 的人"按步走通的部署 SOP。

**章节结构**（命中"手机也能验证"这条最终验收准则）：

1. **目标读者与前置假设**：Ubuntu 24.04，sudo 权限，已有一个解析到 VPS 的域名
2. **一行安装命令**：`curl -fsSL https://raw.githubusercontent.com/<org>/zhenguo/main/scripts/install.sh | bash`
3. **首次启动 token 流程**：dashboard 启动后从 `~/.zhenguo/dashboard_token` 取 token（或 systemd unit 启动后立刻 `journalctl --user -u zhenguo-dashboard | grep token`），第一次用浏览器访问的 URL 形如 `https://<domain>/?token=<token>`
4. **配置 LLM provider**：`zhenguo setup` 走最短路径（custom endpoint + deepseek 各一份示例）
5. **配置一个 IM**：以 Telegram 为最短路径，给出 BotFather 创建 + `zhenguo setup` 选 telegram + 验证消息往返
6. **HTTPS 反代**：
   - 选项 A：nginx + certbot（详细命令）
   - 选项 B：caddy 自动 ACME（更短）
   - 防火墙：`ufw allow 80,443/tcp`
7. **手机访问验证**：手机浏览器打开 `https://<domain>/`，输入 token，看 sessions → 发 Telegram 消息 → dashboard 实时显示对话
8. **升级 / 回滚**：`zhenguo update` 行为说明、`systemctl restart zhenguo-{gateway,dashboard}`、回滚到上个 git tag 的步骤
9. **常见问题**：
   - dashboard token 丢了怎么办（删除文件让脚本重生）
   - gateway 服务起不来时的日志位置（`journalctl --user -u zhenguo-gateway`）
   - LLM 首 token 慢的 self-diagnosis（指向 `/status` 页 + `docs/benchmarks/latency-z5.md`）

**写作要求**：

- 全文中文，与立项大纲风格一致
- 每个命令都给可直接复制粘贴的形式，不留 shell 变量未替换
- 在文档顶部用 callout 提醒：本文档与 `scripts/install.sh` / `deploy/` 模板必须保持同步，改一处需要同步另两处
- 文末附"端到端验收 checklist"（10 条左右），对应大纲 §15.2

### Z8.5 WSL 内冒烟 + SSH 远程操作

**目标**：在当前 WSL 环境（`/home/asfos/zhenguo/`，user = `asfos`）内跑完整部署流程，
Windows 侧用 SSH 连入完成所有操作，把日志钉到 `docs/development/phase-z8-notes.md`。

**WSL → 准 VPS 等价说明**：

- WSL2 自带 systemd（Ubuntu 22.04+ 默认 enabled，需要 `/etc/wsl.conf` 内 `[boot] systemd=true`），
  user-scope `systemctl --user` 与 system-scope 都可用，与真 VPS 行为一致
- 服务监听 127.0.0.1 时 Windows 主机可直接 `localhost:9119` 命中（WSL2 自动端口转发）
- SSH 入口：在 WSL 内启用 `ssh.service`（`sudo systemctl enable --now ssh`），
  Windows 侧 `ssh asfos@<wsl-ip>` 或 `ssh asfos@localhost -p 22` 即可登陆
- LAN 内手机访问：用 `netsh interface portproxy` 把 Windows `:443` 转发到 WSL `:443`，
  手机连同一 WiFi 时通过 Windows 主机 IP 访问。**本步骤是可选 LAN 冒烟**，不通过不阻塞 Phase 验收

**操作清单**（Codex 在 WSL 内执行）：

1. **预备 SSH 入口**（如未启用）：
   - `sudo apt install -y openssh-server`
   - 编辑 `/etc/ssh/sshd_config` 确保 `Port 22` / `PasswordAuthentication yes`（或上传公钥）
   - `sudo systemctl enable --now ssh`
   - 在 `docs/development/phase-z8-notes.md` 记录 WSL IP（`ip addr show eth0` 或 `hostname -I`）
   - Windows 侧从用户机器 `ssh asfos@<wsl-ip>` 验证可登陆
2. **执行 install.sh**（在已有仓库的当前 cwd 用 `--no-clone` 模式，或在临时 user 下做完整 fresh install 二选一；建议两种都跑一遍）：
   - Fresh path：起一个临时 user（`sudo useradd -m zguo-smoke`，`sudo -iu zguo-smoke`），从该用户执行 `curl … | bash`，验证脚本对干净用户能跑通
   - In-place path：当前 `asfos` user 跑 `bash scripts/install.sh --no-clone --skip-setup`，验证既有开发环境上重复跑不破坏现有 `~/.zhenguo/`
3. **配 provider + IM**：deepseek（密钥从 `~/.zhenguo/.env` 或 memory 记录的 bench env location 取）+ Telegram bot（如有现成 bot token 直接复用，否则跳过 IM 联通，仅验 dashboard）
4. **HTTPS 反代验证**（用 self-signed cert，不接 certbot）：
   - `openssl req -x509 -newkey rsa:2048 -keyout /tmp/zhenguo.key -out /tmp/zhenguo.crt -days 30 -nodes -subj "/CN=localhost"`
   - 用 `deploy/nginx.conf.example` 派生一份 `/tmp/zhenguo-nginx.conf`，证书路径指 `/tmp/zhenguo.{crt,key}`
   - `sudo nginx -t -c /tmp/zhenguo-nginx.conf` + `sudo nginx -c /tmp/zhenguo-nginx.conf`
   - Windows 侧浏览器访问 `https://localhost/`，接受 self-signed 警告后进入 dashboard 登录页
5. **LAN 手机冒烟（可选）**：
   - Windows PowerShell（管理员）：`netsh interface portproxy add v4tov4 listenport=443 listenaddress=0.0.0.0 connectport=443 connectaddress=<wsl-ip>`
   - Windows 防火墙开 443 inbound
   - 手机连同 WiFi，浏览器访问 `https://<windows-lan-ip>/`
   - 跑通则记一行验收，跑不通不阻塞 Phase
6. **Telegram 端到端**（如完成 step 3）：手机 Telegram 发消息 → dashboard 实时显示对话 → LLM 回复回来
7. **重启验证**：`sudo systemctl restart zhenguo-gateway zhenguo-dashboard`（或重启 WSL `wsl --shutdown` 后重开），确认两个服务自启
8. 全程把命令、踩坑、修复记到 `docs/development/phase-z8-notes.md`

**验收**：

- step 1, 2, 4, 7 全过，step 3, 6 至少其一过（dashboard 可见 + 至少能配 1 个 provider）
- step 5（LAN 手机）通过则在 notes 内勾选，未通过显式标注原因（不阻塞 Phase 验收）
- `docs/development/phase-z8-notes.md` 给出冒烟时间线 + 端到端首 token p50（与 Z5 benchmark 横向对比，确认 WSL 反代链路上未明显劣化）

---

## 5. 文件清单（Codex 改动地图）

**新建**：

- `zhenguo_cli/_systemd.py`（gateway / dashboard 共享 helper，从 `gateway.py` 抽取）
- `zhenguo_cli/dashboard_service.py`（或并入 `web_server.py`，看抽取后 helper 复用是否更顺）
- `tests/zhenguo_cli/test_dashboard_service.py`
- `tests/zhenguo_cli/test_systemd_templates.py`
- `deploy/README.md`
- `deploy/zhenguo-gateway.service.template`
- `deploy/zhenguo-dashboard.service.template`
- `deploy/nginx.conf.example`
- `deploy/Caddyfile.example`
- `docs/deploy.md`
- `docs/development/phase-z8-notes.md`（实施完写）

**修改**：

- `zhenguo_cli/main.py` — 注册 dashboard service subcommands + help 文案
- `zhenguo_cli/gateway.py` — 切到 `_systemd.py` 的 helper，删除重复代码（行为不变）
- `scripts/install.sh` — 末尾追加 dashboard service prompt；修 `REPO_URL_*` 占位；安装成功提示追加 dashboard 入口
- `docs/development/zhenguo-立项大纲.md` —— Phase Z8 段落补"已完成"快照（在 Codex 完工时改，非现在）
- `README.md` / `README.zh-CN.md` —— 在"快速开始"段追加 dashboard 服务命令（一行）

---

## 6. 验收（最终 Phase 级别）

按立项大纲 §13 + §15.2，按本 Phase 范围（WSL 冒烟）收敛：

1. ✅ 在 WSL 干净 user 下 `bash scripts/install.sh` 完成全自动安装
2. ✅ gateway + dashboard 都是 systemd active(running)，`systemctl restart` / WSL 重开后自启
3. ✅ Windows 侧 SSH 进 WSL 全程操作；Windows 浏览器经 nginx self-signed HTTPS 访问 `https://localhost/` 看到 dashboard 登录页，token 鉴权生效
4. ⚙ Telegram bot 端到端（dashboard 实时显示对话 + LLM 回复）—— 有 bot token 则验证，否则记为遗留
5. ⚙ LAN 内手机访问（Windows portproxy 转发）—— 通过则记一行，不通过不阻塞
6. ✅ `deploy/` 目录 4 件交付物齐全（README、两个 service.template、nginx.conf.example、Caddyfile.example）
7. ✅ `docs/deploy.md` 完整且与脚本 / 模板同步
8. ✅ pytest 两步法净新增 failure = 0（与 Z6 baseline `docs/benchmarks/pytest-z6.log` 对比），日志落 `docs/benchmarks/pytest-z8.log`
9. ✅ `docs/development/phase-z8-notes.md` 记录冒烟时间线、命令、踩坑与遗留项

---

## 7. 风险与回退

| 风险 | 概率 | 影响 | 缓解 |
|---|---|---|---|
| install.sh 末尾追加 dashboard 服务挂载与现有 gateway 分支耦合，回归既有用户流程 | 中 | 中 | 改动用新 helper function，复用 `prompt_yes_no` 同一回答路径；保留默认 yes 但允许跳过 |
| 抽 `_systemd.py` 时 gateway 行为漂移 | 中 | 高（gateway 是核心服务） | 抽取前后对 `tests/zhenguo_cli/test_gateway*.py` 完整跑一遍；新 helper 不引入新逻辑，仅搬移 |
| dashboard 在 system scope 下监听 0.0.0.0 误暴露公网（绕过 nginx 反代） | 低 | 高 | unit 模板硬编码 `--host 127.0.0.1`；nginx 反代是唯一对外入口；`docs/deploy.md` 顶部红字提示 |
| nginx 反代未正确转发 SSE / WebSocket，导致流式输出卡顿 | 中 | 中 | 反代示例显式带 `proxy_buffering off;` + `Upgrade` header；冒烟验证 |
| repo URL 占位符未替换 | 低 | 低 | 用户已确认在 Codex 接手前给出真实 origin，直接硬编码；Codex 起手第一件事就是替换并 grep 确认无残留 |
| WSL 冒烟与真 VPS 行为分歧 | 中 | 低 | systemd / nginx / 端口转发 在 WSL2 上与 VPS 行为等价，差异点（无公网域名、无 certbot 真证书）在 notes 显式列出，留待真部署时单独验证 |
| WSL `ssh.service` 与 Windows OpenSSH server 端口冲突 | 低 | 低 | 默认 WSL ssh 跑 22 端口，Windows 主机若也开了 22 会冲突；冒烟前先 `netstat -an \| grep :22` 检查，必要时改 WSL `Port 2222` |

**回退路径**：

- Z8 是纯增量 Phase，不动 Z0~Z6 的核心代码。若某子任务卡住，可单独回滚该子任务 commit；最坏情况整 Phase revert，仓库回到 Z6 状态不影响已上线功能。

---

## 8. 测试方法

遵循立项大纲 §3.5 两步法：

- **Step A** + **Step B** 全跑，日志落 `docs/benchmarks/pytest-z8.log`
- 净新增 failure = 0（基线 `docs/benchmarks/pytest-z6.log`）
- 新增定向回归套件：
  - `tests/zhenguo_cli/test_dashboard_service.py` —— unit 文件渲染
  - `tests/zhenguo_cli/test_systemd_templates.py` —— 仓库模板 vs 运行时渲染等价
  - `tests/zhenguo_cli/test_gateway*.py` —— 既有套件，确认抽 helper 后未回归
- install.sh 不进 pytest，用真机冒烟覆盖

---

## 9. 上下文交接给 Codex

Codex 接到本 Phase 后建议的实施顺序：

1. 先 Z8.1（抽 helper + 加 dashboard service 子命令 + 单测）
2. 再 Z8.3（落 `deploy/` 模板 + 模板等价测试），确保 Z8.1 的渲染逻辑能直接读这些模板
3. 然后 Z8.2（install.sh 收尾），此时 dashboard service 已可用
4. 接着 Z8.4（写 `docs/deploy.md`），写作过程会反过来发现 1-3 的边界 bug
5. 最后 Z8.5（真机冒烟）

**关键 invariant**：

- 抽 `_systemd.py` 后 gateway 单元文件内容必须与 Z6 末态一字不差（用 `pytest tests/zhenguo_cli/test_gateway*.py` + diff 锚定）
- dashboard unit 模板里 `--host 127.0.0.1` 硬编码不可被环境变量覆盖（防误暴露）
- 仓库内 `deploy/*.service.template` 与运行时输出 bit-identical（`test_systemd_templates.py` 锚定）
- `scripts/install.sh` 主体逻辑不动，只在两处定点追加
