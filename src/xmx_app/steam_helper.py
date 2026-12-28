import json, os, re, shutil, subprocess, time
from pathlib import Path

_LAST_ENERGY = [None, None]

def detect_intel_gpu():
    try:
        out = subprocess.check_output(["lspci"], text=True, stderr=subprocess.DEVNULL)
        for line in out.splitlines():
            if ("VGA" in line or "Display" in line) and "Intel" in line:
                m = re.search(r"\[(Arc [^\]]+)\]", line)
                if m: return f"Intel {m.group(1)}"
                return re.sub(r"Intel Corporation\s*|\s*\(rev [^)]+\)", "", line.split(":", 2)[-1].strip())[:28]
    except Exception: pass
    return "Intel Arc GPU"

def read_intel_telemetry():
    freq, power, temp = "0 MHz", "— W", "—"
    for card in sorted(Path("/sys/class/drm").glob("card[0-9]")):
        dev = card / "device"
        if not (dev / "vendor").exists() or "0x8086" not in (dev / "vendor").read_text(errors="ignore"): continue
        for f in list(dev.rglob("act_freq")) + list(card.rglob("act_freq")) + list(card.rglob("gt_act_freq_mhz")):
            try: freq = f"{int(f.read_text().strip())} MHz"; break
            except Exception: pass
        for hw in dev.glob("hwmon/hwmon*"):
            for tf in ("temp2_input", "temp1_input"):
                if (hw / tf).exists():
                    try: temp = f"{int((hw / tf).read_text().strip()) // 1000}°C"; break
                    except Exception: pass
            for pf in ("power1_input", "power1_average"):
                if (hw / pf).exists():
                    try: power = f"{int((hw / pf).read_text().strip()) / 1_000_000:.0f} W"; break
                    except Exception: pass
            if power == "— W":
                ef_list = list(hw.glob("energy*_input"))
                if ef_list:
                    try:
                        now, e_uj = time.monotonic(), int(ef_list[0].read_text().strip())
                        if _LAST_ENERGY[0] is not None and now > _LAST_ENERGY[0]:
                            watts = (e_uj - _LAST_ENERGY[1]) / 1_000_000 / (now - _LAST_ENERGY[0])
                            if 0 <= watts < 500: power = f"{watts:.0f} W"
                        _LAST_ENERGY[0], _LAST_ENERGY[1] = now, e_uj
                    except Exception: pass
        if temp != "—": break
    return f"{freq} - {power} - {temp}"

def find_steam_libs():
    cands = [Path.home() / ".local/share/Steam", Path.home() / ".steam/steam", Path.home() / ".var/app/com.valvesoftware.Steam/.local/share/Steam"]
    libs = []
    for base in cands:
        if base.exists() and base.resolve() not in [x.resolve() for x in libs]: libs.append(base)
        vdf = base / "steamapps/libraryfolders.vdf"
        if vdf.exists():
            for m in re.finditer(r'"path"\s+"([^"]+)"', vdf.read_text(errors="ignore")):
                p = Path(m.group(1))
                if p.exists() and p.resolve() not in [x.resolve() for x in libs]: libs.append(p)
    return libs

def get_game_install_dir(appid):
    for lib in find_steam_libs():
        acf = lib / f"steamapps/appmanifest_{appid}.acf"
        if acf.exists():
            m = re.search(r'"installdir"\s+"([^"]+)"', acf.read_text(errors="ignore"))
            if m and (lib / "steamapps/common" / m.group(1)).exists(): return lib / "steamapps/common" / m.group(1)
    return None

def get_steam_state_hash():
    m = []
    for lib in find_steam_libs():
        sa = lib / "steamapps"
        if sa.exists(): m.extend([str(sa.stat().st_mtime), str(len(list(sa.glob("appmanifest_*.acf"))))])
    return "|".join(m)

def clear_shader_cache(appid=None):
    rem = 0
    for lib in find_steam_libs():
        sc = lib / "steamapps/shadercache"
        if not sc.exists(): continue
        for t in ([sc / appid] if appid and appid != "GLOBAL" else list(sc.iterdir())):
            if t.exists() and t.is_dir(): shutil.rmtree(t, ignore_errors=True); rem += 1
    return rem

def send_mako_osd(title, body):
    if shutil.which("notify-send"):
        subprocess.Popen(["notify-send", "-a", "Linux XMX Manager", "-i", "video-display", title, body]); return True
    return False

def find_game_art(appid, libs):
    thumb, hero = None, None
    for lib in libs:
        cache = lib / "appcache/librarycache"
        if not cache.exists(): continue
        ad = cache / appid
        if ad.exists():
            hdrs = list(ad.rglob("*header*.jpg"))
            hrs = list(ad.rglob("*library_hero*.jpg")) + list(ad.rglob("*capsule_616x353*.jpg"))
            if hdrs: thumb = hdrs[0]
            hero = hrs[0] if hrs else (hdrs[0] if hdrs else None)
        if not thumb and (cache / f"{appid}_header.jpg").exists(): thumb = cache / f"{appid}_header.jpg"
        if not hero: hero = (cache / f"{appid}_library_hero.jpg") if (cache / f"{appid}_library_hero.jpg").exists() else thumb
        if thumb: break
    return thumb, hero

def scan_games():
    libs, found, skip = find_steam_libs(), [], {"Steamworks", "Steam Linux Runtime", "Proton", "SteamVR", "Lossless Scaling"}
    for lib in libs:
        sa = lib / "steamapps"
        if not sa.exists(): continue
        for acf in sa.glob("appmanifest_*.acf"):
            txt = acf.read_text(errors="ignore")
            mid, mname, mst = re.search(r'"appid"\s+"(\d+)"', txt), re.search(r'"name"\s+"([^"]+)"', txt), re.search(r'"StateFlags"\s+"(\d+)"', txt)
            if mid and mname and (not mst or mst.group(1) == "4") and not any(s.lower() in mname.group(1).lower() for s in skip):
                th, hr = find_game_art(mid.group(1), libs); found.append((mid.group(1), mname.group(1), th, hr))
    return sorted(found, key=lambda x: x[1].lower())

def _find_game_exes(appid):
    exes = []
    libs = [Path.home() / ".local/share/Steam/steamapps"]
    vdf = libs[0] / "libraryfolders.vdf"
    if vdf.exists():
        for m in re.finditer(r"\"path\"\s+\"([^\"]+)\"", vdf.read_text(errors="ignore")):
            lp = Path(m.group(1)) / "steamapps"
            if lp.exists() and lp not in libs:
                libs.append(lp)
    for lib in libs:
        acf = lib / f"appmanifest_{appid}.acf"
        if acf.exists():
            m = re.search(r"\"installdir\"\s+\"([^\"]+)\"", acf.read_text(errors="ignore"))
            if m:
                gdir = lib / "common" / m.group(1)
                if gdir.exists():
                    for exe in gdir.rglob("*.exe"):
                        if not any(x in exe.name.lower() for x in ("crash", "unins", "redist", "setup", "ue4prereq")):
                            exes.append(exe.stem)
    return list(dict.fromkeys(exes))

def build_launch_string(appid, profiles):
    return "# Zero Launch Options needed! Managed automatically via XMX & MangoHud per-exe configs."

def inject_proton(profiles):
    mh_dir = Path.home() / ".config/MangoHud"
    mh_dir.mkdir(parents=True, exist_ok=True)
    for old_f in mh_dir.glob("wine-*.conf"):
        try:
            if "# XMX_MANAGED" in old_f.read_text(errors="ignore"):
                old_f.unlink()
        except Exception:
            pass
    g_env = dict(profiles.get("GLOBAL", {}).get("env", {}))
    active_fg = g_env.get("XESS_FG", "")
    any_mh = False
    for appid, pdata in profiles.items():
        if appid == "GLOBAL" or str(appid).startswith("_") or not isinstance(pdata, dict):
            continue
        env = dict(pdata.get("env", {}))
        if "XESS_FG" in env:
            active_fg = env["XESS_FG"]
        wm = env.get("XMX_WATERMARK") == "1"
        mh_on = env.get("MANGOHUD") == "1"
        if wm or mh_on:
            any_mh = True
            mult = 1
            if "XESS_FG" in env:
                m = str(env["XESS_FG"])
                mult = int(m) if m.isdigit() else 2
                lbl = f"FG_{mult}x" if mult > 2 else "XeFG_2x"
            elif "ENABLE_LSFG" in env:
                mult = int(str(env.get("LSFG_MULTIPLIER", 2)))
                lbl = f"LSFG_{mult}x"
            else:
                lbl = "XMX_ON"
            cfg_lines = ["# XMX_MANAGED", "legacy_layout=0", "font_size=20", "text_color=10B981"]
            if wm:
                base_info = f"_BASE_DIV_{mult}" if (env.get("MH_BASE_FPS") == "1" and mult > 1) else ""
                cfg_lines.append(f"custom_text=ARC_XMX_{lbl}{base_info}_ID_{appid}")
            if env.get("MH_FULL") == "1":
                cfg_lines.extend(["gpu_stats", "gpu_temp", "gpu_core_clock", "cpu_stats", "cpu_temp", "ram"])
            cfg_lines.extend(["fps", "frametime"])
            if env.get("MH_GRAPH") == "1":
                cfg_lines.append("frame_timing")
            for exe_stem in _find_game_exes(appid):
                (mh_dir / f"wine-{exe_stem}.conf").write_text(chr(10).join(cfg_lines) + chr(10))
    env_d = Path.home() / ".config/environment.d/50-xess-xmx.conf"
    if env_d.exists():
        lines_e = [l for l in env_d.read_text().splitlines() if not l.startswith("XESS_FG=") and not l.startswith("MANGOHUD=")]
        if active_fg:
            lines_e.append(f"XESS_FG={active_fg}")
        if any_mh:
            lines_e.append("MANGOHUD=1")
        env_d.write_text(chr(10).join(lines_e) + chr(10))
        subprocess.run(["systemctl", "--user", "set-environment", f"MANGOHUD={1 if any_mh else 0}", f"XESS_FG={active_fg}", "VK_LOADER_LAYERS_ENABLE=VK_LAYER_XESS_xmx:VK_LAYER_MANGOHUD_overlay_x86_64"], check=False)
    return len([k for k, v in profiles.items() if k != "GLOBAL" and not str(k).startswith("_") and isinstance(v, dict)])
