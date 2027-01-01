from hud_manager import ALL_MH_KEYS, build_mangohud_lines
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
    found = set()
    if not appid or appid == "GLOBAL":
        return []
    skip_words = ("crash", "unins", "redist", "setup", "prereq", "dxsetup", "vcredist", "easyanticheat", "battleye", "updater")
    q = chr(34)
    for lib in _all_steam_libs():
        acf = lib / f"appmanifest_{appid}.acf"
        if acf.exists():
            for ln in acf.read_text(errors="ignore").splitlines():
                if (q + "installdir" + q) in ln:
                    parts = ln.split(q)
                    if len(parts) >= 4:
                        gd = lib / "common" / parts[3]
                        if gd.exists():
                            for ef in gd.rglob("*.exe"):
                                low = ef.name.lower()
                                if not any(w in low for w in skip_words):
                                    found.add(ef.stem)
    return sorted(found)
def build_gamescope_prefix(env):
    if env.get("GS_ENABLE") != "1":
        return []
    gs = ["gamescope", "-b" if env.get("GS_BORDERLESS") == "1" else "-f"]
    res_map = {"1080p": ("1920", "1080"), "1440p": ("2560", "1440"), "4k": ("3840", "2160")}
    if str(env.get("GS_RES", "native")) in res_map:
        w, h = res_map[str(env["GS_RES"])]
        gs.extend(["-W", w, "-H", h])
    in_map = {"720p": ("1280", "720"), "900p": ("1600", "900"), "1080p": ("1920", "1080"), "1440p": ("2560", "1440")}
    if str(env.get("GS_IN_RES", "auto")) in in_map:
        iw, ih = in_map[str(env["GS_IN_RES"])]
        gs.extend(["-w", iw, "-h", ih])
    hz = str(env.get("GS_HZ", "0"))
    if hz.isdigit() and int(hz) > 0:
        gs.extend(["-r", hz])
    ups = str(env.get("GS_FILTER", "none"))
    if ups in ("fsr", "nis", "integer", "pixel", "linear"):
        gs.extend(["-F", ups])
    shp = str(env.get("GS_SHARPNESS", "0"))
    if shp.isdigit() and int(shp) > 0:
        gs.extend(["--sharpness", shp])
    for k, flag in [("GS_HDR", "--hdr-enabled"), ("GS_HDR_ITM", "--hdr-itm-enable"), ("GS_VRR", "--adaptive-sync"), ("GS_GRAB_CURSOR", "--force-grab-cursor"), ("GS_TEARING", "--immediate-flips"), ("GS_MANGOAPP", "--mangoapp")]:
        if env.get(k) == "1":
            gs.append(flag)
    gs.append("--")
    return gs

def build_launch_string(appid, profiles):
    is_pg = bool(appid and appid != "GLOBAL" and not str(appid).startswith("_") and isinstance(profiles.get(appid), dict))
    raw = dict(profiles[appid] if is_pg else profiles.get("GLOBAL", {}))
    env = dict(raw.get("env", {}))
    args = list(raw.get("args", []))
    gs_pref = build_gamescope_prefix(env)
    skip = ("XMX_WATERMARK", "MAKO_OSD", "MH_FULL", "MH_GRAPH", "MH_HORIZ", "MH_BASE_FPS")
    parts = []
    for k, v in env.items():
        if str(k).startswith("GS_") or k in skip:
            continue
        if k == "LSFG_MULTIPLIER" and int(v or 0) >= 2:
            parts.extend(["LSFGVK_ENV=1", f"LSFGVK_MULTIPLIER={v}"])
        else:
            parts.append(f"{k}={v}")
    return " ".join(gs_pref + parts + ["%command%"] + args)


def _all_steam_libs():
    libs = [Path.home() / ".local/share/Steam/steamapps"]
    vdf = libs[0] / "libraryfolders.vdf"
    q = chr(34)
    if vdf.exists():
        for line in vdf.read_text(errors="ignore").splitlines():
            if q + "path" + q in line:
                parts = line.split(q)
                if len(parts) >= 4:
                    lp = Path(parts[3]) / "steamapps"
                    if lp.exists() and lp not in libs:
                        libs.append(lp)
    return libs



def _find_lsfg_dll_path():
    cfg_file = Path.home() / ".config/lsfg-vk/conf.toml"
    if cfg_file.exists():
        for ln in cfg_file.read_text(errors="ignore").splitlines():
            if ln.strip().startswith("dll ="):
                parts = ln.split(chr(34))
                if len(parts) >= 2 and Path(parts[1]).exists():
                    return parts[1]
    for lib in _all_steam_libs():
        for dll_name in ("lsfg-vk.dll", "Lossless.dll"):
            cand = lib / "common/Lossless Scaling" / dll_name
            if cand.exists():
                return str(cand)
    return ""

def sync_lsfg_vk_config(profiles):
    cfg_dir = Path.home() / ".config/lsfg-vk"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    cfg_file = cfg_dir / "conf.toml"
    q = chr(34)
    dll_path = ""
    if cfg_file.exists():
        for ln in cfg_file.read_text(errors="ignore").splitlines():
            if ln.strip().startswith("dll ="):
                dll_path = ln.strip()
                break
    if not dll_path:
        for lib in _all_steam_libs():
            for dll_name in ("lsfg-vk.dll", "Lossless.dll"):
                cand = lib / "common/Lossless Scaling" / dll_name
                if cand.exists():
                    dll_path = "dll = " + q + str(cand) + q
                    break
            if dll_path:
                break
    lines = ["version = 2", "", "[global]"]
    if dll_path:
        lines.append(dll_path)
    lines.extend(["allow_fp16 = true", ""])
    g_env = profiles.get("GLOBAL", {}).get("env", {}) if isinstance(profiles.get("GLOBAL"), dict) else {}
    g_mult = int(g_env.get("LSFG_MULTIPLIER", 0) or 0)
    if g_mult >= 2:
        lines.extend([
            "[[profile]]",
            "name = " + q + "XMX-Global" + q,
            "active_in = [" + q + "*" + q + "]",
            f"multiplier = {g_mult}", ("model = " + q + "3.1" + q if str(g_env.get("LSFG_MODEL", "")) == "3.1" else ""),
            "flow_scale = 1.00",
            "performance_mode = false",
            "pacing = " + q + "vsync" + q,
            "override_present_mode = true",
            "preserve_swapchain_image_count = false",
            ""
        ])
    for aid, pdata in profiles.items():
        if aid == "GLOBAL" or str(aid).startswith("_") or not isinstance(pdata, dict):
            continue
        env = pdata.get("env", {})
        mult = int(env.get("LSFG_MULTIPLIER", g_mult) or 0)
        if mult >= 2:
            targets = set()
            for en in _find_game_exes(aid):
                stem = en[:-4] if en.lower().endswith(".exe") else en
                full = f"{stem}.exe"
                targets.update([full, stem])
                if len(full) > 15: targets.add(full[:15])
                if len(stem) > 15: targets.add(stem[:15])
            if targets:
                arr = ", ".join(q + t + q for t in sorted(targets))
                lines.extend([
                    "[[profile]]",
                    "name = " + q + f"Game-{aid}" + q,
                    f"active_in = [{arr}]",
                    f"multiplier = {mult}", ("model = " + q + "3.1" + q if str(env.get("LSFG_MODEL", g_env.get("LSFG_MODEL", ""))) == "3.1" else ""),
                    "flow_scale = 1.00",
                    "performance_mode = false",
                    "pacing = " + q + "vsync" + q,
                    "override_present_mode = true",
                    "preserve_swapchain_image_count = false",
                    ""
                ])
    clean = [ln for i, ln in enumerate(lines) if ln != "" or (i > 0 and lines[i-1] != "")]
    cfg_file.write_text(chr(10).join(clean) + chr(10))

def ensure_patched_mangohud():
    try:
        import json, shutil
        bundled = Path(__file__).resolve().parent / "libMangoHud_xmx.so"
        dst_dir = Path.home() / ".local/share/xmx-manager"
        dst_so = dst_dir / "libMangoHud_xmx.so"
        if bundled.exists():
            dst_dir.mkdir(parents=True, exist_ok=True)
            import hashlib
            if not dst_so.exists() or hashlib.sha256(dst_so.read_bytes()).hexdigest() != hashlib.sha256(bundled.read_bytes()).hexdigest():
                shutil.copy2(bundled, dst_so)
        if dst_so.exists():
            layer_dir = Path.home() / ".local/share/vulkan/implicit_layer.d"
            layer_dir.mkdir(parents=True, exist_ok=True)
            mf = layer_dir / "MangoHud.xmx.json"
            manifest = {
                "file_format_version": "1.0.0",
                "layer": {
                    "name": "VK_LAYER_MANGOHUD_overlay_xmx",
                    "type": "GLOBAL",
                    "library_path": str(dst_so),
                    "api_version": "1.3.0",
                    "implementation_version": "1",
                    "description": "XMX-Patched MangoHud Vulkan Overlay (LSFG-VK & XeFG 3x/4x Post-FG FPS)",
                    "enable_environment": {"MANGOHUD_XMX": "1"},
                    "disable_environment": {"DISABLE_MANGOHUD": "1"}
                }
            }
            mf.write_text(json.dumps(manifest, indent=2) + chr(10))
    except Exception:
        pass

def _patch_proton_scripts_live():
    import re
    nl = chr(10)
    hook_code = nl.join([
        "# XMX_LIVE_HOOK_START",
        "try:",
        "    import json as _xj, os as _xo",
        "    from pathlib import Path as _xp",
        "    _xpf = _xp.home() / '.config/xmx-manager/games_v8.json'",
        "    if _xpf.exists():",
        "        _xd = _xj.loads(_xpf.read_text(encoding='utf-8'))",
        "        _xaid = str(_xo.environ.get('SteamAppId') or _xo.environ.get('STEAM_APP_ID') or '')",
        "        _xg = _xd.get('GLOBAL', {}).get('env', {}) if isinstance(_xd.get('GLOBAL'), dict) else {}",
        "        _xc = _xd.get(_xaid, {}).get('env', {}) if (_xaid and isinstance(_xd.get(_xaid), dict)) else {}",
        "        _xe = {**_xg, **_xc}",
        "        for _xk in ('XESS', 'XESS_FG', 'FSR', 'XESS_ASYNC'):",
        "            _xv = str(_xe.get(_xk, '') or '')",
        "            if _xv and _xv != '0': _xo.environ[_xk] = _xv",
        "            else: _xo.environ.pop(_xk, None)",
        "        _xlsfg = int(_xe.get('LSFG_MULTIPLIER', 0) or 0) >= 2",
        "        _xmh_so = _xp.home() / '.local/share/xmx-manager/libMangoHud_xmx.so'",
        "        _xmh_layer = 'VK_LAYER_MANGOHUD_overlay_xmx' if _xmh_so.exists() else 'VK_LAYER_MANGOHUD_overlay_x86_64'",
        "        _xl = ['VK_LAYER_XESS_xmx'] + (['VK_LAYER_LSFGVK_frame_generation'] if _xlsfg else []) + [_xmh_layer]",
        "        _xo.environ['VK_LOADER_LAYERS_ENABLE'] = ':'.join(_xl)",
        "        if bool(_xe.get('MANGOHUD', True)):",
        "            _xo.environ['MANGOHUD_XMX' if _xmh_so.exists() else 'MANGOHUD'] = '1'",
        "            _xo.environ.pop('MANGOHUD' if _xmh_so.exists() else 'MANGOHUD_XMX', None)",
        "        else:",
        "            _xo.environ.pop('MANGOHUD', None); _xo.environ.pop('MANGOHUD_XMX', None)",
        "except Exception:",
        "    pass",
        "# XMX_LIVE_HOOK_END",
        ""
    ])
    roots = [Path.home() / ".local/share/Steam/compatibilitytools.d"]
    for lib in _all_steam_libs():
        roots.append(lib / "common")
    for r in roots:
        if not r.exists():
            continue
        for pscript in r.glob("*/proton"):
            if not pscript.is_file():
                continue
            try:
                stxt = pscript.read_text(encoding="utf-8", errors="ignore")
                if "import os" not in stxt and "import sys" not in stxt:
                    continue
                stxt = re.sub(r"# XMX_LIVE_HOOK_START.*?# XMX_LIVE_HOOK_END" + nl + "?", "", stxt, flags=re.S)
                lines = stxt.splitlines(keepends=True)
                ins_idx = 1 if (lines and lines[0].startswith("#!")) else 0
                lines.insert(ins_idx, hook_code)
                pscript.write_text("".join(lines), encoding="utf-8")
            except Exception:
                pass

def inject_proton(profiles):
    ensure_patched_mangohud()
    sync_lsfg_vk_config(profiles)
    import os
    cur_layers = os.environ.get("VK_LOADER_LAYERS_ENABLE", "VK_LAYER_XESS_xmx:VK_LAYER_MANGOHUD_overlay_x86_64")
    parts = [x for x in cur_layers.split(":") if x and x not in ("VK_LAYER_LSFGVK_frame_generation", ("VK_LAYER_MANGOHUD_overlay_xmx" if (Path.home() / ".local/share/xmx-manager/libMangoHud_xmx.so").exists() else "VK_LAYER_MANGOHUD_overlay_x86_64"))]
    if locals().get("active_lsfg") or int((profiles.get(str(profiles.get("_active_game", "GLOBAL")), {}).get("env", {}).get("LSFG_MULTIPLIER") or profiles.get("GLOBAL", {}).get("env", {}).get("LSFG_MULTIPLIER") or 0)) >= 2:
        parts.append("VK_LAYER_LSFGVK_frame_generation")
    parts.append(("VK_LAYER_MANGOHUD_overlay_xmx" if (Path.home() / ".local/share/xmx-manager/libMangoHud_xmx.so").exists() else "VK_LAYER_MANGOHUD_overlay_x86_64"))
    cur_layers = ":".join(parts)
    subprocess.run(["systemctl", "--user", "set-environment", f"VK_LOADER_LAYERS_ENABLE={cur_layers}"], check=False)
    for uvar in ("FSR", "XESS_FG", "LSFGVK_ENV", "LSFGVK_MULTIPLIER", "LSFGVK_MODEL"):
        if not locals().get(f"active_{uvar.lower()}", True):
            subprocess.run(["systemctl", "--user", "unset-environment", uvar], check=False)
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
            cfg_lines = build_mangohud_lines(env, appid=appid, lbl=lbl, mult=mult)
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


    # Strict session & environment.d cleanup (#4)
    _g = profiles.get("GLOBAL", {}).get("env", {}) if isinstance(profiles.get("GLOBAL"), dict) else {}
    _sel_id = str(profiles.get("_active_game", "GLOBAL"))
    _cur = profiles.get(_sel_id, {}).get("env", {}) if isinstance(profiles.get(_sel_id), dict) else {}
    _eff = {**_g, **_cur}
    _managed_vars = ("XESS", "XESS_FG", "FSR", "XESS_ASYNC", "LSFGVK_ENV", "LSFGVK_MULTIPLIER", "LSFGVK_MODEL", "LSFGVK_DLL_PATH")
    _to_unset = []
    for _vk in _managed_vars:
        if _vk == "LSFGVK_ENV":
            _val = "1" if int(_eff.get("LSFG_MULTIPLIER", 0) or 0) >= 2 else ""
        elif _vk == "LSFGVK_MULTIPLIER":
            _val = str(_eff.get("LSFG_MULTIPLIER", "")) if int(_eff.get("LSFG_MULTIPLIER", 0) or 0) >= 2 else ""
        elif _vk == "LSFGVK_MODEL":
            _val = "3.1" if (int(_eff.get("LSFG_MULTIPLIER", 0) or 0) >= 2 and str(_eff.get("LSFG_MODEL", "")) == "3.1") else ""
        elif _vk == "LSFGVK_DLL_PATH":
            _val = _find_lsfg_dll_path() if int(_eff.get("LSFG_MULTIPLIER", 0) or 0) >= 2 else ""
        else:
            _val = str(_eff.get(_vk, "") or "")
        if _val and _val != "0":
            subprocess.run(["systemctl", "--user", "set-environment", f"{_vk}={_val}"], check=False)
        else:
            _to_unset.append(_vk)
    _mh_on = bool(_eff.get("MANGOHUD", True))
    if _mh_on:
        _mh_var = "MANGOHUD_XMX" if (Path.home() / ".local/share/xmx-manager/libMangoHud_xmx.so").exists() else "MANGOHUD"
        subprocess.run(["systemctl", "--user", "set-environment", f"{_mh_var}=1"], check=False)
        subprocess.run(["systemctl", "--user", "unset-environment", "MANGOHUD" if _mh_var == "MANGOHUD_XMX" else "MANGOHUD_XMX"], check=False)
    else:
        _to_unset.extend(["MANGOHUD", "MANGOHUD_XMX"])
    if _to_unset:
        subprocess.run(["systemctl", "--user", "unset-environment", *_to_unset], check=False)
    _env_d = Path.home() / ".config/environment.d/50-xess-xmx.conf"
    if _env_d.exists():
        _kept = [ln for ln in _env_d.read_text(errors="ignore").splitlines() if not any(ln.startswith(f"{uv}=") for uv in _to_unset)]
        _env_d.write_text(chr(10).join(_kept) + (chr(10) if _kept else ""))
    _patch_proton_scripts_live()
    return len([k for k, v in profiles.items() if k != "GLOBAL" and not str(k).startswith("_") and isinstance(v, dict)])

def get_game_maintenance_info(appid):
    if not appid or appid == "GLOBAL":
        return {"found": False}
    shader_bytes = 0
    shader_dirs = []
    proton_ver = "Default / Native"
    for lib in _all_steam_libs():
        sc = lib / "shadercache" / str(appid)
        if sc.exists():
            shader_dirs.append(sc)
            for f in sc.rglob("*"):
                if f.is_file():
                    try:
                        shader_bytes += f.stat().st_size
                    except Exception:
                        pass
        vf = lib / "compatdata" / str(appid) / "version"
        if vf.exists():
            try:
                proton_ver = vf.read_text(errors="ignore").strip()
            except Exception:
                pass
    return {
        "found": True,
        "shader_mb": round(shader_bytes / (1024 * 1024), 1),
        "shader_dirs": shader_dirs,
        "proton_ver": proton_ver,
    }

def clear_game_shader_cache(appid):
    import shutil
    info = get_game_maintenance_info(appid)
    if not info.get("found") or not info.get("shader_dirs"):
        return False, "Brak pamieci podrecznej shaderow dla tej gry."
    freed = info["shader_mb"]
    for sd in info["shader_dirs"]:
        try:
            shutil.rmtree(sd)
            sd.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            return False, f"Blad czyszczenia shaderow: {e}"
    return True, f"Wyczyszczono shadery gry ({freed} MB zwolnione)!"


def get_game_proton_info(appid):
    aid = str(appid)
    cvdf = Path.home() / ".local/share/Steam/config/config.vdf"
    if cvdf.exists():
        try:
            import re
            q = chr(34)
            ctext = cvdf.read_text(errors="ignore")
            m_map = re.search(q + "CompatToolMapping" + q + r"\s*\{", ctext)
            if m_map:
                sub = ctext[m_map.end():]
                m_app = re.search(q + re.escape(aid) + q + r"\s*\{([^}]*)\}", sub)
                if not m_app:
                    m_app = re.search(q + "0" + q + r"\s*\{([^}]*)\}", sub)
                if m_app:
                    m_name = re.search(q + "name" + q + r"\s*" + q + r"([^" + q + r"]+)" + q, m_app.group(1))
                    if m_name and m_name.group(1).strip():
                        raw = m_name.group(1).strip()
                        folder_map = {
                            "proton_experimental": "Proton - Experimental",
                            "proton_hotfix": "Proton Hotfix",
                            "proton_10": "Proton 10.0",
                            "proton_9": "Proton 9.0",
                            "proton_8": "Proton 8.0",
                        }
                        nice = {
                            "proton_experimental": "Proton Experimental",
                            "proton_hotfix": "Proton Hotfix",
                            "proton_10": "Proton 10.0",
                            "proton_9": "Proton 9.0",
                            "proton_8": "Proton 8.0",
                        }.get(raw, raw)
                        # Sprawdz dokladny numer buildu w pliku version zainstalowanego narzedzia
                        tdir = folder_map.get(raw, raw)
                        for lib in _all_steam_libs():
                            vf = lib / "common" / tdir / "version"
                            if vf.exists():
                                parts = vf.read_text(errors="ignore").strip().split()
                                if len(parts) >= 2:
                                    return f"{nice} ({parts[1]})"
                        ct_vf = Path.home() / ".local/share/Steam/compatibilitytools.d" / raw / "version"
                        if ct_vf.exists():
                            parts = ct_vf.read_text(errors="ignore").strip().split()
                            if len(parts) >= 2:
                                return f"{nice} ({parts[1]})"
                        return nice
        except Exception:
            pass
    for lib in _all_steam_libs():
        vf = lib / "compatdata" / aid / "version"
        if vf.exists():
            v = vf.read_text(errors="ignore").strip()
            if v:
                return v
    return "Default / Native"
