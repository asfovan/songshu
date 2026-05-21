# Phase S2 — Songshu Rebrand 环境变量 + HOME 切换(BREAKING)

> 起草日:2026-05-21
> 上一阶段:S1 已合入 main(merge commit `0085843ce`,包含 `8ca141503` Codex feat + `1525eb764` Claude fixup);S1 分支已删
> 本阶段目标:**49 个 `ZHENGUO_*` OS env + 6 个 `window.__ZHENGUO_*__` JS dunder global + `~/.zhenguo/` HOME 目录 + `--zhenguo-home` CLI flag** 全量翻 `SONGSHU_*` / `~/.songshu/` / `--songshu-home`;**删除**所有 `HERMES_*` 与 `ZHENGUO_*` 的兼容代码(沿 H2 模式 BREAKING)
> 风险:**高**(blast radius:50 env × 141 py 文件,daemon 起不来即业务断)
> 工时预估:1–2 天
> 关联文档:`docs/development/songshu-rebrand-outline.md` §3 S2、`docs/development/phase-s1-notes.md` §10.3(验收 grep 教训)、`docs/development/phase-h2-plan.md`(H 系列 ENV+HOME 范例,本计划镜像)

---

## 1. 立项动因

S0 冻结 49 OS env + 6 JS dunder + 299 HOME 路径文件的命中基线。S1 把用户面 CLI 字面层抹平,但 **env / HOME 一行没动**(回归对账 §4.2 已确认数字与 S0 完全一致)。S2 把这一层一次性翻干净:

1. **49 个 `ZHENGUO_*` OS env var** → `SONGSHU_*`(完整清单见 outline §2.2.1)
2. **6 个前端 JS `window.__ZHENGUO_*__` global** → `window.__SONGSHU_*__`(backend emit + frontend read,outline §2.2.2)
3. **`~/.zhenguo/` HOME 目录** → `~/.songshu/`(string literal + 默认值;config / sessions / kanban / logs 等)
4. **`--zhenguo-home` CLI flag** → `--songshu-home`(install.sh L112、L142、L1367 + install.ps1 + AGENTS.md + docs/deploy.md L127、L128)
5. **H 系列遗留的 `HERMES_*` 兼容 shim**:`zhenguo_constants.py:14-40` 的 `_zhenguo_env()` 函数与 `sync_zhenguo_env_aliases()` 仍在把 `HERMES_<X>` 当 `ZHENGUO_<X>` 的 fallback / mirror,本期顺手清(沿 outline §1.4 决议 B BREAKING)
6. **`ZHENGUO_HAZELNUT` Python 常量 + `HERMES_CADUCEUS` 死代码 alias**(`zhenguo_cli/banner.py:83, 99`):S1 plan §3 Step 7 显式划归 S2 处理。建议新名 `SONGSHU_BANNER`(沿 outline §2.2.1 注 2),`HERMES_CADUCEUS` 直接删除
7. **`docs/deploy.md` 顶部 BREAKING CHANGE 公告**:沿 H2 范式,告诉操作者老 `~/.zhenguo/` + `ZHENGUO_*` 不再读取

S2 **不动**(留给 S3/S4):

- 5 个根 `zhenguo_*.py` 模块名 + `zhenguo_cli/` 包目录名 → S3
- `from zhenguo_X` / `import zhenguo_X` / `zhenguo_cli.Y` 所有 import 引用(579 文件)→ S3
- 函数名 `_zhenguo_env` / `get_zhenguo_home` / `sync_zhenguo_env_aliases` 标识符(Python identifier)→ S3
- 26 个 `zhenguo-*` registry / toolset keys → S4
- 内核技能目录 `skills/autonomous-ai-agents/zhenguo-agent/` + 3 锚点 → S4
- 服务模板 / homebrew / provider 插件目录 → S4
- 仓库 URL `asfovan/zhenguo` → S4

S2 验收必须确认:**S3/S4 维度数字与 S0 / S1 末态完全一致**(§4.2 回归对账)。

---

## 2. 现状盘点(S0 基线 → S1 末态 → S2 目标)

| 维度 | S0 基线 | S1 末态 | S2 目标 |
|---|---|---|---|
| OS env 唯一计数(`ZHENGUO_*`) | 49 | 49 | **0** |
| JS dunder 唯一计数(`__ZHENGUO_*__`) | 6 | 6 | **0** |
| `~/.zhenguo` HOME 路径字面文件数 | 299 | 298 | **0** |
| `--zhenguo-home` flag 引用 | ? | 6 | **0** |
| `HERMES_*` env shim 命中(`zhenguo_constants.py`) | 2 处(L21, L36) | 同 | **0** |
| `ZHENGUO_HAZELNUT` 常量引用 | 4 | 4 | 改名 `SONGSHU_BANNER` |
| `HERMES_CADUCEUS` 死代码 alias | 1 | 1 | **0**(删除) |
| Python import / 模块名 / 测试目录 | 579 / 5 + 包 + 测试目录 | 同 | **与 S1 末态完全一致**(不动) |
| `zhenguo-*` registry keys | 25 (S1 内 `"zhenguo-installer"` 已切) | 25 | **25**(不动) |

**重点 env 用法位置抽样**(S2 执行时跑完整 grep 落 notes):

- `zhenguo_constants.py:14-40` —— `_zhenguo_env()` 函数定义 + `HERMES_*` 兼容回退
- `zhenguo_constants.py:43-78` —— `get_zhenguo_home()` 函数定义,读 `_zhenguo_env("HOME")` 默认 `~/.zhenguo`
- `scripts/install.sh:48` —— `ZHENGUO_HOME="${ZHENGUO_HOME:-$HOME/.zhenguo}"`
- `scripts/install.sh:52` —— `${ZHENGUO_INSTALL_DIR:-${HERMES_INSTALL_DIR:-}}`(H1 遗漏的 `HERMES_INSTALL_DIR` 一并清)
- `scripts/install.ps1:19` —— `[string]$ZhenGuoHome = "$env:LOCALAPPDATA\zhenguo"`(param 名 + 默认值)
- `zhenguo_cli/web_server.py:3458-3460` —— 后端往 HTML 写 `window.__ZHENGUO_*__` 3 处
- `web/vite.config.ts:56-57` —— dev 时同样写 2 处
- `web/src/plugins/registry.ts:101, 106` —— 前端读 `__ZHENGUO_PLUGINS__` / `__ZHENGUO_PLUGIN_SDK__`
- `web/src/lib/dashboard-flags.ts:13-14` —— 读 `__ZHENGUO_DASHBOARD_*__`
- `plugins/kanban/dashboard/plugin_api.py` —— 内嵌 HTML 也有 `__ZHENGUO_*__`
- `zhenguo_cli/banner.py:78, 82, 83, 99, 523, 526` —— `ZHENGUO_HAZELNUT` 定义 + 注释 + 引用,以及 `HERMES_CADUCEUS = ZHENGUO_HAZELNUT` 死 alias

---

## 3. 实施步骤

> **分支**:`codex/phase-s2-env-home`,基于 main 顶部(`0085843ce`)的下游(本 plan commit 入 main 后的 docs commit 父)
> **风格**:**单 commit** 完成全部改动,便于失败整体 revert
> **测试基线**:Step A 沿用 S1 末态(因为 S1 后整体仍 pass);Step B 在 S2 commit 后跑同一调用

### Step 0 — 起分支 + base 记录

```bash
git fetch origin
git checkout main
git log --oneline -3   # 顶部应为 docs(s2) plan commit + S1 merge + S0 merge
git checkout -b codex/phase-s2-env-home
```

把实际 base hash 填进 `phase-s2-notes.md` header。

### Step 1 — `zhenguo_constants.py` ENV 核心层(最先改,因为是所有调用方的中枢)

文件名 `zhenguo_constants.py` 暂留(S3 改名),**内部大改**:

#### 1.1 重写 `_zhenguo_env()` —— 只读 `SONGSHU_*`,删 `HERMES_*` 回退

```python
def _songshu_env(suffix: str, default: str = "") -> str:
    """Read SONGSHU_<suffix>. No legacy fallbacks (BREAKING since S2)."""
    return os.environ.get(f"SONGSHU_{suffix}", default)
```

**注意**:函数名 `_zhenguo_env` 改成 `_songshu_env` 在严格意义上是 Python 标识符(S3 scope),但**这是 ENV 中枢函数,其语义就是"读 SONGSHU_* 环境变量"**。函数名跟着语义走比跟着模块名走更合理。S1 时 Codex 已把 `shutil.which("zhenguo")` 的字面参数(S1)改了,函数名 `_resolve_zhenguo_bin` 留给 S3 —— 同样思路:**字面+语义层 S2 改,标识符 S3 改**。这里把函数**重命名**作为 S2 例外:函数体语义和函数名绑死,分两阶段会有"S2 改 body / S3 改 name"的别扭。**最终决定**:S2 重命名 `_zhenguo_env → _songshu_env`、`sync_zhenguo_env_aliases → sync_songshu_env_aliases`(后者函数体清空或删除,见 1.2)、`get_zhenguo_home → get_songshu_home`,全仓调用方同步切。如果实施时发现这条决定让 commit 过大,可以**回退到"函数名留 S3"** —— 在 notes §6 写清楚选择。

#### 1.2 删 `sync_zhenguo_env_aliases()` 函数体 + 调用

```python
# 删除整个 sync_zhenguo_env_aliases 函数(L24-37)和它的 L40 调用
# 不再把 SONGSHU_* mirror 到 HERMES_*。沿 H2 BREAKING 模式。
```

#### 1.3 重写 `get_zhenguo_home()`(改名 `get_songshu_home()`,见 1.1 决议)

```python
def get_songshu_home() -> Path:
    """Return the Songshu home directory (~/.songshu by default).

    Reads SONGSHU_HOME when set. No legacy fallbacks (BREAKING since S2).
    """
    val = _songshu_env("HOME", "").strip()
    if val:
        return Path(val).expanduser()
    home = Path.home() / ".songshu"
    # (profile fallback warning logic 保留,只把 ~/.zhenguo → ~/.songshu 路径切了)
    ...
```

注意:函数体里有"profile fallback warning"逻辑(L60-78),保留;只改默认目录 `~/.zhenguo` → `~/.songshu`。

#### 1.4 全仓调用方批量切换(`_zhenguo_env` / `sync_zhenguo_env_aliases` / `get_zhenguo_home`)

```bash
# 1) _zhenguo_env → _songshu_env
grep -RIln '\b_zhenguo_env\b' --include='*.py' . | \
  grep -v '^./source/\|^./.venv/\|^./__pycache__\|^./docs/development/phase-' | \
  xargs sed -i 's/\b_zhenguo_env\b/_songshu_env/g'

# 2) sync_zhenguo_env_aliases — 主要是 zhenguo_constants.py 内部 + import,删除即可
grep -RIln '\bsync_zhenguo_env_aliases\b' --include='*.py' .

# 3) get_zhenguo_home → get_songshu_home
grep -RIln '\bget_zhenguo_home\b' --include='*.py' . | \
  grep -v '^./source/\|^./.venv/\|^./__pycache__\|^./docs/development/phase-' | \
  xargs sed -i 's/\bget_zhenguo_home\b/get_songshu_home/g'

# 4) display_zhenguo_home(skills/productivity/google-workspace/scripts/_zhenguo_home.py 内部 helper)
grep -RIln '\bdisplay_zhenguo_home\b' --include='*.py' . | \
  grep -v '^./source/\|^./.venv/\|^./__pycache__\|^./docs/development/phase-' | \
  xargs sed -i 's/\bdisplay_zhenguo_home\b/display_songshu_home/g'
```

跑完 spot-check:

```bash
python -c "from zhenguo_constants import get_songshu_home, _songshu_env; print(get_songshu_home())"
# 期望:打印 ~/.songshu(或 SONGSHU_HOME 环境变量指向的路径)
```

### Step 2 — 49 个 `ZHENGUO_*` env 字面全量翻 `SONGSHU_*`

全仓批量 sed,但**逐文件 review**(env 名命中点散布在 prod、tests、scripts、docs):

```bash
# 1) 列出所有命中文件
grep -RIln '\bZHENGUO_[A-Z_]\+' \
  --include='*.py' --include='*.sh' --include='*.ps1' --include='*.toml' \
  --include='*.md' --include='*.yaml' --include='*.yml' --include='*.json' \
  --include='*.ts' --include='*.tsx' --include='*.js' \
  . | grep -v '^./.venv/\|^./node_modules/\|^./__pycache__\|^./source/\|^./docs/development/phase-' \
    | grep -v '^./docs/development/songshu-rebrand-outline.md' > /tmp/s2-env-files.txt
wc -l /tmp/s2-env-files.txt
```

```bash
# 2) sed —— ZHENGUO_X → SONGSHU_X(全量,不挑 suffix)
xargs sed -i 's/\bZHENGUO_\([A-Z_][A-Z0-9_]*\)/SONGSHU_\1/g' < /tmp/s2-env-files.txt
```

跑完精确验收:

```bash
# 期望 0 行(白名单除外:docs/development/phase-s*、songshu*、立项大纲)
rg -n '\bZHENGUO_[A-Z_]+[A-Z0-9]' \
  --glob '!.git' --glob '!.venv' --glob '!node_modules' --glob '!__pycache__' \
  --glob '!source' --glob '!docs/development/phase-*' \
  --glob '!docs/development/songshu*' --glob '!docs/development/zhenguo-立项大纲.md'
```

注意特殊场景:

- `pyproject.toml` 已无 `ZHENGUO_*`(S1 翻完);跳过
- `docs/development/phase-h*-{plan,notes}.md` / `phase-z*-{plan,notes}.md` 是历史文档,不动(白名单已排除)
- `tests/test_zhenguo_*.py` 文件名 = S3,但**文件内容**里的 `ZHENGUO_*` env 字面 = S2 翻
- `locales/*.yaml` 已无 `ZHENGUO_*`(S1 翻完);本步只确认

### Step 3 — `~/.zhenguo/` HOME 路径字面全量翻 `~/.songshu/`

```bash
# 1) 列出所有命中文件
rg -ln '~/\.zhenguo|\.zhenguo/|\.zhenguo\\|\.zhenguo"|/root/\.zhenguo|/home/[^/]\+/\.zhenguo' \
  --glob '!.git' --glob '!.venv' --glob '!node_modules' --glob '!__pycache__' \
  --glob '!docs/development/phase-*' --glob '!docs/development/songshu*' \
  --glob '!docs/development/zhenguo-立项大纲.md' > /tmp/s2-home-files.txt
wc -l /tmp/s2-home-files.txt
```

```bash
# 2) sed
xargs sed -i 's|\.zhenguo/|.songshu/|g; s|~/\.zhenguo|~/.songshu|g; s|/root/\.zhenguo|/root/.songshu|g; s|"\.zhenguo"|".songshu"|g' < /tmp/s2-home-files.txt
```

**例外清单(不动)**:

- 仓库本身的 checkout 路径 `/home/asfos/zhenguo`(repo dir,S4 GH rename 时由用户决定是否 rename 本地)
- git 历史 commit message 里的 `~/.zhenguo`(只读)
- `docs/development/phase-h*` / `phase-z*` 历史文档

跑完验收:

```bash
rg -n '~/\.zhenguo|\.zhenguo/|\.zhenguo\\' \
  --glob '!.git' --glob '!.venv' --glob '!node_modules' --glob '!__pycache__' \
  --glob '!source' --glob '!docs/development/phase-*' \
  --glob '!docs/development/songshu*' --glob '!docs/development/zhenguo-立项大纲.md'
# 期望 0
```

**注意**:`docs/Local-Setup.md` 里 `/home/asfos/zhenguo` 是本机仓库路径(S4),**保留**;`~/.zhenguo` 是 HOME(S2),**翻**。两者并存,review 时不要无脑替换。

### Step 4 — `--zhenguo-home` CLI flag → `--songshu-home`

```bash
sed -i 's/--zhenguo-home/--songshu-home/g' \
  scripts/install.sh scripts/install.ps1 \
  AGENTS.md docs/deploy.md
```

**保留** install.sh 顶部对老 flag 的提示(如果有)—— H2 笔记说 H1 把 `--hermes-home` 别名删了,本步参考 H2 处理。本期 BREAKING,直接删 `--zhenguo-home`,不留 alias。

### Step 5 — 6 个 JS `window.__ZHENGUO_*__` global → `__SONGSHU_*__`

涉及文件(11 个,含 1 个测试 + 1 个 plugin):

| 文件 | 行号 | 用途 |
|---|---|---|
| `zhenguo_cli/web_server.py` | 3458–3460 | 后端往 dashboard HTML 注入 `__ZHENGUO_SESSION_TOKEN__` / `__ZHENGUO_DASHBOARD_EMBEDDED_CHAT__` / `__ZHENGUO_BASE_PATH__` |
| `web/vite.config.ts` | 56–57 | dev server 同上(`__ZHENGUO_SESSION_TOKEN__` / `__ZHENGUO_DASHBOARD_EMBEDDED_CHAT__`) |
| `web/src/plugins/registry.ts` | 101, 106 | 写 `__ZHENGUO_PLUGINS__` / `__ZHENGUO_PLUGIN_SDK__`(前端 plugin SDK 入口) |
| `web/src/plugins/slots.ts` | ? | 读 `__ZHENGUO_PLUGINS__` |
| `web/src/lib/api.ts` | ? | 读 `__ZHENGUO_SESSION_TOKEN__` / `__ZHENGUO_BASE_PATH__` |
| `web/src/lib/dashboard-flags.ts` | 13–14 | 读 `__ZHENGUO_DASHBOARD_*__` |
| `web/src/lib/gatewayClient.ts` | ? | 读 `__ZHENGUO_*__` |
| `web/src/components/ChatSidebar.tsx` | ? | 读 |
| `web/src/pages/ChatPage.tsx` | ? | 读 |
| `plugins/kanban/dashboard/plugin_api.py` | ? | 内嵌 HTML 注入 + 读 |
| `plugins/kanban/dashboard/dist/index.js` | ? | 编译后的 plugin bundle,会被 `npm run build` 重打;也可手动 sed |
| `tests/zhenguo_cli/test_dashboard_token.py` | 45 | 测试断言 `__ZHENGUO_SESSION_TOKEN__` 出现在响应里 —— 同步切 |

```bash
# 一把全切
rg -l '__ZHENGUO_[A-Z_]+__' \
  --glob '!.git' --glob '!.venv' --glob '!node_modules' --glob '!__pycache__' \
  --glob '!docs/development/phase-*' --glob '!docs/development/songshu*' \
  --glob '!docs/development/zhenguo-立项大纲.md' \
  | xargs sed -i 's/__ZHENGUO_\([A-Z_]\+\)__/__SONGSHU_\1__/g'
```

跑完:

```bash
# 期望 0
rg -n '__ZHENGUO_[A-Z_]+__' --glob '!docs/development/phase-*' --glob '!docs/development/songshu*'
```

`plugins/kanban/dashboard/dist/index.js` 是 bundle,严格意义上应该 `npm run build` 重新打;但 sed 本身也对(简单字符串替换,bundle 内部不会用到 source map)。S2 后跑一次前端 build 确认即可。

### Step 6 — `ZHENGUO_HAZELNUT` Python 常量 + `HERMES_CADUCEUS` 死 alias

`zhenguo_cli/banner.py`:

- L78 区域注释 `# ZHENGUO_HAZELNUT — line-art squirrel hero...` → `# SONGSHU_BANNER — line-art squirrel hero...`(常量重命名后注释也更顺)
- L82 注释 ``HERMES_CADUCEUS` alias still re-exports it`` → **删除整行**(死 alias 要删)
- L83 `ZHENGUO_HAZELNUT = r"""..."""` → `SONGSHU_BANNER = r"""..."""`
- L99 `HERMES_CADUCEUS = ZHENGUO_HAZELNUT` → **整行删除**
- L523, L526 引用 `ZHENGUO_HAZELNUT` → `SONGSHU_BANNER`

如果 `HERMES_CADUCEUS` 在仓库其它地方被引用,删除前 grep 确认:

```bash
rg -n 'HERMES_CADUCEUS' --glob '!docs/development/phase-h*'
# 期望:仅 banner.py:99 一处(自引);无外部引用
```

### Step 7 — `docs/deploy.md` BREAKING CHANGE 公告(沿 H2 §3 Step 9 范式)

在 `docs/deploy.md` 顶部(标题之后、§1 之前)插入:

```markdown
> **BREAKING CHANGE (Phase S2, 2026-05-21)**:本仓库不再读取
> `ZHENGUO_*` 环境变量或 `~/.zhenguo/` 兼容路径。
>
> - 若你 `.bashrc` / `.zshrc` / systemd unit / 镜像里设置了任何 `ZHENGUO_*`(`ZHENGUO_HOME` / `ZHENGUO_AGENT_API_KEY` / `ZHENGUO_DASHBOARD_TOKEN` 等):
>   全部改成 `SONGSHU_*`,或删除(`SONGSHU_HOME` 缺省即 `~/.songshu/`)。
> - 若 `~/.zhenguo/` 下有真实运行数据(config / sessions / kanban / logs / .env):
>   `mv ~/.zhenguo ~/.songshu`,本仓库不再自动搬迁。
> - install.sh / install.ps1 的 `--zhenguo-home` flag 已删除,改用 `--songshu-home`。
> - 前端 dashboard 通过 `window.__SONGSHU_*__` global 接收 session token / base path,若有第三方脚本读 `window.__ZHENGUO_*__` 需同步切。
>
> 同上一次 H 系列 `HERMES_*` → `ZHENGUO_*` 切换(Z1 / H2),本次也无兼容窗口。
```

如果 `docs/deploy.md` 已经有 H2 时代的 BREAKING CHANGE 段(读 `~/.hermes`),review 看是否要把那段移到"历史"section,本次的放最顶。

### Step 8 — 跑两步 pytest + 写 notes

Step A 基线:**沿用 S1 末态**(`0085843ce`)跑一次 `pytest`,记 K_base
Step B:S2 commit 后跑同一调用,记 K_after
期望 K_after \ K_base = ∅(任何机械漏改导致的失败立即修复)

`docs/development/phase-s2-notes.md` 结构参考 `phase-s1-notes.md`。

### Step 9 — Commit

单 commit:

```text
feat(s2): rename ZHENGUO_* → SONGSHU_* + ~/.zhenguo → ~/.songshu (BREAKING)

Touches the entire env / HOME layer. *not* Python module names, *not*
imports, *not* registry/toolset keys (S3/S4 scope):

  - 49 OS env vars: ZHENGUO_HOME / ZHENGUO_AGENT_API_KEY /
    ZHENGUO_DASHBOARD_TOKEN / ... → SONGSHU_*. Complete list per
    phase-s0-notes §2.2.1.
  - 6 frontend JS dunder globals: window.__ZHENGUO_*__ → __SONGSHU_*__
    (backend emit in zhenguo_cli/web_server.py:3458-3460 + vite.config.ts
    + plugins/kanban/dashboard, frontend read in web/src/lib/* +
    web/src/plugins/*).
  - HOME directory: ~/.zhenguo → ~/.songshu (string literals + default
    values everywhere).
  - CLI flag: --zhenguo-home → --songshu-home (install.sh + install.ps1
    + AGENTS.md + docs/deploy.md).
  - zhenguo_constants.py:
    * Drop _zhenguo_env() HERMES_<X> fallback (H-series tail cleanup)
    * Drop sync_zhenguo_env_aliases() (no more ZHENGUO_* → HERMES_* mirror)
    * Rename helper functions: _zhenguo_env / get_zhenguo_home /
      sync_zhenguo_env_aliases (these are bound to env semantics; cleaner
      to flip with env layer instead of S3 module-name layer)
  - Banner.py: ZHENGUO_HAZELNUT Python const → SONGSHU_BANNER;
    HERMES_CADUCEUS dead alias deleted.
  - docs/deploy.md: BREAKING CHANGE notice at top.

BREAKING CHANGES:
  - Any user with ZHENGUO_HOME / ZHENGUO_* in their shell, systemd unit,
    .env, or image must rename to SONGSHU_*.
  - Users with ~/.zhenguo/ data must `mv ~/.zhenguo ~/.songshu`.
  - HTTP / third-party scripts reading window.__ZHENGUO_*__ must read
    __SONGSHU_*__ instead.
  - install.sh / install.ps1 --zhenguo-home flag removed.

Base: <S2 plan docs commit> (parent: S1 merge 0085843ce)
```

不 push remote。

---

## 4. 验收

> **本次验收 grep 全面采用宽 `\bzhenguo\b` + 白名单 `-v` 过滤**(沿 S1 fixup §10.3 教训)。

### 4.1 S2 范围维度残留(target: 0)

```bash
# A. OS env: 0 ZHENGUO_* unique
rg -o '\bZHENGUO_[A-Z_]+[A-Z0-9]' --no-filename \
  --glob '!.git' --glob '!.venv' --glob '!node_modules' --glob '!__pycache__' \
  --glob '!docs/development/phase-*' --glob '!docs/development/songshu*' \
  --glob '!docs/development/zhenguo-立项大纲.md' \
  | sort -u | wc -l
# 期望 0

# B. JS dunders: 0 __ZHENGUO_*__ unique
rg -o '__ZHENGUO_[A-Z_]+__' --no-filename \
  --glob '!.git' --glob '!.venv' --glob '!node_modules' --glob '!__pycache__' \
  --glob '!docs/development/phase-*' --glob '!docs/development/songshu*' \
  | sort -u | wc -l
# 期望 0

# C. HOME path literal
rg -n '~/\.zhenguo|\.zhenguo/|\.zhenguo\\' \
  --glob '!.git' --glob '!.venv' --glob '!node_modules' --glob '!__pycache__' \
  --glob '!docs/development/phase-*' --glob '!docs/development/songshu*' \
  --glob '!docs/development/zhenguo-立项大纲.md' \
  | wc -l
# 期望 0

# D. CLI flag
rg -n '\-\-zhenguo-home' \
  --glob '!docs/development/phase-*' --glob '!docs/development/songshu*'
# 期望 0

# E. HERMES_* shim residue in zhenguo_constants.py
rg -n 'HERMES_' zhenguo_constants.py
# 期望:0(若 HERMES_CADUCEUS 死 alias 已删,该文件应完全没有 HERMES_)

# F. ZHENGUO_HAZELNUT / HERMES_CADUCEUS
rg -n 'ZHENGUO_HAZELNUT|HERMES_CADUCEUS' \
  --glob '!docs/development/phase-*' --glob '!docs/development/songshu*'
# 期望 0

# G. 宽 zhenguo 残留(envvar/HOME 维度过滤后,看是否还有其它 env-like 命中)
rg -n '\bzhenguo\b' \
  --glob '!.git' --glob '!.venv' --glob '!node_modules' --glob '!__pycache__' \
  --glob '!*.egg-info' --glob '!build' --glob '!dist' \
  --glob '!docs/development/phase-*' --glob '!docs/development/songshu*' \
  --glob '!docs/development/zhenguo-立项大纲.md' --glob '!*.log' \
  --glob '!packaging/homebrew/*' --glob '!docs/benchmarks/latency-z5-pre.md' \
  | rg -v '/home/asfos/zhenguo|asfovan/zhenguo|github\.com.*zhenguo|asfovan\.github\.io/zhenguo|tmux.*zhenguo-gateway|/tmp/zhenguo-gateway|zhenguo-(gateway|dashboard|acp|agent|api|cli|cron|mcp|tools|migration|locale|telegram|feishu|email|update|theme|webhook|wecom|installer|setup|custom|sidebar|api-server|memory-store|node-extract|z0-bench|z0-gateway|skill-authoring|tui-commands|wsl)|zhenguo_cli\.|from zhenguo_|import zhenguo_|zhenguo_(bootstrap|constants|state|time|logging)\b|metadata.*zhenguo|"name": "zhenguo-agent"|skills/autonomous-ai-agents/zhenguo-agent|setup_open_webui|openwebui|run_tests\.sh|hosts\.zhenguo|startswith\("zhenguo-"\)|立项大纲|songshu_dashboard_token|songshu = "zhenguo_cli|zhenguo_cli/auth|zhenguo_cli/banner|zhenguo_cli/main|tests/zhenguo_cli/|test_zhenguo_'
# 期望 0
```

### 4.2 S3/S4 维度回归(必须与 S1 末态完全一致)

| 维度 | S0/S1 基线 | S2 后期望 |
|---|---|---|
| Python import 文件数(`from zhenguo_`/`import zhenguo_`/`zhenguo_cli.`) | 579 | **579**(不变) |
| 5 个根 `zhenguo_*.py` 模块文件存在 | 是 | **是** |
| `zhenguo_cli/` / `tests/zhenguo_cli/` / `tests/zhenguo_state/` 包目录 | 存在 | **存在** |
| `agent/transports/zhenguo_tools_mcp_server.py` 模块文件 | 存在 | **存在** |
| 25 个 `zhenguo-*` registry keys 唯一计数 | 25 | **25** |
| 内核技能目录 `skills/autonomous-ai-agents/zhenguo-agent/` | 存在 | **存在** |
| `metadata.zhenguo:` SKILL.md namespace 命中 | N (S0 未单算,S2 取 S1 后实测为基线) | **不变** |

任何**减少**视为 S2 越界;任何**增加**视为不期望的回归。

### 4.3 白名单组合 grep 行数(每阶段对账)

S0 基线:12,887 行(outline §5.1)
S1 末态:11,660(Codex 报)/ 10,609(我用更严过滤复测)/ 10,000±200(Claude fixup 后 117 文件再降)
S2 估计:**~5,000 行**(env+HOME 是大头,占 S1 末态的 ~一半)

S2 实测填进 notes,比对估计。

### 4.4 关键 Smoke

| 项 | 命令 | 期望 |
|---|---|---|
| 重装 + 启动 | `pip install -e . && songshu --version` | 仍正常 |
| HOME 缺省 | `unset SONGSHU_HOME; songshu --version` 在新机或临时 `HOME=$(mktemp -d)` 下 | 落在 `~/.songshu/` |
| 显式 HOME | `SONGSHU_HOME=/tmp/test-songshu songshu doctor`(轻量自检命令) | 落在 `/tmp/test-songshu/` |
| 不读老环境变量 | `ZHENGUO_HOME=/tmp/oldfoo songshu doctor` | **忽略**,落在默认 `~/.songshu/` |
| dashboard 启动 + cookie + JS | `songshu dashboard --port 9919` → `curl /api/status` → 浏览器 inspect `window.__SONGSHU_SESSION_TOKEN__` | HTTP 200;`__SONGSHU_*__` 在源码里;旧 `__ZHENGUO_*__` 0 处 |
| install.sh 静态检查 | `bash -n scripts/install.sh` | 退出码 0 |
| install.ps1 静态检查 | 至少 `Get-Content scripts/install.ps1 \| Out-Null` 或 `pwsh -NoProfile -Command "Invoke-ScriptAnalyzer ..."` | 无 Error |
| `songshu config get/set` | `songshu config set HTTPS_PROXY http://localhost:7890 && songshu config get HTTPS_PROXY` | 写入 `~/.songshu/.env` 并回读 |

### 4.5 两步 Pytest

- Step A:S1 末态(`0085843ce`)跑 `pytest --maxfail=0 -q -p no:cacheprovider`,记 K_base
- Step B:S2 commit 后跑同一调用,记 K_after
- 期望 K_after \ K_base = ∅(否则逐项分类为"机械漏改"必修 / "已知 xdist flake")
- 日志:`docs/benchmarks/pytest-s2-stepA.log` / `pytest-s2-stepB.log`

---

## 5. 风险与缓解

| 风险 | 概率 | 影响 | 缓解 |
|---|---|---|---|
| `ZHENGUO_*` env 漏改 → daemon/test fixture 读不到默认 | 高(预期可控) | 高 | §4.1.A 期望唯一计数为 0;两步 pytest 兜底;失败 = 整体 revert |
| `~/.zhenguo` HOME 漏改 → 配置/sessions/kanban 读老路径写新路径(数据分裂) | 中 | 高 | 全仓 grep §4.1.C;新机干净起 + 显式 HOME smoke 测试 |
| `_zhenguo_env` / `get_zhenguo_home` 函数重命名扫漏 | 中 | 高 | grep `\b_zhenguo_env\b\|\bget_zhenguo_home\b` 期望 0;pytest collect 兜底 |
| H 系列 shim 删除后某个 H 历史代码路径仍在读 `HERMES_*` | 低 | 中 | `rg 'HERMES_' zhenguo_constants.py` 期望 0;全仓 `rg 'os\.environ.*HERMES_' --type py` 应零 |
| `HERMES_CADUCEUS` 死 alias 被外部依赖(unlikely 但要确认) | 低 | 低 | Step 6 删除前 grep 全仓引用 |
| JS dunder 切换后前端构建缓存 stale(`web/dist/` 旧 bundle 仍含 `__ZHENGUO_*__`) | 中 | 中 | S2 commit 前清 `web/dist/` 或 `web/node_modules/.cache/` 并跑 `npm run build` 重打 |
| install.ps1 PowerShell 路径反斜杠转义 sed 误伤 | 中 | 中 | 改完跑 `pwsh -NoProfile -Command "Get-Content scripts/install.ps1 \| Out-Null"` 静态检查 |
| 老用户`.env` / systemd unit 还在用 `ZHENGUO_HOME` | 高(预期) | 中(BREAKING 已公告) | docs/deploy.md BREAKING CHANGE 段 + commit message;**不**做兼容窗口 |
| Bundle 文件 `plugins/kanban/dashboard/dist/index.js` 改不干净 | 低 | 低 | sed 后 grep 验收;或 `npm run build` plugin 子项目重打(若有) |
| 大批量 sed 误伤注释里看似 `ZHENGUO_X` 但意图保留的字符串 | 低 | 低 | review 关键 prod 文件 diff;特别看 `zhenguo_constants.py` / `zhenguo_cli/config.py` |
| 上游 sync 期间触发巨量冲突 | 中 | 高 | S 系列期间冻结 `git fetch upstream` |

**回退**:S2 单 commit,`git revert <commit>` 即可整体退到 S1 末态(`0085843ce`)。

---

## 6. 测试基线策略

- Step A 基线:在 `0085843ce`(main 当前顶 = S1 merge)跑 `pytest --maxfail=0 -q -p no:cacheprovider -n auto` 一次,记 K_base
- 预期失败集合应与 S1 末态相同(7 个 flake:5 LSP + 2 env_passthrough)
- Step B 在 S2 commit 后跑同一组,K_after \ K_base = ∅
- 关键回归:**daemon 启动**(`zhenguo_cli/main.py` 起 `songshu dashboard`)、**config get/set**(写 `~/.songshu/.env`)、**session token round-trip**(dashboard cookie + `window.__SONGSHU_SESSION_TOKEN__`)

---

## 7. 上游 sync 约束

S 系列期间不要 `git fetch upstream && git merge upstream/main`,直到 S4 完成。S2 期间不开放。

---

## 8. 提交规约

- **分支**:`codex/phase-s2-env-home`,基于 main 顶部(docs(s2) plan 入 main 后的顶)
- **commit 风格**:单一 feat commit,subject `feat(s2): rename ZHENGUO_* → SONGSHU_* + ~/.zhenguo → ~/.songshu (BREAKING)`
- **commit body**:Step 9 给的模板,含 BREAKING CHANGES 段
- **merge 风格**:`--no-ff merge: phase s2 ENV + HOME rename`,沿 S0/S1 形式
- **不要 push 到 origin**,等用户指令

---

## 9. 交付物

- `feat(s2)` commit on `codex/phase-s2-env-home`(单 commit)
- `docs/development/phase-s2-notes.md`(模仿 `phase-s1-notes.md` 结构,**重点**:§3.5 S3/S4 维度回归对账 + §3.6 白名单组合 grep 实测 + §4 两步 pytest delta + §5 smoke 输出 + §6 关键决策记录如函数重命名取舍 + §10 给 S3 的预提醒)
- `docs/benchmarks/pytest-s2-stepA.log` / `pytest-s2-stepB.log`
- 49 env / 6 dunder / HOME / flag / banner const / HERMES shim / docs BREAKING 全部切完
- 白名单组合 grep 实测 + 与估计 ~5,000 的差异说明

---

## 10. 给 Codex 的执行入口提示

```
任务:实施 S2 — Songshu rebrand 环境变量 + HOME 切换(BREAKING)
依据:/home/asfos/zhenguo/docs/development/phase-s2-plan.md
分支:codex/phase-s2-env-home(基于 main 顶部)
提交前必须:
  1. 完成 §3 全部 9 个 Step
  2. §4 验收项全部通过(§4.1.A/B/C/D/E/F/G 全为 0;§4.2 S3/S4 维度数字与 S1 末态完全一致)
  3. 写 phase-s2-notes.md,含:
     - 实测的 S2 维度残留 = 0 验证输出
     - S3/S4 维度回归对账(§4.2 表实测)
     - 白名单组合 grep 实测行数(对账 §4.3 估计 ~5,000)
     - 两步 pytest delta(应 ∅)
     - smoke 输出(songshu --version / dashboard / config / 显式 HOME / 忽略老 env)
     - §6 关键决策记录:函数重命名(_zhenguo_env / get_zhenguo_home)是否提前到 S2,或留 S3
  4. 单 commit + commit message 用 §3 Step 9 模板,含 BREAKING CHANGES 段
  5. docs/deploy.md 顶部 BREAKING CHANGE 公告就位
  6. 不 push remote
完成后等待 Claude 跑 acceptance(独立 grep + smoke 复测 + S3/S4 维度回归对账)
```

**关键提醒(吸收 S1 教训)**:
- 验收 grep 不再用 `\b<命令前缀白名单>\b`;**直接 `\bzhenguo\b` + 白名单 `-v` 过滤**
- §4.1.G 的宽 `\bzhenguo\b` grep 是兜底防漏,期望 0 行;若发现 S2 范围内仍有 `zhenguo` 字面,逐条分类 fix
- S2 BREAKING 影响极大,docs/deploy.md 公告必须完整,commit body 也要包含同样的迁移指令
