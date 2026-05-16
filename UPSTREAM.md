# Upstream Baseline

- Upstream: https://github.com/NousResearch/hermes-agent.git
- Branch: main
- Baseline commit: 559c6ad94aee03ddbd28b9480b9dabac292213a2
- Baseline date: 2026-05-15 22:15:14 -0700
- Fork date: 2026-05-16
- Hermes version (pyproject): 0.13.0

## Sync Strategy

`git fetch upstream && git merge upstream/main`; expected conflict areas after later phases are Z1 rename files and Z2/Z3 deleted adapters/providers.
