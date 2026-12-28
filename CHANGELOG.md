# Changelog

## [0.2.1-alpha] - 2026-12-28
### Added
- **Zero-Launch-Options Steam Automation:** Per-game MangoHud configs (`wine-<exe>.conf`) and live `systemd` / `50-xess-xmx.conf` environment sync — no `%command%` pasting or Steam restarts required.
- **Custom MangoHud Builder (`HUD & Watermark` tab):** Toggle full GPU/CPU/RAM metrics, frametime graph, and pre-FG base FPS divisor (`BASE_DIV_<N>`) in the top verification watermark (`legacy_layout=0`).
- **Strict Per-Game Profile Isolation:** Enabling/disabling *Custom profile for this game* dynamically creates or cleans up per-game configs and falls back cleanly to Global settings.
