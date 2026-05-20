# Phase S0 — Songshu Rebrand 基线冻结(Notes)

> 完成日:2026-05-20
> 分支:`codex/phase-s0-baseline`,base = `11e68fb27`
> 状态:完成,无生产代码改动
> 关联:`docs/development/phase-s0-plan.md`、`docs/development/songshu-rebrand-outline.md`

---

## 1. Scope recap

对应 plan §1–§3:

- 锁定 base commit `11e68fb27`(main HEAD)。
- 按 outline §2.1 的维度逐项跑精确 grep,把命中数与代表文件清单写进本文件 §2。
- 给出"主品牌白名单"组合 grep 命令,在当前 main 跑一遍记基线行数,后续 phase 沿用同一条命令对账,S4 完工时应输出 0 行。
- S0 不改任何生产代码;本次 commit 仅落 plan + notes 两份文档。

工时实绩:~0.5h(纯 grep + 文档落盘)。

---

## 2. 基线 grep 输出

排除规则统一:`!.git !.venv !node_modules !__pycache__ !*.egg-info !build !dist`。

### 2.1 总盘字面命中(大小写不敏感)

```
TOTAL: 14118 hits across 1142 files
```

`--hidden` 对比:`14123 hits across 1143 files`,差异 = 5 hits / 1 file,定位到 `.gitignore`(`zhenguo_cli/web_dist/`、`**/.zhenguo/` 等忽略规则)。`.gitignore` 在 S4 改文件名/HOME 时一并扫到,不单独处理。

Top 30 热区文件(`hits:file`):

```
zhenguo_cli/main.py:555
cli.py:236
gateway/run.py:221
tests/zhenguo_cli/test_backup.py:209
zhenguo_cli/gateway.py:203
scripts/install.sh:195
tests/zhenguo_cli/test_web_server.py:157
zhenguo_cli/config.py:152
tests/zhenguo_cli/test_debug.py:144
tests/tools/test_clipboard.py:135
zhenguo_cli/setup.py:133
zhenguo_cli/web_server.py:132
scripts/install.ps1:128
zhenguo_cli/tips.py:107
docs/development/songshu-rebrand-outline.md:101
docs/development/phase-z1-plan.md:99
tests/zhenguo_cli/test_auth_commands.py:94
docs/development/phase-h-plan.md:89
zhenguo_cli/auth.py:87
zhenguo_cli/doctor.py:86
docs/development/phase-z7-plan.md:86
tests/zhenguo_cli/test_gateway_service.py:85
tests/test_zhenguo_logging.py:84
docs/deploy.md:84
tests/zhenguo_cli/test_config.py:79
run_agent.py:79
zhenguo_cli/profiles.py:78
tui_gateway/server.py:78
tests/tools/test_credential_files.py:78
docs/development/zhenguo-立项大纲.md:77
```

抽样数字对账:outline §2.1 表给的"~13,969 / 1,141 文件"是 plan 起草时的快照;本次实跑 `14118 / 1142`,差异由 `11e68fb27` 之后的 banner/icon swap(`feat(brand): swap ZG hero for squirrel ASCII + 🌰 → 🐿️`)等已合入 commit 引入。差异方向(略增)合理,不视为异常。

### 2.2 `ZHENGUO_*` 大写标识符唯一集合

```
ZHENGUO_AGENT_API_KEY            ZHENGUO_AGENT_HELP_GUIDANCE    ZHENGUO_API_BASE_URL
ZHENGUO_API_CONNECT_HOST         ZHENGUO_API_HOST               ZHENGUO_API_KEY
ZHENGUO_API_MODEL_NAME           ZHENGUO_API_PORT               ZHENGUO_BASE_PATH
ZHENGUO_BENCH_KEY                ZHENGUO_BIN                    ZHENGUO_BUNDLED_SKILLS
ZHENGUO_CMD                      ZHENGUO_DASHBOARD_EMBEDDED_CHAT ZHENGUO_DASHBOARD_REQUIRE_TOKEN
ZHENGUO_DASHBOARD_TOKEN          ZHENGUO_DASHBOARD_TUI          ZHENGUO_DASHBOARD_URL
ZHENGUO_DEBUG_PROMPT             ZHENGUO_ENABLE_PROJECT_PLUGINS ZHENGUO_ENV_FILE
ZHENGUO_GIT_BASH_PATH            ZHENGUO_HAZELNUT               ZHENGUO_HOME
ZHENGUO_HOME_CACHE               ZHENGUO_HOME_DIR               ZHENGUO_HOME_EXPLICIT
ZHENGUO_HOME_MODE                ZHENGUO_INFERENCE_MODEL        ZHENGUO_INFERENCE_PROVIDER
ZHENGUO_INSTALL_DIR              ZHENGUO_LATENCY_TRACE_FLUSH_EACH ZHENGUO_MANAGED
ZHENGUO_MODEL                    ZHENGUO_NONINTERACTIVE         ZHENGUO_OPTIONAL_SKILLS
ZHENGUO_OVERLAYS                 ZHENGUO_PLUGINS                ZHENGUO_PLUGIN_SDK
ZHENGUO_REDACT_SECRETS           ZHENGUO_REPO_URL               ZHENGUO_SESSION_TOKEN
ZHENGUO_SKILLS_DIR               ZHENGUO_TUI_DISABLE_MOUSE      ZHENGUO_TUI_RESUME
ZHENGUO_TUI_SIDECAR_URL          ZHENGUO_USER_AGENT             ZHENGUO_VERSION
ZHENGUO_WEB_DIST
```

- **唯一计数:49**(plan §3 Step 2.2 命令的精确口径:`rg -o 'ZHENGUO_[A-Z_]+[A-Z0-9]' --no-filename`,且排除 `docs/development/songshu-rebrand-outline.md` 自指)。
- 与 outline §2.2 的"50 个"差 1:outline 把 `ZHENGUO_GATEWAY_*` 这一**通配模式**当作具体名字算了一项,但仓库里实际不存在 `ZHENGUO_GATEWAY` 独立 env。所有 gateway 相关 env 都走 `ZHENGUO_DASHBOARD_*`、`ZHENGUO_API_*`、`ZHENGUO_REPO_URL` 这些已在清单内的项。outline 多算 1。
- outline §2.2 表里出现的 `ZHENGUO_BASE_PATH__` / `ZHENGUO_DASHBOARD_EMBEDDED_CHAT__` / `ZHENGUO_DASHBOARD_TUI__` / `ZHENGUO_PLUGINS__` / `ZHENGUO_PLUGIN_SDK__` / `ZHENGUO_SESSION_TOKEN__` **不是 OS env**,而是 `window.__ZHENGUO_*__` 形式的前端 JS dunder 全局变量(`zhenguo_cli/web_server.py:3410+`、`web/vite.config.ts:23+`、`plugins/kanban/dashboard/...`)。它们与同名(去掉前后双下划线后)的 OS env 不是一回事,需要在 S2 时单列一个子任务处理。

**口径修正备忘**(同步回 outline §2.2,详见 §5):

| outline 原始项 | 实际归属 |
|---|---|
| `ZHENGUO_GATEWAY_*`(通配) | outline 误算,仓库内不存在,从清单删除 |
| `ZHENGUO_BASE_PATH__` | 前端 JS dunder global,与 OS env 同根但不同载体 |
| `ZHENGUO_DASHBOARD_EMBEDDED_CHAT__` | 同上 |
| `ZHENGUO_DASHBOARD_TUI__` | 同上 |
| `ZHENGUO_PLUGINS__` | 同上 |
| `ZHENGUO_PLUGIN_SDK__` | 同上 |
| `ZHENGUO_SESSION_TOKEN__` | 同上 |

S2 范围因此精确化为:**49 个 OS env + 6 个 JS `window.__ZHENGUO_*__` 全局**(共 11 个文件中 ~30 处引用,详见 `web/vite.config.ts`、`zhenguo_cli/web_server.py:3458-3460`、`plugins/kanban/dashboard/dist/index.js`、`plugins/kanban/dashboard/plugin_api.py`、`tests/zhenguo_cli/test_dashboard_token.py`)。两类都要在 S2 翻成 `SONGSHU_*`,无兼容。

### 2.3 `zhenguo-*` registry / 工具集键

```
"zhenguo-acp"                "zhenguo-agent"              "zhenguo-api"
"zhenguo-api-server"         "zhenguo-cli"                "zhenguo-cron"
"zhenguo-custom-plugin"      "zhenguo-dashboard"          "zhenguo-dashboard-theme"
"zhenguo-email"              "zhenguo-feishu"             "zhenguo-gateway"
"zhenguo-installer"          "zhenguo-locale"             "zhenguo-mcp"
"zhenguo-migration"          "zhenguo-setup"              "zhenguo-sidebar-plugin-nav-heading"
"zhenguo-telegram"           "zhenguo-theme-custom-css"   "zhenguo-tools"
"zhenguo-update"             "zhenguo-update-"            "zhenguo-webhook"
"zhenguo-wecom"              "zhenguo-wecom-callback"
```

- **唯一计数:26**(outline §2.1 抽样写"20+",实际 26;outline §2.1 列举的 20 个全部命中,新增 6 个:`zhenguo-tools` / `zhenguo-update` / `zhenguo-update-` / `zhenguo-webhook` / `zhenguo-wecom` / `zhenguo-wecom-callback`)。
- `"zhenguo-update-"`(末位带连字符)是 `"zhenguo-update-foo"` 等动态拼接的前缀残留,grep `"zhenguo-[a-z0-9_-]+"` 把开头匹到的就到这里截了;S4 改时按真实键名(应是 `zhenguo-update`)处理。
- 完整位置清单(每键前 5 行命中)已落 `/tmp/songshu-s0-registry-keys-locations.txt`(112 行)。S4 改时直接 `sed -i 's/"zhenguo-X"/"songshu-X"/g'` + Z7 风格 in-memory config migration 即可,本 notes 不再全文嵌入。

### 2.4 根 Python 模块 + 测试目录

根模块(5):

```
zhenguo_bootstrap.py
zhenguo_constants.py
zhenguo_logging.py
zhenguo_state.py
zhenguo_time.py
```

包目录(2):

```
zhenguo_cli/
tests/zhenguo_cli/
tests/zhenguo_state/
```

MCP 服务模块(1):

```
agent/transports/zhenguo_tools_mcp_server.py
```

`test_zhenguo_*.py` 测试文件清单(9):

```
tests/agent/transports/test_zhenguo_tools_mcp_server.py
tests/plugins/model_providers/test_zhenguo_api_profile.py
tests/test_zhenguo_bootstrap.py
tests/test_zhenguo_constants.py
tests/test_zhenguo_home_profile_warning.py
tests/test_zhenguo_logging.py
tests/test_zhenguo_state.py
tests/test_zhenguo_state_wal_fallback.py
tests/zhenguo_cli/test_zhenguo_api_model_api_mode.py
```

S3 范围合计:5 根模块 + 2 测试目录(`zhenguo_cli/` 包目录 + `tests/zhenguo_cli/` 测试目录 + `tests/zhenguo_state/` 测试目录,共 3 目录)+ 1 MCP 模块 + 9 测试文件。outline §2.1 给的"5 文件 + 包目录 + 测试目录 + 1 MCP"对账一致(测试目录数 outline 含糊,以本 notes 为准)。

### 2.5 Python import 引用

口径:`from zhenguo_X` / `import zhenguo_X` / `zhenguo_cli.Y` 三种形式,`--type py`,排 `.venv` / `__pycache__`。

```
import files: 579
import hits:  4409
```

outline §2.1 抽样"579 文件"对账一致。S3 mass rewrite 范围。

### 2.6 `~/.zhenguo` / `.zhenguo/` 路径字面

口径:`~/\.zhenguo|\.zhenguo/|\.zhenguo\\`(Unix 路径 + Windows 反斜杠形式)。

```
HOME-path files: 301
HOME-path hits:  999
```

plan §2 抽样写"429 文件",本次实跑 301,差 128。差异来源:plan §2 表是 outline 起草时的旧 grep(可能口径更宽,例如不带 `~/` 前缀或不限尾随分隔符)。本 notes 采用 plan §3 Step 2.6 给的精确口径,作为 S2 减到 0 的对账锚。outline 数字不再追改,以本 notes 为准。

### 2.7 Console scripts(`pyproject.toml`)

```
6:name = "zhenguo"
128:  "zhenguo[cron]",
129:  "zhenguo[cli]",
130:  "zhenguo[pty]",
131:  "zhenguo[mcp]",
132:  "zhenguo[honcho]",
133:  "zhenguo[acp]",
140:  "zhenguo[termux]",
141:  "zhenguo[google]",
142:  "zhenguo[homeassistant]",
143:  "zhenguo[web]",
178:  "zhenguo[cron]",
179:  "zhenguo[cli]",
180:  "zhenguo[dev]",
181:  "zhenguo[pty]",
182:  "zhenguo[mcp]",
183:  "zhenguo[homeassistant]",
184:  "zhenguo[acp]",
185:  "zhenguo[google]",
186:  "zhenguo[web]",
191:zhenguo = "zhenguo_cli.main:main"
192:zhenguo-agent = "run_agent:main"
193:zhenguo-acp = "acp_adapter.entry:main"
199:zhenguo_cli = ["web_dist/**/*", "tui_dist/**/*", "scripts/install.sh"]
```

- 包名 `name = "zhenguo"` × 1(L6)
- 三个 console scripts(L191–193)
- 19 个 `zhenguo[extra]` 引用(2 个 extras 块各列一遍)
- 1 个 package-data 键(L199 `zhenguo_cli`)

S1 一把翻 `songshu` / `songshu[…]` / `songshu_cli`。

### 2.8 文件名带 `zhenguo` 的

排除 `__pycache__` 和 `.egg-info` 后 30 项:

```
./agent/transports/zhenguo_tools_mcp_server.py
./deploy/zhenguo-dashboard.service.template
./deploy/zhenguo-gateway.service.template
./docs/development/zhenguo-立项大纲.md
./packaging/homebrew/zhenguo.rb
./plugins/model-providers/zhenguo-api
./scripts/zhenguo-gateway
./setup-zhenguo.sh
./skills/autonomous-ai-agents/zhenguo-agent
./skills/productivity/google-workspace/scripts/_zhenguo_home.py
./skills/software-development/debugging-zhenguo-tui-commands
./skills/software-development/zhenguo-agent-skill-authoring
./tests/agent/transports/test_zhenguo_tools_mcp_server.py
./tests/plugins/model_providers/test_zhenguo_api_profile.py
./tests/test_zhenguo_bootstrap.py
./tests/test_zhenguo_constants.py
./tests/test_zhenguo_home_profile_warning.py
./tests/test_zhenguo_logging.py
./tests/test_zhenguo_state.py
./tests/test_zhenguo_state_wal_fallback.py
./tests/zhenguo_cli
./tests/zhenguo_cli/test_zhenguo_api_model_api_mode.py
./tests/zhenguo_state
./zhenguo
./zhenguo_bootstrap.py
./zhenguo_cli
./zhenguo_constants.py
./zhenguo_logging.py
./zhenguo_state.py
./zhenguo_time.py
```

含 `__pycache__` 和 `zhenguo.egg-info` 的"全量原始"清单 33 项,差异 3 项:`./zhenguo.egg-info` + 2 个 `__pycache__/test_zhenguo_*.cpython-311.pyc` —— 后两项是 `pytest` 跑过留下的字节码缓存,不入版本控制,改名时自然消失。

outline §2.1 抽样"~40 文件/目录"对账:本次实测 30(干净)/ 33(含缓存),低于 outline 估值,原因是 outline 起草时把 `.egg-info` 子树和 `__pycache__/*.pyc` 一起算了。本 notes 以 30 为准。

S1 翻 1 项(`./zhenguo` launcher);S3 翻 14 项(根模块 + cli/state 包 + 测试目录与文件 + MCP);S4 翻剩余 15 项(技能目录 / provider 插件 / 服务模板 / homebrew / 立项大纲 / install 脚本 / setup wrapper)。

---

## 3. 白名单

### 3.1 主品牌字符串(应被排除,不视为待替换)

```text
ZhenGuo\.ai            # 主品牌域名 / 公司 brand
ZhenGuoAI              # 旧拼接形式(若有)
ZhenGuo[A-Z]           # 主品牌大小写(如 ZhenGuoDesktop / ZhenGuoHome)
榛果                    # 中文主品牌
由\s*ZhenGuo\.ai        # 出品归属
Powered\s+by\s+ZhenGuo  # 同上
zhenguoFE              # 同级仓库:前端
zhenguoDoc             # 同级仓库:文档
zhenguoapi             # 同级仓库:API
zhenguolawyer          # 旧 Tauri 项目(已废)
```

### 3.2 路径白名单(只读历史 / 本系列文档 / git 内部)

```text
.git/                                       # git 内部
.venv/  node_modules/  __pycache__/  *.egg-info/  build/  dist/   # 二进制 / 构建产物
CHANGELOG.md                                # 历史变更记录
docs/development/phase-h*                   # H 系列历史 plan/notes
docs/development/phase-z*                   # Z 系列历史 plan/notes
docs/development/songshu-*                  # 本 S 系列自己的文档
docs/development/zhenguo-立项大纲.md          # 大纲本身(S4 才改名)
```

### 3.3 组合 grep 命令(后续 phase 验收复用)

```bash
rg -i 'zhenguo' \
  --glob '!.git' --glob '!.venv' --glob '!node_modules' \
  --glob '!__pycache__' --glob '!*.egg-info' --glob '!build' --glob '!dist' \
  --glob '!CHANGELOG.md' \
  --glob '!docs/development/phase-h*' \
  --glob '!docs/development/phase-z*' \
  --glob '!docs/development/songshu*' \
  --glob '!docs/development/zhenguo-立项大纲.md' \
  | rg -v 'ZhenGuo\.ai|ZhenGuoAI|ZhenGuo[A-Z]|榛果|由\s*ZhenGuo|Powered\s+by\s+ZhenGuo|zhenguoFE|zhenguoDoc|zhenguoapi|zhenguolawyer'
```

### 3.4 当前 main 上的输出

- 路径白名单过滤后(未过主品牌):`13037 行`
- 再过主品牌白名单后:**`12887 行`**(本 commit 的对账基线)
- 被主品牌白名单剔除的样本(前 10 行,人工 review 确认确实是品牌引用):
  ```
  tests/acp/test_entry.py:    assert "ZhenGuoHome" in ps1_text
  tests/plugins/model_providers/test_zhenguo_api_profile.py:        assert "榛果" in zhenguo_profile.aliases
  optional-skills/DESCRIPTION.md:Official skills maintained by ZhenGuo.ai that are **not activated by default**.
  scripts/install.sh:    echo "│  An open source AI agent by ZhenGuo.ai.                          │"
  optional-skills/web-development/page-agent/SKILL.md:author: ZhenGuo.ai
  optional-skills/productivity/canvas/SKILL.md:4. Name the token (e.g., "ZhenGuo.ai"), set an optional expiry, and click **Generate Token**
  optional-skills/productivity/canvas/scripts/canvas_api.py:"""Canvas LMS API CLI for ZhenGuo.ai.
  optional-skills/productivity/canvas/scripts/canvas_api.py:        description="Canvas LMS API CLI for ZhenGuo.ai"
  optional-skills/productivity/telephony/SKILL.md:author: ZhenGuo.ai
  optional-skills/migration/DESCRIPTION.md:other agent systems into ZhenGuo.ai.
  ```
  共 150 行命中主品牌白名单。结论:**白名单不过紧、品牌字符串确被正确排除**。

- 待替换池样本(`12887 行` 的前 10 行):
  ```
  acp_registry/agent.json:  "id": "zhenguo",
  acp_registry/agent.json:  "name": "ZhenGuo",
  acp_registry/agent.json:  "repository": "https://github.com/<your-org>/zhenguo",
  acp_registry/agent.json:  "website": "https://github.com/<your-org>/zhenguo",
  acp_registry/agent.json:  "package": "zhenguo[acp]==0.13.0",
  acp_registry/agent.json:  "args": ["zhenguo-acp"]
  zhenguo_bootstrap.py:"""Windows UTF-8 bootstrap for ZhenGuo entry points.
  zhenguo_bootstrap.py:should be imported at the very top of every ZhenGuo entry point
  zhenguo_bootstrap.py:(``zhenguo``, ``zhenguo-agent``, ``zhenguo-acp``, ``python -m gateway.run``,
  zhenguo_bootstrap.py:# Apply on import — entry points just need ``import zhenguo_bootstrap``
  zhenguo_bootstrap.py:# (or ``from zhenguo_bootstrap import apply_windows_utf8_bootstrap``) at
  ```

  注意 `acp_registry/agent.json` 里既有 `"id": "zhenguo"` 也有 `"name": "ZhenGuo"`:前者是 agent slug(S 系列要翻成 `"id": "songshu"`),后者是显示名(目前是主品牌 `ZhenGuo`,S1 时应根据决议改成 `"Songshu"` 或类似,因为整个 agent product 在子品牌化)。两者都不被现行白名单过滤,**正确**地留在 `12887` 待替换池里。

### 3.5 已识别的白名单边界(给 S1–S4 留意)

1. **裸写 `ZhenGuo`(无 `.ai`、无后续大写、无定语)**:`acp_registry/agent.json:"name": "ZhenGuo"` 这种是主品牌单字符串。当前白名单 `ZhenGuo[A-Z]` 不匹配它(后面是引号),会落到待替换池。**这是预期**:S 系列正是要把这种"agent 自称 ZhenGuo"的引用翻成 `Songshu`,把"主品牌 ZhenGuo.ai"留下。如未来需要保留某些独立 `ZhenGuo` 字符串(非 agent 上下文),在对应 phase notes 显式 review。
2. **`ZhenGuoHome` / `ZhenGuoAgent`-style 复合词**:由 `ZhenGuo[A-Z]` 兜住,被正确白名单剔除。S1 / S2 时若发现要把 `ZhenGuoHome` 改成 `SongshuHome`(脚本变量名),需在该 phase 显式列出例外清单。
3. **`zhenguo` 大小写不敏感命中里夹的 `ZHENGUO_*` env**:env 维度由 §2.2 单独覆盖;在主品牌过滤后仍留在待替换池里,**预期之内**。

---

## 4. 后续 phase 的对账目标

每个目标都建立在本 §3.3 组合命令之上,只是改"应剩多少行 / 该维度应剩多少 unique"。

- **S1 完工**:console scripts(plan §2.7)所有行应为 0;banner / session header / install wrapper 维度命中应为 0。组合命令总行数应显著下降但**不**为 0(envvar / 模块名 / 注册表键还在)。
- **S2 完工**:`ZHENGUO_*` envvar 唯一计数应为 **0**(白名单除外);`~/.zhenguo` HOME 路径字面应为 0;6 个 `window.__ZHENGUO_*__` JS dunder global 应为 0。
- **S3 完工**:`from zhenguo_` / `import zhenguo_` / `zhenguo_cli.` 命中应为 0;5 根模块 + 2 测试目录(`tests/zhenguo_cli/`、`tests/zhenguo_state/`)+ 1 MCP 模块全部改名。
- **S4 完工**:26 个 `zhenguo-*` registry key 应为 0;30 个 `zhenguo*` 文件名应为 0;§3.3 组合 grep 命令应输出 **0 行**。

---

## 5. 备注 / 发现

### 5.1 outline 同步项

S0 跑 grep 时发现的 outline 偏差(以本 notes 为权威,outline §2.1 / §2.2 应在下个 commit 或 S1 plan 起草时同步修正,不再单独 spin S0.1):

| 位置 | outline 现状 | 实测 | 处理 |
|---|---|---|---|
| outline §2.1 总盘 | ~13,969 / 1,141 | 14,118 / 1,142 | outline 数字是抽样估值,无需追改;本 notes 锚定实测 |
| outline §2.1 ENV 50 | 50 | **49 OS env + 6 JS dunder global** | 概念区分:OS env 49,前端 `window.__ZHENGUO_*__` 6 个,合计 55 处独立载体 |
| outline §2.2 envvar 清单 | 含 `ZHENGUO_GATEWAY_*` 通配 | 仓库内无此 env | outline 应删除该项 |
| outline §2.2 含 `__` 后缀的 6 项 | 列为 envvar | 是 JS dunder global,不是 OS env | outline 应分到独立子节,S2 plan 拆两段处理 |
| outline §2.1 registry keys "20+" | 20+ | 26 | 新增 6 个:`zhenguo-tools`/`zhenguo-update`/`zhenguo-webhook`/`zhenguo-wecom`/`zhenguo-wecom-callback`(+ 一个 `"zhenguo-update-"` 前缀残留) |
| outline §2.1 HOME 路径 "429 files" | 429 | 301 | 口径不同,本 notes 用 plan §3 Step 2.6 精确口径;outline 数字仅供参考 |
| outline §2.1 文件名 "~40" | ~40 | 30(干净) | outline 把 `.egg-info` / `__pycache__` 算进去了 |

**未触及主品牌字符串**:S0 仅做读取,150 行主品牌字符串保持原样,白名单组合命令确认它们落在排除集。

### 5.2 outline 漏列的新维度?

按本次 grep 结果,outline §2.1 没有显式列但**实际存在**的"第 9 维度":

- **前端 JS `window.__ZHENGUO_*__` 全局**(6 个名字,~10 处引用):上面 §2.2 已并入"envvar 范畴"做语义区分;S2 plan 起草时应在 scope 里单独写一条 "JS dunder globals 同步重命名"。
- **`acp_registry/agent.json` 顶层 agent metadata**(`id` / `name` / `repository` / `website` / `package` / `args`):应在 S1 plan(用户面)或 S4 plan(注册表+文档)里显式枚举,本次 S0 不重新分类,只在此备注。

两项都不构成"S0 必须新起阶段"的理由,记录在此供 S1/S2 plan 起草时直接引用。

### 5.3 风险吸收记录

- plan §5 风险 1(`rg` 漏隐藏文件):跑 `--hidden` 对比,仅 `.gitignore` 多出 5 hits,无业务影响,记录在 §2.1。
- plan §5 风险 2(白名单过松):150 行白名单剔除的样本人工 review,全部为主品牌字符串,无误剔。
- plan §5 风险 3(白名单过紧):§3.4 列出"裸 `ZhenGuo`"和复合词的边界,后续 phase 注意。
- plan §5 风险 4(命中数偏离 outline):已在 §5.1 表格里逐项核对并标注处理方式。
- plan §5 风险 5(分支不合):S0 docs-only,即使不 merge,本 notes 已作为审查材料留底,符合 plan §5。

---

## 6. 验收口径回填(对账 plan §4)

| 项 | 命令 | 实际 | 通过? |
|---|---|---|---|
| S0 不动生产代码 | `git diff main..HEAD --stat` | 仅 `docs/development/phase-s0-{plan,notes}.md` 两份(commit 落地后) | ✅ |
| 8 个维度命中数全部填写完毕 | review §2.1–§2.8 | 全部填妥,含旁注 | ✅ |
| 49/50 `ZHENGUO_*` envvar 与 outline §2.2 对账 | §5.1 表 | outline 多算 1 (`GATEWAY_*` 通配)+ 6 项 JS dunder global 误归类,以本 notes 为准并待 outline 同步 | ✅(差异已解释) |
| 白名单组合命令行数 ≥ 8 个维度命中总和 | §3.4 | 12887 行,远大于各维度单测 | ✅ |
| 是否存在 outline 漏列的第 9 维度 | §5.2 | 2 项次维度(JS dunder global / acp_registry metadata)记录在案,不另起 phase | ✅ |
