# Phase S0 — Songshu Rebrand 基线冻结

> 起草日:2026-05-20
> 上一阶段:无(S 系列起点)
> 本阶段目标:在改任何代码之前,把当前 main 上 `zhenguo` 字面命中按维度精确计数、归档,作为 S1–S4 每阶段"减到 0"的对账锚。**S0 不改任何生产代码**。
> 风险:无
> 工时预估:0.5 天
> 关联文档:`docs/development/songshu-rebrand-outline.md`(总大纲)、`docs/development/phase-h0-notes.md`(上一次 hermes→zhenguo 的基线范例)

---

## 1. 立项动因

S 系列是把 agent 产品名从 `zhenguo` 切到 `songshu` 的镜像重命名,范围、文件、风险等级和 H 系列(hermes→zhenguo)几乎一比一对应。H 系列在 H0 用一份基线笔记把"hermes 命中数"冻结下来,后续每阶段都能用 `comm` / 直接 grep 对账确认确实减到了 0。S 系列照抄这个做法:

1. 锁定 base commit
2. 按 outline §2.1 的维度逐项跑 grep,把命中数与代表文件清单写进 `phase-s0-notes.md`
3. 把验收脚本里的"主品牌白名单"(`ZhenGuo.ai` / `榛果` / 同级仓库名等)显式列出,后续 phase 验收脚本直接复用
4. 起占位分支 `codex/phase-s0-baseline`,把 notes commit 上去,merge 进 main(或保留分支等用户决定)

S0 完成后,Claude 才会基于这份 notes 启动 S1 plan 的对账逻辑(S1 验收时"环境变量层应剩 50 → 50,Python 模块层应剩 N → N",而 S2 完成后"环境变量层应剩 50 → 0")。

---

## 2. 现状盘点(2026-05-20 grep 抽样,完整数字 S0 执行时写入 notes)

| 维度 | 抽样数字 | 备注 |
|---|---|---|
| 字面 `zhenguo`(不区分大小写,排除 .git/.venv/node_modules/__pycache__/*.egg-info) | ~13,969 / 1,141 文件 | 总盘子,S4 完工后应降到只剩主品牌白名单 |
| `ZHENGUO_*` 环境变量(唯一名字集合) | 50 个 | 见 outline §2.2 全量清单 |
| `zhenguo-*` 字符串注册键(`"zhenguo-..."` 双引号包裹) | 20+ 个唯一键 | 见 outline §2.1 |
| 根 `zhenguo_*.py` 模块 + 包目录 | 5 个文件 + `zhenguo_cli/` + `tests/zhenguo_cli/` + `agent/transports/zhenguo_tools_mcp_server.py` | S3 范围 |
| `from zhenguo_` / `import zhenguo_` / `zhenguo_cli.` import 引用 | 579 文件 | S3 mass rewrite 范围 |
| `~/.zhenguo` / `.zhenguo/` 路径字面 | 429 文件 | S2 范围 |
| Console scripts 三件套 | 3 行 in pyproject.toml(L191–193) | `zhenguo`, `zhenguo-agent`, `zhenguo-acp` |
| 文件名带 `zhenguo` 的 | ~40 文件/目录 | 含立项大纲、技能目录、provider 插件、服务模板等 |

精确数字由 S0 执行时填入 notes,本表只列锚定量级。

---

## 3. 实施步骤

> 基线分支:`codex/phase-s0-baseline`,基于 main 当前 HEAD `11e68fb27`。

### Step 1 — 起分支

```bash
git fetch origin
git checkout -b codex/phase-s0-baseline 11e68fb27
git rev-parse HEAD  # 确认与计划文件 §3 一致
```

### Step 2 — 跑 8 个维度的精确 grep,落到 notes

每个维度跑下面这套命令,把"命中数 + 文件列表(前 20 个)"写进 `phase-s0-notes.md` 对应小节:

#### Step 2.1 — 总盘字面命中

```bash
rg -i -c 'zhenguo' \
  --glob '!.git' --glob '!.venv' --glob '!node_modules' \
  --glob '!__pycache__' --glob '!*.egg-info' --glob '!build' --glob '!dist' \
  | awk -F: '{s+=$2; f+=1} END {print "TOTAL: " s " hits across " f " files"}'
```

```bash
rg -i -c 'zhenguo' \
  --glob '!.git' --glob '!.venv' --glob '!node_modules' \
  --glob '!__pycache__' --glob '!*.egg-info' --glob '!build' --glob '!dist' \
  | sort -t: -k2 -nr | head -30
```

#### Step 2.2 — `ZHENGUO_*` 环境变量唯一集合

```bash
rg -o 'ZHENGUO_[A-Z_]+[A-Z0-9]' --no-filename \
  --glob '!.git' --glob '!.venv' --glob '!node_modules' \
  | sort -u | tee /tmp/songshu-s0-envvars.txt
wc -l /tmp/songshu-s0-envvars.txt   # 期望 50(若不一致写进 notes 解释)
```

#### Step 2.3 — `zhenguo-*` 注册表/工具集键

```bash
rg -o '"zhenguo-[a-z0-9_-]+"' --no-filename \
  --glob '!.git' --glob '!.venv' --glob '!node_modules' --glob '!docs/development/songshu*' \
  | sort -u | tee /tmp/songshu-s0-registry-keys.txt
wc -l /tmp/songshu-s0-registry-keys.txt
```

同时记录每个键的命中位置:

```bash
while read key; do
  echo "=== $key ==="
  rg -n -F "$key" --glob '!.git' --glob '!.venv' | head -5
done < /tmp/songshu-s0-registry-keys.txt > /tmp/songshu-s0-registry-keys-locations.txt
```

把 `/tmp/songshu-s0-registry-keys-locations.txt` 完整粘进 notes。

#### Step 2.4 — Python 根模块 + 测试目录

```bash
ls zhenguo_*.py
ls -d zhenguo_cli/ tests/zhenguo_cli/ tests/zhenguo_state/ 2>/dev/null
ls agent/transports/zhenguo_*.py 2>/dev/null
find . -name 'test_zhenguo_*.py' -not -path './.git/*' -not -path './.venv/*'
```

#### Step 2.5 — Python import 引用

```bash
rg -ln 'from zhenguo_|import zhenguo_|zhenguo_cli\.' --type py \
  --glob '!.venv' --glob '!__pycache__' | wc -l
rg -c 'from zhenguo_|import zhenguo_|zhenguo_cli\.' --type py \
  --glob '!.venv' --glob '!__pycache__' \
  | awk -F: '{s+=$2} END {print "import hits: " s}'
```

#### Step 2.6 — `~/.zhenguo` / `.zhenguo/` 路径字面

```bash
rg -ln '~/\.zhenguo|\.zhenguo/|\.zhenguo\\' \
  --glob '!.git' --glob '!.venv' --glob '!node_modules' --glob '!__pycache__' | wc -l
```

#### Step 2.7 — Console scripts

```bash
grep -n 'name = "zhenguo"\|^zhenguo\|^zhenguo-' pyproject.toml
```

预期落在 L6(package name)、L191–193(三个 script)、以及 extras 行(`zhenguo[cron]` 等)。

#### Step 2.8 — 文件名带 `zhenguo` 的

```bash
find . -name '*zhenguo*' \
  -not -path './.git/*' -not -path './.venv/*' \
  -not -path './node_modules/*' -not -path './__pycache__*' \
  -not -path './*.egg-info/*' \
  | sort | tee /tmp/songshu-s0-filenames.txt
wc -l /tmp/songshu-s0-filenames.txt
```

### Step 3 — 主品牌白名单(grep 验收时的 `-v` 排除项)

把以下正则写进 `docs/development/phase-s0-notes.md` 的"白名单"小节,后续每个 phase 验收都直接复用:

```text
# 主品牌字符串(保留,不应被 songshu 替换)
ZhenGuo\.ai            # 主品牌域名 / 公司 brand
ZhenGuoAI              # 旧拼接形式(若有)
ZhenGuo[A-Z]           # 主品牌大小写(如 ZhenGuoDesktop)
榛果                    # 中文主品牌
由\s*ZhenGuo\.ai        # 出品归属表述
Powered\s+by\s+ZhenGuo  # 同上

# 同级仓库 / 工程名(本仓库外的,作为 URL/引用出现时保留)
zhenguoFE              # 前端仓库
zhenguoDoc             # 文档仓库
zhenguoapi             # API 仓库
zhenguolawyer          # 旧 Tauri 项目(已废)

# 历史 / 元数据(只读,不应被改)
docs/development/phase-h.*          # H 系列历史 plan/notes
docs/development/phase-z.*          # Z 系列历史 plan/notes
docs/development/zhenguo-立项大纲.md # 大纲本身(S4 才改名)
docs/development/songshu-.*         # 本 S 系列自己的文档
CHANGELOG.md                        # 历史变更记录
\.git/                              # git 内部
```

S0 笔记里给出一份"组合好的 `rg -v`"命令样板,例如:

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

S0 跑这个命令,把行数(应该比总命中数显著少)和样本输出前 30 行贴进 notes,作为"S4 完工后该命令应输出 0 行"的对账目标。

### Step 4 — 写 phase-s0-notes.md

文件路径:`docs/development/phase-s0-notes.md`。结构模仿 `phase-h0-notes.md`,大致:

```markdown
# Phase S0 — Songshu Rebrand 基线冻结(Notes)

> 完成日:YYYY-MM-DD
> 分支:codex/phase-s0-baseline,base = 11e68fb27
> 状态:完成,无生产代码改动

## 1. Scope recap
…(对应 plan §1–§3)

## 2. 基线 grep 输出
### 2.1 总盘
TOTAL: <N> hits across <M> files

### 2.2 ZHENGUO_* envvars
唯一计数:50
完整清单:(贴 /tmp/songshu-s0-envvars.txt)

### 2.3 zhenguo-* registry keys
唯一计数:<N>
完整清单 + 位置:(贴 /tmp/songshu-s0-registry-keys-locations.txt)

### 2.4 根 Python 模块 + 测试目录
…

### 2.5 Python import 引用
import 引用文件数:<N>
import 命中数:<M>

### 2.6 HOME 路径字面
<N> 文件

### 2.7 Console scripts
…(贴 grep 输出)

### 2.8 文件名清单
<N> 文件/目录(完整清单贴 /tmp/songshu-s0-filenames.txt)

## 3. 白名单
(贴 plan §3 的正则与组合 grep 命令)
组合命令在当前 main 输出:<X> 行(样本前 30 行附后)

## 4. 后续 phase 的对账目标
- S1 完工:console scripts、banner、session header、install wrapper 维度命中数应降到 0
- S2 完工:`ZHENGUO_*` envvars 唯一计数应为 0(白名单除外),HOME 路径字面应为 0
- S3 完工:`from zhenguo_` / `import zhenguo_` / `zhenguo_cli.` 应为 0,根模块文件全部改名
- S4 完工:`zhenguo-*` registry keys、技能目录、provider 插件目录、文件名清单应为 0;§3 组合 grep 命令应输出 0 行

## 5. 备注
- 是否触及主品牌字符串?(预期否)
- 是否发现 outline 漏列的"第 9 维度"?(如发现,补到 outline §2.1)
- 任何执行时的偏差全部记到本节
```

### Step 5 — Commit + 合分支

```bash
git add docs/development/phase-s0-plan.md docs/development/phase-s0-notes.md
git commit -m "docs(s0): freeze zhenguo grep baseline before songshu rebrand

S0 is a docs-only phase; no code changes.
Captures per-dimension grep counts as the reconciliation anchor for S1–S4.

See docs/development/songshu-rebrand-outline.md §3 for the full series plan."
git log --oneline -3
```

**不要 push remote**,等用户决定 merge 时机。

---

## 4. 验收

| 项 | 命令 | 期望 |
|---|---|---|
| S0 不动生产代码 | `git diff main..HEAD --stat` | 仅 docs/development/ 下两份文件 |
| 8 个维度命中数全部填写完毕 | 人工 review notes | notes §2.1–§2.8 每一节都有 `wc` 数字 |
| 50 个 `ZHENGUO_*` envvar 与 outline §2.2 一致 | `diff <(sort /tmp/songshu-s0-envvars.txt) <(sed -n '/^### 2.2 50 个/,/^```$/p' docs/development/songshu-rebrand-outline.md | grep ZHENGUO_)` | 差异 = 0 行(若 outline 漏列,以 notes 为准并同步回 outline) |
| 白名单组合命令在当前 main 行数 ≥ 8 个维度命中数总和 | notes §3 的样本 | 行数与每个维度匹配,主品牌字符串确实在白名单内被排除 |
| 不存在 outline 漏列的第 9 维度 | 人工 review notes §5 | 若有,补 outline §2.1 后再 close S0 |

---

## 5. 风险与缓解

| 风险 | 概率 | 影响 | 缓解 |
|---|---|---|---|
| `rg` 默认规则忽略二进制/隐藏文件,可能漏掉 `.env.example`、`Dockerfile` 之类的 | 低 | 低 | Step 2.1 显式 `--hidden` 跑一次对比,差异写进 notes |
| 白名单正则过度宽松,把真正的 `zhenguo` 子品牌引用也排除掉了(如 `ZhenGuo CLI` 这种过去自称) | 中 | 中 | 把白名单跑出的样本前 30 行人工 review,确认排除的都是主品牌 |
| 白名单过紧,主品牌字符串被算进"待替换"命中 | 低 | 低 | 同上 review,缺漏补正则 |
| 命中数与 outline §2 抽样数字不一致(可能仓库已经动过) | 中 | 低 | 以 S0 当时实跑数字为准,outline 表格里的"~13,969"是预估,可在 notes §2.1 写明实际数 |
| S0 分支后续合不进 main(若用户决定不合) | 低 | 低 | S0 是 docs-only,即使分支不合,plan + notes 也已作为 review 材料留底 |

**回退**:S0 无代码改动,无回退场景。如发现 grep 维度遗漏,在 notes §5 补记并更新 outline,**不**新起 S0.1。

---

## 6. 测试基线策略

S0 不改代码,**不**跑 pytest。两步法基线由 S1 起跑(S1 step A 用当前 main 11e68fb27 作为基线,后续 S2/S3/S4 沿用同一 step A 基线,以便跨阶段对照)。

---

## 7. 上游 sync 约束

S 系列开始后,与 H 系列同款约束:**不 `git fetch upstream && git merge upstream/main`**,直到 S4 完成。S0 期间也不开放。

---

## 8. 提交规约

- **分支**:`codex/phase-s0-baseline`,基于 main `11e68fb27`
- **commit 风格**:单一 docs commit,subject `docs(s0): freeze zhenguo grep baseline before songshu rebrand`
- **merge 风格**:S0 是基线,merge 时机由用户决定;若决定合,沿用 `--no-ff merge: phase s0 ...` 风格
- **不要 push 到 origin**,等用户指令

---

## 9. 交付物

- `docs(s0)` commit on `codex/phase-s0-baseline`
- `docs/development/phase-s0-notes.md`(模仿 `phase-h0-notes.md` 结构)
- 临时文件 `/tmp/songshu-s0-{envvars,registry-keys,registry-keys-locations,filenames}.txt` 可不入库(notes 已贴内容)
- 若发现 outline §2.1 遗漏维度:同 commit 更新 `docs/development/songshu-rebrand-outline.md`

---

## 10. 给 Codex 的执行入口提示

```
任务:实施 S0 — Songshu rebrand 基线冻结
依据:/home/asfos/zhenguo/docs/development/phase-s0-plan.md
分支:codex/phase-s0-baseline(基于 main 11e68fb27)
提交前必须:
  1. 完成 §3 全部 5 个 Step
  2. §4 验收项全部通过(或在 notes §5 说明例外)
  3. 写 phase-s0-notes.md,8 个维度命中数全部落实
  4. 单 commit,subject 见 §8
  5. 不 push remote
完成后等待 Claude 跑 acceptance(read notes + 抽样验证 grep 命令)
```
