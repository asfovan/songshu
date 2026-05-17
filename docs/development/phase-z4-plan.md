# Phase Z4 — Skills system-prompt 默认 opt-in 反转(Step B only)

状态:已完成(2026-05-17),验收记录见 `docs/development/phase-z4-notes.md`。

立项日:2026-05-17
前置:Phase Z0 / Z1 / Z1.5 / Z2 / Z3 已完成。
项目状态:**zhenguo 为全新开发**,无线上老用户、无历史 `~/.zhenguo/config.yaml` 数据需要兼容。

**目标**:把"未启用的 skill 不拼进 system prompt"做成**默认行为**(当前是 opt-out:`skills.disabled`
黑名单;Z4 反转为 opt-in:`skills.enabled` 白名单),让 system prompt token 显著下降、首
token 延迟可观察改善(为 Z5 做铺垫)。

**不做**:磁盘上 `skills/` 的物理减法。85 个 skill 全部保留在仓库内,仅通过 `skills.enabled`
白名单控制是否拼进 prompt。

---

## 1. 设计前提

### 1.1 当前现状(2026-05-17 实测)

- `skills/` 目录:25 个分类(`skills/<category>/`),85 个具体 skill
- 装载入口:`agent/prompt_builder.py::build_skills_system_prompt`(L987-L1218),从
  `run_agent.py` 调用
- 装载粒度:**每个 skill 只拼 "name + description" 一行索引**(L1164-L1206 的
  `index_lines`),完整 SKILL.md 内容不进 prompt
- 完整内容按需加载:`tools/skills_tool.py::skill_view`(L850),agent 主动 tool 调用时才读
- 当前过滤逻辑(L1020 / L1052 / L1077 / L1132):`if name in disabled: continue` —— **黑名单语义**
- 黑名单来源:`~/.zhenguo/config.yaml` 的 `skills.disabled: [...]`,通过
  `agent/skill_utils.py::get_disabled_skill_names`(L121)读取;
  `skills.platform_disabled.<platform>: [...]` 按 platform 覆盖
- `DEFAULT_CONFIG["skills"]`(`zhenguo_cli/config.py` L1074-L1101)**当前没有** `disabled` 或
  `enabled` 字段
- 缓存:
  1. 进程内 LRU `_SKILLS_PROMPT_CACHE`(`prompt_builder.py` L832-L834,最多 8 份;cache key
     含 `tuple(sorted(disabled))`,L1021-L1028)
  2. 磁盘 snapshot `~/.zhenguo/.skills_prompt_snapshot.json`(L838,
     `_SKILLS_SNAPSHOT_VERSION = 1` L835,按 mtime/size manifest 校验;**只缓存原始 skill 元
     数据,不缓存过滤结果**——过滤在 load 后执行)

### 1.2 设计要点

- **opt-in 默认**:`skills.enabled` 是白名单。`DEFAULT_CONFIG` 设 `"enabled": []` → 新用户首次
  启动 prompt 中 skill 索引段为空(只剩 always-on 兜底)
- **Always-on 白名单**:硬编码 `ALWAYS_ON_SKILLS = frozenset({"hermes-agent"})`,
  即使 `skills.enabled` 不含它、或被写进 `skills.disabled` 也强制拼接。理由:
  `hermes-agent` skill 定义 agent 自身行为模式,关掉会导致 self-perception 漂移
- **`skills.disabled` 字段保留作 platform-level deny override**:`platform_disabled.<X>: [...]`
  在某 platform 下硬禁某 skill,优先级 > enabled 白名单(但 < ALWAYS_ON);全局
  `skills.disabled: [...]` 字段不在 DEFAULT_CONFIG 中,仅作老逻辑兜底入口存在
- **Cache key**:include `tuple(sorted(enabled))` 替代 `tuple(sorted(disabled))`,确保 enabled
  集合变化时缓存自动重建;磁盘 snapshot 版本 `_SKILLS_SNAPSHOT_VERSION` **不 bump**(snapshot
  存原始元数据,过滤独立于 snapshot)

### 1.3 不在 Z4 范围

- 磁盘上 `skills/` 的物理减法(原 Step A)——**已取消**,85 个 skill 全部保留
- skill 工具本身(`skill_view` / `skill_manage` / `skill_run` / curator)主体逻辑不动;
  `skill_view` 仅追加 `not_in_enabled_set: true` warning 字段
- 外部 skill dir(`skills.external_dirs`)不动,仍按现有逻辑扫描
- 老用户配置迁移(`_config_version` 升级、migration 块、grandfathering)——**无需,zhenguo
  全新开发**
- prompt 模板预编译(大纲 §10 Phase Z5)与 Z4 关联但不重叠,本 Phase 不做

---

## 2. 改动清单

### 2.1 代码改动

| 文件 | 改动 | 关键行号(当前 HEAD) |
|---|---|---|
| `agent/skill_utils.py` | 新增模块常量 `ALWAYS_ON_SKILLS = frozenset({"hermes-agent"})`;新增 `get_enabled_skill_names(platform=None) -> Set[str]`(读 `skills.enabled`,支持 `platform_enabled.<platform>` 覆盖,与现有 `get_disabled_skill_names` 同款 platform 解析);新增 `resolve_skill_visibility(frontmatter_name, skill_name, *, enabled_set, disabled_set) -> bool`(顺序:① ALWAYS_ON → True;② disabled(平台 override) → False;③ enabled → True;④ 默认 False);保留 `get_disabled_skill_names` 作 platform-level deny override 兜底 | 新增在 L118-L168 附近;`discover_all_skill_config_vars`(L366)内部过滤同步切到 `resolve_skill_visibility` |
| `agent/prompt_builder.py::build_skills_system_prompt` | 把 4 处 `name in disabled` 检查(L1052、L1077、L1132 共 3 处的 `if frontmatter_name in disabled or skill_name in disabled: continue`)统一替换为 `if not resolve_skill_visibility(frontmatter_name, skill_name, enabled_set=enabled, disabled_set=disabled): continue`;cache key(L1021-L1028)新增 `tuple(sorted(enabled))`,可保留 `tuple(sorted(disabled))` | L987-L1218 主体 |
| `agent/prompt_builder.py` cross-reference 渲染 | 若 skill 索引引用的 `related_skills` 目标不在 enabled,渲染成 `<name> (not enabled)` 而非删除——保留 dead link 可见性。**若现有代码无 `related_skills` 渲染段,本条不实施**(grep 确认) | L1164-L1206 视情况增补 |
| `zhenguo_cli/config.py` `DEFAULT_CONFIG["skills"]` | 新增 `"enabled": []` 字段,并加注释说明 opt-in 语义("空列表 = 仅 always-on 内核 skill 进 prompt;用 `/skills` 页面或本字段勾选启用更多")。**不 bump `_config_version`**——纯字段新增由 `load_config` 的 deep-merge 自动填充,无需 migration | L1074-L1101 |
| `tools/skills_tool.py::_find_all_skills` | `disabled` 集合替换为 `resolve_skill_visibility` 过滤;新增可选参数 `include_not_enabled: bool = False`(仅 `--all` flag 用) | L550-L624 |
| `tools/skills_tool.py::skills_list` | 默认仅列 enabled;新增 `all: bool = False` 参数(对应 CLI `--all` flag)显示全部,payload 中标 `not_in_enabled_set` 字段 | L675-L740 |
| `tools/skills_tool.py::skill_view` | 不限制查看;若 `name` 不在 enabled 集合,返回 payload 末追加 `not_in_enabled_set: true` warning,**不改 `success: true`**。现有 `_is_skill_disabled` 硬拒(L1107-L1116)**保留**——它是 platform-level deny,不是用户的 enabled 白名单 | L850-L1120 |
| `zhenguo_cli/skills_hub.py::do_list` / 表格构造 | 状态列从 "enabled / disabled" 改为 "enabled / not-enabled";`enabled_only` 参数语义保留;CLI flag `--enabled-only` 改为默认行为,新增 `--all` 显示全部 | L762-L860 |
| `zhenguo_cli/banner.py::get_available_skills` 调用点 | "Available Skills" 段(L605-L622)拆为两行:`X/Y enabled` 概要 + 仅展示 enabled 的 skill;末尾加一行 dim 提示 `edit skills.enabled in ~/.zhenguo/config.yaml or visit /skills to enable more` | L96-L116(`get_available_skills`)+ L605-L622(渲染) |
| `web/src/pages/SkillsPage.tsx` | 复选框语义反转:勾选 = 写入 `skills.enabled`,取消 = 从 `skills.enabled` 移除;默认全部未勾选;`hermes-agent` 行复选框置灰 + tooltip "kernel skill, always on" | 现有 disabled 写回 API 改为 enabled |
| `web/src/i18n/zh.ts` / `en.ts` / `zh-hant.ts` | `skills.toggleHint` / `skills.disabledForCli` 等文案改写为 enabled 语义;新增 `skills.alwaysOnHint` | 三语言同步 |

**关键不变项**:
- `_SKILLS_SNAPSHOT_VERSION = 1` 不变(snapshot 文件结构未变,过滤独立于 snapshot)
- `skills.platform_disabled.<X>` 配置语义不变,仍作硬性 deny override
- `skill_view` 的 platform 检查与 `_is_skill_disabled` 硬拒逻辑不变
- `_config_version` 不变(仍 23,无 migration)

### 2.2 测试

| 文件 | 处理 |
|---|---|
| `tests/agent/test_skill_utils.py` | 新增 `test_get_enabled_skill_names_*`、`test_resolve_skill_visibility_always_on`、`test_resolve_skill_visibility_disabled_overrides_enabled`、`test_resolve_skill_visibility_default_false`;原有 `test_get_disabled_*` 保留(测兜底语义) |
| `tests/agent/test_skill_commands.py` / `test_skill_commands_reload.py` | 涉及"未配置 disabled → 全开"的 assertion 反转为"未配置 enabled → 仅 always-on" |
| `tests/tools/test_skills_tool.py` / `test_skills_hub.py` / `test_skills_sync.py` / `test_skill_manager_tool.py` | 默认列出全部的 assertion 改成"默认仅 enabled,加 `all=True` 列全部";`skill_view` 在 name 不在 enabled 时 assert payload 含 `not_in_enabled_set: true` 而非 `success: false` |
| `tests/zhenguo_cli/test_skills_hub.py` / `test_skills_subparser.py` / `test_skills_skip_confirm.py` / `test_skills_config.py` / `test_skills_install_flags.py` | fixture 中 `skills.disabled: [...]` 改为 `skills.enabled: [...]`;assertion 反转 |
| `tests/zhenguo_cli/test_startup_plugin_gating.py` | 新增 banner "X/Y enabled" 文案断言 |
| `tests/test_project_metadata.py` | **无需改**——skill 总数未变(仍 85) |

---

## 3. 执行顺序

1. **Step 1 — 后端核心反转**:改 `agent/skill_utils.py`(新增 ALWAYS_ON / 两个新函数)+
   `agent/prompt_builder.py`(替换 3 处 disabled 检查 + cache key 增加 enabled tuple)。本地跑:
   ```
   uv run python -c "from agent.prompt_builder import build_skills_system_prompt; s=build_skills_system_prompt(); print(len(s), s[:200])"
   ```
   预期:空 `skills.enabled` 配置下,prompt 仅含 `hermes-agent` 一条索引或为空字符串。
2. **Step 2 — config schema**:`zhenguo_cli/config.py::DEFAULT_CONFIG["skills"]` 新增
   `"enabled": []`。跑 `uv run python -c "from zhenguo_cli.config import DEFAULT_CONFIG; print(DEFAULT_CONFIG['skills'])"` 确认。
3. **Step 3 — CLI/工具表面**:`tools/skills_tool.py`(`_find_all_skills` / `skills_list` /
   `skill_view`)+ `zhenguo_cli/skills_hub.py`(`do_list`)+ `zhenguo_cli/banner.py`(L605-L622)。
4. **Step 4 — Web UI**:`web/src/pages/SkillsPage.tsx` 复选框语义反转 + i18n 三语言;
   `cd web && npm run build` 通过。
5. **Step 5 — 测试**(大纲 §3.5 两步法):
   - Step A 主 baseline:`uv run pytest tests -n auto --tb=line -p no:cacheprovider --ignore=tests/run_agent/test_provider_parity.py --ignore=tests/run_agent/test_real_interrupt_subagent.py --ignore=tests/run_agent/test_context_token_tracking.py --ignore=tests/run_agent/test_codex_app_server_integration.py`
   - Step B 慢文件:`uv run pytest -n auto --tb=line -p no:cacheprovider tests/run_agent/test_provider_parity.py tests/run_agent/test_real_interrupt_subagent.py tests/run_agent/test_context_token_tracking.py tests/run_agent/test_codex_app_server_integration.py`
   - 合并保存到 `docs/benchmarks/pytest-z4.log`,与 `pytest-z3.log` 对比净新增 failure = 0
6. **Step 6 — Token 对比 + 文档**:
   - 启动前(当前 HEAD)与启动后(应用 Z4 改动后)分别跑
     `ZHENGUO_DEBUG_PROMPT=1 uv run zhenguo --oneshot "ping"`,记录 system prompt token 数到
     `docs/benchmarks/prompt-token-z4.md`
   - 写 `docs/development/phase-z4-notes.md`(模板见 §4.5)
   - 大纲 §9 状态改"已完成"

**commit 拆分建议**(便于回滚):
- Commit 1:Step 1 + Step 2(后端 + config schema)
- Commit 2:Step 3 + Step 4 + Step 5 测试更新(CLI/Web/测试)
- Commit 3:Step 6 文档

---

## 4. 验收

### 4.1 静态检查

- `find skills -maxdepth 2 -mindepth 2 -type d ! -name __pycache__ | wc -l` ≈ **85**(确认未误删 skill)
- `grep -rn "skills\.disabled\b" agent/ zhenguo_cli/ tools/ web/src/ 2>&1 | grep -v "test_\|notes"` 命中应只剩 platform-level override 兜底(`get_disabled_skill_names`、`_is_skill_disabled` 等)
- `uv run python -c "from zhenguo_cli.config import DEFAULT_CONFIG; assert 'enabled' in DEFAULT_CONFIG['skills']"` 通过
- `uv run python -m compileall -q agent zhenguo_cli tools` 通过
- `cd web && npm run build` 通过

### 4.2 运行时

- `uv run zhenguo --version` 通过
- `uv run zhenguo doctor` 在 Skills 段输出 `X/Y enabled`(Y = 85,X = enabled 集合大小)
- 首次启动(无 `~/.zhenguo/config.yaml`):正常生成默认 config,`skills.enabled: []`,
  `build_skills_system_prompt` 仅含 always-on 内容
- **prompt token 对比(关键)**:
  ```
  ZHENGUO_DEBUG_PROMPT=1 uv run zhenguo --oneshot "ping"
  ```
  Z3 状态(本计划开工前)与 Z4 完成后各跑一次,在 `docs/benchmarks/prompt-token-z4.md` 记录前后
  system prompt token 数。**目标:下降 ≥ 80%**(空 enabled + always-on 仅 hermes-agent 一条
  索引;原计划 30% 目标基于 ≤22 白名单估算,Step B 单做空白名单可达 ≥ 95%,目标设 80% 留余地)

### 4.3 Web UI

- `cd web && npm run dev` 启动后访问 `127.0.0.1:9119/skills`:复选框默认全部未勾选,
  反映 `skills.enabled: []` 初始状态
- 勾选 → 后端 `PATCH /api/config` 写回 `skills.enabled: [<name>, ...]` → 刷新页面保留
- 取消勾选 → `skills.enabled` 中该项被移除
- `hermes-agent` 行复选框置灰 + tooltip 提示 "kernel skill, always on"
- `/plugins` 页面不受影响

### 4.4 pytest 对比

按大纲 §3.5 两步法,合并保存到 `docs/benchmarks/pytest-z4.log`,与 `pytest-z3.log` 对比:
**Z4 净新增 failure 应为 0**(白名单变更带来的 assertion 改动应同步更新到测试)。

### 4.5 文档同步

新建 `docs/development/phase-z4-notes.md`,登记:

- **Code Changes**:实际改动文件清单 + 关键 diff 摘要(不必贴全 diff,引用本计划 §2.1 即可)
- **Test Changes**:改动的测试文件清单
- **Verification**:grep 结果、compileall 结果、npm build 结果、pytest 两步结果、**prompt
  token 对比数字**(具体 N → M tokens、下降百分比)

大纲 §9(Phase Z4)状态从"计划"改写为"已完成(2026-05-XX),验收记录见
`docs/development/phase-z4-notes.md`"。

---

## 5. 风险与回滚

| 风险 | 兜底 |
|---|---|
| 旧 in-process LRU cache 与新 schema 不一致 | cache key 加入 `enabled` tuple,enabled 变化时自动 miss;磁盘 snapshot 文件结构未变,无需 invalidate |
| `hermes-agent` 被用户误关 → agent self-perception 漂移 | `resolve_skill_visibility` 硬编码 ALWAYS_ON_SKILLS 兜底,`skills.enabled` / `skills.disabled` 都关不掉;Web `/skills` 页面 UI 置灰 + tooltip 提示 |
| 用户白名单里漏了某个 skill,但其它 skill 的 `related_skills` cross-reference 字段指向它 | `prompt_builder` 渲染 cross-reference 段时,若目标不在 enabled,**渲染成 `<name> (not enabled)` 而不是删掉**;`skill_view(<漏的>)` 仍能查看(不在 enabled 仅返回 warning 字段) |
| 回滚需求 | 本 Phase **不动磁盘**,所有改动都是代码 + config schema 字段新增,纯 `git revert` 即可。建议拆 3 个 commit(§3 末尾),逐个 revert 粒度最小 |

---

## 6. 估时

- Step 1:0.5 天(skill_utils + prompt_builder + cache key)
- Step 2:0.1 天(config DEFAULT 新增字段)
- Step 3:0.5 天(CLI/工具表面:skills_tool / skills_hub / banner)
- Step 4:0.25 天(Web UI 复选框反转 + i18n 三语言 + npm build 通过)
- Step 5:0.25 天(测试反转 + 两步法 pytest)
- Step 6:0.25 天(token 对比 + 文档扫尾 + 大纲状态更新)

合计:**约 1.85 天**(原立项大纲 §9 估时 2 天,因取消 Step A 物理减法 + 取消老用户 migration,
小幅缩短)。
