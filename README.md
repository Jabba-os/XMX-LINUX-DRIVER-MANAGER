# XMX Linux Driver Manager (`v0.2.1-alpha`)

![Version](https://shields.io)
![Platform](https://shields.io)
![GPU](https://shields.io)
![License](https://shields.io)

A clean, easy-to-use control panel for **Intel Arc (Alchemist & Battlemage)** graphics cards on Linux. Turn on **Intel XeSS**, **Multi-Frame Generation (2x–5x)**, **OptiScaler**, **Lossless Scaling**, and **MangoHud** for your Steam games with a single click — no terminal commands, config editing, or Steam Launch Options needed.

📓 **Follow development progress in [`DEVLOG.md`](DEVLOG.md).**

> **ℹ️ Good to know:** This app is a simple all-in-one manager that sets up and connects trusted open-source tools made by the Linux gaming community (all credited with links below).

> **⚠️ Alpha Notice (`v0.2.1-alpha`):** Early public alpha release tested on CachyOS (KDE Plasma 6 / Wayland) with Intel Arc Battlemage GPUs.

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

  - **External `LSFG-VK 4.0` (`lsfg-vk 2.1.0`):** Tested and confirmed working smoothly in *Mafia: The Old Country* via the **LSFG-VK & Mako** tab (note: MangoHud currently still displays the pre-LSFG base FPS readout).
---

## 🛠️ Tech Stack & Development

- **Language & GUI:** Python 3, PyQt6 (custom Liquid Glass QSS theme), Pillow
- **System Integration:** Linux `sysfs` / `hwmon` GPU telemetry, Steam VDF/ACF parsers, Wayland/X11 desktop integration
- **AI-Assisted Development:** Architected and developed with assistance from **Google Gemini**.

## 📄 License

Distributed under the **MIT License** (see [`LICENSE`](LICENSE)). Third-party tools configured by this application remain under their respective open-source licenses.
