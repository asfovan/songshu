# Deploy Notes

> **BREAKING CHANGE (Phase H2, 2026-05-17)**: ZhenGuo no longer reads
> `HERMES_HOME`, `HERMES_HOME_MODE`, or the legacy `~/.hermes/` data path.
>
> - If your shell profile, systemd unit, launchd service, or image sets
>   `HERMES_HOME`, rename it to `ZHENGUO_HOME` or remove it to use the
>   default `~/.zhenguo/`.
> - If you have real runtime data under `~/.hermes/`, move it manually:
>   `mv ~/.hermes ~/.zhenguo`.
> - `HERMES_HOME_MODE` is now `ZHENGUO_HOME_MODE`.

