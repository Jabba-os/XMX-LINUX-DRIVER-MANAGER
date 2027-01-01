# Changelog

## [v0.2.5-alpha] — 2027-01-01

## What's New in `v0.2.5-alpha` (Complete `0.2.x` Feature Release Before `v0.3.0` Stabilization)

- **Custom User-Saved GPU Presets & Two-Way Tray Sync (`gpu_tuner.py`, `gpu_watcher.py`, `ui_pages.py`):** Save named custom GPU presets (`TDP`, `Min Clock`, `Max Clock`, `Kernel Power Profile`), highlight the active preset button (`Silent / Eco`, `Balanced / Stock`, `Performance / OC`) in real time, and keep the **GPU** tab and **System Tray** (`✓`) synchronized in both directions.
- **Custom MangoHud Overlay Configurator (`hud_manager.py` & `HUD` tab):** Built-in benchmark & compact profiles (`Minimal FPS`, `Benchmark Suite` with `1% Low` & frametime graph, `Compact Top Bar`, `Full Telemetry`), custom user HUD presets, screen position/font controls, and a compact 2-column grid of 14 individual metric checkboxes.
- **Full Gamescope Compositor Suite (`steam_helper.py` & `Gamescope` tab):** Output resolution (`-W/-H`), internal render resolution (`-w/-h`), upscaling filters (`FSR`, `NIS`, `Integer`, `Pixel`, `Linear`), `--sharpness`, `--hdr-enabled`, `--hdr-itm-enable`, `--adaptive-sync` (VRR), `--force-grab-cursor`, and `--immediate-flips` in a clean 2-column grid.
- **One-Click Scenario Presets, Clean Game-Name Cloner & Live Launch Preview (`Tweaks` & `Arguments`):** Highlighted one-click scenario presets (`Max FPS / Competitive`, `Ultra + XeFG 3x`, `Quiet / Eco 60Hz`), clean game-name profile cloning (`Clone Settings From Profile`), live game search & `Configured` filter in the sidebar, and a live read-only `%command%` preview with one-click copy in `Arguments`.
- **Streamlined Single-Word Navigation & Addon Lifecycle (`XeSS`, `FrameGen`, `Tweaks`, `Arguments`, `HUD`, `Gamescope`):** Crisp single-word tabs, OptiScaler (`Proxy + Injector + Addon`) unified under `FrameGen`, one-click `Uninstall LSFG-VK` + dynamic `Reinstall / Update`, 14 predefined Steam launch flags, and removal of unused Mako options.
- **Graphics & Layer Self-Test Diagnostics (`System Diagnostics`):** Live `Vulkan` & `Mesa` detection, active stack health checks, interactive **Run Graphics Self-Test (`[OK]`)** covering 11 subsystems, and one-click **Copy Diagnostic Report (Markdown)**.
- **Automated Test Suite (`tests/test_v024.py` + `tests/test_v025.py`):** 23 automated unit and PyQt6 UI integration tests passing.

---

## [v0.2.4-alpha] — 2027-01-01

## What's New & Verified in `v0.2.4-alpha`

- **Background Auto-GPU Process Watcher (`#5` — `src/xmx_app/gpu_watcher.py`):** Polls `/proc` every 3 seconds for running game executables mapped to your Steam library, automatically applying per-game GPU tuning presets (`Eco / Power Saving`, `Balanced / Stock`, `Performance / OC`) on game launch and reverting to `GLOBAL` / `Balanced` when the game exits.
- **One-Click Passwordless Auto-GPU (Polkit Rule Toggle):** Added an **Enable / Disable Passwordless Auto-GPU (Polkit Rule)** toggle button in the **GPU Control OC** tab (`wheel` & `sudo` group support for Arch/CachyOS, Fedora/Nobara, Ubuntu/Debian/Mint, and openSUSE) so background Auto-GPU switching works seamlessly without repeated `pkexec` password prompts.
- **Per-Game Auto-GPU Selector & Live Status Banner (`Tweaks & EnvVars`):** Added a dedicated **Per-Game Auto-GPU Profile** card with a live status badge (`Auto-GPU: <Game> -> <Preset>` / `Standby`) and optional system tray notifications (`Show tray notification on Auto-GPU profile switch` in **Settings**).
- **Per-Game Profile Reset & JSON Backup/Restore:** Added a **Reset Game Profile / Reset GLOBAL Profile** button in `Tweaks & EnvVars` to clear overrides back to defaults, plus **Export / Restore Backup (JSON)** buttons in **Settings** (`games_v8.json`, `gpu_tuning.json`, `app_settings.json`).
- **SHA256 Verification for Bundled `libMangoHud_xmx.so`:** `ensure_patched_mangohud()` now compares `SHA256` digests rather than file sizes alone so updated custom MangoHud layers deploy automatically.
- **Automated Test Suite (`tests/test_v024.py`):** Added 8 automated unit and PyQt6 UI integration tests covering the Auto-GPU watcher lifecycle, `TWEAKS` UI rendering, profile reset, JSON backup/restore, Polkit rule generation, and direct CLI imports.

---

> **Testing Note:** Live-verified on **CachyOS (KDE Plasma 6 / Wayland)** with **AMD Ryzen 7 5800X + Intel Arc B570** (automatic OC/Eco switching, Polkit passwordless rule toggle, and system tray notifications confirmed).

---

## [v0.2.3-alpha] — 2026-12-30

## What's New & Fixed in `v0.2.3-alpha`

- **Zero-Restart Live Proton Hook (`_patch_proton_scripts_live`):** Injects a lightweight live loader at the top of installed Proton scripts (`Proton Experimental`, `Proton 10.0`, `Proton 9.0`, `compatibilitytools.d/*`) that reads `~/.config/xmx-manager/games_v8.json` at game launch—applying or unsetting `XESS`, `XESS_FG`, `FSR`, `XESS_ASYNC`, `MANGOHUD_XMX`, and `VK_LOADER_LAYERS_ENABLE` immediately after clicking **Apply**, without ever needing to restart Steam.
- **Bundled Custom-Patched MangoHud Layer (`libMangoHud_xmx.so` / `MANGOHUD_XMX=1`) (`#1`):** Ships a prebuilt XMX-patched MangoHud Vulkan layer (`VK_LAYER_MANGOHUD_overlay_xmx`) directly inside the package and `.AppImage`, automatically deployed on launch to display true post-frame-generation FPS (e.g., `136–144 FPS` instead of pre-FG `36 FPS`) for `LSFG-VK` and `XeFG 3x/4x` without overlapping the system MangoHud layer.
- **Strict Session Environment Cleanup (`#4`):** Toggling off `FSR=xess`, `XESS_FG`, `XESS_ASYNC`, or `LSFG-VK` immediately removes those variables from `systemd --user`, `~/.config/environment.d/50-xess-xmx.conf`, and the active game process on **Apply**, restoring native in-game FSR Frame Generation options.
- **UE5 & LSFG-VK Conflict Guardrails (`#3`):** Enabling `LSFG-VK` automatically disables conflicting `XESS_FG` for the active game profile, while toggling on `XESS_ASYNC=1` logs an inline warning for Unreal Engine 5 titles shipping native `libxell.dll`.
- **Optional Steam Launch Options Copy Dialog (`#7`):** Hidden the Steam Launch Options copy modal by default and added an opt-in checkbox in **Settings** (`Show Steam Launch Options Copy Dialog`).
- **Exact Per-Game Proton Version Detection & UE5 MangoHud Profiles:** Reads the exact per-game compatibility tool and build number from Steam's `CompatToolMapping` (e.g., `Proton 10.0 (10.0-4)`), auto-generates `wine-<game>-Win64-Shipping.conf` configs for UE5 titles, deduplicates refresh logs (`#2`), and fixes `closeEvent` when *Minimize to System Tray* is unchecked.

---

## Known Bugs & Limitations

- **Auto GPU Profile Watcher:** The per-game `Auto GPU Preset` UI selector is present, while the background process watcher applying presets automatically on `.exe` launch is scheduled for `v0.2.5-alpha` (`#5`).
- **Real-Time Telemetry Graphs:** Live GPU/frametime history charts are scheduled for `v0.3.0` (`#6`).

---

> **Testing Note:** Tested on **CachyOS (KDE Plasma 6 / Wayland)** with **AMD Ryzen 7 5800X + Intel Arc B570**. Other Linux distributions (`install.sh` supports `pacman`, `dnf`, `apt-get`, `zypper`) and Intel Arc models are supported in code — feedback and bug reports are welcome!

---

## Known Bugs & Limitations

- **Auto GPU Profile Watcher:** The per-game `Auto GPU Preset` UI selector is present, while the background process watcher applying presets automatically on `.exe` launch is scheduled for `v0.2.5-alpha` (`#5`).
- **Real-Time Telemetry Graphs:** Live GPU/frametime history charts are scheduled for `v0.3.0` (`#6`).

---

> **Testing Note:** Tested on **CachyOS (KDE Plasma 6 / Wayland)** with **AMD Ryzen 7 5800X + Intel Arc B570**. Other Linux distributions (`install.sh` supports `pacman`, `dnf`, `apt-get`, `zypper`) and Intel Arc models are supported in code — feedback and bug reports are welcome!

---

## [v0.2.2-alpha] — 2026-12-29

### Added
- **Browser-Style 4-Tab Navigation & Live `PL` / `EN` Switching:** Clean text navigation across *Games & Mods*, *GPU Control & OC*, *System & Diagnostics*, and *Settings* with auto-wrapping `FlowLayout` sub-tabs, manual game list refresh (`↻`), and a soft blurred game-art backdrop.
- **Universal Intel Arc GPU Control & OC (`gpu_tuner.py`):** Auto-detection across both `xe` and legacy `i915` kernel drivers, hardware telemetry (`VRAM`, active/boost clocks, fan `RPM`, `GPU pkg` & `VRAM` temperatures), 1-click presets (*Silent / Eco*, *Balanced / Stock*, *Performance / OC*), manual TDP (`power1_cap`) & clock sliders safely capped at `rp0_freq`, and optional `systemd` boot persistence.
- **`lsfg-vk 2.1.0` & Gamescope Microcompositor Integration:** Automated `version = 2` `conf.toml` generation (`[[profile]]` + `active_in = [...]` array syntax) across multi-drive Steam libraries, **LSFG 4.0 vs. 3.1** model selector, and per-game `Gamescope` controls.
- **External Launchers & Per-Game Maintenance:** Pre-existing OptiScaler detection/cleanup inside game folders, per-game **Proton** version readout, 1-click **Steam Shader Cache** cleanup, and per-game **Auto GPU Preset** selector.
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
