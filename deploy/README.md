# Songshu Deploy Artifacts

`scripts/install.sh` is the official installer. The files in this directory are
checked-in deployment references for operators and tests.

- `songshu-gateway.service.template` and `songshu-dashboard.service.template`
  are the systemd unit templates used by `songshu gateway install` and
  `songshu dashboard install`.
- The CLI substitutes `@...@` placeholders and writes the rendered unit to
  `~/.config/systemd/user/` or `/etc/systemd/system/`.
- To inspect the unit that is actually active on a host, use
  `systemctl cat songshu-gateway` or `systemctl cat songshu-dashboard`.

Keep these templates, `scripts/install.sh`, and `docs/deploy.md` in sync.
