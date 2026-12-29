# Developer Log (Devlog) — XMX Linux Driver Manager

Chronological engineering log tracking new features, hardware testing on **Intel Arc B570 (Battlemage)**, bug fixes, and architectural decisions.

---

## 2026-12-29 (Evening) — *Cyberpunk 2077* v2.51 Ray Tracing Ultra Benchmarks (`v0.2.2-alpha`)
### Benchmark Results (1080p, Custom Max + RT Ultra, Proton Experimental)
- **Native 1080p (No Upscaler / FG):** `20.65 Avg FPS` (`15.78` Min / `29.00` Max).
- **Intel XeSS 2.0 (`Quality`, No FG):** Reproduced an engine `flatlined` crash under full RT Ultra load.
- **Intel XeSS 2.0 (`Quality`) + `XeFG 2x`:** `47.33 Avg FPS` (`32.88` Min / `61.84` Max), more than doubling baseline performance.
- **Intel XeSS 2.0 (`Auto`) + `XeFG 3x`:** `~55–60 FPS` *(likely inaccurate due to the known MangoHud FPS readout bug at `3x`/`4x`; `50 FPS` frame cap recommended for optimal pacing)*.
- **Layer & HUD Findings:** Verified in-flight DLL replacement (`libxess_fg.dll 1.1.0.19 -> 1.3.1.78`) and isolated `VK_LAYER_LSFGVK_frame_generation` so it only loads when LSFG-VK is active, preventing swapchain conflicts with `VK_LAYER_XESS_xmx`. Documented that MangoHud reports full FPS at `2x` but shows half-refresh base FPS (`72 FPS` on `144 Hz`) at `3x`/`4x`.

---

## 2026-12-29 — `lsfg-vk 2.1.0` Integration, Model Switcher & Multi-Drive `.exe` Discovery (`0.2.2 dev`)
### What Was Built & Fixed Today
- **Full `lsfg-vk 2.1.0` Pipeline Integration:**
  - Updated environment variable mapping to match the latest `lsfg-vk 2.1.0` layer (`LSFGVK_ENV=1`, `LSFGVK_MULTIPLIER`, `LSFGVK_DLL_PATH`, and `DISABLE_LSFGVK`), and automatically injected `VK_LAYER_LSFGVK_frame_generation` into `VK_LOADER_LAYERS_ENABLE`.
  - Updated `~/.config/lsfg-vk/conf.toml` generation to strict `version = 2` (`[[profile]]` + `active_in = [...]` array syntax), auto-locating `lsfg-vk.dll` / `Lossless.dll` across any secondary Steam drive via `libraryfolders.vdf`.
- **LSFG Model Version Selector (`4.0` vs. `3.1`):** Added a model selector in the **LSFG-VK & Mako** tab allowing users to switch between **LSFG 4.0 (Default / Best Quality)** and **LSFG 3.1 (Legacy / Fast)**.
- **Universal Multi-Drive `.exe` Discovery & Session Cleanup:** Enhanced `_find_game_exes()` to recursively scan game folders across all mounted Steam libraries (including `Binaries/Win64/`, `bin/x64/`, and 15-character Linux `/proc/comm` process names) and added automatic `systemctl --user unset-environment` cleanup when toggles like `FSR=xess` are disabled.

### Known Issue (Deferred)
- **MangoHud FPS Counter with `LSFG-VK`:** Frame generation via `lsfg-vk 2.1.0` works visually in-game, however **MangoHud** currently still reports the pre-LSFG base framerate on Wayland/XWayland despite layer ordering adjustments. Investigating MangoHud post-present frame counting for `LSFG-VK` is deferred for a future update.

---

## 2026-12-28 (Night) — Game Testing & Compatibility Findings (`0.2.2 dev version`)
### Tested: *Mafia: The Old Country* (1080p, Ryzen 7 5800X + Intel Arc B570)
- **Proton 10.0 vs. Proton Experimental:** Discovered that running this Unreal Engine 5 title on **Proton 10.0** causes severe VKD3D/CPU queue stalls (GPU utilization drops to ~29% at ~25–30 FPS, and enabling `XESS_ASYNC=1` triggers a Wine C++ Runtime crash). Switching to **Proton Experimental** resolves the bottleneck and unlocks hardware **XeSS 3.0 MFG 3x**, raising the FPS counter to **~74+ FPS (`13.5 ms`)**.
- **Frame Pacing & Final Recommendation:** Because the game ships with built-in UE5 `Intel XeSS 3.0.5` libraries that enforce their own frame pacing (`XMX_LAYER_PACE=1`), noticeable micro-stuttering persists with forced `XeFG`. For the smoothest gameplay in *Mafia: The Old Country*, disabling `XESS=auto` / `XeFG` in XMX Manager and using **in-game `AMD FSR (Native)` + built-in `FSR Frame Generation`** (~50–60 FPS) is recommended.
- **UI & Add-on Scanner Validation:** Verified automatic detection and cleanup of pre-existing Goverlay/OptiScaler installations (`dxgi.dll`, `OptiScaler.ini`), per-game `Clear Shader Cache`, `Clear Log` button, and live `PL` / `EN` switching across all 4 browser-style top tabs.

---

## 2026-12-28 — Preparing `v0.2.2-alpha` (Local Build & QA Testing)
### What Was Built Today
- **Browser-Style Top Tab Navigation & Larger UI (`1280x820`):** Replaced crowded rows with clean text navigation across **Games & Mods**, **GPU Control & OC**, **System & Diagnostics**, and **Settings**, an auto-wrapping `FlowLayout` for per-game sub-tabs, a quick game-list refresh button (`↻`), and a soft blurred game-art backdrop.
- **Universal Intel Arc GPU Control & OC (`gpu_tuner.py`):**
  - Auto-detects any Intel Arc GPU (`0x8086`) across both `xe` and legacy `i915` kernel drivers.
  - Displays live hardware specs (`VRAM`, active/boost clocks, fan `RPM`, `GPU pkg` temp, and `VRAM` memory chip temps) alongside 1-click presets (**Silent / Eco**, **Balanced / Stock**, **Performance / OC**), manual TDP (`power1_cap`) and clock (`min_freq` / `max_freq`) sliders safely capped at `rp0_freq`, and optional `systemd` boot persistence.
- **Gamescope Microcompositor Integration:** Added per-game and global toggles for `gamescope` (`-f` / `-b`, output resolution `1080p`/`1440p`/`4K`, refresh cap `-r`, AMD FSR / NIS filters `-F`, and `--mangoapp`).
- **Smart Add-on Detection & Per-Game Maintenance (`addons_manager.py`):**
  - Automatically scans Steam library directories (`libraryfolders.vdf` + `appmanifest_*.acf`) to detect pre-existing **OptiScaler** installations (e.g., *Mafia: The Old Country*) and offers 1-click injection/removal without touching Steam Launch Options.
  - Detects system-wide **LSFG-VK** layers, downloads releases from GitHub (`cdozdil/OptiScaler`, `PancakeTAS/lsfg-vk`), shows per-game **Proton** versions, and provides 1-click per-game **Steam Shader Cache** cleanup.
- **KDE System Tray, Startup Driver Update Check & Deep-Sleep Mode:** Added `QSystemTrayIcon` integration, quick GPU preset switching from the tray right-click menu, `--minimized` autostart, startup update notifications for the custom `xess-xmx-linux` driver, and a `0% CPU` + RAM cache release mode when minimized to tray.

### Next Steps
- Run full stability and UI bug testing across multiple Steam titles on **CachyOS (KDE Plasma 6 / Wayland)** before packaging and publishing the `v0.2.2-alpha` `.AppImage` release.

---

## 2026-12-28 — Released `v0.2.1-alpha`
### Breakthroughs & Fixes
- **Zero-Launch-Options Steam Automation:** Eliminated the need to paste `%command%` strings into Steam or restart Steam when changing Frame Gen multipliers (`2x`–`5x`). Generates per-executable `wine-<exe>.conf` files in `~/.config/MangoHud/` and live-syncs `systemd` / `50-xess-xmx.conf`.
- **MangoHud `legacy_layout=0` & Base FPS Watermark:** Fixed UE5 startup crashes (*Everwind*) and rendered `ARC_XMX_FG_<N>x_BASE_DIV_<N>_ID_<APPID>` cleanly at the top of the overlay.
- **Multi-Distro Installer (`install.sh`):** Added automatic package detection for `pacman`, `dnf`, `apt-get`, and `zypper` (tested exclusively on CachyOS).

---

## 2026-12-27 — Released `v0.1.0-alpha`
### Initial Public Release
- Built the initial PyQt6 control hub orchestrating `xess-xmx-linux` (`HHHHanasak1`), `OptiScaler`, `lsfg-vk`, `MangoHud`, and `Mako` OSD.
- Validated **Intel XeSS 3.0 Multi-Frame Generation (2x–4x)** on **Ryzen 7 5800X + Intel Arc B570** in *Everwind* (1080p Ultra: `~80 FPS` XeSS Quality -> `~200–210 FPS` with XeFG 4x).
