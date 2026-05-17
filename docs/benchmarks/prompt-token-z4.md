# Phase Z4 Prompt Token Benchmark

日期: 2026-05-17

## 方法

- 使用临时 `ZHENGUO_HOME` / `HERMES_HOME`, 将仓库 `skills/` 软链到临时 home。
- Z3 等价基线: 将扫描到的全部 skill 名称写入 `skills.enabled`, 近似 Z3 的默认全可见索引。
- Z4 默认态: `skills.enabled: []`, 仅 `ALWAYS_ON_SKILLS` 注入 prompt。
- token 估算使用 `agent.model_metadata.estimate_tokens_rough`。

## 结果

| 指标 | Z3 等价 | Z4 默认 |
|---|---:|---:|
| 扫描到的 skill 名称数 | 87 | 87 |
| prompt 中 skill 索引条目 | 82 | 1 |
| skill prompt 字符数 | 10587 | 1870 |
| 估算 token | 2647 | 468 |

token 下降: **82.3%**。

Z4 默认仅注入 always-on 条目:

```text
    - hermes-agent: Configure, extend, or contribute to Hermes Agent.
```

说明: 物理目录检查为 85 个 skill 目录；扫描名数量为 87, 来自现有 frontmatter / 索引扫描结果。
