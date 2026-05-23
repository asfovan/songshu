# AGENTS.md

本文件是仓库的**唯一权威规则源**。`CLAUDE.md` 只是入口指针。
`rules/*.md` 承载跨目录细则。`docs/` **不在 git 追踪范围**(已 gitignore),只作本地草稿 / 笔记 / 阶段计划,**不构成任何前置条件**。

---

## 一、项目状态

- **项目名**:Songshu(中文 **松鼠**,🐿️)—— 是 **榛果 / ZhenGuo.ai** 旗下产品。代码 / 文档 / persona 出现产品中文名时一律用 `松鼠`;只有表达公司 / 平台 / 出品方时才用 `榛果`。
- **来源**:fork from `hermes`,改名为 songshu,后端 + `web/` 前端**单仓库**。
- **位置**:`/home/asfos/songshu/`(WSL,dev repo)。所有开发 / 构建 / 测试 / 部署都在 Linux 环境。Windows 仅作 IDE 编辑入口(VS Code Remote-WSL 推荐)。
- **主大纲**:`docs/development/songshu-立项大纲.md`(Phase Z0 → Z8 + A0,工时预估见文件内)—— **本地文件,不在 git 中**。
- **改造目标**:做减法(IM 28→7、provider 29→~7、skill 默认禁用)+ 响应优化(4 个 hotspot)+ 全局改名。
- **部署目标**:Linux VPS / 裸机;本地 WSL 与 prod 等价。
- **改名进度**:`zhenguo`/`ZHENGUO_*` → `songshu`/`SONGSHU_*` 已通过 Phase S1–S5 完成;**Phase S6**(2026-05-23)收尾 12 个残留 `HERMES_*` env vars:7 个第三方上游 namespace (Gemini/Qwen/Langfuse) 改成 `GEMINI_*`/`QWEN_*`/`LANGFUSE_*`,3 个内部 setting (MAX_ITERATIONS、PREFILL_MESSAGES_FILE、EPHEMERAL_SYSTEM_PROMPT) 改成 `SONGSHU_*`,2 个 deprecated (TOOL_PROGRESS、TOOL_PROGRESS_MODE) 删除(`config.yaml` 的 `display.tool_progress` 接管)。**其他 HERMES_\* 内部 env**(session 簿记、kanban、CLI flag 等)继续保留,不在 S6 范围。

---

## 二、安装态约定

### 三种代码位置

| 路径 | 用途 |
|---|---|
| `/home/asfos/songshu/` | **dev repo**。Codex / Claude 改代码、git 操作都在这里 |
| `~/.songshu/songshu/` | install.sh 装出来的**运行时副本**(editable venv) |
| `~/.songshu/` | **SONGSHU_HOME 数据**(.env / config.yaml / SOUL.md / sessions / profiles / logs / ...) |

用户敲 `songshu`(`~/.local/bin/songshu` wrapper)走的是**运行时副本**,**不是 dev repo**。

### install.sh 默认路径

- `INSTALL_DIR = $SONGSHU_HOME/songshu`,`SONGSHU_HOME = $HOME/.songshu`(install.sh:48)
- 想覆盖:`--songshu-home <dir>` 或 `SONGSHU_INSTALL_DIR=<dir>`
- 历史上曾用 `~/songshu-agent/` 布局,现已统一回 install.sh 默认值 `~/.songshu/`,遵循 dotdir 惯例

### 代码合并后必须做的同步

Codex 每次把代码合并进 main 并 push 之后,如果 `~/.songshu/songshu` 存在,必须执行:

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

- editable install(`__editable__.songshu-*.pth`),纯 Python 改动 `git pull` 后即时生效,**不需 reinstall**
- install.sh 用的目录名是 `venv/`(不带点),不是 dev repo 的 `.venv/`;`uv pip install` 必须显式 `VIRTUAL_ENV=$(pwd)/venv`,否则会在旁边新建一个 `.venv` 孤儿
- 副本 remote 应该是 SSH;如发现是 HTTPS(install.sh 历史上走过 fallback),执行 `git remote set-url origin git@github.com:asfovan/songshu.git`
- 副本不存在(用户没在本机装运行时)则整个同步动作跳过

---

## 三、Git 与 GitHub

### 远端

- `origin = git@github.com:asfovan/songshu.git`(**仓库私有**)
- HTTPS form(`https://github.com/asfovan/songshu.git`)仅作 install.sh 的 SSH→HTTPS fallback 兜底 —— 但 private repo 下 HTTPS clone 需要凭证(PAT / credential helper),无凭证会卡在交互式 username/password 提示,因此**实际不可依赖**。**始终保证 SSH 可用**才是正解。

### SSH 私钥(WSL 侧)

- 私钥 `~/.ssh/id_ed25519` / 公钥 `~/.ssh/id_ed25519.pub`,无 passphrase,只存在 WSL 内
- 公钥已挂载到 GitHub 账户 `asfovan` 的 SSH keys
- `~/.ssh/config` 必含:
  ```
  Host github.com
    HostName github.com
    User git
    IdentityFile ~/.ssh/id_ed25519
    IdentitiesOnly yes
    # WSL → GitHub 直连经常被限速到 30 KB/s,走 SOCKS5 出去 ~4-8 MB/s
    ProxyCommand nc -X 5 -x 127.0.0.1:10808 %h %p
  ```
- 健康检查:`ssh -T git@github.com` 应返回 `Hi asfovan! You've successfully authenticated, but GitHub does not provide shell access.`

#### ProxyCommand 段的适用范围

**只对 WSL 本机有效**,**不要**跟着代码同步到 VPS:

- WSL:Clash/V2Ray 在 Windows 侧监听 `127.0.0.1:10808`(SOCKS5),WSL loopback 可达,git ssh 通过这条隧道出海外节点,稳定快速
- 海外 VPS:直连 GitHub 通常 1-10 MB/s,**不需要 ProxyCommand**,带上反而失败(VPS 没有 10808 监听)
- 国内 VPS:需要在 VPS 上自己装代理客户端,然后 ProxyCommand 指向 VPS 本地端口

### 失败排查顺序

1. `ssh -T git@github.com` 看具体报错
2. `ls -la ~/.ssh/id_ed25519*`,私钥权限必须 `600`,公钥 `644`
3. `grep -A6 "Host github.com" ~/.ssh/config` 确认 IdentityFile + ProxyCommand(若是 WSL)
4. Clash/V2Ray 在 `127.0.0.1:10808` 是否真的在监听:`ss -ltn | grep 10808`
5. 都正常仍失败 → 公钥可能被从 GitHub 上误删,重新把 `~/.ssh/id_ed25519.pub` 贴回 https://github.com/settings/keys

### 重生密钥(仅在密钥泄露 / 丢失时执行)

```bash
ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519 -N "" -C "asfos@songshu-wsl"
cat ~/.ssh/id_ed25519.pub   # 复制到 GitHub Settings → SSH keys
```

### 禁忌

- 不在 WSL 内安装 / 配置 Git Credential Manager
- 不让 git 走 HTTPS 远端(private repo 下迟早卡死)
- 不把私钥写进任何仓库内文件或 commit

### 分支 / 提交

- **Codex**:接到新任务时自动创建分支,基于当前代码 + 用户指令直接开发;完成后做最小验证,等用户决定是否提交 / 合并 / 删分支
- 是否提交、合并、删除分支,**以用户当前对话指令为准**,不再依赖 Claude 审核或阶段计划文档

---

## 四、开发规则

### 执行依据

- **唯一权威 = `AGENTS.md` + `rules/*.md` + 用户当前对话指令**
- `docs/` 是**本地草稿区**(已 gitignore),笔记 / 评估记录 / 阶段说明都放这里,**不作权威**,可随时清理、重建、重组
- Codex 开始实现前先检查当前代码,有歧义 / 需求冲突 / 明显超出任务边界时停下确认
- 长期规则**只能**写入 `AGENTS.md` 或 `rules/*.md`,不要散落到 docs(docs 不进 git,写在那里等于丢)

### 不造轮子(硬约束)

1. 遇到需要新能力时,**先在 GitHub 上查找成熟开源仓库**,不从零实现
2. 对候选仓库做对比(技术栈兼容性、维护活跃度、许可证、社区规模、与松鼠产品需求匹配度),至少覆盖 2-3 个候选
3. 确定后**基于仓库改造**,优先级:**改造 > 薄封装 > 重写**
4. 记录上游版本与改造点(commit message / 文件 header)

### 文档落点

- 规则新增 / 变更 / 废弃 → 改 `AGENTS.md` 或 `rules/*.md`
- Claude Code plan 模式生成的计划文件,统一落到 `docs/development/`(命名 `phase-<id>-plan.md` 或 `<topic>-plan.md`)—— **本地文件,不进 git**;比 `~/.claude/plans/` 更直观,也避免阶段计划污染仓库历史

---

## 五、目录范围

仓库长期维护的核心内容:

| 路径 | 性质 |
|---|---|
| `AGENTS.md` | 仓库级规则(本文件) |
| `rules/` | 跨目录复用的维护规则 |
| `skills/` | 便携工具包,按需引入 / 移除,非长期固定资产 |
| `docs/` | 本地草稿区(gitignored),非权威,不进版本 |
| `source/` | 基座工程 / 参考仓库,**非必要禁止读取**(省 token) |

---

## 六、开发命令

```bash
# dev repo 起手式
cd /home/asfos/songshu
uv sync
(cd web && npm install)

# 跑测试
pytest

# 开发预览(web dashboard)
songshu dashboard --port 9119

# 启动 gateway 前台(daemon 模式用 `songshu gateway install + start`)
songshu gateway run

# Proxy / Network setup(messaging 平台必须的)
songshu setup network        # 菜单:Enable / Change / Disable
songshu config set HTTPS_PROXY http://127.0.0.1:10808   # 脚本式
songshu config unset HTTPS_PROXY                         # 删
```

---

## 七、技术栈速查

- Python 依赖统一用 `uv`(不要 pip / poetry)
- 前端用 `npm`(`web/` 目录,Vite + React 19 + TypeScript)
- 服务:gateway + dashboard 都走 systemd user service(linger 启用)
- SONGSHU_HOME 下 `.env` 是 gateway daemon 读取的运行时配置(systemd unit 不继承 shell env,proxy / API key 等必须持久化到 .env)
