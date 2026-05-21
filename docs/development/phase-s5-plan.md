# Phase S5: 撤销错误的 songshu-api 命名，正名为 fengniao

> 日期:2026-05-21
> 状态:**PLAN(待 Codex 执行)**
> 上游:S4 已合入 main(`d4af0472f`),先行 commit `c62002352`(fix: correct Fengniao branding + api.zhenguo.ai URL on songshu-api provider)
> 基线 commit:`c62002352`
> 风险等级:**★(低)** — 范围窄(单个 provider plugin + 其少数引用),热路径已在 S1–S4 翻完,无 in-flight 用户数据迁移

---

## 1. Context / Why

S1–S4 把 hermes / zhenguo → songshu 的批量改名做完之后,留下了一处事实性命名错误:**LLM 中转 provider `songshu-api`**。

**事实背景**(2026-05-21 用户确认):

- **主品牌(保留不动)**:`榛果 / ZhenGuo.ai` —— 公司与平台层名称,upstream API 域名 `api.zhenguo.ai`
- **LLM 中转 API 子品牌**:`蜂鸟 / Fengniao` —— 榛果旗下的 LLM 中转 API 产品线
- **松鼠 / Songshu**:本仓库 agent 产品,**不是** LLM 中转服务,根本没有 "Songshu API" 这一说

S1–S4 批量 sed 把上游 hermes 时代的 LLM 中转 provider 标识符全部按相同模板翻成 `songshu-api`,导致:

- 用户看到的标签是 `Songshu API (榛果)`,既混淆 agent 产品与平台子品牌,又把无关 LLM 中转 API 挂到松鼠头上
- URL 字面被错改成 `api.songshu.ai`(实际不存在),指向真实 endpoint `api.zhenguo.ai` 的能力被打断

文案 + URL 错标已在 `c62002352` 修复(非 breaking,纯 string 改动)。本 phase 处理**工程标识符层**:provider id、env var、类名、函数名、目录名、测试文件名 —— 这一层是 BREAKING(用户已在 `~/.songshu/config.yaml` 写下 `provider: songshu-api`、env 已设 `SONGSHU_AGENT_API_KEY` 的会失效)。

**与 S2 / Z1 / H2 一致,本 phase 不写兼容窗口**:当前仍在测试期,老配置直接失效;config 加载到 `provider: songshu-api` 作为 unknown 处理,env var 读不到。

---

## 2. 命名约定(对齐同级 provider 风格)

| 维度 | 旧 | 新 | 备注 |
|---|---|---|---|
| Provider id | `songshu-api` | **`fengniao`** | 跟 `anthropic` / `deepseek` / `zai` 风格对齐,不带 `-api` 后缀 |
| Aliases | `("songshu", "榛果")` | **`("蜂鸟", "fengniao-api")`** | `蜂鸟` 是中文锚点,`fengniao-api` 留作字面手抖容错 |
| Env var | `SONGSHU_AGENT_API_KEY` | **`FENGNIAO_API_KEY`** | 跟 `ANTHROPIC_API_KEY` / `DEEPSEEK_API_KEY` 风格对齐 |
| 展示名 | `Songshu API (榛果)` → 已在 `c62002352` 改成 `Fengniao API (蜂鸟)` | **保持 `Fengniao API (蜂鸟)`** | |
| 类名 | `SongshuApiProfile` | **`FengniaoProfile`** | |
| 实例变量 | `songshu_api` | **`fengniao`** | |
| 函数名 | `songshu_api_model_api_mode` | **`fengniao_model_api_mode`** | |
| 插件目录 | `plugins/model-providers/songshu-api/` | **`plugins/model-providers/fengniao/`** | |
| plugin.yaml `name:` | `songshu-api-provider` | **`fengniao-provider`** | |
| 测试文件 | `test_songshu_api_profile.py` | **`test_fengniao_profile.py`** | |
| 测试文件 | `test_songshu_api_model_api_mode.py` | **`test_fengniao_model_api_mode.py`** | |
| 测试类 | `TestSongshuApiProfile` | **`TestFengniaoProfile`** | |
| 测试类 | `TestSongshuApiModelApiMode` | **`TestFengniaoModelApiMode`** | |

### 2.1 严格不动的 carve-out

| 标识符 | 含义 | 理由 |
|---|---|---|
| `songshu-api-server`(toolset 名)| 松鼠**自己**暴露的 OpenAI 兼容 API server 平台 | 是松鼠产品的一部分,不是 Fengniao 中转 |
| `TestSongshuApiServerToolset`(`tests/gateway/test_api_server_toolset.py`)| 上面那个 toolset 的测试 | 同上 |
| `test_songshu_api_server_toolset_includes_web_search`(`tests/test_toolsets.py:262`)| 同上 | 同上 |
| `gateway/platforms/api_server.py` 内文档 / docstring 提及的 `"songshu-api-server"` | 同上 | 同上 |
| `api.zhenguo.ai` URL | 真实上游 endpoint | 已是正确值 |
| `榛果` / `ZhenGuo.ai` / "Powered by ZhenGuo" 等主品牌字符串 | S4 验收白名单 | outline §5.1 acceptance rule |

**Phase 验收 grep 必须显式排除 `songshu-api-server`**,否则会误判 carve-out 范围。

---

## 3. Impact / 待改清单

### 3.1 Production code(4 个文件)

| 文件 | 行 | 改动 |
|---|---|---|
| `plugins/model-providers/songshu-api/__init__.py` | 13 | 模块 docstring 内 `songshu_cli.models.songshu_api_model_api_mode` 改函数引用 |
| | 19 | docstring 内 `_PROVIDER_MODELS["songshu-api"]` → `["fengniao"]` |
| | 26 | `class SongshuApiProfile` → `FengniaoProfile` |
| | 38-55 | 实例 `songshu_api = SongshuApiProfile(...)` → `fengniao = FengniaoProfile(...)`;name / aliases / env_vars 三个字段同步改;`register_provider(songshu_api)` 同步 |
| `songshu_cli/models.py` | 205 | `"songshu-api": [` → `"fengniao": [` |
| | 2016 | `def songshu_api_model_api_mode` → `def fengniao_model_api_mode` |
| `songshu_cli/runtime_provider.py` | 256 | `if provider == "songshu-api":` → `if provider == "fengniao":` |
| | 258,261 | import + 调用同步 |
| `songshu_cli/model_switch.py` | 1052 | 列表里的 `"songshu-api"` → `"fengniao"` |
| `songshu_cli/config.py` | 1657 | `"SONGSHU_AGENT_API_KEY"` key → `"FENGNIAO_API_KEY"`(连同 description / prompt 内 "Songshu" 字面同步) |

### 3.2 插件清单

| 文件 | 改动 |
|---|---|
| `plugins/model-providers/songshu-api/plugin.yaml` | `name: songshu-api-provider` → `fengniao-provider`;`author: Songshu` 保持(代码作者),不动 |
| 目录 `plugins/model-providers/songshu-api/` | 整体 rename → `plugins/model-providers/fengniao/` |

### 3.3 Tests(5 个文件,其中 2 个 rename)

| 文件 | 改动 |
|---|---|
| `tests/plugins/model_providers/test_songshu_api_profile.py` | rename → `test_fengniao_profile.py`;内文 `TestSongshuApiProfile` → `TestFengniaoProfile`;所有 `"songshu-api"` / `"songshu"` / `"榛果"` 字面 → `"fengniao"` / `"蜂鸟"`;`SONGSHU_AGENT_API_KEY` → `FENGNIAO_API_KEY`;局部变量 `songshu_profile` → `fengniao_profile` |
| `tests/songshu_cli/test_songshu_api_model_api_mode.py` | rename → `test_fengniao_model_api_mode.py`;内文 `TestSongshuApiModelApiMode` → `TestFengniaoModelApiMode`;import + 函数调用同步 |
| `tests/songshu_cli/test_api_key_providers.py` | 行 49 注释 + 行 57 列表项 `"songshu-api"` → `"fengniao"` |
| `tests/providers/test_plugin_discovery.py` | 行 42 注释里的 `songshu-api gateway` → `fengniao gateway` |

### 3.4 总规模

约 **9 个文件改动 + 2 个文件 rename**,总行数预计 **< 80 行**。无 in-memory migration、无前端字段变更、无 wire identifier 改动 —— 不触及网络协议。

---

## 4. 拆 commit

| Commit | 范围 | 预算 |
|---|---|---|
| **S5**(单 commit) | 全部 §3 改动 | 1 commit,~80 行 |

不拆 a/b/c —— S4 拆的原因是范围大(~2,000 行),S5 只有 ~80 行,一个原子 commit 更便于回滚。

Commit message 模板:

```
feat(s5): rename songshu-api provider → fengniao (BREAKING)

S1–S4 batch sed wrongly relabeled an LLM relay provider with the
agent product's brand. Real provider belongs to the parent ZhenGuo.ai
platform's Fengniao (蜂鸟) sub-product line. URL + visible labels
already corrected in c62002352; this commit moves the engineering
identifier layer.

BREAKING:
- provider id  : songshu-api → fengniao
- env var      : SONGSHU_AGENT_API_KEY → FENGNIAO_API_KEY
- alias chain  : ("songshu", "榛果") → ("蜂鸟", "fengniao-api")
- class name   : SongshuApiProfile → FengniaoProfile
- function     : songshu_api_model_api_mode → fengniao_model_api_mode
- plugin dir   : plugins/model-providers/songshu-api/ → fengniao/

Carve-out:
- songshu-api-server (Songshu's own OpenAI-compatible API server
  platform) is NOT renamed — it's a Songshu product feature, not
  the Fengniao relay.

No compat window (matches Z1 / H2 / S2 policy). Existing user
config containing `provider: songshu-api` or `SONGSHU_AGENT_API_KEY`
must be migrated manually.
```

---

## 5. 验收

### 5.1 Grep gates(改完必跑,全部 0 才能合)

```bash
# A. Fengniao 子品牌错标地方零残留(provider id / env var / 蛇形函数名)
rg -n '"songshu-api"|songshu_api_model_api_mode|SONGSHU_AGENT_API_KEY|SongshuApiProfile' \
   --type-add 'src:*.{py,yaml,json,toml,sh,ts,tsx}' -tsrc \
   /home/asfos/songshu \
   | rg -v 'docs/development/phase-s[0-4]|songshu-rebrand-outline'
# 应为 0

# B. carve-out 没被误改(songshu-api-server 等)
rg -n 'songshu-api-server' /home/asfos/songshu --type-add 'src:*.{py,yaml,md}' -tsrc | wc -l
# 应该 ≥ 5(toolsets.py / gateway/platforms/api_server.py / tests / 等)
# 与基线 commit c62002352 时相同数量,不允许少

# C. 新标识符到位
rg -n '"fengniao"|fengniao_model_api_mode|FENGNIAO_API_KEY|FengniaoProfile' \
   --type-add 'src:*.{py,yaml,json,toml,sh}' -tsrc \
   /home/asfos/songshu | wc -l
# 应 ≥ 10

# D. 主品牌白名单仍在(防误伤)
rg -n 'ZhenGuo\.ai|榛果' /home/asfos/songshu --type-add 'src:*.{py,yaml,md}' -tsrc | wc -l
# 应 > 0,与基线相同

# E. plugin 目录改名
test -d /home/asfos/songshu/plugins/model-providers/fengniao && \
test ! -e /home/asfos/songshu/plugins/model-providers/songshu-api && \
echo "✓ plugin dir renamed"
```

### 5.2 测试

```bash
cd /home/asfos/songshu
uv run pytest tests/plugins/model_providers/test_fengniao_profile.py \
              tests/songshu_cli/test_fengniao_model_api_mode.py \
              tests/songshu_cli/test_api_key_providers.py \
              tests/providers/test_plugin_discovery.py -x
# 应全 pass
```

全量回归(可选,但建议跑):

```bash
uv run pytest -x
# baseline 是 S4 完工时的 18924 passed / 0 failed(见 phase-s4-notes)
# S5 改动后期望 18924 ± 2 passed(测试文件改名 / class 改名不影响计数)
```

---

## 6. 回滚

```bash
git revert HEAD            # 撤销 S5 commit
git revert HEAD~1          # 撤销 c62002352 文案 + URL 修复(可选;通常不需要,因为它是事实纠正)
```

或者(更激进,放弃所有 phase-S5 相关改动):

```bash
git reset --hard c62002352  # 回到只有 §1 文案 + URL 修复的状态
```

---

## 7. Out of scope(不在 S5)

- **`songshu-api-server` 重命名**:这是松鼠自身的 OpenAI 兼容 API server 平台名,跟 Fengniao 中转 provider 是不同概念,不动
- **写 in-memory 配置迁移**:S2 / Z1 / H2 都未写,本 phase 沿用
- **公布 BREAKING CHANGE 公告**:由用户在 `docs/deploy.md` §6 上方插入新的"BREAKING CHANGE (Phase S5)"段落,本 phase 不强制
- **upstream Fengniao API 接入测试**:本 phase 只重命名,不验证 endpoint 通信。endpoint 验证由用户用真实 `FENGNIAO_API_KEY` 自测
