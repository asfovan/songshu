# AGENTS.md

本文件是仓库的**唯一权威规则源**。`CLAUDE.md` 只是入口指针。
`rules/*.md` 承载跨目录细则,`docs/` 仅作可选笔记,均不构成硬性前置条件。

---

## 一、项目状态

- **项目名**:ZhenGuo(中文 **榛果**,hazelnut,🐿️)—— **不是"真果"**。LLM 在无中文锚点时容易猜错字,代码 / 文档 / persona 出现中文时一律用 `榛果`。
- **来源**:fork from `hermes`,改名为 zhenguo,后端 + `web/` 前端**单仓库**。
- **位置**:`/home/asfos/zhenguo/`(WSL,dev repo)。所有开发 / 构建 / 测试 / 部署都在 Linux 环境。Windows 仅作 IDE 编辑入口(VS Code Remote-WSL 推荐)。
- **主大纲**:`docs/development/zhenguo-立项大纲.md`(Phase Z0 → Z8 + A0,工时预估见文件内)。
- **改造目标**:做减法(IM 28→7、provider 29→~7、skill 默认禁用)+ 响应优化(4 个 hotspot)+ 全局改名。
- **部署目标**:Linux VPS / 裸机;本地 WSL 与 prod 等价。

### Hermes 参考环境(baseline,只读对照)

- 源码:`/home/asfos/hermes/`(本地用户已授权直接访问,不必走 SSH)
- 服务:dashboard 在 `127.0.0.1:9119`、OpenAI 兼容 API 在 `127.0.0.1:8642`
- ⚠ songshu dashboard 默认端口**同样是 9119** —— 同时启动会冲突,跑 songshu dashboard 时需先停 hermes 的(或换端口 `--port`)

---

## 二、安装态约定

### 三种代码位置

| 路径 | 用途 |
|---|---|
| `/home/asfos/zhenguo/` | **dev repo**。Codex / Claude 改代码、git 操作都在这里 |
| `~/.zhenguo/zhenguo/` | install.sh 装出来的**运行时副本**(editable venv) |
| `~/.zhenguo/` | **ZHENGUO_HOME 数据**(.env / config.yaml / SOUL.md / sessions / profiles / logs / ...) |

用户敲 `zhenguo`(`~/.local/bin/zhenguo` wrapper)走的是**运行时副本**,**不是 dev repo**。

### install.sh 默认路径

- `INSTALL_DIR = $ZHENGUO_HOME/zhenguo`,`ZHENGUO_HOME = $HOME/.zhenguo`(install.sh:48)
- 想覆盖:`--zhenguo-home <dir>` 或 `ZHENGUO_INSTALL_DIR=<dir>`
- 历史上曾用 `~/zhenguo-agent/` 布局,现已统一回 install.sh 默认值 `~/.zhenguo/`,遵循 dotdir 惯例

### 代码合并后必须做的同步

Codex 每次把代码合并进 main 并 push 之后,如果 `~/.zhenguo/zhenguo` 存在,必须执行:

```bash
[ -d ~/.zhenguo/zhenguo ] && (
  cd ~/.zhenguo/zhenguo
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

- editable install(`__editable__.zhenguo-*.pth`),纯 Python 改动 `git pull` 后即时生效,**不需 reinstall**
- install.sh 用的目录名是 `venv/`(不带点),不是 dev repo 的 `.venv/`;`uv pip install` 必须显式 `VIRTUAL_ENV=$(pwd)/venv`,否则会在旁边新建一个 `.venv` 孤儿
- 副本 remote 应该是 SSH;如发现是 HTTPS(install.sh 历史上走过 fallback),执行 `git remote set-url origin git@github.com:asfovan/zhenguo.git`
- 副本不存在(用户没在本机装运行时)则整个同步动作跳过

---

## 三、Git 与 GitHub

### 远端

- `origin = git@github.com:asfovan/zhenguo.git`(**仓库私有**)
- HTTPS form(`https://github.com/asfovan/zhenguo.git`)仅作 install.sh 的 SSH→HTTPS fallback 兜底 —— 但 private repo 下 HTTPS clone 需要凭证(PAT / credential helper),无凭证会卡在交互式 username/password 提示,因此**实际不可依赖**。**始终保证 SSH 可用**才是正解。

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
ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519 -N "" -C "asfos@zhenguo-wsl"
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
- `docs/` 是可选笔记 / 评估记录 / 阶段说明,**不作权威**,可被清理、重建、重组
- Codex 开始实现前先检查当前代码,有歧义 / 需求冲突 / 明显超出任务边界时停下确认
- 长期规则**只能**写入 `AGENTS.md` 或 `rules/*.md`,不要散落到临时 docs

### 不造轮子(硬约束)

1. 遇到需要新能力时,**先在 GitHub 上查找成熟开源仓库**,不从零实现
2. 对候选仓库做对比(技术栈兼容性、维护活跃度、许可证、社区规模、与榛果需求匹配度),至少覆盖 2-3 个候选
3. 确定后**基于仓库改造**,优先级:**改造 > 薄封装 > 重写**
4. 记录上游版本与改造点(commit message / 文件 header)

### 文档落点

- 规则新增 / 变更 / 废弃 → 改 `AGENTS.md` 或 `rules/*.md`
- Claude Code plan 模式生成的计划文件,统一落到 `docs/development/`(命名 `phase-<id>-plan.md` 或 `<topic>-plan.md`),**不留在 `~/.claude/plans/`** —— 便于跟随仓库版本管理

---

## 五、目录范围

仓库长期维护的核心内容:

| 路径 | 性质 |
|---|---|
| `AGENTS.md` | 仓库级规则(本文件) |
| `rules/` | 跨目录复用的维护规则 |
| `skills/` | 便携工具包,按需引入 / 移除,非长期固定资产 |
| `docs/` | 可选文档区,非权威 |
| `source/` | 基座工程 / 参考仓库,**非必要禁止读取**(省 token) |

---

## 六、开发命令

```bash
# dev repo 起手式
cd /home/asfos/zhenguo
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
- ZHENGUO_HOME 下 `.env` 是 gateway daemon 读取的运行时配置(systemd unit 不继承 shell env,proxy / API key 等必须持久化到 .env)
