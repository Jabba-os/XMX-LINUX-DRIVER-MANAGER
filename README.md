# XMX Linux Driver Manager (`v0.2.2-alpha`)

![Version](https://shields.io)
![Platform](https://shields.io)
![GPU](https://shields.io)
![License](https://shields.io)

DISCLAIMER:Please before reporting an issue check if there is listed your problem already and check roadmap if am working on this right now (i update it 2/3 times a day)


A clean, easy-to-use control panel for **Intel Arc (Alchemist & Battlemage)** graphics cards on Linux. Turn on **Intel XeSS**, **Multi-Frame Generation (2x–5x)**, **OptiScaler**, **Lossless Scaling**, and **MangoHud** for your Steam games with a single click — no terminal commands, config editing, or Steam Launch Options needed.

📓 **Follow development progress in [`DEVLOG.md`](DEVLOG.md).**

> **ℹ️ Good to know:** This app is a simple all-in-one manager that sets up and connects trusted open-source tools made by the Linux gaming community (all credited with links below).

> **⚠️ Alpha Notice (`v0.2.2-alpha`):** Early public alpha release tested on CachyOS (KDE Plasma 6 / Wayland) with Intel Arc Battlemage GPUs.

---

## ⚙️ How It Works (In Brief)

**XMX Linux Driver Manager** is a lightweight Python/PyQt6 frontend that automates Intel Arc gaming setups on Linux without bundling any third-party binaries:

1. **Driver & Layer Setup:** Fetches and installs the custom Intel XeSS XMX Vulkan layer from **[HHHHanasak1/xess-xmx-linux](https://github.com)** directly from GitHub.
2. **Upscaler & Frame Gen Orchestration:** Configures **XeSS 3.0 MFG (`XESS_FG=2..5`)**, injects **[cdozdil/OptiScaler](https://github.com)** DLL proxies (`dxgi.dll` / `winmm.dll`) into Steam game folders, or enables **[PancakeTAS/lsfg-vk](https://github.com)** Vulkan frame generation.
3. **Steam & Overlay Integration:** Auto-scans Steam libraries (`libraryfolders.vdf` / `appmanifest_*.acf`), generates ready-to-paste `%command%` launch options with **[flightlessmango/MangoHud](https://github.com)** verification badges and **[emersion/mako](https://github.com)** OSD notifications, and reads live GPU telemetry from Linux `sysfs`/`hwmon`.

---

## 🔗 Built On & Third-Party Projects

This project relies on and integrates the following open-source projects created by their respective authors:

| Project | Repository | Role in XMX Linux Driver Manager |
|---|---|---|
| **xess-xmx-linux** | https://https://https://github.com | Core Intel XeSS XMX Vulkan layer, ANV CM kernel injection, XeSS 3.0 MFG (`2x`–`5x`), and XeSS SDK runtime bridge |
| **OptiScaler** | https://https://https://github.com | Per-game DLL proxy (`dxgi.dll` / `winmm.dll` / `version.dll`) enabling XeSS XMX upscaling & frame generation in DLSS/FSR games |
| **lsfg-vk** | https://https://https://github.com | Lossless Scaling Vulkan frame generation layer (`ENABLE_LSFG`, frame multiplier & performance mode) |
| **MangoHud** | https://https://https://github.com | In-game Vulkan/OpenGL performance overlay, FPS/frametime metrics, and active XMX verification watermark |
| **Mako** | https://https://https://github.com | Lightweight Wayland notification daemon used for desktop OSD launch toasts (`notify-send`) |
| **Proton / Valve** | https://https://https://github.com | Steam Windows-to-Linux compatibility layer & `localconfig.vdf` launch options integration |

---

## ✨ Features

- **One-Click `xess-xmx-linux` Manager:** Fetches the latest release from GitHub, installs, updates, or cleanly uninstalls the third-party XMX Vulkan layer.
- **Intel XeSS 3.0 MFG & XeFG Control:** Configure `XESS=auto`, `XESS_FG` (`2x`–`5x` multipliers), `XESS_ASYNC=1`, `FSR=xess` routing, and `OFLOW_FG=1` globally or per Steam game.
- **Per-Game OptiScaler Injector:** One-click injection and removal of `dxgi.dll`, `winmm.dll`, or `version.dll` directly into Steam game folders.
- **LSFG-VK & Mako OSD Integration:** Frame multiplier sliders (`2x`–`4x`), performance mode, HDR support, and desktop OSD notifications.
- **Steam Launch Options Generator:** Copies ready-to-paste `%command%` launch strings to the clipboard and persists profiles in `localconfig.vdf`.
- **Live Intel Arc Telemetry:** Real-time GPU clock (`MHz`), power draw (`W`), and temperature (`°C`) with zero-CPU idle pause when minimized.
- **Bilingual UI (`EN` / `PL`):** Instant language toggle from the top bar.

---

## 📋 System Requirements

- **GPU:** Intel Arc Dedicated or Integrated GPU with XMX / Xe support (Alchemist A-series & Battlemage B-series)
- **OS:** **Tested only on CachyOS** (the installer also supports Arch, Fedora/Nobara, Ubuntu/Debian, and openSUSE, though other distros are currently untested)
- **Kernel & Vulkan:** Linux Kernel **6.12+** + basic Intel Vulkan runtime (`vulkan-intel` / `mesa-vulkan-drivers`) — the custom **[xess-xmx-linux](https://github.com/HHHHanasak1/xess-xmx-linux)** driver/layer is **downloaded and installed automatically by the app in 1 click**
- **Software Dependencies:** `Python 3.10+`, `PyQt6`, `Pillow`, `Steam` (native Linux client), `MangoHud` (optional, for in-game overlay & watermark)

---

## 🚀 Quick Installation (All Major Distros)

The installer automatically detects **Arch / CachyOS**, **Fedora / Nobara**, **Ubuntu / Debian / Mint**, and **openSUSE**:

```bash
git clone https://github.com/Jabba-os/XMX-LINUX-DRIVER-MANAGER.git
cd XMX-LINUX-DRIVER-MANAGER
chmod +x install.sh
./install.sh
```

Launch **Linux XMX Manager** from your application menu or run `~/bin/xmx-manager.py`.


## 📊 Benchmarks

- **Test Build:** Ryzen 7 5800X, Intel Arc B570, 1080p, 16 GB RAM, CachyOS (always tested on up-to-date packages, XMX Manager `0.2.2 dev version`)

### Everwind (Ultra Preset, 1080p)

| Upscaling / Frame Generation Mode | Average FPS |
|---|---|
| **XeSS Quality** | `~80 FPS` |
| **XeSS Quality + XeFG 2x** | `~140–160 FPS` |
| **XeSS Quality + XeFG 3x** | `~180 FPS` |
| **XeSS Quality + XeFG 4x** | `~200–210 FPS` |

---

### Mafia: The Old Country (1080p, Tested on XMX Manager `0.2.2 dev version`)
- **Status:** ⚠️ Micro-stuttering with `XeFG` — **Recommended: In-Game `AMD FSR (Native)` + `FSR Frame Gen` (~50–60 FPS)**
- **Why `XeFG` is not recommended here:**
  - On **Proton 10.0**, the game suffers from severe VKD3D/CPU queue stalls (GPU usage drops to ~29% at ~25–30 FPS, and `XESS_ASYNC=1` triggers a Wine C++ Runtime error).
  - Switching to **Proton Experimental** unlocks **XeSS 3.0 MFG 3x** and boosts the FPS counter to **~74+ FPS (`13.5 ms`)**, **however noticeable micro-stuttering persists** because the game engine forces its own frame pacing path (`XMX_LAYER_PACE=1`) over its built-in UE5 XeSS 3.0.5 libraries.
  - **Best Smoothness:** Disable `XESS=auto` and `XeFG` for this title in XMX Manager and use **in-game `AMD FSR (Native)` + built-in `FSR Frame Generation`** for smooth **~50–60 FPS**(on medium/high) without micro-stutters.

  - **External `LSFG-VK 4.0` (`lsfg-vk 2.1.0`):** Tested and confirmed working in *Mafia: The Old Country* via the **LSFG-VK & Mako** tab (note: MangoHud currently still displays the pre-LSFG base FPS readout).
---

### Cyberpunk 2077 (v2.51, 1080p, Custom Max + Ray Tracing Ultra, Tested on `v0.2.3-dev-version`)
- **Proton Version:** `Proton Experimental` (`--launcher-skip`)
- **Driver Hook Behavior:** Automatically upgrades built-in `libxess.dll` (`2.0.1.41` -> `2.0.2.68`), `libxess_fg.dll` (`1.1.0.19` -> `1.3.1.78`), and `libxell.dll` (`1.1.0.6` -> `1.3.2.10`).

| Configuration (1080p, Max + RT Ultra) | Avg FPS | Min / Max FPS | Notes |
| :--- | :---: | :---: | :--- |
| **Native 1080p (No Upscaler / No FG)** | `20.65 FPS` | `15.78` / `29.00` | Built-in benchmark (`64.54s`, `1333` frames) |
| **Intel XeSS 2.0 (`Auto`) — No FG** | `Crash` | — | Engine `flatlined` crash on RT Ultra without FG |
| **Intel XeSS 2.0 (`Auto`) + `XeFG 2x`** | `140-150 FPS while driving around around 120 recommended for smooth gameplay on highest settings` | - | gameplay heywood |
| **Intel XeSS 2.0 (`Auto`) + `XeFG 3x`** | `~ most of time 160-170 up to 200 FPS driving around with car around 140 FPS most recommended with 144hz monitor` | — | gameplay heywood |
| **Intel XeSS 2.0 (`Auto`) + `XeFG 4x`** | `~200 FPS but not recommended game slows down alot` | — | gameplay heywood |

- **Technical Notes:**
  - In-game **Frame Generation** must be set to **`Intel XeSS Frame Generation`** (keep `FSR=xess` disabled since the game ships native XeSS FG).
  - **MangoHud Readout:** MangoHud accurately reports multiplied FPS at **`2x`**, while at **`3x` / `4x`** on Wayland (`144 Hz` display) it reflects the pre-compositor base framerate (`72 FPS` cap = half refresh rate).

---

### Custom-Patched MangoHud Layer (`libMangoHud_xmx.so`)
- **What was modified:** Built a dedicated Vulkan overlay library (`src/xmx_app/libMangoHud_xmx.so`, registered as `VK_LAYER_MANGOHUD_overlay_xmx` with trigger `MANGOHUD_XMX=1`) patched in `src/overlay.cpp` (`sw_stats.fps`) to read active frame-generation multipliers directly from `~/.config/lsfg-vk/conf.toml` (`multiplier`) and environment variables (`LSFGVK_MULTIPLIER`, `LSFG_MULTIPLIER`, `XESS_FG >= 3`).
- **Why it is needed:** Upstream `MangoHud` counts `vkQueuePresentKHR` calls before `VK_LAYER_LSFGVK_frame_generation` and `VK_LAYER_XESS_xmx` (`3x`/`4x`) present interpolated frames to the Wayland/XWayland compositor (e.g., showing `36 FPS` instead of `144 FPS` at `4x` on a `144 Hz` display). Using a dedicated `MANGOHUD_XMX=1` trigger also prevents the system `MangoHud` layer from overlapping the patched overlay.

---

## 🛠️ Tech Stack & Development

- **Language & GUI:** Python 3, PyQt6 (custom Liquid Glass QSS theme), Pillow
- **System Integration:** Linux `sysfs` / `hwmon` GPU telemetry, Steam VDF/ACF parsers, Wayland/X11 desktop integration
- **AI-Assisted Development:** Architected and developed with assistance from **Google Gemini**.

## 📄 License

Distributed under the **MIT License** (see [`LICENSE`](LICENSE)). Third-party tools configured by this application remain under their respective open-source licenses.
