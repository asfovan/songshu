> zhenguo 是 [hermes-agent](https://github.com/NousResearch/hermes-agent) 的 fork。上游基线记录在 [UPSTREAM.md](./UPSTREAM.md)，当前长期开发大纲见 [docs/development/zhenguo-立项大纲.md](./docs/development/zhenguo-立项大纲.md)。

# zhenguo

zhenguo 是面向 Linux / WSL / VPS 的 always-on LLM agent 平台。当前基于 hermes-agent 代码库做减法和响应优化，保留消息网关、浏览器 dashboard、OpenAI 兼容 API server、精选模型 provider、精选 skills 等核心能力。

当前仓库处于 Phase Z1：全局从 `hermes` 改名到 `zhenguo`，同时保留必要的旧入口兼容。

## 当前范围

- Python 包：`zhenguo_cli`
- 主 CLI：`zhenguo`
- 旧 CLI 兼容入口：`hermes`、`hermes-agent`、`hermes-acp`
- 数据目录：`~/.zhenguo`
- 旧数据兼容：迁移期继续读取 `~/.hermes` 与 `HERMES_*`
- Dashboard 前端：`web/`
- 已删除上游 release notes、公开 website、GitHub 模板/CI、Docker 安装产物

## 开发环境

```bash
cd /home/asfos/zhenguo
uv sync
cd web && npm install && cd ..
```

常用命令：

```bash
uv run zhenguo --version
uv run zhenguo dashboard --port 9119
uv run zhenguo gateway run
uv run pytest
```

本地 editable 安装可用：

```bash
./setup-zhenguo.sh
./zhenguo --version
```

## 安装 URL 占位

Phase Z1 尚未最终确定公开 origin。安装脚本中暂时使用：

```text
https://github.com/<your-org>/zhenguo.git
```

TODO(Z8)：部署打包阶段确定真实仓库地址后统一回填。

## 兼容说明

`hermes` 命令名与 `hermes_cli` import 当前作为兼容 shim 保留。新代码应使用 `zhenguo`、`zhenguo-agent`、`zhenguo-acp` 与 `zhenguo_cli`。

环境变量以 `ZHENGUO_*` 为新规范；`HERMES_*` 仍作为回退读取，以便旧配置在 `~/.hermes` 迁移到 `~/.zhenguo` 期间继续工作。

## 文档

上游公开 Docusaurus 文档站已从本 fork 删除。当前开发笔记放在 [docs/development/](./docs/development/)，仓库级规则放在 [AGENTS.md](./AGENTS.md)。

## 许可证

MIT，沿用 upstream hermes-agent 基线。详见 [LICENSE](./LICENSE)。
