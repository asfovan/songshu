# Phase S4 Notes — Final cleanup (skills + registry + wire + docs)

Date: 2026-05-21
Branch: `codex/phase-s4-cleanup`
Base commit: `52dc828be` (S4 plan)

---

## 1. Scope recap

按 `phase-s4-plan.md` 收尾 `zhenguo` → `songshu` 重命名,分三个 commit:

- **S4a** (`25c286961`) — Always-on 内核技能 + 3 锚点
  - `skills/autonomous-ai-agents/zhenguo-agent/` → `songshu-agent/`
  - `skills/software-development/zhenguo-agent-skill-authoring/` → `songshu-agent-skill-authoring/`
  - `skills/software-development/debugging-zhenguo-tui-commands/` → `debugging-songshu-tui-commands/`
  - `skills/productivity/google-workspace/scripts/_zhenguo_home.py` → `_songshu_home.py`(含 4 个调用方更新)
  - `agent/skill_utils.py:28`、`agent/prompt_builder.py:148,1215`、`agent/copilot_acp_client.py:524` 三个锚点全部翻 `songshu-agent`
- **S4b** (`f16253e88`) — 注册表键 + wire 标识符 + Python 内部命名(**BREAKING**)
  - 26 个 `zhenguo-*` 注册表/工具集/插件键(完整清单见 `phase-s0-notes.md` §2.3)
  - `gateway/run.py` 的 `_resolve_zhenguo_bin` / `zhenguo_cmd` / `zhenguo_bin` 内部函数 / 变量
  - `songshu_constants.py` 的 `get_default_zhenguo_root` / `get_zhenguo_dir` / `_zhenguo_ipv4_patched`
  - `songshu_logging.py` 的 `_zhenguo_session_injector` / `_zhenguo_verbose` / `zhenguo_home` 参数
  - `songshu_cli/web_server.py` 的 `/api/zhenguo/update` 路由、`"zhenguo_home"` JSON 字段、`_spawn_zhenguo_action`、`"zhenguo-dashboard/1.0"` User-Agent
  - `songshu_cli/models.py` 的 `zhenguo_api_model_api_mode`
  - `plugins/model-providers/zhenguo-api/` → `songshu-api/`
  - `deploy/zhenguo-{gateway,dashboard}.service.template` → `songshu-{...}`
  - `packaging/homebrew/zhenguo.rb` → `songshu.rb`
  - `pyproject.toml` extras `songshu[...]`、所有 backend 测试同步
  - **不写 in-memory config migration**:用户决议(2026-05-21 当前在测试阶段,旧 `~/.songshu` 老配置不复用,新装从零开始)
- **S4c** — 文档 + 前端 + URL + 本地路径示例 + 本 notes 文件
  - `docs/development/zhenguo-立项大纲.md` → `songshu-立项大纲.md`(整文件改名 + 内文 songshu 字样翻新)
  - `AGENTS.md` / `CLAUDE.md` / `README.md` / `README.zh-CN.md` / `BENCHMARKS.md`
  - `docs/deploy.md` / `docs/Local-Setup.md` / `docs/benchmarks/latency-z5*.md`
  - `web/` 全量(`@zhenguo/ui` → `@songshu/ui` npm scope、i18n / themes localStorage keys、ARIA IDs、`__ZHENGUO_*__` JS dunder globals)
  - `ui-tui/src/components/branding.tsx`
  - `scripts/install.{sh,ps1,cmd}` / `acp_adapter/bootstrap/bootstrap_browser_tools.{sh,ps1}`
  - `flake.nix`、`constraints-termux.txt`、`deploy/README.md`、`packaging/homebrew/README.md`
  - 文档示例路径 `/home/asfos/zhenguo` → `/home/asfos/songshu`
  - 39 处 `github.com/asfovan/zhenguo` → `asfovan/songshu`(GH repo rename 由用户在 S4 完工后手动执行,见 §5 用户清单)
  - 其余 `skills/*/SKILL.md`(149 个文件)的文档级 `zhenguo` 字样统一翻 `songshu`

---

## 2. Validation

### 2.1 Static grep(残留)

```bash
rg -i 'zhenguo' \
  --glob '!.git' --glob '!.venv' --glob '!node_modules' \
  --glob '!__pycache__' --glob '!*.egg-info' --glob '!build' --glob '!dist' \
  --glob '!CHANGELOG.md' \
  --glob '!docs/development/phase-h*' \
  --glob '!docs/development/phase-z*' \
  --glob '!docs/development/phase-s*' \
  --glob '!docs/development/songshu-rebrand-outline.md' \
  --glob '!docs/development/songshu-立项大纲.md' \
  | rg -v 'ZhenGuo\.ai|ZhenGuoAI|ZhenGuo[A-Z]|榛果|由\s*ZhenGuo|Powered\s+by\s+ZhenGuo|__KEEP_ZHENGUO_FE__|__KEEP_ZHENGUO_DOC__|__KEEP_ZHENGUO_API__|__KEEP_ZHENGUO_LAWYER__'
# → 0
```

S 系列全量收尾达成。剩余允许保留的 `zhenguo` 字样:

- `phase-h*-{plan,notes}.md` / `phase-z*-{plan,notes}.md` / `phase-s*-{plan,notes}.md` 历史阶段文档(只读)
- `songshu-rebrand-outline.md` / `songshu-立项大纲.md`(项目大纲自指,可读性需要)
- 白名单主品牌字符串(`ZhenGuo.ai` / `榛果` / `Powered by ZhenGuo`)

### 2.2 Smoke

- `uv run python -c "import songshu_cli; import songshu_constants; import songshu_logging; import songshu_state; import songshu_bootstrap; import songshu_time"` → 全部 OK
- 3 锚点位置核对:`agent/skill_utils.py:28` `ALWAYS_ON_SKILLS = frozenset({"songshu-agent"})`、`agent/prompt_builder.py:148/1215` skill_view 字符串、`agent/copilot_acp_client.py:524` ACP `clientInfo.name`
- 26 个 `songshu-*` 注册表键全部到位(`rg -o '"songshu-[a-z-]+"'` 一一核对)
- `@songshu/ui` npm scope 切换完毕,`@zhenguo/ui` 0 残留
- `__ZHENGUO_*__` 0 残留(白名单外)
- `deploy/songshu-{gateway,dashboard}.service.template`、`packaging/homebrew/songshu.rb`、`plugins/model-providers/songshu-api/` 三处文件级重命名生效

### 2.3 Targeted pytest

```text
uv run --all-extras pytest \
  tests/songshu_cli/test_dashboard_token.py \
  tests/songshu_cli/test_dashboard_service.py \
  tests/test_songshu_constants.py \
  tests/test_songshu_logging.py \
  tests/agent/test_skill_utils.py \
  -q
→ 98 passed in 1.93s
```

包含:
- dashboard token 写盘 + ENV 覆盖 + `__SONGSHU_SESSION_TOKEN__` 注入
- service mode token 校验(401 / cookie set)
- 3 个 always-on 锚点

### 2.4 Full pytest

```text
uv run --all-extras pytest --maxfail=0 -q -p no:cacheprovider
→ 18924 passed, 94 skipped, 209 warnings in 1480.07s (0:24:40)
pytest exit code: 0
K_after \ K_base = ∅
```

对账 S3 step B(`phase-s3-notes.md` §2.4):S3 = 18859 passed / 159 skipped。S4 step B 多出 65 个 passed、少了 65 个 skipped(本机环境差异,不在 rebrand 影响范围)。无新失败。

完整日志:`docs/benchmarks/pytest-s4-stepB.log`(`.gitignore` 排除)。

### 2.5 S4 边界核对(对应 phase-s3-notes.md §2.1 的反向)

```text
zhenguo-agent py strings: 0
zhenguo registry keys:    0
@zhenguo/ui:              0
skill dir:                0 (only songshu-agent)
homebrew formula:         0 (only songshu.rb)
provider dir:             0 (only songshu-api)
```

---

## 3. Fixes made during validation

无。Codex 提交的工作树残留 grep 直接 = 0,3 锚点 / 26 registry key / wire identifiers / pyproject extras / 服务模板 / homebrew / 前端 npm scope / dunder globals 全部命中,无需 Claude fixup。

---

## 4. 提交结构

- `25c286961 refactor(s4a): rename always-on kernel skill + 3 anchors + google-workspace _songshu_home`(13 文件,91+/91-)
- `f16253e88 feat(s4b): rename songshu-* registry keys + wire identifiers + Python internals (BREAKING)`(180 文件,1027+/1026-)
- 本 commit (`s4c`):文档 + 前端 + URLs + 本地路径 + 本 notes 文件

Codex 最初把 423 文件改动留在工作树未提交,Claude 在验收阶段按 plan 切成上述 3 commit 并补 notes。

---

## 5. 用户侧 post-S4 操作清单

按 `phase-s4-plan.md` §11 走完 S 系列收尾(代码侧 S4 已完工,以下步骤由用户在 GH 控制台 + 本机操作):

1. GH UI 重命名仓库:`asfovan/zhenguo` → `asfovan/songshu`(GH 自动 301 旧 URL)
2. 本机迁移工作目录:`mv ~/zhenguo ~/songshu` + `cd ~/songshu && git remote set-url origin git@github.com:asfovan/songshu.git`
3. 重建虚拟环境:`rm -rf .venv && uv sync --all-extras`
4. **BREAKING** — 清理旧 HOME 重新 setup:`rm -rf ~/.songshu && uv run songshu setup`
5. Homebrew 切换:`brew uninstall --cask zhenguo && brew install --cask songshu`(若装过)
6. E2E 验收:`songshu --version` / `songshu dashboard` 起 / `songshu-agent` 跑一个 run / dashboard 端 LLM Providers 卡片确认 `SONGSHU_AGENT_API_KEY` 显示

任一步出错回 main commit 时序定位 → 单 commit revert(`git revert -m1 <merge-commit>`)。
