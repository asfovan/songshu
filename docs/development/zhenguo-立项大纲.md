# zhenguo 立项大纲

> **本文档是 zhenguo 项目当前唯一权威开发大纲**。
> 立项日:2026-05-16。

---

## 0. 重大方向变更说明(必读)

### 0.1 项目历史背景

本仓库(`E:\zhenguo`)原是基于 `source/zhenguo-lawyer` 改造的 **Tauri v2 + React 19 桌面 GUI**,代号"榛果 / ZhenGuoAI",目标是给 hermes 写一个本地远控管理界面。

截至 2026-05-15,该路线已累计:
- **31,450 行 Rust** (96 个 Tauri 命令 + 17 个 API 模块)
- **18 个 Phase 移植**(phase 1 ~ phase 18 文档在本目录,后续作废)
- 强耦合 hermes API,基本上是 hermes dashboard 的桌面版重写

### 0.2 方向变更的触发

2026-05-16 与 Claude 复盘项目时,发现三个事实彻底改变了路线判断:

1. **hermes 自带 web dashboard**:`/home/asfos/hermes/web/` 是 React + TypeScript + Vite 前端,后端 `hermes_cli/web_server.py` 是 FastAPI + uvicorn,默认运行在 `127.0.0.1:9119`,功能覆盖 sessions / config / model / env / providers/oauth / logs / cron/jobs / profiles / gateway 控制 — **此前没意识到 hermes 自带 UI,导致 Tauri app 的 95% 工作是在重复造轮子**。
2. **核心使用场景是手机/异地访问**:用户明确表态"常常不在电脑旁,手机访问重要"。Tauri 桌面端无法满足,而浏览器版 hermes dashboard 天然胜任。
3. **hermes 的"笨重"是广度膨胀,不是核心复杂**:697k 行 Python 里,内置了 28 个 IM adapter + 29 个 LLM provider + 27 类 skill 分类。用户实际只需要 3 个 IM + ~7 个 provider + 几个 skill,即砍掉 80% 后的核心约 ~150k 行,完全可读可控。

### 0.3 最终决策

| 项目 | 旧方向 | 新方向 |
|---|---|---|
| **后端** | 用 hermes 不动 | **Fork hermes → 改名 zhenguo,做减法 + 响应优化** |
| **前端** | 自写 Tauri 桌面 GUI | **使用 hermes 自带的 React web dashboard(改名)** |
| **Fork 粒度** | — | **单仓库**(后端 + `web/` 前端在同一仓库) |
| **本地 app 仓库** | 持续开发 | **整体废弃,所有现有代码删除,从 0 开始** |
| **多主机管理** | Tauri host-store | 后期作为 dashboard 内置功能(Phase Z7) |
| **项目位置** | Windows `E:\zhenguo` | **WSL `/home/asfos/zhenguo/`**(Linux 一等公民,本地开发即 prod 预演) |

### 0.4 本仓库当前清理动作(位置迁移)

**项目位置从 Windows 侧 `E:\zhenguo` 迁移到 WSL `/home/asfos/zhenguo/`。**

迁移规则:
- 把 `E:\zhenguo` 下以下文件复制到 `/home/asfos/zhenguo/`:
  - `CLAUDE.md` / `AGENTS.md` / `rules/`(若存在)
  - 本文件 `docs/development/zhenguo-立项大纲.md`
- 其余文件(`app/`、`source/`、旧 `docs/development/phase-1` ~ `phase-18.md`、`zhenguo修复开发大纲.md` 等)**不迁移**,Tauri 路线相关产物全部废弃
- 迁移完成后,用户手动删除整个 `E:\zhenguo` 目录
- 同时把 `~/.claude/projects/-mnt-e-zhenguo/memory/` 复制到 `~/.claude/projects/-home-asfos-zhenguo/memory/`(Claude Code project key 跟随 cwd 变化)
- 后续所有 Phase 操作均在 `/home/asfos/zhenguo/` 进行

迁移后,本仓库将通过 `git fetch upstream + git merge upstream/main --allow-unrelated-histories` 把 hermes 源码合入规则仓库,作为起点,逐步执行下述 Phase 完成改造。

---

## 1. 项目目标

打造 **zhenguo**:一个可以部署在远程 VPS 或本地 NAS 上的 always-on LLM agent 平台,核心特性:

- **始终在线**:基于 hermes 的 asyncio gateway,常驻进程接收 IM 消息触发 agent
- **多 IM 接入**:Telegram + 飞书 + 企业微信 + Webhook + Email + OpenAI 兼容 API server
- **Skill 标准**:符合 Anthropic SKILL.md + YAML frontmatter 规范,用户可自定义/引入第三方 skill
- **国产 LLM 友好**:支持 deepseek / qwen / GLM 等国产模型 + 自定义 endpoint(OpenAI 兼容协议)
- **极致响应**:从消息进入到首 token 输出 p50 ≤ baseline 80%(具体 4 个 hotspot 见 Phase Z5)
- **浏览器/手机管理**:沿用 hermes 自带的 React dashboard(改名 zhenguo),HTTPS + token 认证

**主要应用场景**:Crypto / 股票量化 / 爬虫 — 全部需要 7x24 在线,且经常在外不便开电脑。

---

## 2. 上游版本与许可证

- **Fork 基线**:hermes 截至 2026-05-16 的最新 main(具体 commit 在 Phase Z0 锁定并写入 `UPSTREAM.md`)
- **远程**:`origin = github.com/<user>/zhenguo`,`upstream = github.com/<hermes-org>/hermes`
- **同步策略**:`git fetch upstream && git merge upstream/main`(预计 Z1 改名 + Z2/Z3 减法之后,冲突主要集中在已删 adapter / provider 与改名文件)
- **许可证**:沿用 hermes 上游许可证

---

## 3. 路线总图

```
hermes (upstream)
   │
   └── fork → zhenguo (单仓库:后端 + web/ 前端)
          ├── Z0 Fork & 基线               (3-5 天)
          ├── Z1 全局改名 hermes → zhenguo  (3-5 天)  ★必须一次性做完
          ├── Z1.5 Docker 代码侧拆除        (2 天)
          ├── Z2 IM Adapter 减法 (28 → 7)   (3 天)
          ├── Z3 LLM Provider 减法 (29 → ~7) (2-3 天)
          ├── Z4 Skills 减法 + 默认禁用     (2 天)
          ├── Z5 响应速度优化 (4 hotspot)   (1-2 周)   ★关键 Phase
          ├── Z6 Config schema 收敛         (3 天)
          ├── Z7 多主机能力                 (后期可选)
          └── Z8 部署形态                    (3-5 天)
```

总工时预估:**4-6 周**(单人,不含 Z7)。

---

## 4. Phase 0 — 项目位置 + 文档迁移 (1 天,前置)

**目标**:把项目从 Windows 侧搬到 WSL,所有后续 Phase 均在 WSL 进行。

**步骤**:
1. `mkdir -p /home/asfos/zhenguo`
2. 把 `E:\zhenguo` 下 `CLAUDE.md`、`AGENTS.md`、`rules/`(若存在)、本文件 `docs/development/zhenguo-立项大纲.md` 复制到 `/home/asfos/zhenguo/`
3. 在 `/home/asfos/zhenguo/` 初始化 git:`git init && git add . && git commit -m "chore: import rules from former E:\\zhenguo"`
4. 复制 memory 目录:`cp -r ~/.claude/projects/-mnt-e-zhenguo/memory ~/.claude/projects/-home-asfos-zhenguo/memory`(注意 project key 跟随 cwd 自动变化)
5. 用户手动 `rm -rf E:\zhenguo` 清理 Windows 侧
6. 用户下次开 Claude Code / Codex 会话时,把 working directory 切到 `/home/asfos/zhenguo`

**验收**:
- `ls /home/asfos/zhenguo/` 看到 `CLAUDE.md`、`AGENTS.md`、`docs/development/zhenguo-立项大纲.md`
- `cat /home/asfos/zhenguo/AGENTS.md` 无任何 `E:\` / Tauri / Windows 构建残留
- 新会话能正常读到 `project_zhenguo.md` memory

---

## 5. Phase Z0 — Fork & 基线 (3-5 天)

**目标**:把 hermes 切到独立仓库(WSL 侧),跑通基线测试,锁定上游 commit。

**前置**:Phase 0 完成,`/home/asfos/zhenguo/` 已有规则文档但无代码。

**操作**:
1. 在 GitHub 新建 `zhenguo` 仓库(私有 / 公开由用户决定)
2. 在 WSL `/home/asfos/zhenguo/` 执行:
   - `git remote add upstream https://github.com/<hermes-org>/hermes.git`
   - `git fetch upstream`
   - `git merge upstream/main --allow-unrelated-histories`(把 hermes 代码合入规则仓库;冲突应为空)
   - `git remote add origin <zhenguo 仓库 URL>`
   - `git push -u origin main`
3. 创建 `UPSTREAM.md` 记录基线 commit hash + fork 日期 + 上游 URL
4. 验证基础环境(全部在 WSL):
   - `uv sync`(hermes 用 uv 管理 Python 依赖)
   - `cd web && npm install`
   - `pytest`(全套测试,作为 baseline 基准)
   - `hermes dashboard --port 9119` 启动 + 浏览器访问 OK
   - `hermes gateway run` 启动 + 看到 daemon 进程

**验收**:
- `BENCHMARKS.md` 初版写入 baseline 数据(下面 Z5 用):跑 10 轮基准对话,记录 p50 首 token 延迟、p95 首 token 延迟、总往返 LLM 时间
- 仓库 README 顶部加 "zhenguo - fork of hermes" 标识
- `ls /home/asfos/zhenguo/` 同时看到规则(CLAUDE.md / AGENTS.md / docs/)+ hermes 源码(`hermes_cli/`、`web/`、`gateway/` 等)

---

## 6. Phase Z1 — 全局改名 hermes → zhenguo (3-5 天)

**目标**:把所有用户可见的 hermes 字眼改为 zhenguo,保留向后兼容别名。

### 5.1 改名清单

| 改名项 | from | to | 兼容策略 |
|---|---|---|---|
| Python 包 | `hermes_cli` | `zhenguo_cli` | 旧路径 import 保留,加 DeprecationWarning |
| CLI 二进制 | `hermes` | `zhenguo` | 同时安装 `hermes` symlink |
| 数据目录 | `~/.hermes/` | `~/.zhenguo/` | 首次启动检测旧目录 → 自动复制 |
| 环境变量 | `HERMES_*` | `ZHENGUO_*` | 旧变量保留生效 |
| Web title / brand | "Hermes Agent" | "ZhenGuo" | 一次性改 |
| API 路径前缀 | `/api/`, `/v1/` | **保持不动** | 不改 — 避免破坏前后端契约 |
| Config schema 顶层 key | 保留 | 保留 | 不改 |
| 文档 | hermes | zhenguo | 全替换 |

### 5.2 关键文件

- `hermes_cli/main.py` — CLI 入口
- `hermes_cli/web_server.py:194-224` — 中间件 token 注入(`window.__HERMES_SESSION_TOKEN__`)
- `pyproject.toml` — 包名 + entrypoint
- `web/package.json`、`web/index.html`、`web/src/main.tsx` — 前端
- `website/` — 文档站(可选保留旧名作 attribution)

### 5.3 风险

此 Phase 之后跟 upstream sync 会出现大量 diff。**Z1 必须一次性做完且改名规则稳定**,后续 Phase 不能再调改名细节,否则历次合并 upstream 会一直冲突。

### 5.4 验收

- `zhenguo dashboard` 启动,浏览器访问 9119,UI 显示 "ZhenGuo" 而非 "Hermes"
- 旧 `~/.hermes/` 自动迁移到 `~/.zhenguo/` 成功(用真实环境的旧 hermes 配置验证)
- `hermes` 命令仍可用(symlink),会输出"建议使用 zhenguo"的提示

### 5.5 Z1 实际范围扩张

Z1 同步处理以下一次性 fork 清理,避免后续同步 upstream 时反复冲突:

- 删除上游历史 release notes:`RELEASE_v0.2.0.md` ~ `RELEASE_v0.13.0.md`
- 删除 Docker 安装产物:`Dockerfile`、`docker-compose.yml`、`.dockerignore`、`docker/`
- 删除对外开源文档与 GitHub 模板:`CONTRIBUTING.md`、`SECURITY.md`、`website/`、`.github/`
- 代码侧 Docker 检测逻辑不在 Z1 拆除,已在 Phase Z1.5 完成清理

## 6.5 Phase Z1.5 — Docker 代码侧拆除 (2 天)

**目标**:删除 Z1 保留下来的 Docker runtime 兼容逻辑,让 zhenguo 明确以 Linux 裸机 / WSL / VPS 为部署形态。

**状态**:已完成(2026-05-16),验收记录见 `docs/development/phase-z1.5-notes.md`。

**范围**:
- 拆除 Python 代码中的 `is_in_docker()`、`/.dockerenv`、`/opt/data` 等容器路径处理
- 清理 Playwright / browser / terminal backend 中的 Docker 适配分支
- 删除测试里仅验证 Docker 容器运行的用例或改为裸机语义
- 详细计划:`docs/development/phase-z1.5-plan.md`
- 完成记录:`docs/development/phase-z1.5-notes.md`

---

## 7. Phase Z2 — IM Adapter 减法 (3 天)

**状态**:已完成(2026-05-16),验收记录见 `docs/development/phase-z2-notes.md`。

**目标**:`gateway/platforms/` 从 28 个 adapter 砍到 7 个。

### 6.1 保留 / 删除清单

**保留**:
- `base.py`、`helpers.py`、`_http_client_limits.py`(基础设施)
- `api_server.py`(OpenAI 兼容 API server,跑在 8642)
- `webhook.py`(通用 webhook 入站)
- `email.py`(邮件入站/出站)
- `telegram.py` + `telegram_network.py`
- `feishu.py` + `feishu_comment.py` + `feishu_comment_rules.py`
- `wecom.py` + `wecom_callback.py` + `wecom_crypto.py`

**删除**:
- `bluebubbles.py`, `dingtalk.py`, `discord.py`, `homeassistant.py`, `matrix.py`, `mattermost.py`
- `qqbot/`, `signal.py` + `signal_rate_limit.py`, `slack.py`, `sms.py`
- `weixin.py`(个人微信,逆向方案不稳定,放弃)
- `whatsapp.py`, `yuanbao.py` + `yuanbao_media.py` + `yuanbao_proto.py` + `yuanbao_sticker.py`
- `msgraph_webhook.py`(Teams 专用 Graph webhook ingress,按 Z2 默认决策删除)

### 6.2 操作

- 删除上述目录/文件
- 删除 `tests/platforms/` 对应测试
- 删除 `website/docs/user-guide/messaging/` 对应文档
- 检查 `gateway/platforms/base.py` 无被删 adapter 的反向引用

### 6.3 已查证安全删除

所有 adapter 独立继承 `BasePlatformAdapter`(`gateway/platforms/base.py`),无 cross-adapter import。

### 6.4 验收

- `zhenguo gateway run` 启动不报 ImportError
- `pytest tests/platforms/` 全绿
- `~/.zhenguo/config.yaml` 中已删 adapter 的字段配置不会让代码崩(Z6 统一清理 schema)

---

## 8. Phase Z3 — LLM Provider 减法 (2-3 天)

**目标**:`plugins/model-providers/` 从 29 个砍到 ~7 个。

### 7.1 保留 / 删除清单

**保留**(7 个):
- `custom/` — 自定义 endpoint(用户主力)
- `openai_compat/` — OpenAI 兼容协议通用
- `deepseek/` — 国产首选
- `qwen/` 或 `alibaba/` — 通义千问
- `zhipu/` — 智谱 GLM
- `anthropic/` — 开发调试用
- `ollama/` — 本地推理

**删除**:其余 ~22 个 provider

### 7.2 操作

- 删除目录 + 测试 + 文档
- 检查 provider registry(`agent/skill_preprocessing.py` 等)无硬编码引用
- 更新 `web/src/` 中 model picker UI 的 provider 列表

### 7.3 验收

- `/api/model/options` 返回的 provider 列表只剩保留项
- 自定义 endpoint + deepseek 推理通(实际调一次)
- model picker UI 显示干净,无 dead option

---

## 9. Phase Z4 — Skills 默认禁用 / opt-in (已完成, 2026-05-17)

**目标**:默认不把未启用 skill 拼进 system prompt, 通过 `skills.enabled` 白名单控制可见性。

本 Phase 实际按 `docs/development/phase-z4-plan.md` 的 Step B only 执行: **不删除**仓库内
`skills/` 物理目录, 85 个 skill 继续保留; 仅反转 system prompt / slash command / CLI / Web
可见性语义。

### 8.1 已完成操作

- `skills.enabled: []` 作为默认配置, 空白名单下仅 always-on 内核 skill 注入 prompt。
- `hermes-agent` 设为 always-on, 不能被 `skills.enabled` 或 `skills.disabled` 关闭。
- `skills.disabled` / `skills.platform_disabled` 保留为 deny override 兜底。
- prompt builder cache key 加入 enabled 集合, 磁盘 snapshot 结构不变。
- CLI/Web Skills 页面语义改为 checked = enabled; list 默认仅显示 enabled, `--all` 显示全部。

### 8.2 验收

- Z4 targeted suite: `629 passed, 5 warnings`。
- prompt token: Z3 等价 `2647` tokens → Z4 默认 `468` tokens, 下降 `82.3%`。
- 验收记录见 `docs/development/phase-z4-notes.md`。

---

## 10. Phase Z5 — 响应速度优化(关键 Phase,1-2 周)

**目标**:消息进入到首 token 输出的 **p50 端到端延迟 ≤ baseline 80%**。

> 以下 4 个 hotspot 基于 2026-05-16 在 WSL 上对 hermes 当前版本的调研。fork 之后版本可能漂移,Z5 开始时需先用 Z5.4 的埋点跑一遍 baseline 重新定位热点,再开工 Z5.1~5.3/5.5。

### 9.1 Z5.1 LLM 客户端连接复用(高优先级)

- **现状**:`plugins/model-providers/anthropic/__init__.py:22-39` 用 `urllib.request.urlopen`,每次新建 TCP 连接,无 keep-alive
- **改造**:换 `httpx` 模块级单例 + connection pool
- **其他 provider**:检查 deepseek / custom 是否复用 module-level httpx client(openai SDK 内部 httpx 默认有连接池,但 client 实例化时机要验证 — 不能每次调用都 `new OpenAI()`)
- **预期收益**:每次调用省 50-200ms(TLS handshake + TCP slow start)

### 9.2 Z5.2 AIAgent 初始化优化

- **现状**:`gateway/run.py:8957` 处 `AIAgent()` 实例化约 ~20ms,每个 session 新建一次(虽然之后在 LRU cache 复用)
- **改造**:
  - 把 tool schema 编译移到模块级缓存
  - System prompt 模板的固定部分(skill manifest 等)预编译
  - 实例化只做 session-specific 部分(会话历史绑定)
- **预期收益**:每次冷启动会话省 ~15ms

### 9.3 Z5.3 SQLite WAL 模式

- **现状**:`hermes_state.py:208` `_execute_write` 用 `BEGIN IMMEDIATE` + Python `threading.Lock`,读写争锁
- **改造**:数据库连接初始化时 `PRAGMA journal_mode=WAL`,允许并发读
- **预期收益**:并发场景下读 session 不再被写阻塞;单消息场景影响小但符合最佳实践

### 9.4 Z5.4 端到端 Latency 埋点(verification 必需,先做)

- 在 3 个点埋时间戳:
  1. `_handle_message()` 入口(`gateway/run.py:4645` 附近)
  2. 首个 stream delta(`run_agent.py:6690` 附近 `_fire_stream_delta`)
  3. Stream 结束
- 输出 trace 到结构化日志 + `/api/status` 暴露 p50 / p95
- 这是 Z5 的 verification 基础,**Z5 第一步先做这个,否则无法量化前后优化效果**

### 9.5 Z5.5 上下文裁剪策略

- 超长 session 历史自动 trim(如 > 32k token 时砍中段),避免每次 LLM 调用都跑满 context
- 实现位置:`run_agent.py` context 拼接处
- **注意**:必须保留首条 system prompt + 最近 N 轮,只砍中间;否则 agent 会丢上下文

### 9.6 Z5 整体验收

- 跑一组基准对话(10 轮,custom endpoint + deepseek),记录 p50 / p95 首 token 延迟
- 与 Z0 baseline 对比 ≤ 80%(具体数字写入 `BENCHMARKS.md`)
- 单连接复用通过 `tcpdump` 或 `ss -i` 验证 keep-alive 生效

---

## 11. Phase Z6 — Config Schema 收敛 (3 天)

**目标**:删掉已删 IM/provider 的 config 字段,schema 干净。

**操作**:
- 删除 `platforms.{已删 adapter}` 字段
- 删除 `providers.{已删 provider}` 字段
- 新 schema 版本号 `v1`(原 hermes 无显式版本号,加上)
- 迁移工具 `zhenguo migrate-config`,把旧 `~/.hermes/config.yaml` 转 `~/.zhenguo/config.yaml`
- 更新 `/api/config/schema`(用于 dashboard 的设置页表单生成)

**已查证安全**:hermes 全代码用 `.get(key, default)` 模式,删字段不会 KeyError(`gateway/run.py:2442+` 等多处证据)。

**验收**:
- Dashboard 设置页打开无 dead field
- `zhenguo migrate-config` 跑一个旧 hermes config.yaml 成功

---

## 12. Phase Z7 — 多主机能力 (后期可选,首版不做)

**目标**:Dashboard 内置主机切换,从一个界面管多个 zhenguo 实例。

**预期实现**:
- `~/.zhenguo/hosts.yaml` 描述其他 zhenguo 实例:
  ```yaml
  hosts:
    - name: vps-crypto
      url: https://crypto.zhenguo.example.com
      token: xxx
    - name: home-nas
      url: http://192.168.1.10:9119
      token: yyy
  ```
- Dashboard 右上角"主机切换"下拉,前端把 `/api/*` 调用按选中 host 重定向(或前端拦截 fetch base URL)
- **不做 SSH 隧道**,纯 HTTPS + token(简化原 app 仓库 host-store 的 SSH 隧道方案)

**为什么后期**:首版用户多主机数量有限(2-3 台),浏览器开多个标签页足够。本 Phase 是当用户实例数 > 5 时再做。

---

## 13. Phase Z8 — 部署形态 (3-5 天)

**目标**:远程 VPS 一键部署 zhenguo。

**交付物**:
- `zhenguo.service` — systemd unit
- `deploy/install.sh` — 远程安装脚本(`curl ... | bash`):拉 release tarball 或 git checkout,初始化 config + 生成 token
- `deploy/nginx.conf.example` — HTTPS 反代示例(可换 caddy)
- `docs/deploy.md` — 部署文档

**验收**:在一台空 VPS(Ubuntu 24.04)上从零部署成功,浏览器(手机也试)访问 `https://your-host/` 看到 dashboard 登录页。

---

## 14. 关键文件清单(改造时优先关注)

> 路径基于 fork 时的 hermes 当前版本,可能因上游更新而漂移,以实际仓库内搜索为准。

**减法相关**:
- `gateway/platforms/` — IM adapter 目录
- `plugins/model-providers/` — LLM provider 目录
- `skills/` — Skills 目录

**改名相关**:
- `hermes_cli/main.py`
- `hermes_cli/web_server.py:194-224`(API routes + 中间件 token 注入)
- `web/package.json`、`web/index.html`、`web/src/main.tsx`
- `pyproject.toml`

**响应速度优化相关**:
- `plugins/model-providers/anthropic/__init__.py:22-39` — urllib → httpx
- `gateway/run.py:8957` — AIAgent 实例化
- `gateway/run.py:4645` — `_handle_message` 入口(埋点)
- `run_agent.py:6690` — `_fire_stream_delta`(埋点)
- `hermes_state.py:208` — `_execute_write` 锁
- `agent/prompt_builder.py` — skill prompt 构建 + disabled_skill_names

---

## 15. 端到端验收(每个 Phase 结束 + 最终)

### 14.1 每个 Phase 结束跑

1. `pytest` 全套
2. `zhenguo dashboard` 启动,浏览器访问 9119,登录、看 sessions、改 config 都通
3. `zhenguo gateway run` 启动,从 telegram 发消息 → agent 回复 → 流式输出正常
4. Z5 完成后:跑 latency 基准脚本,p50/p95 写入 `BENCHMARKS.md`

### 14.2 整体最终验收

- 一台远程 VPS 部署 zhenguo
- 手机浏览器登录 dashboard 看 chat
- Telegram 给 bot 发消息,在 dashboard 实时看到对话 + 收到 LLM 回复
- 首 token 延迟 < 1.5s(custom endpoint + deepseek,普通对话)
- 代码行数从 ~700k 减到 < 200k(约 70%)
- `git fetch upstream && git merge upstream/main` 可以合上游大部分补丁(冲突主要集中在改名 + 已删 adapter / provider)

---
