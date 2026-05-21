# Phase S4: 收尾 — 技能 + 注册表 + Wire identifiers + 前端 + 文档 + 仓库 URL

> 日期:2026-05-21
> 状态:**PLAN(待 Codex 执行)**
> 上游:S3 已合入 main(`c81abd6ac`),`docs/development/songshu-rebrand-outline.md` §3 S4 段
> 基线 commit:`c81abd6ac`(merge: phase s3 …)
> 风险等级:**★★★(中)** — 范围最广但热路径已在 S1–S3 翻完,S4 都是"长尾命名 + 文档"

---

## 1. Context / Why

S0–S3 已经把热路径(用户面 CLI / env / HOME / Python 模块)全部翻到 `songshu`。S4 把剩下的**长尾命名**清干净:

- 内核技能 + 其他 zhenguo-* 技能目录
- 20 个 `zhenguo-*` registry/toolset/plugin keys
- 内部 Python 识别符(`_spawn_zhenguo_action` / `update_zhenguo` / `get_zhenguo_dir` / `_zhenguo_*` 私有属性等 — S3 plan 灰区裁决留给 S4 的"function/parameter name"层)
- Wire identifiers(`/api/zhenguo/update` route、`"zhenguo_home"` JSON 字段、`"zhenguo-dashboard/1.0"` User-Agent)
- 前端 npm scope `@zhenguo/ui` + i18n + localStorage key + UI class/ID names
- Provider 插件 / 服务模板 / Homebrew formula
- 文档 / 大纲 / AGENTS.md / CLAUDE.md
- GitHub repo URL(配合用户手动 GH rename)
- 文档里写死的本地路径 `/home/asfos/zhenguo`(配合用户本地 `mv ~/zhenguo ~/songshu`)

**用户决议(2026-05-21)**:S4 **不写** in-memory config migration。当前还在测试期,老用户配置直接失效;`~/.songshu/songshu_config.yaml` 里残留的 `zhenguo-*` 键作为 unknown key 报错或忽略即可。这把 outline §3 S4 / §6 的 Z7 范式 in-memory migration 段砍掉,省一个 commit + 一组迁移测试。

S4 完工后,outline §5.1 acceptance grep 输出应**整体为 0**(全系列 S 收官)。

---

## 2. Impact

### 2.1 残留分布(S3 完工后,白名单过滤后约 1,815 行)

```
按目录桶:
  283  songshu_cli/             — 内部函数/属性名 + wire identifiers
  254  tests/songshu_cli/       — 上述的 mirror
  180  web/src/i18n/            — UI brand 文案 + storage key + i18n string keys
  119  tests/gateway/           — registry key 字面 + gateway 内部名
   54  web/src/pages/           — UI brand 文案
   54  skills/creative/popular-web-designs/templates/   — 模板示例文本
   49  scripts/                 — install.sh / install.ps1 长尾(repo URL等)
   43  docs/                    — 各类指南、Local-Setup、deploy、benchmarks
   34  skills/autonomous-ai-agents/zhenguo-agent/       — kernel SKILL.md 内文
   29  tools/
   25  web/src/components/
   24  tests/plugins/model_providers/
   24  gateway/
   19  toolsets.py               — registry keys
   19  tests/tools/
   15  AGENTS.md                 — 入口指针 + 路径示例
   13  agent/transports/
   12  packaging/homebrew/
   12  agent/lsp/
   11  skills/software-development/zhenguo-agent-skill-authoring/
   11  skills/software-development/python-debugpy/
   10  songshu_logging.py        — 内部私有属性 (_zhenguo_verbose 等)
   10  skills/software-development/debugging-zhenguo-tui-commands/
  ...
```

### 2.2 三个 commit 拆分(预算)

| Commit | 范围 | 预算文件数 | 预算行数 |
|---|---|---|---|
| **S4a** Always-on 内核技能 + 3 锚点 + 其他技能 | skills/* dirs + 3 锚点 + `_zhenguo_home.py` 文件名 + 内文 | ~50 | ~150 |
| **S4b** Registry keys + Wire identifiers + 内部 Python 识别符 + provider/templates/homebrew | toolsets.py、47 个有 zhenguo-* keys 的 .py/.toml/.json、`songshu_cli/web_server.py` 内部 + `gateway/run.py` 内部 + 2 deploy 模板 + homebrew + plugin dir | ~200 | ~800 |
| **S4c** Docs + 前端 + Repo URL + 本地路径 | 大纲改名 + AGENTS.md/CLAUDE.md/README/deploy.md/Local-Setup.md + web/(@zhenguo/ui + i18n + storage key + class names)+ 39 处 github.com/asfovan/zhenguo + 文档里写死的 `/home/asfos/zhenguo` 示例 | ~200 | ~900 |

总计 ~1,800–2,000 行,与 §2.1 估算吻合。

### 2.3 关键明细

#### S4a — 内核技能 + 锚点(3 处)

```
skills/autonomous-ai-agents/zhenguo-agent/   → songshu-agent/   (整目录改名)
skills/software-development/zhenguo-agent-skill-authoring/    → songshu-agent-skill-authoring/
skills/software-development/debugging-zhenguo-tui-commands/   → debugging-songshu-tui-commands/
skills/productivity/google-workspace/scripts/_zhenguo_home.py → _songshu_home.py
```

锚点(3 处,outline §3 S4 强制):
- `agent/skill_utils.py:28` — `frozenset({"zhenguo-agent"})` → `frozenset({"songshu-agent"})`
- `agent/prompt_builder.py:148`, `:1215` — skill_view 字符串里的 `zhenguo-agent`
- `agent/copilot_acp_client.py:524` — ACP identity 字段 `"name": "zhenguo-agent"`

锚点 +1(S0 笔记原本没列但其实存在):
- `agent/prompt_builder.py:149` — `Docs: https://github.com/asfovan/zhenguo` — github URL(也可挪到 S4c)
- `gateway/run.py:1379-1382, 6752` — `_find_skill("zhenguo-agent")` / `/skill zhenguo-agent`

#### S4b — Registry keys(20 unique × 47 files)+ wire identifiers + 内部 Python 名

**Registry keys**(完整清单已在 S3 验收对账过):

```
"zhenguo-acp" "zhenguo-agent" "zhenguo-api" "zhenguo-api-server"
"zhenguo-cli" "zhenguo-cron" "zhenguo-custom-plugin" "zhenguo-dashboard"
"zhenguo-email" "zhenguo-feishu" "zhenguo-gateway" "zhenguo-mcp"
"zhenguo-migration" "zhenguo-setup" "zhenguo-telegram" "zhenguo-tools"
"zhenguo-update" "zhenguo-webhook" "zhenguo-wecom" "zhenguo-wecom-callback"
```

→ 全部翻 `"songshu-*"`。**无 in-memory migration**(用户决议)。

**Wire identifiers + Python 内部名**(S3 plan 灰区):

`songshu_cli/web_server.py`:
- L727: `"zhenguo_home"` JSON 字段 → `"songshu_home"`
- L769, L823, L838: `def _spawn_zhenguo_action(...)` + 2 处调用 → `_spawn_songshu_action`
- L834: `@app.post("/api/zhenguo/update")` → `/api/songshu/update`
- L835: `async def update_zhenguo():` → `update_songshu`
- L1818: `"User-Agent": "zhenguo-dashboard/1.0"` → `"songshu-dashboard/1.0"`

`gateway/run.py`:
- L977: `def _resolve_zhenguo_bin()` → `_resolve_songshu_bin`
- L989-991, L3038-3112, L12508+: 调用方变量名 `zhenguo_bin` / `zhenguo_cmd`(局部变量,本 commit 内同步改)

`songshu_constants.py`:
- L74: `def get_default_zhenguo_root()` → `get_default_songshu_root`
- L123: `def get_zhenguo_dir(new_subpath, old_name)` → `get_songshu_dir`
- L289, L305: `_zhenguo_ipv4_patched` 私有属性 → `_songshu_ipv4_patched`
- L43: `get_default_zhenguo_root()` 注释引用同步

`songshu_logging.py`:
- L104, L113, L274, L280: `_zhenguo_session_injector` / `_zhenguo_verbose` 私有 attr → `_songshu_*`
- L158, L172, L198: `zhenguo_home` 参数名 → `songshu_home`

`songshu_cli/models.py`:
- L2016: `def zhenguo_api_model_api_mode(...)` → `songshu_api_model_api_mode`

`gateway/pairing.py`:
- L30: `from songshu_constants import get_zhenguo_dir` → `get_songshu_dir`
- L47: `PAIRING_DIR = get_zhenguo_dir(...)` 调用方同步

**Provider 插件目录改名**:
```
plugins/model-providers/zhenguo-api/ → songshu-api/
```
+ 内文 `provider_id`、`plugin_id`、注册逻辑、相关测试 `tests/plugins/model_providers/test_songshu_api_profile.py`(S3 已改名,内文残留再扫一次)。

**服务模板改名**:
```
deploy/zhenguo-gateway.service.template   → songshu-gateway.service.template
deploy/zhenguo-dashboard.service.template → songshu-dashboard.service.template
```
+ 模板内文 `SERVICE_NAME = "zhenguo-gateway"` 等。

**Homebrew formula**:
```
packaging/homebrew/zhenguo.rb → songshu.rb
```
+ Ruby class 名 `class Zhenguo` → `class Songshu`、cask 名、依赖名。

**toolsets.py** 内 19 处 `zhenguo-*` toolset key → `songshu-*`(在 §S4b 同 sed batch 里完成)。

#### S4c — Docs + 前端 + Repo URL + 本地路径

**文档**:
```
docs/development/zhenguo-立项大纲.md → songshu-立项大纲.md
```
- 内文 "zhenguo agent" 字样 → "songshu"
- `AGENTS.md`:L13 主大纲指针;L31/L48/L49/L12 路径示例 `/home/asfos/zhenguo` → `/home/asfos/songshu`(配合用户本地 `mv ~/zhenguo ~/songshu`);L41 历史路径 `~/zhenguo-agent/` 引用(历史描述,可保留也可改 — 倾向保留,因为是历史叙事)
- `CLAUDE.md`:入口指针更新(指向新大纲)
- `README.md` / `README.zh-CN.md`:品牌段
- `docs/deploy.md`:S2 已加 BREAKING 公告,S4 同步 sed
- `docs/Local-Setup.md`:tmux session 名 `zhenguo-gateway`、`/tmp/zhenguo-gateway.log`、`/home/asfos/zhenguo` 路径示例
- `docs/benchmarks/latency-z*.md`:历史 benchmark 数据,文本里的 zhenguo 命令引用同步(历史 commit hash 不动)

**前端**:
- `web/package.json` / `web/tsconfig.app.json` / `web/vite.config.ts` alias:`@zhenguo/ui` → `@songshu/ui`(31 files import)
- `web/src/i18n/context.tsx:63` localStorage key `"zhenguo-locale"` → `"songshu-locale"`
- `web/src/themes/context.tsx:27, 209` localStorage / CSS ID `"zhenguo-dashboard-theme"` / `"zhenguo-theme-custom-css"` → `"songshu-*"`
- `web/src/contexts/SystemActions.tsx:13` `update: "zhenguo-update"` → S4b 已经把 registry key 翻了,本处随 S4b 一致
- `web/src/pages/ConfigPage.tsx:326` `a.download = "zhenguo-config.json"` → `songshu-config.json`
- `web/src/pages/ChatPage.tsx:822` `className="zhenguo-chat-xterm-host …"` → `songshu-chat-xterm-host`
- `web/src/App.tsx:536, 545` `aria-labelledby="zhenguo-sidebar-plugin-nav-heading"` 等 ARIA ID → `songshu-*`
- `web/src/i18n/types.ts:468` 注释 `(plugins/zhenguo-achievements)` 同步

**仓库 URL(39 处)**:
- `github.com/asfovan/zhenguo` → `asfovan/songshu`
- 涉及:README、`scripts/install.sh`、`scripts/install.ps1`、`scripts/install.cmd`、`packaging/homebrew/songshu.rb`(本 commit 已改名)、`agent/prompt_builder.py:149` 等

**用户侧 GH rename(由用户手动执行,§11 给指令)**:
- `asfovan/zhenguo` → `asfovan/songshu` 在 GitHub UI 操作
- GitHub 自动保留旧 URL 301
- 本地 `git remote set-url origin git@github.com:asfovan/songshu.git`(也可不做,301 仍工作)

---

## 3. Scope

### 3.1 做什么

按 §2.2 三个 commit 拆分,共覆盖:
1. 内核 + 周边 4 个技能目录改名 + 3 处 + 1 个 helper 文件改名
2. 20 个 registry keys 全翻 `songshu-*`,无 migration
3. 7 处 wire identifiers + 全仓 zhenguo Python 内部名(函数/参数/属性)
4. 4 个 dir/文件改名(provider plugin / 2 服务模板 / homebrew formula)
5. 前端 npm scope + localStorage + UI class/ID + i18n storage key
6. 文档 + 大纲文件改名 + 入口指针 + 39 处 GitHub URL + 文档里写死的本地路径

### 3.2 不做什么

- **in-memory config migration**(用户决议,2026-05-21):用户清空本地 config 重 setup 即可
- **`/home/asfos/zhenguo` 目录改名**:不是 S4 代码改动,留给用户在本地 `mv ~/zhenguo ~/songshu`,docs 里写死的路径同步翻
- **历史 git commit hash 引用**:CHANGELOG / phase-z*-notes / phase-h*-notes / phase-s*-notes 不动(白名单)
- **historical context**(`AGENTS.md:41` "历史上曾用 `~/zhenguo-agent/`"):保留为历史叙事
- **同名外部仓库**:`zhenguoFE` / `zhenguoDoc` / `zhenguoapi` / `zhenguolawyer` 是同级仓库名,保留(白名单)
- **H 系列遗留**(`HERMES_*` 内部 env、`ensure_hermes_home` 函数名):仍不在 S 系列范围

### 3.3 灰区裁决(S3 plan 灰区在本期一并落地)

| 灰区 | 决议 |
|---|---|
| `_spawn_zhenguo_action` / `update_zhenguo` 私有函数名 | **改** → `_spawn_songshu_action` / `update_songshu` |
| `"zhenguo_home"` JSON 字段 | **改** → `"songshu_home"`(无 wire 兼容,前端也跟着 sed) |
| `/api/zhenguo/update` route 路径 | **改** → `/api/songshu/update`(前端 fetch 一起改) |
| `"zhenguo-dashboard/1.0"` User-Agent | **改** → `"songshu-dashboard/1.0"` |
| `get_zhenguo_dir` / `get_default_zhenguo_root` 函数名 | **改** |
| `_zhenguo_session_injector` / `_zhenguo_verbose` / `_zhenguo_ipv4_patched` 私有 attr | **改**(因 setattr 命中 `getattr(..., "_zhenguo_...", False)`,字面和 attr 名必须同步) |
| `zhenguo_home` 参数名 | **改** → `songshu_home`(关注调用方) |
| `web/src/i18n/types.ts:468` 注释里 `(plugins/zhenguo-achievements)` | **改**(若该插件存在);若插件目录不存在(plugins/ 下只有 model-providers/zhenguo-api),作为 dead 注释翻或删除 |
| `tests/songshu_cli/test_completion.py:130-145` `compdef zhenguo` 断言 | **改** → `compdef songshu`(对应实现可能在 S1 已经翻,只是测试断言滞后) |
| `tests/songshu_cli/test_debug.py:16` `_isolate_zhenguo_home_env` 测试 fixture 名 | **改** → `_isolate_songshu_home_env` |
| `tests/songshu_cli/test_relaunch.py:16,26` `resolve_zhenguo_bin()` 调用 | **改** → `resolve_songshu_bin`(配合 S4b 的 `_resolve_songshu_bin`) |
| `tests/songshu_cli/test_codex_runtime_plugin_migration.py:490,510` `test_expose_zhenguo_tools_*` 测试方法名 | **改** → `test_expose_songshu_tools_*` |
| `tests/songshu_cli/test_web_server.py:701` `test_profile_setup_command_uses_zhenguo_for_default_profile` | **改** → `test_..._uses_songshu_...`(配合实现的 default profile 名) |
| `tests/songshu_cli/test_kanban_boards.py:56` 注释 | **改**(注释也要 fresh) |

---

## 4. Steps

### 4.1 准备

```bash
git checkout -b codex/phase-s4-cleanup
git rev-parse HEAD  # 应为 c81abd6ac 或之后的同步 commit
```

### 4.2 Commit S4a — Always-on 内核技能 + 3 锚点

```bash
# 4 个 skill 目录改名
git mv skills/autonomous-ai-agents/zhenguo-agent skills/autonomous-ai-agents/songshu-agent
git mv skills/software-development/zhenguo-agent-skill-authoring skills/software-development/songshu-agent-skill-authoring
git mv skills/software-development/debugging-zhenguo-tui-commands skills/software-development/debugging-songshu-tui-commands
git mv skills/productivity/google-workspace/scripts/_zhenguo_home.py skills/productivity/google-workspace/scripts/_songshu_home.py

# 3 锚点 + 附加
sed -i 's/"zhenguo-agent"/"songshu-agent"/g' agent/skill_utils.py agent/copilot_acp_client.py
sed -i "s/\`zhenguo-agent\`/\`songshu-agent\`/g" agent/prompt_builder.py
sed -i "s/skill_view(name='zhenguo-agent')/skill_view(name='songshu-agent')/g" agent/prompt_builder.py

# Gateway 内的内核技能引用
sed -i 's/_find_skill("zhenguo-agent")/_find_skill("songshu-agent")/g; s|\\/skill zhenguo-agent|/skill songshu-agent|g' gateway/run.py

# 改名后的目录内文同步(SKILL.md 等)
rg -l --hidden 'zhenguo-agent\|debugging-zhenguo-tui-commands\|zhenguo-agent-skill-authoring' \
  skills/autonomous-ai-agents/songshu-agent \
  skills/software-development/songshu-agent-skill-authoring \
  skills/software-development/debugging-songshu-tui-commands \
  | xargs -r sed -i 's/zhenguo-agent/songshu-agent/g; s/debugging-zhenguo-tui-commands/debugging-songshu-tui-commands/g; s/zhenguo-agent-skill-authoring/songshu-agent-skill-authoring/g'

# _songshu_home.py 内文 + 调用方同步
rg -l '_zhenguo_home' --type py | xargs -r sed -i 's/_zhenguo_home/_songshu_home/g'

# verify 4a
rg -l 'zhenguo-agent\|zhenguo-agent-skill-authoring\|debugging-zhenguo-tui-commands\|_zhenguo_home' --type py --type md \
  | grep -v 'phase-' | grep -v 'songshu-rebrand-outline' | grep -v 'zhenguo-立项大纲'
# 期望:空

git add -A
git commit -m "feat(s4a): rename always-on kernel skill zhenguo-agent → songshu-agent + 3 anchor points"
```

### 4.3 Commit S4b — Registry keys + Wire identifiers + Python 内部识别符

**Step 4b.1 — 20 个 registry keys 全仓翻**(double-quoted、single-quoted、bare-in-yaml 都覆盖):

```bash
keys=(zhenguo-acp zhenguo-agent zhenguo-api zhenguo-api-server zhenguo-cli zhenguo-cron \
      zhenguo-custom-plugin zhenguo-dashboard zhenguo-email zhenguo-feishu zhenguo-gateway \
      zhenguo-mcp zhenguo-migration zhenguo-setup zhenguo-telegram zhenguo-tools zhenguo-update \
      zhenguo-webhook zhenguo-wecom zhenguo-wecom-callback)

for k in "${keys[@]}"; do
  new=${k//zhenguo/songshu}
  rg -l --type py --type toml --type json --type yaml --type yml --type ts --type tsx --type md \
     --glob '!docs/development/phase-*' \
     --glob '!docs/development/songshu-rebrand-outline.md' \
     --glob '!docs/development/zhenguo-立项大纲.md' \
     --glob '!CHANGELOG.md' \
     "${k}" \
    | xargs -r sed -i "s/${k}/${new}/g"
done

# verify 4b.1
git grep -E -o '"zhenguo-[a-z]+(-[a-z]+)*"' HEAD -- '*.py' '*.toml' '*.json' '*.yaml' '*.yml' | sort -u
# 期望:空
```

**Step 4b.2 — Wire identifiers + Python 内部识别符**(逐项 sed):

```bash
# songshu_cli/web_server.py
sed -i \
  -e 's/_spawn_zhenguo_action/_spawn_songshu_action/g' \
  -e 's/def update_zhenguo/def update_songshu/g' \
  -e 's|/api/zhenguo/update|/api/songshu/update|g' \
  -e 's/"zhenguo_home"/"songshu_home"/g' \
  -e 's|"zhenguo-dashboard/1\.0"|"songshu-dashboard/1.0"|g' \
  songshu_cli/web_server.py

# 调用方:可能在 tests 或 web/src/ 里
rg -l '_spawn_zhenguo_action\|update_zhenguo\|"zhenguo_home"\|/api/zhenguo/update' --type py --type ts --type tsx \
  | xargs -r sed -i \
    -e 's/_spawn_zhenguo_action/_spawn_songshu_action/g' \
    -e 's/update_zhenguo/update_songshu/g' \
    -e 's|/api/zhenguo/update|/api/songshu/update|g' \
    -e 's/"zhenguo_home"/"songshu_home"/g'

# gateway/run.py + pairing.py
sed -i \
  -e 's/_resolve_zhenguo_bin/_resolve_songshu_bin/g' \
  -e 's/\bzhenguo_cmd\b/songshu_cmd/g' \
  -e 's/\bzhenguo_bin\b/songshu_bin/g' \
  gateway/run.py
sed -i 's/get_zhenguo_dir/get_songshu_dir/g' gateway/pairing.py

# songshu_constants.py
sed -i \
  -e 's/get_default_zhenguo_root/get_default_songshu_root/g' \
  -e 's/get_zhenguo_dir/get_songshu_dir/g' \
  -e 's/_zhenguo_ipv4_patched/_songshu_ipv4_patched/g' \
  songshu_constants.py
# 调用方
rg -l 'get_default_zhenguo_root\|get_zhenguo_dir' --type py | xargs -r sed -i \
  -e 's/get_default_zhenguo_root/get_default_songshu_root/g' \
  -e 's/get_zhenguo_dir/get_songshu_dir/g'

# songshu_logging.py 私有 attr + 参数
sed -i \
  -e 's/_zhenguo_session_injector/_songshu_session_injector/g' \
  -e 's/_zhenguo_verbose/_songshu_verbose/g' \
  -e 's/\bzhenguo_home\b/songshu_home/g' \
  songshu_logging.py
# 调用方对 zhenguo_home 参数名
rg -l '\bzhenguo_home=' --type py | xargs -r sed -i 's/\bzhenguo_home=/songshu_home=/g'

# songshu_cli/models.py
sed -i 's/def zhenguo_api_model_api_mode/def songshu_api_model_api_mode/g' songshu_cli/models.py
rg -l 'zhenguo_api_model_api_mode' --type py | xargs -r sed -i 's/zhenguo_api_model_api_mode/songshu_api_model_api_mode/g'

# tests 灰区(S3 plan §3.3 列出)
sed -i 's/_isolate_zhenguo_home_env/_isolate_songshu_home_env/g' tests/songshu_cli/test_debug.py
sed -i 's/test_expose_zhenguo_tools/test_expose_songshu_tools/g' tests/songshu_cli/test_codex_runtime_plugin_migration.py
sed -i 's/test_profile_setup_command_uses_zhenguo_for_default_profile/test_profile_setup_command_uses_songshu_for_default_profile/g' tests/songshu_cli/test_web_server.py
sed -i 's/resolve_zhenguo_bin/resolve_songshu_bin/g' tests/songshu_cli/test_relaunch.py
sed -i 's/compdef zhenguo/compdef songshu/g; s/_zhenguo zhenguo/_songshu songshu/g' tests/songshu_cli/test_completion.py
```

**Step 4b.3 — 文件/目录改名**:

```bash
# Provider 插件
git mv plugins/model-providers/zhenguo-api plugins/model-providers/songshu-api
# 内文同步
rg -l 'zhenguo-api\|zhenguo_api' plugins/model-providers/songshu-api | xargs -r sed -i 's/zhenguo-api/songshu-api/g; s/zhenguo_api/songshu_api/g'

# 服务模板
git mv deploy/zhenguo-gateway.service.template deploy/songshu-gateway.service.template
git mv deploy/zhenguo-dashboard.service.template deploy/songshu-dashboard.service.template
sed -i 's/zhenguo-gateway/songshu-gateway/g; s/zhenguo-dashboard/songshu-dashboard/g' \
  deploy/songshu-gateway.service.template deploy/songshu-dashboard.service.template

# Homebrew formula
git mv packaging/homebrew/zhenguo.rb packaging/homebrew/songshu.rb
sed -i \
  -e 's/class Zhenguo/class Songshu/g' \
  -e 's/zhenguo/songshu/g' \
  -e 's/ZhenGuo/Songshu/g' \
  packaging/homebrew/songshu.rb
# Ruby class 名 + cask 名 + 依赖 — 手工 review 一次

# scripts/zhenguo-gateway wrapper(S1 应已改名,核查)
[ -f scripts/zhenguo-gateway ] && git mv scripts/zhenguo-gateway scripts/songshu-gateway || echo "already renamed"
```

**Step 4b.4 — verify**:

```bash
# A. Registry keys 应全 0
git grep -E -o '"zhenguo-[a-z]+(-[a-z]+)*"' HEAD -- '*.py' '*.toml' '*.json' '*.yaml' '*.yml' | sort -u | wc -l   # 期望 0

# B. Wire identifiers 应全 0
rg '_spawn_zhenguo_action\|def update_zhenguo\|/api/zhenguo/\|"zhenguo_home"\|"zhenguo-dashboard/1\.0"' --type py 2>/dev/null | wc -l   # 期望 0

# C. 内部 Python 名
rg 'get_zhenguo_dir\|get_default_zhenguo_root\|_resolve_zhenguo_bin\|_zhenguo_session_injector\|_zhenguo_verbose\|_zhenguo_ipv4_patched\|zhenguo_api_model_api_mode' --type py 2>/dev/null | wc -l   # 期望 0

# D. 目录 / 文件
ls plugins/model-providers/zhenguo-api 2>/dev/null && echo FAIL || echo OK
ls deploy/zhenguo-*.service.template 2>/dev/null && echo FAIL || echo OK
ls packaging/homebrew/zhenguo.rb 2>/dev/null && echo FAIL || echo OK

git add -A
git commit -m "refactor(s4b): rename registry keys + wire identifiers + internal Python names → songshu (BREAKING)"
```

### 4.4 Commit S4c — Docs + 前端 + Repo URL + 本地路径

**Step 4c.1 — 大纲 + AGENTS.md/CLAUDE.md**:

```bash
git mv docs/development/zhenguo-立项大纲.md docs/development/songshu-立项大纲.md
sed -i 's/zhenguo agent/songshu/g; s/zhenguo-立项大纲/songshu-立项大纲/g' \
  docs/development/songshu-立项大纲.md AGENTS.md CLAUDE.md

# AGENTS.md / CLAUDE.md 入口指针 + 本地路径
sed -i 's|/home/asfos/zhenguo|/home/asfos/songshu|g' AGENTS.md CLAUDE.md docs/Local-Setup.md docs/deploy.md
sed -i 's|~/.songshu/zhenguo|~/.songshu/songshu|g' AGENTS.md   # install 后的 runtime 副本目录
```

**Step 4c.2 — 文档同步**:

```bash
# README / deploy / Local-Setup / installation
rg -l 'zhenguo' docs/ --glob '!docs/development/phase-*' --glob '!docs/development/songshu-立项大纲.md' \
  | xargs -r sed -i 's/zhenguo/songshu/g'
# !! 危险:全词替换可能误伤 docs 里残留的主品牌引用,sed 后必须复跑 §5.1 grep
# 谨慎做法:对每个文件单独审核 diff(用 git add -p)

sed -i 's/zhenguo/songshu/g' README.md README.zh-CN.md
# 同样要 review,确保 ZhenGuo.ai / 榛果 / 由 ZhenGuo.ai 等保留
```

**Step 4c.3 — 前端**:

```bash
# npm scope @zhenguo/ui → @songshu/ui
rg -l '@zhenguo/ui' web/ | xargs -r sed -i 's|@zhenguo/ui|@songshu/ui|g'
# Vite alias / tsconfig path 同步
sed -i 's|@zhenguo/ui|@songshu/ui|g' web/vite.config.ts web/tsconfig.app.json

# i18n / theme storage keys
sed -i 's/"zhenguo-locale"/"songshu-locale"/g' web/src/i18n/context.tsx
sed -i 's/"zhenguo-dashboard-theme"/"songshu-dashboard-theme"/g; s/"zhenguo-theme-custom-css"/"songshu-theme-custom-css"/g' web/src/themes/context.tsx

# UI class / ID names
rg -l 'zhenguo-(chat-xterm-host\|sidebar-plugin-nav-heading\|config\.json)' web/src \
  | xargs -r sed -i \
    -e 's/zhenguo-chat-xterm-host/songshu-chat-xterm-host/g' \
    -e 's/zhenguo-sidebar-plugin-nav-heading/songshu-sidebar-plugin-nav-heading/g' \
    -e 's/zhenguo-config\.json/songshu-config.json/g'

# i18n 文本 / 注释
sed -i 's/zhenguo/songshu/g' web/src/i18n/types.ts web/src/i18n/context.tsx
# 危险:同样必须 review,主品牌引用保留
```

**Step 4c.4 — GitHub URL(39 处)**:

```bash
rg -l 'github\.com/asfovan/zhenguo' \
  --glob '!docs/development/phase-*' \
  --glob '!CHANGELOG.md' \
  | xargs -r sed -i 's|github\.com/asfovan/zhenguo|github.com/asfovan/songshu|g'

# verify
rg 'github\.com/asfovan/zhenguo' --glob '!docs/development/phase-*' --glob '!CHANGELOG.md' | wc -l   # 期望 0
```

**Step 4c.5 — install.sh / install.ps1 长尾**:

```bash
# scripts/install.sh + install.ps1 残留(S1 漏改 + S2 漏改 + S4 长尾)
rg -n 'zhenguo' scripts/install.sh scripts/install.ps1 scripts/install.cmd 2>/dev/null
# 单独人工 review,把所有非 S4 边界的 zhenguo 翻完
```

**Step 4c.6 — verify + commit**:

```bash
# §5.1 outline acceptance grep(全系列 S 收官)
rg -i 'zhenguo' \
  --glob '!.git' --glob '!.venv' --glob '!node_modules' \
  --glob '!__pycache__' --glob '!*.egg-info' --glob '!build' --glob '!dist' \
  --glob '!*web_dist*' --glob '!*tui_dist*' \
  --glob '!CHANGELOG.md' \
  --glob '!docs/development/phase-h*' \
  --glob '!docs/development/phase-z*' \
  --glob '!docs/development/phase-s*' \
  --glob '!docs/development/songshu-立项大纲.md' \
  | rg -v 'ZhenGuo\.ai|ZhenGuoAI|ZhenGuo[A-Z]|榛果|由\s*ZhenGuo|Powered\s+by\s+ZhenGuo|zhenguoFE|zhenguoDoc|zhenguoapi|zhenguolawyer'
# 期望:0(白名单和 phase 文档已 exclude)

git add -A
git commit -m "docs(s4c): rename docs, frontend, repo URLs, local paths → songshu (final S series cleanup)"
```

---

## 5. Verification

### 5.0 Pre-run 环境清扫(沿用 S3 §5.0)

```bash
if find /tmp -maxdepth 1 -name .git -type d -empty -print | grep -q .; then rmdir /tmp/.git; fi
find . -name __pycache__ -type d -prune -exec rm -rf {} + 2>/dev/null
find . -name '*.pyc' -delete 2>/dev/null
rm -rf zhenguo.egg-info songshu.egg-info build dist *.egg-info
uv sync --reinstall
```

### 5.1 Static grep(必须全 0)

```bash
# A. 全仓 zhenguo(outline §5.1 acceptance grep,本期收尾应整体为 0)
rg -i 'zhenguo' \
  --glob '!.git' --glob '!.venv' --glob '!node_modules' \
  --glob '!__pycache__' --glob '!*.egg-info' --glob '!build' --glob '!dist' \
  --glob '!*web_dist*' --glob '!*tui_dist*' \
  --glob '!CHANGELOG.md' \
  --glob '!docs/development/phase-h*' \
  --glob '!docs/development/phase-z*' \
  --glob '!docs/development/phase-s*' \
  --glob '!docs/development/songshu-立项大纲.md' \
  | rg -v 'ZhenGuo\.ai|ZhenGuoAI|ZhenGuo[A-Z]|榛果|由\s*ZhenGuo|Powered\s+by\s+ZhenGuo|zhenguoFE|zhenguoDoc|zhenguoapi|zhenguolawyer' \
  | wc -l
# 期望:0

# B. 旧 zhenguo-立项大纲.md 不存在
[ -f docs/development/zhenguo-立项大纲.md ] && echo FAIL || echo OK
[ -f docs/development/songshu-立项大纲.md ] && echo OK || echo FAIL

# C. 旧 skill / plugin / template / homebrew 不存在
[ -d skills/autonomous-ai-agents/zhenguo-agent ] && echo FAIL || echo OK
[ -d plugins/model-providers/zhenguo-api ] && echo FAIL || echo OK
[ -f deploy/zhenguo-gateway.service.template ] && echo FAIL || echo OK
[ -f packaging/homebrew/zhenguo.rb ] && echo FAIL || echo OK
```

### 5.2 Smoke

```bash
# 1. 包导入 + console scripts
uv run python -c "import songshu_cli; import songshu_constants; print('ok')"
uv run songshu --version
uv run songshu-agent --help
uv run songshu-acp --help

# 2. always-on 技能能找到
uv run python -c "from agent.skill_utils import ALWAYS_ON_SKILLS; assert 'songshu-agent' in ALWAYS_ON_SKILLS"

# 3. dashboard daemon 起停 + /api/songshu/update route 注册
(cd web && npm run build)
SONGSHU_HOME=/tmp/songshu-s4-smoke uv run songshu dashboard --no-browser --port 0 &
DPID=$!
sleep 5
# 验证 route 改了(curl /api/songshu/update,应该返回 401 require_token)
# 然后 kill
kill $DPID

# 4. compileall
uv run python -m compileall -q songshu_constants.py songshu_cli agent tools gateway plugins cron acp_adapter

# 5. install.sh syntax
bash -n scripts/install.sh

# 6. Web build(@songshu/ui 应该 resolve 成功)
(cd web && npm install && npm run build)

# 7. Homebrew formula syntax
ruby -wc packaging/homebrew/songshu.rb || echo "ruby not installed, skip"
```

### 5.3 两步 Pytest

**Step A — 基线**:S3 验收 targeted + smoke 全过,可复用 `pytest-s3-stepB.log` 作为 K_base(若 Codex 重跑 S2/S3 已知失败集合空集仍 valid)。

**Step B1 — Targeted 子集**(S4 高危区):

```bash
# 4a — kernel skill
uv run --all-extras pytest tests/skills -x -q 2>&1 | tail -10

# 4b — registry keys / wire / internal names
uv run --all-extras pytest tests/songshu_cli/test_codex_runtime_plugin_migration.py \
                                tests/songshu_cli/test_web_server.py \
                                tests/songshu_cli/test_relaunch.py \
                                tests/songshu_cli/test_completion.py \
                                tests/songshu_cli/test_debug.py \
                                tests/songshu_cli/test_dashboard_token.py \
                                tests/gateway \
                                tests/tools/test_delegate_composite_toolsets.py \
                                tests/plugins/model_providers/test_songshu_api_profile.py \
                                tests/agent/transports/test_songshu_tools_mcp_server.py \
                                -x --maxfail=10 -q 2>&1 | tail -15

# 4c — docs / frontend (Python 侧基本无)
# 主要靠 web build pass 验证
```

**Step B2 — 全量**(沿用 S2/S3 三联监控):

```bash
uv run --all-extras pytest --maxfail=0 -q -p no:cacheprovider > docs/benchmarks/pytest-s4-stepB.log 2>&1 &
PID=$!
# 三联监控
tail -n 20 docs/benchmarks/pytest-s4-stepB.log
stat -c '%s %y' docs/benchmarks/pytest-s4-stepB.log
ps -p $PID
wait $PID
grep -E '^(FAILED|ERROR|passed|failed|skipped)' docs/benchmarks/pytest-s4-stepB.log | tail -5
```

**Delta**:期望 K_after \ K_base = ∅(K_base = S3 终态空集)。

---

## 6. Risk + Mitigation

| 风险 | 缓解 |
|---|---|
| Wide-sweep sed 误伤主品牌(ZhenGuo.ai / 榛果) | sed 后立刻跑 §5.1 acceptance grep,任何主品牌字符串被翻必须 revert |
| 全量 sed 把 phase-* / outline 文档自指翻掉 | 所有 sed 命令带 `--glob '!docs/development/phase-*'` `--glob '!*songshu-rebrand-outline*'` `--glob '!*zhenguo-立项大纲*'` 排除 |
| Registry keys 改完老 config 加载失败 | **预期**(用户决议:无 migration)。在 BREAKING 公告里说明 |
| @zhenguo/ui npm scope 改完 web build 挂 | Vite alias + tsconfig path 必须同步;若有 `node_modules/@zhenguo/ui/` 软链,需 `rm -rf node_modules && npm install` 重建 |
| `/api/zhenguo/update` 改完前端 fetch 仍指旧路径 | 全仓 sed 覆盖前端代码,加上 web build 作为 gate |
| Wire identifier `"zhenguo_home"` JSON 字段改完前端拿不到 | 前端代码同步 sed(`web/src/` 内对 `zhenguo_home` 的引用) |
| Homebrew formula Ruby class 名改完 brew install 挂 | Ruby class 名必须与文件名匹配;`ruby -wc packaging/homebrew/songshu.rb` 验证语法 |
| 文档里 `/home/asfos/zhenguo` 翻 `/home/asfos/songshu` 但用户本地还没 mv | 文档是示例路径,用户读时会自行替换为自己的本地路径;在 §11 给明确 mv 指令 |
| 3 个 commit 内某个 commit 单独不可编译 | S4 容许非严格单 commit,但每个 commit 内部应自洽(S4a 完了能 import,S4b 完了能起 dashboard,S4c 完了 web build pass) |

---

## 7. Test Plan

见 §5.3。

---

## 8. Commit / Merge Notes

### 8.1 三个 commit 各自 message 模板

```
feat(s4a): rename always-on kernel skill zhenguo-agent → songshu-agent + 3 anchors

- skills/autonomous-ai-agents/zhenguo-agent/ → songshu-agent/
- skills/software-development/{zhenguo-agent-skill-authoring,debugging-zhenguo-tui-commands}/ → songshu-*
- skills/productivity/google-workspace/scripts/_zhenguo_home.py → _songshu_home.py
- agent/skill_utils.py L28: ALWAYS_ON_SKILLS frozenset
- agent/prompt_builder.py L148, L1215: skill_view 字符串
- agent/copilot_acp_client.py L524: ACP identity
- gateway/run.py L1379, L1382, L6752: _find_skill + /skill ref
```

```
refactor(s4b): rename registry keys + wire identifiers + internal Python names → songshu (BREAKING)

- 20 个 zhenguo-* registry/toolset/plugin keys → songshu-*
- songshu_cli/web_server.py wire identifiers:_spawn_zhenguo_action /
  update_zhenguo / /api/zhenguo/update / "zhenguo_home" /
  "zhenguo-dashboard/1.0" User-Agent
- gateway/run.py + pairing.py 内部识别符
- songshu_constants.py / songshu_logging.py / songshu_cli/models.py
  内部函数 / 参数 / 私有属性
- plugins/model-providers/zhenguo-api/ → songshu-api/
- deploy/zhenguo-{gateway,dashboard}.service.template → songshu-*
- packaging/homebrew/zhenguo.rb → songshu.rb(Ruby class 重命名)
- BREAKING:老 ~/.songshu/songshu_config.yaml 里残留 zhenguo-* 键
  作为 unknown key 报错。本项目在测试期,无 in-memory migration。
```

```
docs(s4c): rename docs, frontend, repo URLs, local paths → songshu (final S series cleanup)

- docs/development/zhenguo-立项大纲.md → songshu-立项大纲.md
- AGENTS.md / CLAUDE.md 入口指针更新
- README* / docs/deploy.md / docs/Local-Setup.md 同步
- web/ npm scope @zhenguo/ui → @songshu/ui(31 files)
- web/src/i18n / themes / pages localStorage keys + ARIA IDs
- 39 处 github.com/asfovan/zhenguo → asfovan/songshu
- 文档里写死的本地路径 /home/asfos/zhenguo → /home/asfos/songshu
  (配合用户本地 mv ~/zhenguo ~/songshu,见 outline §11)

S 系列收官:outline §5.1 acceptance grep 输出 = 0。
```

### 8.2 Merge

```bash
git checkout main
git merge --no-ff codex/phase-s4-cleanup -m "merge: phase s4 final cleanup → S series complete"
git branch -d codex/phase-s4-cleanup
```

---

## 9. 给 Codex 的备注

1. **不要用 `sed -i 's/zhenguo/songshu/g'`** 不带 glob 排除 — 会一把翻掉 phase notes / outline / CHANGELOG / git 历史叙事,产生伪阳性。每个 sed 命令必须带 `--glob '!docs/development/phase-*'` `--glob '!CHANGELOG.md'`。
2. **主品牌字符串绝对不能翻**。任何 sed 后立刻跑 outline §5.1 acceptance grep 反向验证白名单(`ZhenGuo.ai` / `榛果` 等仍在)。
3. **3 个 commit 自洽性**:S4a 完了 `from agent.skill_utils import ALWAYS_ON_SKILLS; "songshu-agent" in ALWAYS_ON_SKILLS` 应为 True;S4b 完了 dashboard daemon 能起、registry key 加载老配置应失败(BREAKING);S4c 完了 web build pass。
4. **web build 是独立 gate**(S2 实测教训):S4c 完了必跑 `(cd web && rm -rf node_modules && npm install && npm run build)`,确保 @songshu/ui resolve 成功。
5. **三联监控 + 末尾噪声**(S2 实测固化):全量 pytest 末尾 96-99% 可能慢,看 `tail/stat/ps`,只看 exit code 和 summary 行。
6. **/tmp/.git 污染**(S2 实测):pre-flight 清扫。
7. **Homebrew formula Ruby class 名必须 PascalCase**:文件名 `songshu.rb` ↔ class `Songshu`(不是 `songshu` 也不是 `Songshu`);ruby 大小写敏感,改错会 `brew install` 挂。
8. **`/home/asfos/zhenguo` → `/home/asfos/songshu`** 这一 sed 只动**文档**(AGENTS.md/CLAUDE.md/docs/Local-Setup.md),不动任何代码。代码层面没有 hardcode 这个路径。
9. **GH repo rename 用户手动做**,Codex 不要试图运行 `gh repo rename`。phase-s4-notes.md 里写明这一步用户去做,Codex 只负责改代码里的 URL。
10. **测试 `compdef zhenguo` 这种** completion 类断言,要确认实现侧(可能在 zsh completion 模板里)也翻了 — sed 应该覆盖,但 review 一下。
11. **`tests/tools/test_delegate_composite_toolsets.py:14` `_expand_parent_toolsets({"zhenguo-cli"})`** — 这条会在 §4b.1 registry key 全仓 sed 时被命中翻成 `{"songshu-cli"}`,自动同步。
12. **测试日志 `*.log` 默认 .gitignore**:notes 里贴关键 summary 行。

---

## 10. Acceptance 责任划分

| 步骤 | 谁 |
|---|---|
| §5.0 pre-flight | Codex |
| Commit S4a / S4b / S4c | Codex(单独 commit,每个 commit 自洽) |
| §5.1 grep 全 0 验收 | Codex(写 notes)+ Claude(独立复跑) |
| §5.2 smoke | Codex 一遍,Claude 复跑(dashboard + agent run 端到端) |
| §5.3 Step B1 targeted | Codex |
| §5.3 Step B2 全量 | Codex(+三联监控) |
| Merge 决定 | 用户 |
| GH repo rename | **用户手动** |
| 本地 `mv ~/zhenguo ~/songshu` | **用户手动**(S4 merge + GH rename 后) |
| Fresh install 端到端 | 用户(用 README 新指令验证) |

---

## 11. 用户侧 post-S4 操作清单

S4 merge 后,用户按这个顺序做:

### 11.1 GitHub repo rename

1. 浏览器打开 `https://github.com/asfovan/zhenguo/settings`
2. 滚动到 **Repository name**,改成 `songshu`,点 **Rename**
3. GitHub 自动保留旧 URL 301(`asfovan/zhenguo` HTTP 请求会跳转到 `asfovan/songshu`)
4. 验证:`gh repo view asfovan/songshu` 能拉到信息

### 11.2 本地 clone 改名

```bash
cd ~
mv zhenguo songshu        # 本地目录改名
cd songshu
git remote set-url origin git@github.com:asfovan/songshu.git
git remote -v             # 确认 origin 指向新 URL
git fetch                 # 验证能拉到 main
```

> 不做 `git remote set-url` 也能工作(GitHub 301),但显式更干净。

### 11.3 本地 venv / install 重置

```bash
# 在新路径 ~/songshu 下
rm -rf .venv
uv sync --all-extras
# console scripts 应该指向 songshu_cli.main:main
which songshu             # 期望 ~/songshu/.venv/bin/songshu
uv run songshu --version
```

### 11.4 老 ~/.songshu/ 清理(BREAKING)

```bash
# 老配置里残留 zhenguo-* keys 已不被识别,直接清:
rm -rf ~/.songshu
# 重新跑 setup
uv run songshu setup
```

### 11.5 Homebrew(若之前装过)

```bash
# 旧 cask 卸载
brew uninstall --cask zhenguo 2>/dev/null || true
# 新 formula 装上(假设 tap 已配置)
brew install --cask songshu
```

### 11.6 端到端验证

```bash
uv run songshu --version
uv run songshu dashboard --no-browser &
# 浏览器打开 http://localhost:8888(或 dashboard 起的端口),确认:
# - LLM Providers 卡片显示 SONGSHU_AGENT_API_KEY
# - URL 路径里 /api/songshu/update 工作
# - localStorage key songshu-locale / songshu-dashboard-theme 写入
# - 没有 404/500 之类错误
uv run songshu-agent  # 起一个 run,Claude / GPT 经 songshu-api 网关
```
