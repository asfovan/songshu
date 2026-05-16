# Phase Z1.5 — Docker 代码侧拆除

立项日:2026-05-16
前置:Phase Z1 已完成,改名落地,`docs/development/phase-z1-notes.md` 已验收。
目标:把 Z1 故意保留的 Docker 运行时兼容逻辑从代码中彻底剥离,使 zhenguo 明确以 Linux 裸机 / WSL / VPS 为唯一部署形态,跟 0.3 节"Unix-only + 私有仓库"的方向一致。

## 1. 设计前提

- **zhenguo 进程自身永远不会运行在 Docker / Podman 容器内**:不再需要 `is_container()` / `is_in_docker()` 这种"自我感知"。
- **`/opt/data` 这个 hermes-docker-image 专用的 HERMES_HOME 默认值不再需要**:数据目录始终走 `~/.zhenguo` 或显式 `ZHENGUO_HOME`。
- **terminal_tool / browser_tool / code_execution_tool 里的 Docker sandbox 适配也下线**:用户选择的代码执行环境收敛到 `local`、`modal`、`daytona`、`vercel`、`ssh`、`singularity`(后续 Phase 还会进一步收敛,此处先把 `docker` 选项从选单里删掉)。
- **官方 Docker checkout 检测下线**:`_is_official_docker_checkout`、`Refusing to run gateway as root inside official Docker image` 这些守护逻辑也一并删除,因为不再会出现这种部署形态。
- **保留向后兼容的"读取"路径**(例如旧用户的 `~/.hermes` 自动迁移)不在 Z1.5 范围内,Z1 已经处理。

## 2. 范围清单

### 2.1 通用容器探测(必删)

| 文件 | 内容 | 处理 |
|---|---|---|
| `hermes_constants.py` | `is_container()` + `_container_detected` 缓存 | 整体删除函数与缓存变量 |
| `zhenguo_cli/config.py` | `_is_container()` 私有 helper | 整体删除函数 |
| `zhenguo_cli/config.py:289-290` | `from hermes_constants import is_container` + 分支 | 删除分支,只保留非容器逻辑 |
| `zhenguo_cli/config.py:400` | `if is_managed() or _is_container():` | 收敛为 `if is_managed():` |
| `zhenguo_cli/setup.py:2685-2686` | `from hermes_constants import is_container` + setup 分支 | 删除分支 |
| `zhenguo_cli/gateway.py:984/986/1178/1223/5105/5135/5178` | `is_container()` 调用与 Docker 路由分支 | 全部删除,gateway 默认按 systemd / launchd / 裸机分支处理 |

### 2.2 Docker checkout 守护(必删)

| 文件 | 内容 | 处理 |
|---|---|---|
| `zhenguo_cli/gateway.py` | `_is_official_docker_checkout`、`HERMES_ALLOW_ROOT_GATEWAY`、`Refusing to run the ZhenGuo gateway as root inside the official Docker image` 整段 | 删除 helper + 调用点;保留普通 root 提示(如有) |
| `zhenguo_cli/gateway.py:1269` | docstring `Works correctly in Docker (HERMES_HOME=/opt/data)` | 修订为仅描述裸机/profile 行为 |
| `zhenguo_cli/main.py:178/6848` | `/opt/data/profiles/coder` / `Docker-aware — uses /opt/data in Docker` 注释 | 删除注释 |

### 2.3 `/opt/data` HERMES_HOME 默认值(必删)

| 文件 | 内容 | 处理 |
|---|---|---|
| `zhenguo_cli/profiles.py:229` | docstring `(e.g. ``/opt/data``)` | 改写为只举 `~/.zhenguo` / 显式自定义 |
| 其他 grep 命中 | docstring / 注释里出现 `/opt/data` | 一并改写,无功能影响只是文案 |

### 2.4 Browser / Playwright Docker 适配(必删)

| 文件 | 内容 | 处理 |
|---|---|---|
| `tools/browser_tool.py:3464` | `if os.path.exists("/.dockerenv")` | 删除分支,Playwright 一律按 native 启动 |
| 同文件其他 Playwright Docker 启动参数(若 grep 命中)| 例如 `--no-sandbox` 仅在容器内启用、`/usr/lib/playwright` 之类 docker-image 专用路径 | 走 native 行为 |

### 2.5 Terminal sandbox Docker 后端(下线 `docker` 选项)

| 文件 | 内容 | 处理 |
|---|---|---|
| `tools/environments/docker.py` (656 行) | `DockerEnvironment` 类 | 整体删除 |
| `tools/environments/__init__.py` | 若导出 `DockerEnvironment` | 删除导出 |
| `tools/terminal_tool.py:889/1142/1252` | `_DockerEnvironment` 导入 + 注册 + `'docker'` 字符串选单 | 删除导入、删除分支、错误提示删 `'docker'` 选项 |
| `tools/terminal_tool.py:1015/1060-1093/2293` | `TERMINAL_DOCKER_*` 一系列环境变量读取与 `--print-config` 输出 | 全部删除 |
| `tools/code_execution_tool.py` | `'docker'` 选项 / DockerEnvironment 引用(若有) | 一并清理 |
| `tools/credential_files.py`、`tools/file_tools.py`、`tools/skills_tool.py`、`tools/approval.py` | `"docker"` 字面量匹配(grep 命中,需逐个审查) | 仅删除选 docker 后端相关的分支,保留 docker 作为字符串字面量(例如错误信息文本)若其他工具仍引用 |
| `gateway/run.py` 命中 | 若 gateway 启动器涉及 docker(预期没有真分支) | 审查后处理 |

### 2.6 配置 / 文档表面(必改)

| 文件 | 内容 | 处理 |
|---|---|---|
| `zhenguo_cli/web_server.py` 命中 | 任何提到 docker 的字面量 | 视情况删除/改写 |
| `optional-skills/migration/openclaw-migration/scripts/openclaw_to_hermes.py` | 历史脚本,docker 引用 | 不动(属于一次性迁移工具) |
| `scripts/build_skills_index.py` | docker 引用 | 审查后处理 |
| `tools/voice_mode.py` | docker 引用 | 审查后处理 |

### 2.7 测试文件

| 文件 | 处理 |
|---|---|
| `tests/zhenguo_cli/test_container_aware_cli.py` | 整文件删除 |
| `tests/tools/test_docker_find.py` | 整文件删除 |
| `tests/test_hermes_constants.py` | 删除 `is_container` 相关用例 |
| `tests/zhenguo_cli/test_setup.py` | 删除 `is_container` 相关分支用例 |
| `tests/zhenguo_cli/test_gateway.py` | 删除 `test_run_gateway_refuses_root_in_official_docker` 等用例 |
| `tests/zhenguo_cli/test_gateway_service.py` | 删除 docker 相关 systemd 分支用例(如有) |
| `tests/zhenguo_cli/test_set_config_value.py::test_terminal_docker_cwd_mount_flag_goes_to_config_and_env` | 删除 |
| `tests/tools/test_terminal_config_env_sync.py` | 删除 `TERMINAL_DOCKER_*` 相关用例 |
| `tests/tools/test_terminal_requirements.py` | 删除 docker 后端选项校验 |
| `tests/tools/test_parse_env_var.py` | 删除涉及 docker env 的用例 |
| `tests/tools/test_modal_sandbox_fixes.py` | 仅删除提到 docker 比较的用例 |
| `tests/tools/test_approval.py` | 删除 docker 后端审批用例(若有) |
| `tests/gateway/test_runner_startup_failures.py` | 仅删除 docker-specific 用例(若有) |
| `tests/conftest.py` | docker 相关 fixture 删除 |

### 2.8 入口外围(改名/纯字符串)

- `HERMES_ALLOW_ROOT_GATEWAY` 环境变量本身没有用户使用场景,直接删 — 不保留兼容。

## 3. 执行顺序(建议)

1. **Step 1 — 删检测函数本体**:删 `hermes_constants.py::is_container`、`zhenguo_cli/config.py::_is_container`。
2. **Step 2 — 删调用方**:逐文件改 `zhenguo_cli/setup.py`、`zhenguo_cli/gateway.py`、`zhenguo_cli/config.py`、`zhenguo_cli/main.py`、`zhenguo_cli/profiles.py`、`zhenguo_cli/web_server.py`、`tools/browser_tool.py`,确保删除分支后仍可以正常 import。
3. **Step 3 — 删 Docker checkout 守护**:`_is_official_docker_checkout`、`HERMES_ALLOW_ROOT_GATEWAY`、根上的 `Refusing to run gateway as root inside Docker image`。
4. **Step 4 — 删 terminal sandbox docker 后端**:`tools/environments/docker.py` 整文件 + terminal_tool 引用 + `TERMINAL_DOCKER_*` env 处理 + `'docker'` 字符串选项。
5. **Step 5 — 删/改对应测试**:按 2.7 表逐文件处理。
6. **Step 6 — 文档/注释扫尾**:`docs/`、`AGENTS.md`、`README*`、模块 docstring 中提到的 `/opt/data` / `is_in_docker` 文案。
7. **Step 7 — 同步 `docs/development/zhenguo-立项大纲.md` 6.5 节**:把"详细计划另起"占位换成"已完成,参见 `phase-z1.5-plan.md` 与 `phase-z1.5-notes.md`"。

## 4. 验收

### 4.1 静态检查

- `grep -rln --include='*.py' 'is_container\|is_in_docker\|/\.dockerenv\|/opt/data\|TERMINAL_DOCKER\|_is_official_docker_checkout\|HERMES_ALLOW_ROOT_GATEWAY'` 必须只剩允许的尾巴:
  - `optional-skills/migration/openclaw-migration/scripts/openclaw_to_hermes.py`(一次性历史脚本,允许保留)
  - 测试中故意 grep 这些 token 的"防再现回归"用例(若有,合规)
- `uv run python -m compileall -q hermes_constants.py zhenguo_cli/ tools/ gateway/ agent/` 通过。

### 4.2 运行时

- `uv run zhenguo --version` 通过。
- `uv run zhenguo doctor` 不再输出"running in Docker / container" 字样。
- `uv run zhenguo setup --print-config 2>&1 | grep -i docker` 应当无命中(除非完全是历史文案残留,需归档说明)。
- `uv run pytest -q` 与 Z1 完成时(`docs/benchmarks/pytest-z1-final.log`)比较:
  - 删除的测试在 deletion list 中明确登记;
  - 删除后净新增 failure 应为 0(即剩下的 failure 都属于 Z0 baseline 已经存在的 pollution 类型)。
- 把全量 pytest 结果存为 `docs/benchmarks/pytest-z1.5.log`,与 `pytest-z1-final.log` 做 `comm -13` 对比,确认无回归。

### 4.3 文档同步

- `docs/development/phase-z1.5-notes.md` 新建,登记本轮删除清单 + grep 残留分类 + pytest 数据。
- 大纲 6.5 节状态从"计划"转为"已完成,参见 notes"。
- `docs/development/phase-z1-notes.md` 中"Intentional Hermes Residuals" 章节里关于 Docker 的两条(`is_in_docker` / `/opt/data` 与 official-docker-checkout)从"延后到 Z1.5"改写为"已在 Z1.5 拆除"。

## 5. 风险与回滚

- **风险点 1**:`is_container()` 在 30+ 文件 grep 之外仍然有间接调用(例如 plugin / skill 代码)。
  - 兜底:Step 1 之后立刻跑 `uv run python -c "import zhenguo_cli, gateway, tools"`,若 ImportError 则补齐。
- **风险点 2**:terminal_tool 的 `DockerEnvironment` 被用户 `config.yaml` 引用。
  - 兜底:Step 4 改完后保留一个明确的友好错误信息:"docker terminal backend 已在 Z1.5 中下线,改用 local / modal / daytona / vercel / ssh / singularity",指导用户更新配置。
- **风险点 3**:`HERMES_ALLOW_ROOT_GATEWAY` / Official-Docker-checkout 守护被运维脚本依赖。
  - 兜底:本仓库为私有 fork,用户已确认没有依赖该路径,可直接删除;Step 3 中在 PR 描述里注明。
- 回滚:本 Phase 全部改动局限在 `hermes_constants.py` / `zhenguo_cli/` / `tools/` / `tests/` 几个目录,若验收阶段发现破坏性问题,`git revert` 单 Phase commit 即可。

## 6. 估时

- Step 1-3:0.5 天(纯删除 + 一次 sanity import 检查)
- Step 4:0.5 天(terminal sandbox + 环境变量,代码集中)
- Step 5:0.5 天(测试增删)
- Step 6-7 + 验收:0.5 天

合计:**2 天**,与立项大纲 6.5 节预估一致。
