# Project Roadmap — XMX Linux Driver Manager (`v0.1.0` → `v0.3.0`)

Comprehensive engineering roadmap covering completed releases, active `v0.2.2-alpha` development, known bug fixes, and planned features leading up to **`v0.3.0`**.

---

## ✅ Completed Milestones

### `v0.1.0-alpha` — Initial Release
- PyQt6 control hub orchestrating `xess-xmx-linux` (`HHHHanasak1`), `OptiScaler`, `lsfg-vk`, `MangoHud`, and `Mako` OSD.
- Validated **Intel XeSS 3.0 Multi-Frame Generation (`2x`–`4x`)** on **Intel Arc B570 (Battlemage)**.

### `v0.2.1-alpha` — Zero-Launch-Options Steam Automation
- Per-executable `wine-<exe>.conf` generation for MangoHud (`legacy_layout=0`) with pre-FG base FPS divisor watermark (`ARC_XMX_FG_<N>x_BASE_DIV_<N>_ID_<APPID>`).
- Live `systemd` & `environment.d` synchronization eliminating manual `%command%` Steam launch options.
- Multi-distro `install.sh` support (`pacman`, `dnf`, `apt-get`, `zypper`).

---

## 🚧 In Progress (`v0.2.2-alpha` — Local Build & QA Testing)

- **Browser-Style 4-Tab UI & Live Bilingual (`PL` / `EN`) Switching:**
  - Clean text navigation across **Games & Mods**, **GPU Control & OC**, **System & Diagnostics**, and **Settings**, auto-wrapping `FlowLayout` sub-tabs, manual library refresh (`↻`), and a blurred game-art backdrop.
- **Universal Intel Arc GPU Control & OC (`gpu_tuner.py`):**
  - Auto-detection across `xe` and `i915` kernel drivers, hardware telemetry (`VRAM`, active/boost clocks, fan `RPM`, `GPU pkg` & `VRAM` temps), 1-click presets (**Silent / Eco**, **Balanced / Stock**, **Performance / OC**), TDP/clock sliders safely capped at `rp0_freq`, and optional `systemd` boot persistence.
- **`lsfg-vk 2.1.0` & Gamescope Microcompositor Integration:**
  - Automated `version = 2` `conf.toml` generation (`[[profile]]` + `active_in = [...]` array syntax), multi-drive Steam library scanning (`libraryfolders.vdf`), **LSFG 4.0 vs. 3.1** model selector, and per-game `Gamescope` controls.
- **External Launchers & Per-Game Maintenance:**
  - Automatic detection of **Heroic Games Launcher** (GOG / Epic) and **Lutris** titles alongside Steam games.
  - Pre-existing OptiScaler detection/cleanup inside game directories, per-game **Proton** version readout, 1-click **Steam Shader Cache** cleanup, and per-game **Auto GPU Preset** selector.
- **KDE System Tray & Deep-Sleep Mode:**
  - Single tray icon with right-click GPU preset switching, `--minimized` autostart, startup update checks for `xess-xmx-linux`, and `0% CPU` + RAM cache cleanup when hidden to tray.

---

## 🐞 Known Bugs & Stabilization Fixes (Priority Targets)

- [ ] **Post-LSFG MangoHud FPS Counter on Wayland/XWayland:** Fix Vulkan implicit/explicit layer presentation ordering (`VK_LOADER_LAYERS_ENABLE`) so MangoHud reports full multiplied FPS rather than pre-LSFG base FPS when `lsfg-vk 2.1.0` is active.
- [ ] **Strict Session Environment Cleanup (`FSR=xess` / `XESS_FG`):** Ensure toggling off `FSR=xess` or `XESS_FG` immediately unsets stale variables from `systemd` user sessions without requiring a Steam restart to restore native in-game FSR FG options (e.g., *Mafia: The Old Country*).
- [ ] **UI Log Deduplication:** Prevent repeated `Refreshed Steam games list` entries in the bottom log panel when clicking the manual refresh button (`↻`).
- [ ] **Automatic Conflict Guardrails for UE5 Titles:** Automatically disable `XESS_FG` when `LSFG-VK` is enabled for a title, and warn/guard against `XESS_ASYNC=1` in Unreal Engine 5 games with native `libxell.dll` to prevent *Wine C++ Runtime* crashes.
- [ ] **Duplicate Vulkan Layer Diagnostics:** Detect and clean up conflicting duplicate JSON manifests between `~/.local/share/vulkan/implicit_layer.d/` and `/usr/share/vulkan/implicit_layer.d/`.
- [ ] **Full `PL` / `EN` String Audit:** Ensure 100% of dynamic status messages, tooltips, and external launcher badges update immediately upon switching languages.

---

## 🔮 Planned Milestones (`v0.2.5-alpha` → `v0.3.0`)

### `v0.2.5-alpha` — Dynamic Runtime Automation & Advanced Frame Gen
- [ ] **Background Process Watcher for Auto GPU Profiles:** Automatically detect when a configured game `.exe` (Steam, Heroic, or Lutris) starts, apply its assigned GPU TDP/clock preset (`Performance / OC`), and restore `Balanced / Silent` clocks upon game exit.
- [ ] **Advanced `LSFG-VK` Tuning Controls:** Expose `flow_scale` slider (`50%`–`100%`), `performance_mode` toggle, `pacing` mode selector (`vsync` / `immediate`), and HDR support inside the **LSFG-VK & Mako** tab.
- [ ] **Extended Gamescope Options:** Add HDR output (`--hdr-enabled`), FSR/NIS sharpness slider (`--fsr-sharpness`), and adaptive sync (`--adaptive-sync`) toggles.

### `v0.3.0` — Telemetry Graphs, Vulkan Layer Health & Community Presets
- [ ] **Real-Time Telemetry & Frametime Graphs:** Live interactive charts inside **GPU Control & OC** tracking GPU power draw (`W`), core clock (`MHz`), fan `RPM`, and `GPU / VRAM` temperatures over time.
- [ ] **1-Click Vulkan Layer Health & Conflict Resolver:** Built-in diagnostic tool in **System & Diagnostics** that verifies active Vulkan layers (`VK_LAYER_XESS_xmx`, `VK_LAYER_LSFGVK_frame_generation`, `MangoHud`) and repairs broken/duplicate manifests.
- [ ] **Per-Game Profile Export/Import & Community Presets:** Shareable JSON game presets with tested Proton, XeFG, and LSFG-VK configurations across **Intel Arc Alchemist (A380–A770)** and **Battlemage (B570/B580)** GPUs.
- [ ] **Native Distribution Packages (AUR / Flatpak):** Provide an AUR `PKGBUILD` alongside the standalone `.AppImage` for effortless updates on Arch/CachyOS systems.
