# ZhenGuo Deploy Artifacts

`scripts/install.sh` is the official installer. The files in this directory are
checked-in deployment references for operators and tests.

- `zhenguo-gateway.service.template` and `zhenguo-dashboard.service.template`
  are the systemd unit templates used by `zhenguo gateway install` and
  `zhenguo dashboard install`.
- The CLI substitutes `@...@` placeholders and writes the rendered unit to
  `~/.config/systemd/user/` or `/etc/systemd/system/`.
- To inspect the unit that is actually active on a host, use
  `systemctl cat zhenguo-gateway` or `systemctl cat zhenguo-dashboard`.

Keep these templates, `scripts/install.sh`, and `docs/deploy.md` in sync.
