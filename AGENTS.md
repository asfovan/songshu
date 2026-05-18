# AGENTS.md

## 规则体系

- `AGENTS.md` 与 `rules/`：Schema 层。负责定义目录边界、落库规则、回写规则和巡检规则
- `CLAUDE.md`：历史入口指针，不单独承载规则内容

### 规则落点约定

- 仓库级、长期有效、默认必须遵守的规则：写在本文件（根 `AGENTS.md`）
- 跨目录但不属于根级默认规则的细则：写在 `rules/`
- 仅对某个目录、工具包或局部流程生效的说明：写回对应目录内说明文件

## Git 原则

- **Codex**
  - 接到新的开发任务时，自动创建分支，然后基于当前代码与用户指令直接开发
  - 完成开发后，先做最小必要验证，再等待用户决定是否提交、合并、删分支
- **分支合并**
  - 不再依赖 Claude 审核或阶段计划文档
  - 是否提交、合并、删除分支，以用户当前指令为准

### GitHub SSH 认证

仓库远端固定走 SSH，不走 HTTPS + PAT。所有 `git fetch / push` 通过下列配置直接走。

- **远端**：`origin = git@github.com:asfovan/zhenguo.git`（HTTPS form 仅用于 `scripts/install.*` 安装脚本展示给最终用户）
- **WSL 侧私钥**：`~/.ssh/id_ed25519` / 公钥 `~/.ssh/id_ed25519.pub`，无 passphrase，凭证仅存在 WSL 内
- **ssh config**：`~/.ssh/config` 内含
  ```
  Host github.com
    HostName github.com
    User git
    IdentityFile ~/.ssh/id_ed25519
    IdentitiesOnly yes
  ```
- **公钥已注册**：GitHub 账户 `asfovan` 的 SSH keys 已挂载该公钥
- **健康检查**：`ssh -T git@github.com` 应返回 `Hi asfovan! You've successfully authenticated, but GitHub does not provide shell access.`
- **失败排查顺序**：
  1. `ssh -T git@github.com` 看具体报错
  2. `ls -la ~/.ssh/id_ed25519*`，私钥权限必须是 `600`，公钥 `644`
  3. `grep -A4 "Host github.com" ~/.ssh/config` 确认 IdentityFile 路径
  4. 都正常仍失败 → 公钥可能被从 GitHub 上误删，重新把 `~/.ssh/id_ed25519.pub` 内容贴回 https://github.com/settings/keys
- **重生密钥**（仅在密钥泄露 / 丢失时执行）：
  ```bash
  ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519 -N "" -C "asfos@zhenguo-wsl"
  cat ~/.ssh/id_ed25519.pub   # 复制到 GitHub Settings → SSH keys
  ```
- **不要做**：不要在 WSL 内安装 / 配置 Git Credential Manager；不要让 git 走 HTTPS 远端；不要把私钥写进任何仓库内文件或 commit

### 安装态副本同步

本机 WSL 上保留了一份 install.sh 装出来的运行时副本：

- 代码 + editable venv：`~/zhenguo-agent/zhenguo/`
- ZHENGUO_HOME 数据（.env / config.yaml / sessions 等）：`~/zhenguo-agent/`
- 用户敲 `zhenguo`（`~/.local/bin/zhenguo` wrapper）默认走的是这份副本，**不是 dev repo `/home/asfos/zhenguo`**

**约定**：Codex 每次将代码合并进 main 并 push 之后，如果 `~/zhenguo-agent/zhenguo` 存在，必须执行同步动作；否则用户敲 `zhenguo` 看到的是旧版本，开发反馈失真。

同步动作：

```bash
[ -d ~/zhenguo-agent/zhenguo ] && (
  cd ~/zhenguo-agent/zhenguo
  git pull --ff-only origin main
  # 仅当本次 pull 触及 pyproject.toml / uv.lock 时才重装 deps
  if git diff --name-only ORIG_HEAD HEAD | grep -qE '^(pyproject\.toml|uv\.lock)$'; then
    VIRTUAL_ENV="$(pwd)/venv" uv pip install -e .
  fi
  # 仅当本次 pull 触及 web/ 时才重建前端
  if git diff --name-only ORIG_HEAD HEAD | grep -q '^web/'; then
    (cd web && npm install && npm run build)
  fi
  # service 在跑时按需重启：zhenguo dashboard restart && zhenguo gateway restart
)
```

要点：

- editable install（`__editable__.zhenguo-*.pth`），纯 Python 改动 `git pull` 后即时生效，不需 reinstall
- install.sh 用的目录名是 `venv/`（不带点），不是 dev repo 的 `.venv/`；`uv pip install` 必须显式 `VIRTUAL_ENV=$(pwd)/venv`，否则会在旁边新建一个 `.venv` 孤儿
- 副本 remote 应该是 SSH（`git@github.com:asfovan/zhenguo.git`），如发现是 HTTPS（install.sh 历史上走过 fallback），按 GitHub SSH 认证段 `git remote set-url origin git@github.com:asfovan/zhenguo.git`
- 副本不存在（用户没在本机装运行时）则整个同步动作跳过

## 核心开发规则

### 项目当前状态：zhenguo (fork hermes)

- **fork hermes**： **fork hermes → 改名 zhenguo，单仓库**（后端 + `web/` 前端在同一仓库）
- **项目位置**：`/home/asfos/zhenguo/`（WSL 侧），新仓库以 `git fetch upstream + git merge --allow-unrelated-histories` 把 hermes 源码合入
- **当前主大纲**：`docs/development/zhenguo-立项大纲.md`，Phase Z0 → Z8 + A0，工时预估 4-6 周
- 核心改造目标：做减法（IM 28→7、provider 29→~7、skill 默认禁用）+ 响应优化（4 个 hotspot）+ 全局改名

### Hermes 参考环境

- WSL 环境中已安装 `hermes` 原版，作为 baseline 参考与延迟对照
- SSH 账号：`asfos`，密码：`yakexi`
- hermes 自带 web dashboard 运行在 `127.0.0.1:9119`（React + Vite + FastAPI），OpenAI 兼容 API 运行在 `127.0.0.1:8642`
- 如需读取 hermes 源码：`/home/asfos/hermes/`（已被本地用户授权直接访问，不必走 SSH）

### 执行依据

- `AGENTS.md`、`rules/` 与用户当前对话指令，共同构成唯一执行依据
- `docs/` 下内容如果存在，只作为辅助笔记或归档，不作为默认权威来源
- Codex 在开始实现前应先检查当前代码，再在合理范围内直接落地修改
- 遇到高风险歧义、需求冲突或明显超出当前任务边界的情况，再停下向用户确认

### 单代理开发约定

- 当前默认由 Codex 单独承担调研、实现、验证与提交前整理
- 如需补充文档，可按需在 `docs/` 中新建，但这些文档默认不是强制前置条件
- 规则变更优先修改 `AGENTS.md` 或 `rules/`，不要把长期规则散落到临时文档

### 不造轮子原则

这是贯穿整个开发过程的硬约束：

1. 遇到需要新能力时，**先在 GitHub 上查找成熟的开源仓库**，不从零实现
2. 对候选仓库做分析对比（技术栈兼容性、维护活跃度、许可证、社区规模、与榛果需求的匹配度），至少覆盖 2-3 个候选方案
3. 确定方案后，再基于仓库进行改造
4. 优先级：**改造 > 薄封装 > 重写**
5. 基于第三方仓库改造时，记录上游版本与改造点

### 文档规则

- 规则新增、变更或废弃一律修改 `AGENTS.md` 或 `rules/*.md`
- `docs/` 仅作为可选工作笔记、评估记录或阶段说明存放区
- `docs/` 可被清理、重建或重组；其中内容默认不作为代码实施的硬前置条件
- 若某份文档需要成为硬规则，必须把规则回写到 `AGENTS.md` 或 `rules/*.md`
- Claude Code plan 模式产生的计划文件统一落地到 `docs/development/`（命名形如 `phase-<id>-plan.md` 或 `<topic>-plan.md`），不要留在 `~/.claude/plans/` 下，便于跟随仓库版本管理

## 项目范围

本仓库长期维护的核心内容：

- `AGENTS.md`：仓库级规则
- `rules/`：跨目录复用的维护规则
- `skills/`：便携工具包，按需引入、按需移除，不视为仓库级长期固定资产
- `docs/`：可选文档区，不视为仓库级权威规则来源
- `source/`：基座工程与参考仓库，非必要禁止读取这个文件夹，以节省 token

## 开发命令

```bash
cd /home/asfos/zhenguo
uv sync
cd web && npm install && cd ..
zhenguo dashboard --port 9119   # 开发预览 web dashboard
zhenguo gateway run             # 启动 gateway daemon
pytest                          # 跑测试
```

## 当前仓库约定

- zhenguo 项目位于 WSL `/home/asfos/zhenguo/`，所有开发、构建、测试、部署均在 Linux 环境
- Windows 仅作 IDE 编辑入口（VS Code Remote-WSL 推荐）
- Python 依赖统一用 `uv`，前端用 `npm`（`web/` 目录）
- 部署目标 = Linux VPS / 裸机；本地 WSL 与 prod 环境等价
