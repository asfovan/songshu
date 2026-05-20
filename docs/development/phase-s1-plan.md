# Phase S1 — Songshu Rebrand 用户面 CLI 切换

> 起草日:2026-05-20
> 上一阶段:S0 已合入 main(merge commit `6acb08813`,包含 `d3bdd66a1` Codex plan+notes + `40ec11eb4` Claude outline tracking fixup);`codex/phase-s0-baseline` 分支保留留底
> 本阶段目标:把用户能**直接看到 / 直接敲 / 直接 import 包**的字面 `zhenguo` 切到 `songshu` —— 不动 env var、不动 HOME、不动 Python 模块名、不动 registry 键
> 风险:中
> 工时预估:1–2 天
> 关联文档:`docs/development/songshu-rebrand-outline.md` §3 S1、`docs/development/phase-s0-notes.md`(基线对账)、`docs/development/phase-h1-notes.md`(H1 范例,虽无独立 plan,可参考 H2 plan 模板)

---

## 1. 立项动因

S0 把字面 `zhenguo` 命中冻结到 14,118 / 1,142,outline §3.3 白名单组合 grep 基线 12,887 行。S1 的目标是抹掉其中"用户感知层"的部分:

1. **PyPI 包名**(`pip install zhenguo` → `pip install songshu`):outline §1.4 决议 A,旧包停更
2. **三个 console scripts**(`zhenguo` / `zhenguo-agent` / `zhenguo-acp`):用户敲的命令
3. **install.sh / install.ps1 / setup-zhenguo.sh / ./zhenguo 启动器**:用户跑安装时看到的路径与命令
4. **CLI help text / banner / tips**:用户每次进 CLI 看到的字面 brand
5. **Web session header `X-Zhenguo-Session-Token`**:前端 ↔ 后端协议层的 brand 字符串(outline §1.4 决议 C)
6. **`.zhenguo.md` 项目配置惯例**:用户在自己工程根写的项目级 rules 文件名
7. **ACP 注册表 `acp_registry/agent.json`**:agent slug / package name / args(repository URL 字段保留到 S4 配合 GH rename)

S1 **不动**(留给后续阶段):

- 49 个 `ZHENGUO_*` env var + 6 个 JS `window.__ZHENGUO_*__` global —— S2
- `~/.zhenguo` HOME 目录与所有 fallback 代码 —— S2
- `--zhenguo-home` CLI flag(与 HOME env 绑定)—— S2
- 5 个根 Python 模块 + `zhenguo_cli/` 包 + 测试目录 + import 引用 —— S3
- 26 个 `zhenguo-*` registry / toolset keys —— S4
- 内核技能 `zhenguo-agent` + 3 锚点 —— S4
- 服务模板 / homebrew / provider 插件目录 —— S4
- 仓库 URL `asfovan/zhenguo`(配合 GitHub rename 那天)—— S4
- `ZHENGUO_HAZELNUT` Python 常量名 + `HERMES_CADUCEUS` 死代码 alias —— S2 同 env 一把翻
- `_HERMES_MD_NAMES` Python 标识符 —— S1 顺手清(它是 H 系列留的死命名,本身和"用户看到的 `.songshu.md` 改名"是同步行为)

S2/S3/S4 还会用到 S0 的对账基线,因此 S1 验收 grep 要求是:**S1 范围维度(console scripts、session header、install wrapper、banner 文字、tips、acp_registry、.zhenguo.md)在白名单组合 grep 里降到 0**;envvar / 模块 / registry 维度数字不变。

---

## 2. 现状盘点(2026-05-20 抽样,完整数字 S1 执行时一并填到 notes)

| 维度 | 数量 | 代表位置 | S1 操作 |
|---|---|---|---|
| `pyproject.toml` 包名 | 1 处 | `L6 name = "zhenguo"` | 改 `"songshu"` |
| `pyproject.toml` description | 1 处 | `L8 description = "ZhenGuo always-on LLM agent platform"` | 改 `"Songshu always-on LLM agent platform — a ZhenGuo.ai product"` |
| `pyproject.toml` extras 引用 | 19 处 | `L128–143`、`L178–187` 的 `"zhenguo[cron]"` 等 | 全改 `"songshu[...]"` |
| `pyproject.toml` console scripts | 3 处 | `L191–193` | `zhenguo`/`zhenguo-agent`/`zhenguo-acp` → `songshu`/`songshu-agent`/`songshu-acp`,target module 保持 `zhenguo_cli.main:main` 等(S3 才改) |
| 顶层 `./zhenguo` launcher | 1 文件 | 仓库根 `./zhenguo` Python 启动器 | `git mv ./zhenguo ./songshu` + 内文 docstring `ZhenGuo CLI launcher` → `Songshu CLI launcher` |
| `setup-zhenguo.sh` | 1 文件 | 仓库根 | `git mv setup-zhenguo.sh setup-songshu.sh` + 内文 `ZhenGuo Setup Script` → `Songshu Setup Script` |
| `scripts/zhenguo-gateway` wrapper | 1 文件 | `scripts/zhenguo-gateway` | `git mv scripts/zhenguo-gateway scripts/songshu-gateway` + 内文(注意 `SERVICE_NAME = "zhenguo-gateway"` 是 registry key,**留给 S4**,但 wrapper 文件名 + 用户敲的 CLI 名是 S1) |
| `scripts/install.sh` brand 部分 | ~195 hits / 单文件 | `scripts/install.sh` | 见 §3 Step 6 详细清单(install dir 路径、banner、help text;**不动** `ZHENGUO_HOME`、`--zhenguo-home`) |
| `scripts/install.ps1` brand 部分 | ~128 hits / 单文件 | `scripts/install.ps1` | 见 §3 Step 7 |
| Banner 文字(`zhenguo_cli/banner.py`) | ~10 处用户面字符串 | `zhenguo_cli/banner.py`:`f"ZhenGuo v{VERSION}"` 等 | 改 `"Songshu v..."`;变量名 `ZHENGUO_HAZELNUT` / `HERMES_CADUCEUS` **不动**(S2 同 env 一并翻) |
| `zhenguo_cli/tips.py` | 16 处 `ZhenGuo` | `zhenguo_cli/tips.py` 全文 | 全改 `Songshu`(注意:tips 里 `~/.zhenguo`、`zhenguo dashboard` 这种是命令 + HOME,**HOME 路径不动**、**命令字面改**) |
| Web 会话头(decision C) | 3 处 | `zhenguo_cli/web_server.py:125`、`web/src/lib/api.ts:31`、`docs/deploy.md:200` | `X-Zhenguo-Session-Token` → `X-Songshu-Session-Token`(前后端同步,deploy.md 文案同步) |
| `.zhenguo.md` 项目配置惯例 | 5 处 prod + 7 处 test | `agent/prompt_builder.py:91, 95, 1284, 1300, 1372` + `tests/agent/test_prompt_builder.py` | `.zhenguo.md` → `.songshu.md`;同时把 `_HERMES_MD_NAMES = (".zhenguo.md", "HERMES.md")` 改成 `_SONGSHU_MD_NAMES = (".songshu.md",)`,删 `HERMES.md` 死兼容,测试同步改 `.songshu.md` |
| `acp_registry/agent.json` | 4 字段 | 见 §3 Step 9 | `"id"`、`"name"`、`"package"`、`"args"` 改 songshu;`"repository"`/`"website"`/`"description"` 保留(repo URL 在 S4 配合 GH rename;`"by Nous Research"` 是 Z7 该清的旧文案残留,**顺手清**) |
| CLI 其它用户面字符串 | 待 §3 Step 10 grep 圈定 | `cli.py`、`zhenguo_cli/main.py`、help/usage 字符串 | 字面 `ZhenGuo` / `zhenguo` 改 songshu;**主品牌 `ZhenGuo.ai` 保留** |
| `README.md` / `README.zh-CN.md` 用户面段 | 待 §3 Step 11 grep 圈定 | 仓库根 | 产品名字面改;`ZhenGuo.ai` 出品归属保留 |

---

## 3. 实施步骤

> **分支**:`codex/phase-s1-cli`,基于 main 顶部 `6acb08813`(S0 merge commit)
> **风格**:单 commit。S1 范围比较碎,但属于"同一层(用户面)同时切",一次性提交便于失败整体 revert

### Step 0 — 起分支 + 记录 base

```bash
git fetch origin
git checkout main
git rev-parse HEAD  # 应为引入本 plan 的 `docs(s1)` commit;其父是 S0 merge `6acb08813`
git log --oneline -3  # 核对 main 顶就是 docs(s1) plan + S0 merge
git checkout -b codex/phase-s1-cli
```

把实际 base hash 填进 `phase-s1-notes.md` header。代码意义上 S1 起点 = S0 末态 `6acb08813`;`docs(s1)` 那一笔只加 plan,无代码改动。

把 base hash 填进 notes header。

### Step 1 — `pyproject.toml`(包名 / description / extras / console scripts)

精确改动(行号以当前 main 为准,Codex 应以实际为准):

```toml
# L6
name = "songshu"

# L8
description = "Songshu always-on LLM agent platform — a ZhenGuo.ai product"

# L128–143、L178–187 全部 zhenguo[...] → songshu[...](保持 extras 列表内 19 项一一对应)

# L191–193
[project.scripts]
songshu = "zhenguo_cli.main:main"
songshu-agent = "run_agent:main"
songshu-acp = "acp_adapter.entry:main"
```

**不要**动 L196(`py-modules = ["zhenguo_bootstrap", ...]`)、L199(`zhenguo_cli = [...]`)、L204(`include = [..., "zhenguo_cli", ...]`)—— 这些是 Python 模块/包名,S3 改。

### Step 2 — 顶层 `./zhenguo` launcher

```bash
git mv ./zhenguo ./songshu
sed -i 's/ZhenGuo CLI launcher/Songshu CLI launcher/' ./songshu
# 同时检查 ./songshu 内是否还有其它 ZhenGuo / zhenguo 字面(保留 ZhenGuo.ai 主品牌)
rg -n 'ZhenGuo\|zhenguo' ./songshu
```

### Step 3 — `setup-zhenguo.sh`

```bash
git mv setup-zhenguo.sh setup-songshu.sh
sed -i 's/ZhenGuo Setup Script/Songshu Setup Script/' setup-songshu.sh
sed -i 's/\.\/setup-zhenguo\.sh/.\/setup-songshu.sh/g' setup-songshu.sh
# 其余字面 zhenguo / ZhenGuo 命中按规则处理:ZhenGuo.ai 保留,产品名替换
rg -n 'zhenguo\|ZhenGuo' setup-songshu.sh
```

### Step 4 — `scripts/zhenguo-gateway` wrapper

```bash
git mv scripts/zhenguo-gateway scripts/songshu-gateway
# 内文里 systemd `SERVICE_NAME = "zhenguo-gateway"` 是 registry key,留给 S4;
# 但 wrapper 自身的 brand 文案(usage / echo)在 S1 改
rg -n 'zhenguo\|ZhenGuo' scripts/songshu-gateway
```

**重要**:S4 时会同步改 systemd service name + `deploy/zhenguo-gateway.service.template`。S1 只改 wrapper 文件名和它的用户面输出;**不**改其内部对 `zhenguo-gateway.service` 的引用(S4 一并)。如有疑问,在 notes 里列出具体行,标 "S4 范围"。

### Step 5 — `scripts/install.sh`

`install.sh` ~195 hit 是 S1 单文件最大头。明确划分:

**S1 改**:
- L3 `# ZhenGuo Installer` → `# Songshu Installer`
- L9、L46–47:仓库 URL `asfovan/zhenguo` —— **保留**(S4 配合 GH rename)
- L52–53、L63–64、L77、L130、L140–142、L144、L148–151、L154、L159、L178、L180:
  - `/usr/local/lib/zhenguo`、`/usr/local/bin/zhenguo`、`~/.zhenguo/zhenguo`(install dir 路径里的 inner `zhenguo`)→ `songshu`
  - banner 文字 `🐿️ ZhenGuo Installer` → `🐿️ Songshu Installer`
  - help text `An open source AI agent by ZhenGuo.ai` —— **`ZhenGuo.ai` 保留**(主品牌);其它"ZhenGuo"字面看上下文,产品名一律 `Songshu`
  - L244、L265:`*.bak-pre-zhenguo-cn-mirror` backup 后缀 → `*.bak-pre-songshu-cn-mirror`

**S1 不动**:
- L48 `ZHENGUO_HOME="${ZHENGUO_HOME:-$HOME/.zhenguo}"` —— env + HOME 在 S2
- L52 `${ZHENGUO_INSTALL_DIR:-${HERMES_INSTALL_DIR:-}}` —— env 在 S2(`HERMES_INSTALL_DIR` 是 H1 遗漏,本系列不处理)
- L112 `--zhenguo-home` flag —— S2 同 env

**注意 install.sh 的 `*-pre-zhenguo-cn-mirror`**:这是一次性生成的备份文件后缀,纯字符串,无版本兼容负担,S1 直接切。

### Step 6 — `scripts/install.ps1`

镜像 install.sh:

**S1 改**:
- L2、L41:`ZhenGuo Installer` → `Songshu Installer`
- L19–20:`$ZhenGuoHome` 参数名 / `%LOCALAPPDATA%\zhenguo\zhenguo`(install dir inner `zhenguo`)→ `songshu`(param 名 `$ZhenGuoHome` 是 HOME,**留 S2**)
- L29–30:repo URL 保留(S4)
- L245、L252、L258、L265–266、L270、L282、L285、L303、L306、L326、L392、L402:行内 brand 文案 + git 子目录路径,产品名翻 songshu,`ZhenGuo`(主品牌处)保留

S1 不动:`$ZhenGuoHome` param 名、`%LOCALAPPDATA%\zhenguo`(外层 HOME 等价物)、`ZHENGUO_GIT_BASH_PATH` env(S2)

### Step 7 — `zhenguo_cli/banner.py`(用户面文字)

只改用户**看到的**字符串(版本行、catch 文案);**不**改 Python 标识符(`ZHENGUO_HAZELNUT` / `HERMES_CADUCEUS`,S2)、**不**改 import 路径(S3)。

- L83 区域注释 `# ZHENGUO_HAZELNUT — line-art squirrel hero...`:留;改名留 S2
- L99 `HERMES_CADUCEUS = ZHENGUO_HAZELNUT`:H 系列死代码 alias,**S1 不动**(S2 跟 ZHENGUO_HAZELNUT 一起处理);若 Codex 确认无任何引用,可在 S2 一并删
- L240、L290、L357:docstring `"""Check whether a ZhenGuo update is available."""` 等 → `"""Check whether a Songshu update is available."""`
- L397:`f"ZhenGuo v{VERSION}"` → `f"Songshu v{VERSION}"`
- L534:`ZhenGuo.ai` credit —— **保留**(主品牌)

逐行 review,产品名翻 songshu,主品牌保留。

### Step 8 — `zhenguo_cli/tips.py`(16 处 ZhenGuo CLI 提示)

```bash
rg -n 'ZhenGuo' zhenguo_cli/tips.py
```

16 行命中,逐行翻 `ZhenGuo` → `Songshu`(全是产品名上下文,无主品牌)。

注意行内同时含 `zhenguo dashboard`、`zhenguo backup` 等**命令**字面:命令是 S1 改的(已经在 Step 1 把 console script 改名),所以一并翻 `songshu dashboard` / `songshu backup` 等。`~/.zhenguo` 路径出现在 tips 里也**保留**(HOME 在 S2)。

样例:`"zhenguo mcp serve runs ZhenGuo itself as an MCP server for other agents."` → `"songshu mcp serve runs Songshu itself as an MCP server for other agents."`

### Step 9 — `acp_registry/agent.json`

```json
{
  "id": "songshu",
  "name": "Songshu",
  "version": "0.13.0",
  "description": "Self-improving open-source AI agent by ZhenGuo.ai with ACP editor integration, persistent memory, skills, and rich tool support.",
  "repository": "https://github.com/<your-org>/zhenguo",
  "website": "https://github.com/<your-org>/zhenguo",
  "authors": ["ZhenGuo.ai"],
  "license": "MIT",
  "distribution": {
    "uvx": {
      "package": "songshu[acp]==0.13.0",
      "args": ["songshu-acp"]
    }
  }
}
```

改:`id`、`name`、`description`(把 `by Nous Research` 残留改成 `by ZhenGuo.ai`,顺手清 Z7 漏的尾巴)、`authors`、`distribution.uvx.package`、`distribution.uvx.args`。
**保留**:`repository`、`website`(S4 配合 GH rename 那天再切到 `/songshu`)。

### Step 10 — Web session header(decision C)

```bash
# 后端
sed -i 's/X-Zhenguo-Session-Token/X-Songshu-Session-Token/' zhenguo_cli/web_server.py
# 前端
sed -i 's/X-Zhenguo-Session-Token/X-Songshu-Session-Token/' web/src/lib/api.ts
# 文档
sed -i 's/X-Zhenguo-Session-Token/X-Songshu-Session-Token/' docs/deploy.md
```

跑完核对:

```bash
rg -n 'X-Zhenguo-Session-Token\|X-Songshu-Session-Token' \
  --glob '!docs/development/phase-z*' --glob '!docs/development/phase-h*' \
  --glob '!docs/development/phase-s*' --glob '!docs/development/songshu*'
# 期望:3 行,全是 X-Songshu-Session-Token
```

### Step 11 — `.zhenguo.md` 项目配置惯例

```python
# agent/prompt_builder.py:91
_SONGSHU_MD_NAMES = (".songshu.md",)
# 函数名 _find_hermes_md 顺手改 _find_songshu_md(纯内部 helper,死命名清理)
```

docstring 内 ".zhenguo.md / HERMES.md" → ".songshu.md"(删 HERMES.md 兜底,H 系列没清干净);测试同步改:

```bash
sed -i 's/\.zhenguo\.md/.songshu.md/g' tests/agent/test_prompt_builder.py
sed -i 's/HERMES\.md//g' tests/agent/test_prompt_builder.py  # 谨慎,按 review 处理
sed -i 's/_HERMES_MD_NAMES/_SONGSHU_MD_NAMES/g' tests/agent/test_prompt_builder.py
sed -i 's/_find_hermes_md/_find_songshu_md/g' tests/agent/test_prompt_builder.py
```

**重要**:不要无脑 sed,要 review。`HERMES.md` 测试用例如果是测"兼容老 HERMES.md"的语义,应该**整段删除**(它是 H 系列遗留,本就该清);若是测一般的 markdown discovery 行为,改名 `.songshu.md` 即可。

### Step 12 — CLI 其它用户面 brand(cli.py / zhenguo_cli/main.py / readme)

```bash
# 圈定剩余的 user-facing ZhenGuo 字符串(已剔除 ZhenGuo.ai 主品牌、已做的 banner/tips/acp/install)
rg -n 'ZhenGuo' cli.py zhenguo_cli/main.py zhenguo_cli/skills_hub.py \
  README.md README.zh-CN.md docs/deploy.md \
  --no-heading | grep -v 'ZhenGuo\.ai\|ZhenGuoAI'
```

逐行 review:

- `cli.py:2366` `f"\n[{title_color}]{tiny_line}[/] [dim {dim_color}]- ZhenGuo.ai[/]\n"` —— **保留**(`ZhenGuo.ai`)
- `zhenguo_cli/skills_hub.py:356` `c.print(f"... ZhenGuo.ai[/]")` —— **保留**
- `README.md` / `README.zh-CN.md` 标题与 quickstart 命令 → 产品名翻 `Songshu`,出品归属保留 `ZhenGuo.ai`
- `docs/deploy.md` 用户面段(不是 BREAKING CHANGE 区,S2 才加):产品名翻 `Songshu`

### Step 13 — 重装 + smoke 验证

```bash
# 在仓库根
pip install -e .   # 重生成 .egg-info 与 console scripts
which songshu      # 期望 .venv/bin/songshu
which zhenguo      # 期望:无(旧 script 已撤)
songshu --version  # 期望:正常打印,banner 显示 "Songshu v0.13.0 ... ZhenGuo.ai"
songshu --help     # 期望:产品名 Songshu;主品牌 ZhenGuo.ai 仍可见
```

Web session 头一致性:

```bash
# 在另一个 shell
songshu dashboard --port 9119 &
sleep 3
curl -sI http://localhost:9119/api/status | grep -i 'X-Songshu-Session-Token'  # 仅作示意,根据实际响应头检查
kill %1
```

### Step 14 — 跑两步 pytest + 写 notes

Step A 基线沿用 S0 时的 main(`11e68fb27`)跑的结果(若 S0 未跑过 step A,则在 S1 开始前先在 `11e68fb27` 上跑一次 pytest 记基线);Step B 在 S1 commit 后跑同一 pytest 调用,对比 K_after \ K_base = ∅。

`docs/development/phase-s1-notes.md` 结构参考 phase-h1-notes.md。

### Step 15 — Commit

单 commit:

```text
feat(s1): rename zhenguo → songshu at the user-facing layer

Touches the layers users see / type / send over the wire, *not* env vars,
HOME, Python module names, or registry keys (S2/S3/S4 scope):

  - pyproject.toml: package name, description, 19 extras refs, 3 console
    scripts (zhenguo / -agent / -acp → songshu / -agent / -acp). Target
    modules (`zhenguo_cli.main:main` etc.) stay until S3.
  - Launchers / installers: ./zhenguo → ./songshu, setup-zhenguo.sh →
    setup-songshu.sh, scripts/zhenguo-gateway → scripts/songshu-gateway,
    install.sh / install.ps1 banner + paths (install dir flips; HOME and
    --zhenguo-home flag stay until S2).
  - Banner / tips: user-facing product name strings flipped; ZhenGuo.ai
    parent-brand mentions preserved.
  - Web session header: X-Zhenguo-Session-Token → X-Songshu-Session-Token
    in backend (zhenguo_cli/web_server.py:125), frontend
    (web/src/lib/api.ts:31), and docs/deploy.md.
  - .zhenguo.md project config convention → .songshu.md; cleans up the
    H-series leftover _HERMES_MD_NAMES identifier + dead HERMES.md compat.
  - acp_registry/agent.json: id/name/package/args flipped to songshu;
    repository/website URLs stay until S4 (GH rename day); cleans up
    Z7-leftover "by Nous Research" attribution string.

BREAKING CHANGES:
  - `pip install zhenguo` no longer publishes; new package is `songshu`.
  - `zhenguo` / `zhenguo-agent` / `zhenguo-acp` commands renamed.
  - HTTP clients hitting the dashboard must send `X-Songshu-Session-Token`.
  - `.zhenguo.md` files in user projects must be renamed to `.songshu.md`
    (HERMES.md compat removed in the same commit).

Base: 6acb08813 (S0 merge commit on main)
```

不 push remote。

---

## 4. 验收

| 项 | 命令 | 期望 |
|---|---|---|
| 包安装后 `songshu --version` 工作 | `pip install -e . && songshu --version` | 正常输出 `Songshu v...`;banner 含 `🐿️` 与 `ZhenGuo.ai` 主品牌 |
| 旧 `zhenguo` 命令不存在 | `which zhenguo` | 无(.venv/bin 下应无) |
| 三个新 console script 全部就位 | `ls .venv/bin/songshu*` | `songshu`、`songshu-agent`、`songshu-acp` |
| Web session header 切换一致 | `rg X-Zhenguo-Session-Token --glob '!docs/development/phase-*' --glob '!docs/development/songshu*'` | 0 行 |
| `X-Songshu-Session-Token` 三处全在 | `rg X-Songshu-Session-Token` | 3 行(backend、frontend、deploy.md) |
| `.zhenguo.md` 配置字面残留 | `rg '\.zhenguo\.md' --glob '!docs/development/phase-*' --glob '!docs/development/songshu*'` | 0 行 |
| `_HERMES_MD_NAMES` / `_find_hermes_md` 死命名清理 | `rg '_HERMES_MD_NAMES\|_find_hermes_md'` | 0 行(本 plan 内引用除外) |
| acp_registry slug 切换 | `rg '"id": "zhenguo"\|"id": "songshu"' acp_registry/agent.json` | `"id": "songshu"` |
| pyproject 包名 / scripts | `grep -n 'name = \|^songshu\|^zhenguo' pyproject.toml` | `name = "songshu"`,三个 `songshu` script |
| install.sh banner brand | `grep -n 'Songshu Installer\|ZhenGuo Installer' scripts/install.sh` | 产品名 Songshu Installer;ZhenGuo.ai 主品牌可保留 |
| **S1 范围维度** grep 残留 | (见 §4.1) | 0 |
| **S2/S3/S4 范围维度**不动 | (见 §4.2) | 与 S0 基线**完全相同**的命中数 |
| 白名单组合 grep 行数 | (见 §4.3) | 显著下降(从 12,887 → ~目标值,在 notes 写实测) |
| Step A / Step B pytest | 两步法日志 | K_after \ K_base = ∅ |
| dashboard smoke | `songshu dashboard --port 9119` → curl `/api/status` | HTTP 200,token 协议正常 |
| ACP smoke | `songshu-acp --help`(若支持) | 退出码 0 |

### 4.1 S1 范围维度残留 grep(命令)

```bash
# A. 用户面命令字面(`zhenguo` 作为命令前缀)
rg -n '\bzhenguo (--?|help|version|dashboard|gateway|backup|restore|mcp|tools|config|tui|cron|acp|setup|doctor|optimize)\b' \
  --glob '!.git' --glob '!.venv' --glob '!node_modules' \
  --glob '!docs/development/phase-*' --glob '!docs/development/songshu*' \
  --glob '!docs/development/zhenguo-立项大纲.md'
# 期望 0(除非是 zhenguo_cli.main:main 这种模块路径,但 module 还在 S3,模块路径不该在 grep 文本里 false-match,故应为 0)

# B. 安装路径里的 inner `zhenguo`(不含 HOME 等价物)
rg -n '/usr/local/(bin|lib)/zhenguo\|%LOCALAPPDATA%\\\\zhenguo\\\\zhenguo' \
  --glob '!docs/development/phase-*' --glob '!docs/development/songshu*'
# 期望 0

# C. Session header 旧名
rg -n 'X-Zhenguo-Session-Token' \
  --glob '!docs/development/phase-*' --glob '!docs/development/songshu*'
# 期望 0

# D. 配置文件惯例旧名
rg -n '\.zhenguo\.md' \
  --glob '!docs/development/phase-*' --glob '!docs/development/songshu*'
# 期望 0
```

### 4.2 S2/S3/S4 维度**保持基线**(回归检测)

| 维度 | S0 基线 | S1 后期望 |
|---|---|---|
| `ZHENGUO_*` OS env 唯一计数 | 49 | **49**(不变) |
| `__ZHENGUO_*__` JS dunder 唯一计数 | 6 | **6**(不变) |
| `from zhenguo_` / `import zhenguo_` / `zhenguo_cli.` import 文件数 | 579 | **579**(不变,console script target 仍指向 `zhenguo_cli.main:main`) |
| `~/.zhenguo` HOME 路径字面文件数 | 299 | **≈299**(±5 内,因 install dir 路径里的 inner `zhenguo` 切走可能略减) |
| `"zhenguo-*"` registry keys 唯一计数 | 26 | **26**(不变;wrapper 改了但 `SERVICE_NAME` 字符串留给 S4) |
| 5 根 Python 模块文件名 | 存在 | **仍存在**(S3 才改) |
| 内核技能目录 `skills/autonomous-ai-agents/zhenguo-agent/` | 存在 | **仍存在**(S4) |

任何**减少**视为 S1 越界,需要在 notes 解释;任何**增加**视为不期望的回归,需要立即查。

### 4.3 白名单组合 grep 目标值(估计)

S0 基线 12,887 行。S1 移除的层级粗估:

- pyproject 内 ~22 行
- tips.py 16 行
- banner.py ~6 行
- cli.py 部分 ~30 行(粗估,实际以执行为准)
- install.sh ~80 行(file 内最大宗)
- install.ps1 ~50 行
- `.zhenguo.md` 相关 ~12 行
- acp_registry/agent.json 4 行
- session header 3 行
- 其它 ~10 行

估计 S1 后白名单组合 grep ~12,650 行(±100)。Codex 实测填进 notes,后续 S2/S3/S4 按相同节奏对账。

---

## 5. 风险与缓解

| 风险 | 概率 | 影响 | 缓解 |
|---|---|---|---|
| Console script target 还指向 `zhenguo_cli.main:main`,S3 改模块名时 console script 暂时引用旧路径 | 高(预期) | 低 | S3 在改模块名时,同步改 pyproject `[project.scripts]` 的 target;S1–S3 之间 `pip install -e .` 重装即可衔接 |
| `pip install -e .` 重生成 `.egg-info` 时名字从 `zhenguo` 切到 `songshu`,旧 `.egg-info` 残留干扰 import | 中 | 低 | Step 13 前显式 `rm -rf zhenguo.egg-info songshu.egg-info` 再装 |
| `setup-songshu.sh` 改名后,任何外部脚本 hardcode `./setup-zhenguo.sh` 的会断 | 低 | 低 | 仓库内 grep `setup-zhenguo`,凡有引用同步切;外部脚本不在仓库内,无法处理(BREAKING) |
| `acp_registry/agent.json` 改了 id 但 `agent/copilot_acp_client.py:524` 仍是 `"zhenguo-agent"`(S4 锚点) | 高(预期) | 低 | 这是 ACP **技能** identity(S4 范围),与 ACP **agent registry** identity(S1)是两层;S1 改 registry id,S4 改技能锚点;两者不冲突,但在 notes 里写清楚区分 |
| HERMES.md 测试用例无脑 sed 删除导致测试失败 | 中 | 中 | Step 11 强调 review,逐用例判断"测兼容"还是"测一般 discovery" |
| install.ps1 PowerShell 字符串里的反斜杠转义 sed 误伤 | 中 | 中 | install.ps1 改完跑 `pwsh -NoProfile -Command "Invoke-ScriptAnalyzer -Path scripts/install.ps1"` 或至少 `Get-Content scripts/install.ps1 | Out-Null` 静态语法检查 |
| 改名后 `pip install -e .` 出 build 报错(setuptools 旧 `.egg-info` 与 pyproject 新 name 冲突) | 中 | 中 | `pip install -e . --force-reinstall` 或先清 .egg-info |
| Web 前端 build 没重打,session header 旧值仍在 dist 里 | 中 | 中 | `npm run build`(或仓库实际命令)重打 `web/dist`,同 commit 提交新 `web/dist/`(若入版本控制) |
| Smoke 测 dashboard 端口被占 | 低 | 低 | Codex 选不常用端口,如 `--port 9919` |
| 上游 sync 期间触发巨量冲突 | 中 | 高 | S 系列期间冻结 `git fetch upstream` |

**回退**:S1 单 commit,`git revert <commit>` 即可整体退到 S0 末态(`6acb08813`)。

---

## 6. 测试基线策略

- Step A 基线:在 `11e68fb27`(S0 base = main 当前)跑一次 `pytest --maxfail=0 -q -p no:cacheprovider`,记 K_base
- Step B:在 S1 commit 后跑同一调用,记 K_after
- 期望 K_after \ K_base = ∅;若有,逐项分类为"机械漏改"(必修)或"已知 xdist worker 隔离老问题/H 系列遗留"(写进 notes,不阻塞)
- pytest 日志归档到 `docs/benchmarks/pytest-s1-stepA.log` / `pytest-s1-stepB.log`(沿用 H 系列路径)

---

## 7. 上游 sync 约束

S 系列期间不要 `git fetch upstream && git merge upstream/main`,直到 S4 完成。S1 期间也不开放。

---

## 8. 提交规约

- **分支**:`codex/phase-s1-cli`,基于 main 顶部 `6acb08813`(S0 merge commit)
- **commit 风格**:单一 feat commit,subject `feat(s1): rename zhenguo → songshu at the user-facing layer`
- **commit body**:Step 15 给的模板,含 BREAKING CHANGES 段
- **merge 风格**:`--no-ff merge: phase s1 ...`,沿用 H 系列形式;merge 时机由用户决定
- **不要 push 到 origin**,等用户指令

---

## 9. 交付物

- `feat(s1)` commit on `codex/phase-s1-cli`(单 commit)
- `docs/development/phase-s1-notes.md`(模仿 phase-h1-notes.md 结构)
- `docs/benchmarks/pytest-s1-stepA.log` / `pytest-s1-stepB.log`
- pyproject + 安装链 / 启动器 / installer / banner / tips / session header / acp_registry / .zhenguo.md 全部切完
- 白名单组合 grep 行数实测 + 与估计值的差异说明,写进 notes §4.3

---

## 10. 给 Codex 的执行入口提示

```
任务:实施 S1 — Songshu rebrand 用户面 CLI 切换
依据:/home/asfos/zhenguo/docs/development/phase-s1-plan.md
分支:codex/phase-s1-cli(基于 6acb08813)
提交前必须:
  1. 完成 §3 全部 15 个 Step
  2. §4 验收项全部通过(或在 notes §5 说明例外)
  3. 写 phase-s1-notes.md,含:
     - 实测的 S1 维度残留 = 0 验证输出
     - S2/S3/S4 维度未变的回归对账(§4.2 表实测)
     - 白名单组合 grep 实测行数(对账 §4.3 估计)
     - 两步 pytest delta(应 ∅)
     - smoke 输出截图或日志片段
  4. 单 commit + commit message 用 §3 Step 15 模板
  5. 不 push remote
完成后等待 Claude 跑 acceptance(重装 + smoke 复测 + grep 残留独立复核 + S2/S3/S4 维度回归对账)
```
