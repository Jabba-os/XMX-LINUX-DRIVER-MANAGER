# Changelog

## [v0.2.2-alpha] — 2026-12-29

### Added
- **Browser-Style 4-Tab Navigation & Live `PL` / `EN` Switching:** Clean text navigation across *Games & Mods*, *GPU Control & OC*, *System & Diagnostics*, and *Settings* with auto-wrapping `FlowLayout` sub-tabs, manual game list refresh (`↻`), and a soft blurred game-art backdrop.
- **Universal Intel Arc GPU Control & OC (`gpu_tuner.py`):** Auto-detection across both `xe` and legacy `i915` kernel drivers, hardware telemetry (`VRAM`, active/boost clocks, fan `RPM`, `GPU pkg` & `VRAM` temperatures), 1-click presets (*Silent / Eco*, *Balanced / Stock*, *Performance / OC*), manual TDP (`power1_cap`) & clock sliders safely capped at `rp0_freq`, and optional `systemd` boot persistence.
- **`lsfg-vk 2.1.0` & Gamescope Microcompositor Integration:** Automated `version = 2` `conf.toml` generation (`[[profile]]` + `active_in = [...]` array syntax) across multi-drive Steam libraries, **LSFG 4.0 vs. 3.1** model selector, and per-game `Gamescope` controls.
- **External Launchers & Per-Game Maintenance:** Automatic detection of **Heroic Games Launcher** (GOG / Epic) and **Lutris** titles alongside Steam games, pre-existing OptiScaler detection/cleanup inside game folders, per-game **Proton** version readout, 1-click **Steam Shader Cache** cleanup, and per-game **Auto GPU Preset** selector.
- **KDE System Tray & Deep-Sleep Mode:** Single tray icon with right-click GPU preset switching, `--minimized` autostart, startup update checks for `xess-xmx-linux`, and `0% CPU` + RAM cache cleanup when minimized to tray.

### Known Bugs & Limitations (Tracked for Next Patch)
- **MangoHud Post-LSFG FPS Readout:** When using `lsfg-vk 2.1.0` on Wayland/XWayland, frame generation works visually in-game, however MangoHud currently still displays the pre-LSFG base FPS counter.
- **Unreal Engine 5 Titles with Built-In XeSS 3.0 (e.g., *Mafia: The Old Country*):**
  - Running on **Proton 10.0** causes VKD3D/CPU queue stalls (~29% GPU usage) and `XESS_ASYNC=1` triggers a Wine C++ Runtime error.
  - Even on **Proton Experimental**, micro-stuttering persists with forced `XeFG` due to the engine enforcing its own frame pacing path (`XMX_LAYER_PACE=1`). Using in-game `AMD FSR (Native)` + `FSR Frame Gen` or external `LSFG-VK 4.0` is recommended for this title.
- **Session Environment Reset (`FSR=xess`):** Toggling off `FSR=xess` may require restarting Steam once so the Steam client drops cached session variables and restores native in-game FSR FG options.
- **UI Log Deduplication:** Clicking the manual Steam library refresh button (`↻`) can log repeated refresh confirmation lines in the bottom panel.
- **Auto GPU Profile Watcher:** Per-game `Auto GPU Preset` UI selector is present, while the background process watcher applying presets automatically on `.exe` launch is scheduled for `v0.2.5-alpha`.

---

## [0.2.1-alpha] - 2026-12-28
### Added
- **Zero-Launch-Options Steam Automation:** Per-game MangoHud configs (`wine-<exe>.conf`) and live `systemd` / `50-xess-xmx.conf` environment sync — no `%command%` pasting or Steam restarts required.
- **Custom MangoHud Builder (`HUD & Watermark` tab):** Toggle full GPU/CPU/RAM metrics, frametime graph, and pre-FG base FPS divisor (`BASE_DIV_<N>`) in the top verification watermark (`legacy_layout=0`).
- **Strict Per-Game Profile Isolation:** Enabling/disabling *Custom profile for this game* dynamically creates or cleans up per-game configs and falls back cleanly to Global settings.
