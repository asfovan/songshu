# AGENTS.md

本文件是仓库的**唯一权威规则源**。`CLAUDE.md` 只是入口指针。
`rules/*.md` 在存在时承载跨目录细则。`docs/` 已 gitignore,只作本地草稿 / 笔记 / 阶段计划,**不构成任何前置条件**。

---

## 一、权威来源

- 执行依据只来自 `AGENTS.md`、`rules/*.md`、当前对话中的用户指令。
- 长期规则只能写入 `AGENTS.md` 或 `rules/*.md`;不要写进 `docs/` 充当规则,因为 `docs/` 不进 git。
- 开始实现前先检查当前代码。遇到歧义、需求冲突、明显超出任务边界时先确认。
- 不把阶段计划、历史进度、临时 TODO、个人笔记写入本文件;这些内容放 `docs/development/`。

---

## 二、命名规则

- 产品名:Songshu,中文写 **松鼠**。
- 公司 / 平台 / 出品方:榛果 / ZhenGuo.ai。
- 代码、文档、persona 中出现产品中文名时一律用 `松鼠`;只有表达公司 / 平台 / 出品方时才用 `榛果`。
- 新增内部配置和环境变量默认使用 `SONGSHU_*`。保留 legacy 名称只能用于兼容既有行为,并在代码或测试中说明原因。

---

## 三、安装态约定

### 三种代码位置

| 路径 | 用途 |
|---|---|
| `/home/asfos/repo/songshu/` | **dev repo**。Codex / Claude 改代码、git 操作都在这里 |
| `~/.songshu/songshu/` | install.sh 装出来的**运行时副本**(editable venv) |
| `~/.songshu/` | default profile 的 **SONGSHU_HOME 数据**(.env / config.yaml / SOUL.md / sessions / profiles / logs / ...) |

用户敲 `songshu`(`~/.local/bin/songshu` wrapper)走的是**运行时副本**,不是 dev repo。

### Profile 目录

- default profile 就是 `~/.songshu/`,不是 `~/.songshu/profiles/default/`。
- 命名 profile 位于 `~/.songshu/profiles/<name>/`。
- `~/.songshu/songshu/` 虽然在 `~/.songshu/` 下,但它是运行时代码副本,不是 profile 数据。

### install.sh 默认路径

- 默认 `SONGSHU_HOME=$HOME/.songshu`。
- 默认 `INSTALL_DIR=$SONGSHU_HOME/songshu`。
- 可通过 `--songshu-home <dir>` 或 `SONGSHU_INSTALL_DIR=<dir>` 覆盖。
- 运行时 venv 目录名是 `venv/`,不是 dev repo 的 `.venv/`。

### 合并后同步运行时副本

每次把代码合并进 `main` 并 push 后,如果 `~/.songshu/songshu` 存在,必须同步:

```bash
[ -d ~/.songshu/songshu ] && (
  cd ~/.songshu/songshu
  git pull --ff-only origin main
  # 仅当本次 pull 触及 pyproject.toml / uv.lock 时才重装 deps
  if git diff --name-only ORIG_HEAD HEAD | grep -qE '^(pyproject\.toml|uv\.lock)$'; then
    VIRTUAL_ENV="$(pwd)/venv" uv pip install -e .
  fi
  # 仅当本次 pull 触及 web/ 时才重建前端
  if git diff --name-only ORIG_HEAD HEAD | grep -q '^web/'; then
    (cd web && npm install && npm run build)
  fi
  # service 在跑时按需重启:songshu dashboard restart && songshu gateway restart
)
```

要点:

- editable install 下,纯 Python 改动 `git pull` 后即时生效,通常不需要 reinstall。
- 运行时副本重装依赖时必须显式 `VIRTUAL_ENV="$(pwd)/venv"`,避免在旁边新建孤儿 `.venv`。
- 运行时副本 remote 应该是 SSH;如发现是 HTTPS,执行 `git remote set-url origin git@github.com:asfovan/songshu.git`。
- 副本不存在时跳过同步。

---

## 四、Git 与 GitHub

- 远端 `origin` 使用 `git@github.com:asfovan/songshu.git`。
- private repo 下不要依赖 HTTPS remote;无凭证时会卡在交互式 username/password。
- 不在 WSL 内安装 / 配置 Git Credential Manager。
- 不把私钥、token、PAT、API key 写进仓库文件或 commit。
- 接到新任务时创建任务分支;是否提交、合并、删除分支以当前用户指令为准。
- 可能存在用户或其他工具留下的未提交改动。不要回滚自己没做的改动;若影响当前任务,先理解并与之协作。

### WSL SSH 约束

- WSL 本机可用 `~/.ssh/id_ed25519` 直连 GitHub。
- WSL 的 GitHub SSH ProxyCommand 只对本机有效,不要同步到 VPS / 裸机 / 容器。
- VPS / 裸机通常直连 GitHub,不应继承 WSL 的 `127.0.0.1:10808` 代理假设。

---

## 五、开发规则

### 不造轮子

1. 遇到需要新能力时,先查找成熟开源实现,不要默认从零实现。
2. 对候选方案比较技术栈兼容性、维护活跃度、许可证、社区规模、与松鼠需求匹配度。
3. 优先级:改造 > 薄封装 > 重写。
4. 记录上游版本与改造点(commit message / 文件 header / 相关文档均可)。

### 代码修改

- 优先沿用仓库既有模式、框架、helper API。
- 变更范围保持最小,避免无关重构和元数据 churn。
- 配置、结构化数据、协议文本优先用结构化 API 或 parser,不要用脆弱字符串拼接。
- 新增抽象必须解决真实复杂度、明显重复或匹配已有本地模式。
- 测试覆盖按风险决定:共享逻辑、跨模块契约、用户可见工作流需要更明确的回归测试。

### 文档落点

- 规则新增 / 变更 / 废弃 → `AGENTS.md` 或 `rules/*.md`。
- 阶段计划 / 草稿 / 评估记录 → `docs/development/`。
- `docs/` 不进 git,不要把它当作协作前置条件或唯一事实来源。

---

## 六、平台与运行时

### 平台兼容性硬约束

- 当前开发与验证可能在 WSL 中进行,但 **WSL 问题修复不得影响原生 macOS / 原生 Linux 的正常行为**。
- WSL 专用 workaround 必须显式受 `is_wsl()` / WSL 环境判断约束,不能把 WSL 的 namespace、Windows PATH、ProxyCommand、`nsenter`、`/mnt/c/...`、`/init` 等假设泛化到 macOS、Linux VPS、裸机或容器。
- 只在 WSL 上验证过 systemd / PATH / SSH / service install/status/start 等修复时,必须用单元测试覆盖非 WSL / macOS / 原生 Linux 不走 WSL 分支;无法实际运行对应平台时在回复里说明验证边界。
- 禁止为修复 WSL 登录 / user systemd bus 问题无保护地改 `.bashrc`、profile、systemd unit 或 sudoers。涉及 `exec sudo nsenter ...` 这类登录链路改动时,必须先验证 sudoers 免密可用且有失败旁路。

### 服务管理路径

- Linux:gateway / dashboard 默认使用 systemd **user** service,按需支持 system service;`systemctl --user` 语义不能为 WSL 让步。
- macOS:不使用 systemd,保持 launchd / 前台运行路径;**不得引入 systemd 依赖**。
- 状态查询 (`gateway status` / `dashboard status`) 是**只读**操作,绝不能因 D-Bus 不可达而 raise — 必须降级到读 PID 文件 / `/proc` / unit 文件后返回信息。
- 启停类 (`start`/`stop`/`restart`/`install`/`uninstall`) 才允许预检 D-Bus 失败 abort,且失败提示要给具体可执行的修复指令,不要含糊的"换个 shell 试试"。

### 运行时配置

- `SONGSHU_HOME/.env` 是 daemon 读取的运行时配置入口。systemd unit 不继承交互 shell env,proxy / API key 等**必须持久化到 `.env`**。
- Proxy 配置优先通过下面三个入口,不要让用户改 systemd unit:
  - `songshu setup network`
  - `songshu config set HTTPS_PROXY http://127.0.0.1:10808`
  - `songshu config unset HTTPS_PROXY`

---

## 七、WSL 已知陷阱

### `/run/user/$UID` 被 WSLg stacked tmpfs 遮蔽 ⚠

**症状**:`systemctl --user *` 全部报 `Failed to connect to bus: No such file or directory`,
但 `ss -lx` 又显示 `/run/user/$UID/bus` 在 LISTEN,且 linger=yes、user@$UID.service active。

**真因**:WSLg 在 systemd-logind 创建的 user runtime tmpfs (mode=700, uid=$UID) 之上,
**再叠一层 tmpfs (mode=755)** 用来放 `wayland-0` / `vscode-ipc-*` 套接字。顶层那层是空的,把底下
systemd 的 `bus`、`systemd/private` 全屏蔽。pid 1、systemd --user、shell 都在**同一个 mount
namespace** — 这不是 namespace 分裂问题,看 `/proc/self/mountinfo` 会看到两条 `/run/user/$UID` 记录就是它。

**正确的 workaround**:
```bash
sudo umount -l /run/user/$UID   # lazy umount,WSLg / VS Code 已开的句柄不受影响
```

**永久禁掉**(在 Windows 侧 `%USERPROFILE%\.wslconfig`):
```ini
[wsl2]
guiApplications=false
```

**绝对不要给出的错误指引**:

- ❌ `sudo nsenter -t <systemd-user-pid> -m -- sudo -u "$USER" -i` —— 实测无效,pid 1 和 systemd --user 同 ns,nsenter 不解决遮蔽。
- ❌ `systemctl start user@$UID.service` —— linger=yes 时 service 已 active,start 是 no-op,不会重新 bind socket。
- ❌ 建议用户 `wsl --shutdown` 再开 —— 重开后 WSLg 还是会叠回来,问题再出现。

代码里需要给 D-Bus-not-reachable 提示时,先调 `songshu_cli._systemd.detect_user_runtime_stacked_overlay()`
判一下,有 overlay 就走 `umount -l` 提示,没有再退到通用 `daemon-reexec` / `restart user@` 建议。

### 其它 WSL 注意点

- `XDG_RUNTIME_DIR` 在 WSL 可能带尾斜杠 (`/run/user/1000/`) — 用 `Path` 拼接而不是字符串拼接。
- `pgrep -f 'systemd --user'` 在 WSL 可能误抓到正在 fork 中的子进程 (subprocess 已 fork 但还没 exec) — 进程检测要从 `/proc/$PID/cmdline` 直读,不要走 `ps`/`pgrep`。
- WSL 下 `/run/user/$UID` 还有同样格式的镜像挂载在 `/mnt/wslg/run/user/$UID/`,排查时一并看。

---

## 八、目录范围

仓库长期维护的核心内容:

| 路径 | 性质 |
|---|---|
| `AGENTS.md` | 仓库级规则(本文件) |
| `rules/` | 跨目录复用规则;不存在时不要假设有规则 |
| `skills/` | 便携工具包,按需引入 / 移除 |
| `docs/` | 本地草稿区(gitignored),非权威,不进版本 |
| `source/` | 基座工程 / 参考仓库,非必要禁止读取 |

---

## 九、开发命令

```bash
# dev repo 起手式
cd /home/asfos/repo/songshu
uv sync
(cd web && npm install)

# 跑测试
pytest

# 开发预览(web dashboard)
songshu dashboard --port 9119

# 启动 gateway 前台
songshu gateway run
```

技术栈:

- Python 依赖统一用 `uv`,不要引入 pip / poetry 流程。
- 前端用 `npm`(`web/` 目录,Vite + React + TypeScript)。
