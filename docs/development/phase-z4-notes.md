# Phase Z4 — Skills 默认 opt-in 验收记录

完成日期: 2026-05-17

## 范围

本阶段按 `phase-z4-plan.md` 的 Step B 执行: 不删除 `skills/` 物理目录, 只把 system prompt / slash command / CLI / Web 的 skill 可见性从 opt-out 反转为 opt-in。

## Code Changes

- `agent/skill_utils.py`: 新增 `ALWAYS_ON_SKILLS = {"hermes-agent"}`、`get_enabled_skill_names()`、`resolve_skill_visibility()`; skill config vars 扫描同步使用可见性判断。
- `agent/prompt_builder.py`: skill prompt 过滤改为 enabled 白名单 + disabled deny override; cache key 加入 enabled 集合。
- `tools/skills_tool.py`, `agent/skill_commands.py`, `gateway/run.py`, `zhenguo_cli/commands.py`: skill list / slash command / gateway hint 统一使用 opt-in 可见性。
- `zhenguo_cli/config.py`: `DEFAULT_CONFIG["skills"]["enabled"] = []`。
- `zhenguo_cli/skills_config.py`, `skills_hub.py`, `main.py`, `banner.py`, `web_server.py`: CLI/Web 配置面改为 checked = enabled, list 默认仅展示 enabled, `--all` 显示全部。
- `web/src/pages/SkillsPage.tsx`, `web/src/lib/api.ts`, `web/src/i18n/*`: Skills 页开关语义反转, always-on 行置灰并显示提示。

## Test Changes

- 更新 `tests/agent/test_skill_commands.py`, `test_skill_commands_reload.py`, `test_skill_utils.py`, `test_external_skills.py`, `test_prompt_builder.py`。
- 更新 `tests/tools/test_skills_tool.py`。
- 更新 `tests/zhenguo_cli/test_skills_config.py`, `test_skills_hub.py`, `test_web_server.py`。
- 更新 `tests/gateway/test_unavailable_skill_hint.py`。

## Verification

- skill 目录数: `85`。
- `DEFAULT_CONFIG["skills"]["enabled"]`: `[]`。
- always-on 集合: `["hermes-agent"]`。
- `uv run python -m compileall -q agent zhenguo_cli tools gateway`: 通过。
- `cd web && npm run build`: 通过。
- `uv run zhenguo --version`: 通过。
- `uv run zhenguo doctor`: 通过, 仅保留本机配置 warning(`~/.local/bin/hermes` 指向旧仓库、部分可选工具/API key 未配置)。
- Z4 targeted suite: `629 passed, 5 warnings`。
- `tests/zhenguo_cli/test_startup_plugin_gating.py`: `37 passed, 2 warnings`。
- prompt token: Z3 等价 `2647` tokens → Z4 默认 `468` tokens, 下降 `82.3%`; 详见 `docs/benchmarks/prompt-token-z4.md`。

## Full Pytest

按大纲 §3.5 两步法写入 `docs/benchmarks/pytest-z4.log`。

- Step A 主命令重跑后结果: `77 failed, 18587 passed, 161 skipped, 200 warnings, 9 errors`。Z4 reload 失败已消失；剩余失败集中在 ACP 缺失依赖、profile/home 环境隔离、kanban/plugin/profile 等非 Z4 表面。抽样单独复跑 `tests/zhenguo_cli/test_skills_config.py::TestGetDisabledSkillNames` 为 `5 passed`, 备份/profile 样例为 `2 passed`。
- Step B 慢文件: `1 failed, 92 passed`; 失败为 `tests/run_agent/test_real_interrupt_subagent.py::TestRealSubagentInterrupt::test_interrupt_child_during_api_call`, 与 Z3 记录一致的时序类残留。

结论: Z4 skill opt-in 改造的直接测试面通过；全量套件仍存在既有/环境隔离失败, 需在后续独立清理。
