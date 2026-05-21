# Phase S5 Notes — Rename songshu-api provider → fengniao

Date: 2026-05-21
Base commit: `c62002352` (fix: correct Fengniao branding + api.zhenguo.ai URL on songshu-api provider)
Plan commit: `11760665f` (docs(s5): plan rename songshu-api provider → fengniao)
Rename commit: `2bce7fcc4` (feat(s5): rename songshu-api provider → fengniao (BREAKING))

---

## 1. Scope recap

按 `phase-s5-plan.md` 单 commit 收尾。S1–S4 把 LLM 中转 provider 错按"agent 产品"语义翻成 `songshu-api`。正名:

- **主品牌(保留不动)**:`榛果 / ZhenGuo.ai`
- **LLM 中转子品牌**:`蜂鸟 / Fengniao` —— 本 phase 正名目标
- **carve-out**:`songshu-api-server`(松鼠自己的 OpenAI-compatible API server toolset)与本 phase 无关,**不动**

### 1.1 文案 + URL(基线 `c62002352`,非 breaking)

- `Songshu API (榛果)` → `Fengniao API (蜂鸟)` (display_name / description / docstring / plugin.yaml description / config.py wizard 文案)
- `https://api.songshu.ai` → `https://api.zhenguo.ai` (signup_url / base_url / 6 处 docstring/comment/test 引用)

### 1.2 工程标识符(本 commit `2bce7fcc4`,**BREAKING**)

| 维度 | 旧 | 新 |
|---|---|---|
| Provider id | `songshu-api` | `fengniao` |
| Aliases | `("songshu", "榛果")` | `("蜂鸟", "fengniao-api")` |
| Env var | `SONGSHU_AGENT_API_KEY` | `FENGNIAO_API_KEY` |
| 类名 | `SongshuApiProfile` | `FengniaoProfile` |
| 实例变量 | `songshu_api` | `fengniao` |
| 函数名 | `songshu_api_model_api_mode` | `fengniao_model_api_mode` |
| 插件目录 | `plugins/model-providers/songshu-api/` | `plugins/model-providers/fengniao/` |
| plugin.yaml `name:` | `songshu-api-provider` | `fengniao-provider` |
| 测试文件 | `test_songshu_api_profile.py` / `test_songshu_api_model_api_mode.py` | `test_fengniao_profile.py` / `test_fengniao_model_api_mode.py` |
| 测试类 | `TestSongshuApiProfile` / `TestSongshuApiModelApiMode` | `TestFengniaoProfile` / `TestFengniaoModelApiMode` |

**未写 in-memory config migration**:与 Z1 / H2 / S2 / S4 一致,沿用"硬切无回退"。`~/.songshu/songshu_config.yaml` 残留 `provider: songshu-api` / 环境变量 `SONGSHU_AGENT_API_KEY` 失效。

---

## 2. Validation

### 2.1 Acceptance gates(phase-s5-plan §5.1)

```bash
# A. 错标 0 残留
rg -n '"songshu-api"|songshu_api_model_api_mode|SONGSHU_AGENT_API_KEY|SongshuApiProfile' \
   --type-add 'src:*.{py,yaml,json,toml,sh,ts,tsx}' -tsrc \
   . | rg -v 'docs/development/phase-s[0-4]|songshu-rebrand-outline'
# → 0 ✓

# B. carve-out songshu-api-server 占位数
rg -n 'songshu-api-server' . --type-add 'src:*.{py,yaml,md}' -tsrc | wc -l
# → 26(基线 c62002352 同数,无误伤)✓

# C. 新标识符到位
rg -n '"fengniao"|fengniao_model_api_mode|FENGNIAO_API_KEY|FengniaoProfile' \
   --type-add 'src:*.{py,yaml,json,toml,sh}' -tsrc . | wc -l
# → 40 ✓

# D. 主品牌白名单仍在
rg -n 'ZhenGuo\.ai|榛果' . --type-add 'src:*.{py,yaml,md}' -tsrc | wc -l
# → 120 ✓

# E. plugin 目录改名
test -d plugins/model-providers/fengniao && test ! -e plugins/model-providers/songshu-api
# → ✓ ok
```

### 2.2 直接受影响测试(全 pass)

```bash
uv run pytest tests/plugins/model_providers/test_fengniao_profile.py \
              tests/songshu_cli/test_fengniao_model_api_mode.py \
              tests/songshu_cli/test_api_key_providers.py \
              tests/providers/test_plugin_discovery.py
# → 30 passed in 1.73s ✓
```

### 2.3 全量回归(`uv run pytest -x -q`)

```
1 failed, 13581 passed, 42 skipped, 208 warnings in 1482.74s (0:24:42)
```

**唯一 fail**:

```
tests/songshu_cli/test_cmd_update.py::TestCmdUpdateBranchFallback::test_update_refreshes_repo_and_tui_node_dependencies
```

Bisect 结论:**与 S5 无关**。检查在 `c62002352`(纯文案 + URL 修复)即同样 fail,且 S5 全部改动文件 (`plugins/model-providers/fengniao/`, `songshu_cli/{config,model_switch,models,runtime_provider}.py`, 上述 4 个测试)与 `songshu_cli/commands/update.py` / npm / web 构建路径无任何交集。

失败原因(留给后续 phase):`songshu update` 触发 `npm ci` + `npm run build` 在 `web/` 目录被调用两次(stdout 出现两次 `Building web UI...`),测试 fixture 只断言一次。属于 cmd_update 内部 dispatch 重复,非 S5 引入。

---

## 3. Commit 链

```
2bce7fcc4 feat(s5): rename songshu-api provider → fengniao (BREAKING)
11760665f docs(s5): plan rename songshu-api provider → fengniao
c62002352 fix(provider): correct Fengniao branding + api.zhenguo.ai URL on songshu-api provider
d4af0472f merge: phase s4 final cleanup — kernel skill + registry + wire + docs  ← S5 上游基线
```

---

## 4. 用户清单(S5 完工后需要做的事)

- [ ] 把已配置的 `SONGSHU_AGENT_API_KEY=...` 改成 `FENGNIAO_API_KEY=...`(`.bashrc` / `.zshrc` / systemd unit / `~/.songshu/.env` / 镜像)
- [ ] `~/.songshu/songshu_config.yaml` 里 `model.provider: songshu-api`(或 `songshu` / `榛果` alias)改成 `fengniao`(或 `蜂鸟` alias)
- [ ] 用真实 `FENGNIAO_API_KEY` 跑一次 `songshu --model claude-opus-4-7 "hi"` 验证 endpoint 通信(plan §7 out-of-scope)
- [ ] 如有部署机:`(cd ~/.songshu/songshu && git pull --ff-only origin main)` 拉本次 3 个 commit,无需 reinstall(纯 Python + plugin 目录改名,editable install 即时生效)

---

## 5. Out of scope(留给后续)

- `test_update_refreshes_repo_and_tui_node_dependencies` 失败修复 —— 与 `songshu update` 命令的 npm 调用顺序有关,需要独立 phase 调查
- `songshu-api-server` 平台命名审视(松鼠**自己**的 API server)—— 现状保留,如未来要重命名 ZhenGuo / Songshu 边界需要单独 phase
