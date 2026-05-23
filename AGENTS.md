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

## 六、平台兼容性

- 当前开发与验证可能在 WSL 中进行,但 **WSL 问题修复不得影响原生 macOS / 原生 Linux 的正常行为**。
- WSL 专用 workaround 必须显式受 `is_wsl()` / WSL 环境判断约束,不能把 WSL 的 namespace、Windows PATH、ProxyCommand、`nsenter` 等假设泛化到 macOS、Linux VPS、裸机或容器。
- 修改 service 管理逻辑时必须区分平台:
  - macOS 保持 launchd / 前台运行路径,不得引入 systemd 依赖。
  - 原生 Linux 保持标准 systemd / `systemctl --user` 语义,WSL 的 user-bus / mount-namespace 异常只能作为诊断或受限 fallback。
  - Linux VPS / 裸机不应继承 WSL 侧的 SSH ProxyCommand、Windows PATH、`/mnt/c/...` 路径或 `nsenter` 登录 hack。
- 如果只在 WSL 上验证了 systemd、PATH、SSH、service install/status/start 等修复,必须用单元测试覆盖非 WSL / macOS / 原生 Linux 不走 WSL 分支;无法实际运行对应平台时,在回复里说明验证边界。
- 禁止为了修复 WSL 登录 / user systemd bus 问题,无保护地改 `.bashrc`、profile、systemd unit 或 sudoers。涉及 `exec sudo nsenter ...` 这类登录链路改动时,必须先验证 sudoers 免密可用且有失败旁路。

---

## 七、服务与运行时配置

- Linux 上 gateway / dashboard 默认使用 systemd user service;按需支持 system service。
- macOS 不使用 systemd;保持 launchd / 前台运行路径。
- `SONGSHU_HOME/.env` 是 daemon 读取的运行时配置入口。systemd unit 不继承交互 shell env,proxy / API key 等必须持久化到 `.env`。
- Proxy 配置优先通过:
  - `songshu setup network`
  - `songshu config set HTTPS_PROXY http://127.0.0.1:10808`
  - `songshu config unset HTTPS_PROXY`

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
