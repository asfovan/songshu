# Phase Z7 — 彻底清除 Hermes/Nous 残留 计划

> 起草日:2026-05-18
> 状态:已完成分支验证(2026-05-19);未提交、未合并
> 前置:Phase Z1(改名 hermes → zhenguo)已完成。
> 项目状态:**无 hermes 老用户**(由 fork owner 在 2026-05-18 确认),
>            无 Nous Research 使用方,无历史 `~/.zhenguo/config.yaml` 兼容包袱以外的迁移需求。
> 工时预估:1-2 天(单人)
> 大纲对应:此为收尾性清理 Phase,无单独的大纲条目

---

## 1. 目标

把 Z1 改名运动遗留下来的三类残留一次性清干净:

1. **Nous Research 集成全部拔除** — `nous_subscription.py` 整文件、`auth.py` 里的 Nous OAuth 路径、provider 注册里的 `"nous"` 分支、CLI/README/dashboard 提到 Nous 的所有地方。
2. **Legacy hermes-service 检测代码移除** — `gateway.py` 里专门识别 pre-Z1 `hermes.service` 的扫描和 prompt 路径,以及 doctor / main 里的调用点。
3. **Toolset 注册表 `hermes-*` 系列 key 重命名为 `zhenguo-*`** — `toolsets.py` 注册表 + 所有读取方 + 测试,并加 migration 兼容旧 config.yaml。

## 2. 不做的

- 不动 `gateway.py` 里 `zhenguo_cli.main gateway` 等**自家进程匹配 marker**(只删 `hermes_cli.main gateway` 这几条)
- 不改 `providers/base.py` 的 HTTP **User-Agent**(`hermes-cli/<ver>`) — 某些 provider WAF 可能就认这个 UA,留作后续 Phase 在确认每家服务方都接受新 UA 后单独迁移
- 不改 `web/src/i18n/*` 里残留的 `documentation` / `openDocumentation` 等已被前一轮删 Documentation tab 失效的字符串 — 不影响功能,留作日后顺手清
- 不动 `docs/development/phase-h*.md` 系列历史 plan/notes — 那些是历史记录

## 3. 设计前提(必读)

### 3.1 无线上老用户

fork owner 已确认这个 fork(`asfovan/zhenguo`)**没有任何从 pre-Z1 hermes 装机升级而来的用户**。
这意味着:

- 不需要保留兼容 `~/.config/systemd/user/hermes.service` 的检测代码
- 不需要保留兼容 `hermes_cli.main gateway` 这种 ExecStart 字面量
- 不需要在 `auth.py` 里继续维护 hermes-era 的 share-state 迁移逻辑(如果有)

### 3.2 Nous Research 不被使用

fork owner 不用 Nous 的 inference 服务,也不打算让任何下游用户用 Nous。所以:

- Nous OAuth 登录入口可以删
- Nous portal / inference URL 常量可以删
- provider 注册表里 `"nous"` 这个 provider 整条可以删
- `nous_subscription.py` 里的订阅 / 计费 / agent key minting 整文件可以删

### 3.3 上游合并冲突的风险

`asfovan/zhenguo` 如果将来想从 `nousresearch/hermes-agent` 上游同步 commits,这次清理会引入
**持续的、大面积的合并冲突**。fork owner 已知该风险并接受。后续如果改主意要重新合 Nous 回来,
按本 plan 反向操作即可,工作量类似。

### 3.4 Toolset 重命名的 migration 必要性

虽然没有老 hermes 用户,但**有当前在用 zhenguo 的用户(包括 fork owner 自己)**,他们的
`~/.zhenguo/config.yaml` 已经写着 `toolsets: ["hermes-cli"]`(继承自默认值)。直接改注册表
key 会让这些用户升级后 toolset 解析失败 → 工具集变空 → 所有工具不可用。**必须加 migration**
让旧 key 名继续可解析。

---

## 4. Task A — 移除 Nous Research 集成

### 4.1 直接删除的文件

```
zhenguo_cli/nous_subscription.py        # 整文件 (29 KB)
```

### 4.2 `zhenguo_cli/auth.py` 剔除范围

通过 `grep -n "nous\|NOUS" zhenguo_cli/auth.py` 定位下列结构,**整段删除**:

| 行号(2026-05-18 抓取,执行时以最新为准) | 内容 | 处理 |
|---|---|---|
| 66-71 | `DEFAULT_NOUS_PORTAL_URL` / `DEFAULT_NOUS_INFERENCE_URL` / `DEFAULT_NOUS_CLIENT_ID` / `DEFAULT_NOUS_SCOPE` / `DEFAULT_AGENT_KEY_MIN_TTL_SECONDS` 等 NOUS 前缀常量 | 全删 |
| 750-752 | `providers["nous"] = systems["nous_portal"]` 与相关 active_provider 计算 | 删 nous 分支,保留其它 provider 处理 |
| 3125-3500+ | `_nous_shared_*` / `refresh_nous_oauth_*` / `_merge_shared_nous_*` / `_read_shared_nous_state` / `_try_import_shared_nous_state` 等 OAuth 函数 + 常量 `NOUS_SHARED_STORE_FILENAME` | 整组删 |
| 3424, 3431, 3458, 3479, 3486 等 | `provider="nous"` 作为 AuthError 字段 | 整个抛出 AuthError 的调用链如果只服务 Nous,跟函数一起删;如果是通用错误处理路径,改为不再带 nous 标识 |
| 3745 附近 | `state.get("client_id", "hermes-cli")` — 这是 Nous shared store 反序列化 | 跟函数一起删 |

**做法**:删干净后跑 `python -c "import zhenguo_cli.auth"`,看有没有未定义引用。

### 4.3 dashboard 侧 Nous 入口

- `web/src/` 下搜 `nous` / `Nous` — 通常在 EnvPage 的 provider 列表或登录页里。整段删,涉及 i18n string 跟着删。
- dashboard 编译后产物需重建一次(`cd web && npm run build`),由 Phase Z7 commit message 提示用户(也可借助 commit `24a746716` 的 `zhenguo update` 自动重建逻辑)。

### 4.4 散落引用清单(grep 命令本身)

```
grep -rn -E "nous|nousresearch|NOUS_" --include="*.py" --include="*.ts" --include="*.tsx" \
    --include="*.yaml" --include="*.md" --include="*.sh" \
    /home/asfos/zhenguo \
    | grep -vE "node_modules|web_dist|/docs/development/phase-[hz]"
```

预计涉及文件(2026-05-18 抓取):

```
zhenguo_cli/nous_subscription.py       # 整删
zhenguo_cli/auth.py                    # 段删 (见 4.2)
zhenguo_cli/dump.py                    # 删 NOUS_API_KEY 行 (L256)
zhenguo_cli/providers.py               # 删 nous provider 注册
zhenguo_cli/main.py                    # 删 --client-id 参数 (L9119, L9465);删 zhenguo login nous 子命令
zhenguo_cli/inventory.py               # 删 nous 分支
zhenguo_cli/model_catalog.py           # 删 nous 模型条目
zhenguo_cli/kanban.py                  # 检查是否仅是 user-agent 字串
zhenguo_cli/kanban_db.py               # 同上
zhenguo_cli/voice.py                   # 检查
zhenguo_cli/tools_config.py            # 删 nous 相关 default-off / configurable 条目
zhenguo_cli/gateway.py                 # 检查 (subscription drain 等)
zhenguo_state.py                       # 检查 (state schema 里有没有 nous_*)
cli.py                                 # 删 nous 分支
run_agent.py                           # 删 provider 分支
toolset_distributions.py               # 删 nous 相关 toolset 分发
trajectory_compressor.py               # 检查是否仅是注释
README.md / README.zh-CN.md / UPSTREAM.md / BENCHMARKS.md   # 改营销文案
```

每个文件**单独 commit** 或同主题合 commit,Codex 自己判断粒度。提交时确保:
- 删除后 `pytest tests/` 全绿(测试里 Nous 相关 testcase 一起删)
- `python -m zhenguo_cli.main --help` 不报 ImportError
- dashboard 重建后能正常启动(`/api/dashboard/plugins/rescan` 200)

### 4.5 验证

```bash
# 1. 仓内不再有 nous 字面
grep -rnE "\bnous\b|\bNOUS\b" --include="*.py" --include="*.ts" --include="*.tsx" \
    /home/asfos/zhenguo \
    | grep -vE "node_modules|web_dist|/docs/development/phase-z[1-7]" \
    || echo "✓ no nous refs"

# 2. 测试通过
cd /home/asfos/zhenguo && pytest -x

# 3. CLI 自检
python -m zhenguo_cli.main --help
python -m zhenguo_cli.main doctor 2>&1 | grep -i nous && echo "✗ doctor still mentions nous" || echo "✓"

# 4. dashboard 重建并启动
cd web && npm run build
systemctl --user restart zhenguo-dashboard
sleep 2
ss -tlnp | grep 9119
```

---

## 5. Task B — 移除 Legacy hermes-service 检测代码

### 5.1 范围

`gateway.py:1530-1665` 一整段(约 130 行),具体包括:

- 常量 `_LEGACY_SERVICE_NAMES`、`_LEGACY_UNIT_EXECSTART_MARKERS`
- 函数 `_legacy_unit_search_paths()`、`_find_legacy_hermes_units()`、`has_legacy_hermes_units()`
- `_offer_to_remove_legacy_units()`(如有) — gateway.py:2411 附近

### 5.2 调用点清理

- `main.py` 里两处调用 `has_legacy_hermes_units()` / `supports_systemd_services()`(约 L7649、L7777、L8160 — 以执行时实际抓取为准)
- `doctor.py:157-186` 的 `check_warn` legacy gateway 警告(注意:这处现在的检测的是 zhenguo-gateway 的 linger 状态,不是 hermes 残留 — **只删 hermes 残留部分**,linger 检查保留)

### 5.3 验证

```bash
# 1. 仓内不再有 hermes.service 字面引用
grep -rnE 'hermes\.service|_LEGACY_SERVICE|_LEGACY_UNIT|_find_legacy_hermes' /home/asfos/zhenguo \
    --include="*.py" \
    | grep -vE "/docs/development/phase-z[1-7]" \
    || echo "✓"

# 2. 启动 gateway 不报错
zhenguo gateway --help
```

---

## 6. Task C — Toolset 注册表 `hermes-*` → `zhenguo-*` 重命名 + Migration

### 6.1 注册表本体

`toolsets.py:340-410` 的 dict keys(7 条),按下表重命名:

| 旧 key | 新 key |
|---|---|
| `hermes-cli` | `zhenguo-cli` |
| `hermes-cron` | `zhenguo-cron` |
| `hermes-telegram` | `zhenguo-telegram` |
| `hermes-email` | `zhenguo-email` |
| `hermes-feishu` | `zhenguo-feishu` |
| `hermes-wecom` | `zhenguo-wecom` |
| `hermes-wecom-callback` | `zhenguo-wecom-callback` |

同时把每个 `description` 字段里的 `hermes-cli` / `hermes` 字样改成 `zhenguo`(注释里也改)。

### 6.2 所有读取方同步

执行时跑这个 grep 拿到完整列表:

```bash
grep -rn -E "['\"](hermes-cli|hermes-cron|hermes-telegram|hermes-email|hermes-feishu|hermes-wecom)" \
    --include="*.py" /home/asfos/zhenguo \
    | grep -vE "/docs/development/phase-z[1-7]"
```

预计文件(2026-05-18 抓取):

```
zhenguo_cli/config.py:376              # DEFAULT_CONFIG["toolsets"] = ["hermes-cli"]  → ["zhenguo-cli"]
zhenguo_cli/dump.py:291                # fallback ["hermes-cli"]  → ["zhenguo-cli"]
zhenguo_cli/platforms.py:22-onwards    # default_toolset="hermes-cli" → "zhenguo-cli";其余 hermes-telegram 等同步
zhenguo_cli/nous_subscription.py:25    # 已在 Task A 整文件删,本表无效
zhenguo_cli/tools_config.py            # L1052, L1062, L1095, L1251 等注释 + 平台 toolset 检测列表
zhenguo_cli/cli.py:13941               # 注释
zhenguo_cli/model_tools.py:355         # 注释
tools/delegate_tool.py:468, 471, 942   # 注释 + composite toolset 展开示例
```

### 6.3 Migration 代码

在 `zhenguo_cli/config.py::load_config()` 里(Z6 已经收敛过这块,加新逻辑务必和谐),
**读取 config.yaml 后立即跑一遍 key 重写**:

```python
# Phase Z7 migration: rename hermes-* toolset keys to zhenguo-*.
# Triggered once per load_config call;不修改 disk,只改 in-memory dict。
# 如需持久化(避免每次 load 都跑),由 save_config 路径捎带写回,但这非必须。
_TOOLSET_KEY_MIGRATION = {
    "hermes-cli": "zhenguo-cli",
    "hermes-cron": "zhenguo-cron",
    "hermes-telegram": "zhenguo-telegram",
    "hermes-email": "zhenguo-email",
    "hermes-feishu": "zhenguo-feishu",
    "hermes-wecom": "zhenguo-wecom",
    "hermes-wecom-callback": "zhenguo-wecom-callback",
}

def _migrate_legacy_toolset_keys(cfg: Dict[str, Any]) -> None:
    """In-place rewrite of Z1-era hermes-* toolset keys to zhenguo-* names.

    Applied to top-level `toolsets`, `disabled_toolsets`, and per-platform
    `platform_toolsets`. Idempotent.
    """
    def _rewrite(seq: list) -> list:
        return [_TOOLSET_KEY_MIGRATION.get(x, x) for x in seq]

    if isinstance(cfg.get("toolsets"), list):
        cfg["toolsets"] = _rewrite(cfg["toolsets"])
    if isinstance(cfg.get("disabled_toolsets"), list):
        cfg["disabled_toolsets"] = _rewrite(cfg["disabled_toolsets"])
    platform_toolsets = cfg.get("platform_toolsets")
    if isinstance(platform_toolsets, dict):
        for platform, tsl in list(platform_toolsets.items()):
            if isinstance(tsl, list):
                platform_toolsets[platform] = _rewrite(tsl)
```

调用点:`load_config()` 在 `_deep_merge(DEFAULT_CONFIG, user_config)` 之后、return 之前。

**save_config 不主动重写 yaml**(保持 disk 不可见副作用最小)。下次用户在 dashboard ConfigPage 改任何字段时,save_config 会把 in-memory 的新 key 写回 disk,自然完成持久化。

### 6.4 测试更新

```
tests/test_toolsets.py                   # L222 "hermes-cli" → "zhenguo-cli"
tests/zhenguo_cli/test_tools_config.py   # L94, L132 同步
tests/zhenguo_cli/test_config.py         # 新加一个 test_migrate_legacy_toolset_keys
```

新 test 至少覆盖:

```python
def test_migrate_legacy_toolset_keys_top_level():
    cfg = {"toolsets": ["hermes-cli", "spotify"]}
    _migrate_legacy_toolset_keys(cfg)
    assert cfg["toolsets"] == ["zhenguo-cli", "spotify"]

def test_migrate_legacy_toolset_keys_disabled_and_platform():
    cfg = {
        "disabled_toolsets": ["hermes-telegram"],
        "platform_toolsets": {"cli": ["hermes-cli", "homeassistant"]},
    }
    _migrate_legacy_toolset_keys(cfg)
    assert cfg["disabled_toolsets"] == ["zhenguo-telegram"]
    assert cfg["platform_toolsets"]["cli"] == ["zhenguo-cli", "homeassistant"]

def test_migrate_legacy_toolset_keys_idempotent():
    cfg = {"toolsets": ["zhenguo-cli"]}
    _migrate_legacy_toolset_keys(cfg)
    _migrate_legacy_toolset_keys(cfg)
    assert cfg["toolsets"] == ["zhenguo-cli"]
```

### 6.5 验证

```bash
# 1. 仓内 hermes-cli 等只在 docs 历史 plan 里出现,代码里不再有
grep -rnE "['\"](hermes-cli|hermes-cron|hermes-telegram|hermes-email|hermes-feishu|hermes-wecom)" \
    --include="*.py" /home/asfos/zhenguo \
    | grep -vE "/docs/development/phase-z[1-7]|_TOOLSET_KEY_MIGRATION|test_migrate" \
    || echo "✓"

# 2. 测试通过
pytest tests/test_toolsets.py tests/zhenguo_cli/test_tools_config.py tests/zhenguo_cli/test_config.py -v

# 3. 升级现有 user config 不破:
cat ~/.zhenguo/config.yaml | grep -A1 "^toolsets:"     # 看到旧 key 也无所谓
python -c "from zhenguo_cli.config import load_config; print(load_config()['toolsets'])"
# 期待输出: ['zhenguo-cli']

# 4. ConfigPage 显示新 key
TOKEN=$(cat ~/.zhenguo/dashboard_token)
curl -s "http://127.0.0.1:9119/api/config" -H "Cookie: zhenguo_dashboard_token=$TOKEN" \
    | python -m json.tool | grep -A2 toolsets
```

---

## 7. 验证清单(全部任务后)

- [x] `grep -rE "\bnous\b|\bNOUS\b" --include="*.py" zhenguo_cli/` 只命中 Phase Z7 注释或 phase-z7-notes.md
- [x] `grep -rE 'hermes\.service|_find_legacy_hermes' --include="*.py" zhenguo_cli/` 空
- [x] `grep -rE "['\"](hermes-cli|hermes-cron|hermes-)" --include="*.py" zhenguo_cli/` 空(migration / 兼容入口 / runtime service kind / UA 例外除外)
- [x] `pytest -x` 全绿(`TMPDIR=/home/asfos/pytest-z7 uv run pytest -x -n0 -q`:18851 passed,159 skipped)
- [x] `python -m zhenguo_cli.main --help` / `... doctor` 不报错
- [x] dashboard 重建(`cd web && npm run build` 通过);未重启 9119,避免与 Hermes baseline dashboard 端口冲突
- [x] 现有 `~/.zhenguo/config.yaml` 旧 key 经 migration 后能正常加载(单元测试覆盖)

---

## 8. 提交策略

每个 Task 一个 commit,顺序:

1. `refactor(z7): purge Nous Research integration`
   - 整删 `nous_subscription.py`
   - `auth.py` 剔 Nous OAuth
   - 所有散落 nous 引用
   - dashboard 侧 Nous 入口
   - README/UPSTREAM/BENCHMARKS 营销文案
2. `refactor(z7): drop legacy hermes-service detection (no pre-Z1 users)`
   - `gateway.py` 一段
   - `main.py` / `doctor.py` 调用点
3. `refactor(z7): rename hermes-* toolset keys to zhenguo-* + migration`
   - `toolsets.py` 注册表
   - 所有读取方
   - `config.py` 加 migration
   - 测试更新 + 新测试
4. `chore(z7): rebuild web_dist after dashboard cleanups`(只在 Task A 改了 web/ 时需要)

每个 commit 都以独立 PR 推或合一个 PR 都可,Codex 自决。最后在 `docs/development/phase-z7-notes.md` 记一笔执行总结(走完哪些 grep、跑了哪些测试、有没有踩坑)。

---

## 9. 风险 & 应对

| 风险 | 应对 |
|---|---|
| `auth.py` 剔 Nous 时误删了通用错误处理路径 | 每删一段函数后跑 `python -c "import zhenguo_cli.auth"`,IDE 找未解析引用;加完后跑全测试 |
| Dashboard 编译后产物没同步 → 用户看到旧界面 | 走 `cd web && npm run build`,或依赖 Phase Z 之前 `24a746716` 已有的 update 自动重建逻辑 |
| Migration 漏处理某种 toolsets 嵌套形式(如 profile 级 config.yaml) | 把 grep `toolsets` / `disabled_toolsets` / `platform_toolsets` 出现的所有路径都纳入 migration 调用点 |
| 上游(`nousresearch/hermes-agent`)以后想 merge 进来 | 已知不做,本 fork 与上游断开 |
| `providers/base.py` 的 UA `hermes-cli/<ver>` 没改 → 第三方 provider 还能识别 | 本 Phase 故意不动,见 §2 |

---

## 10. 备注

- 这份 plan 起草时已经验证过 fork owner 的两个前提条件(无 hermes 老用户、不使用 Nous)。如执行期发现某条前提不成立,**立即暂停** Codex 自动执行,联系 owner 重新评估。
- Migration 代码的 `_TOOLSET_KEY_MIGRATION` dict 一旦合入,**至少保留 6 个月** 再考虑删除,给所有现有用户充分的升级窗口。
- 完成后请把 `docs/development/zhenguo-立项大纲.md` 里相关条目状态更新为"已完成(Phase Z7)"。
