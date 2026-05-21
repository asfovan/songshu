Homebrew packaging notes for Songshu.

Use `packaging/homebrew/songshu.rb` as a tap or `homebrew-core` starting point.

Key choices:
- Stable builds should target the semver-named sdist asset attached to each GitHub release, not the CalVer tag tarball.
- `faster-whisper` now lives in the `voice` extra, which keeps wheel-only transitive dependencies out of the base Homebrew formula.
- The wrapper exports `SONGSHU_BUNDLED_SKILLS`, `SONGSHU_OPTIONAL_SKILLS`, and `SONGSHU_MANAGED=homebrew`, plus legacy `HERMES_*` aliases, so packaged installs keep runtime assets and defer upgrades to Homebrew.

Typical update flow:
1. Bump the formula `url`, `version`, and `sha256`.
2. Refresh Python resources with `brew update-python-resources --print-only songshu`.
3. Keep `ignore_packages: %w[certifi cryptography pydantic]`.
4. Verify `brew audit --new --strict songshu` and `brew test songshu`.
