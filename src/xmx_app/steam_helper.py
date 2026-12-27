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
    return f"{freq}  •  {power}  •  {temp}"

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

def inject_proton(profiles):
    s_tag, e_tag = "# --- XMX_PER_GAME_START ---", "# --- XMX_PER_GAME_END ---"
    pjson = json.dumps(profiles)
    tpl = "\n" + s_tag + """
import os as _os, sys as _sys, json as _json, subprocess as _sp, shutil as _sh, pathlib as _pl
_env_conf = _pl.Path.home() / ".config/environment.d/50-xess-xmx.conf"
if _env_conf.exists():
    for _ln in _env_conf.read_text(errors="ignore").splitlines():
        if "=" in _ln and not _ln.strip().startswith("#"):
            _ek, _ev = _ln.split("=", 1)
            _os.environ.setdefault(_ek.strip(), _ev.strip().strip('"'))
_p = _json.loads('''__PJSON__''')
_id = _os.environ.get("SteamAppId") or _os.environ.get("STEAM_COMPAT_APP_ID") or ""
_is_per_game = bool(_id and _id in _p)
_raw = dict(_p[_id] if _is_per_game else _p.get("GLOBAL", {}))
_env = dict(_raw.get("env", {}))
_args = list(_raw.get("args", []))
if _args:
    _sys.argv.extend([a for a in _args if a not in _sys.argv])
_wm = _env.pop("XMX_WATERMARK", None) == "1"
_xmx_layer = _env_conf.exists()
if _wm and _is_per_game and (_xmx_layer or "ENABLE_LSFG" in _env):
    _env["MANGOHUD"] = "1"
    _prev = _env.get("MANGOHUD_CONFIG", "")
    if "XESS_FG" in _env:
        _mult = _env["XESS_FG"]
        _fg_label = f"XeSS 3.0 MFG [{_mult}x]" if int(_mult) > 2 else "XeSS XeFG [2x]"
    elif "ENABLE_LSFG" in _env:
        _mult = _env.get("LSFG_MULTIPLIER", "2")
        _fg_label = f"LSFG-VK [{_mult}x]"
        _env["LSFG_SHOW_FPS"] = "1"
    else:
        _fg_label = "XeSS XMX Upscaler"
    _wm_cfg = f"custom_text=ARC XMX • {_fg_label} • PG:{_id},font_size=19,text_color=10B981,fps,frametime,present_mode"
    _env["MANGOHUD_CONFIG_APPEND"] = _wm_cfg
    if _prev: _env["MANGOHUD_CONFIG"] = _prev
if _env.pop("MAKO_OSD", None) == "1" and _sh.which("notify-send"):
    _tags = [k for k in ("XESS","XESS_FG","ENABLE_LSFG","MANGOHUD") if k in _env]
    _sp.Popen(["notify-send", "-a", "Linux XMX Manager", f"Profil aktywny: {_id}", ", ".join(_tags) or "Domyslny"])
for _k, _v in _env.items():
    _os.environ[_k] = str(_v)
try:
    user_settings.update(_env)
except NameError:
    user_settings = dict(_env)
""" + e_tag + "\n"
    patch = tpl.replace("__PJSON__", pjson)
    cnt = 0
    for lib in find_steam_libs():
        for base in [lib / "steamapps/common", lib / "compatibilitytools.d"]:
            if not base.exists(): continue
            for pdir in base.glob("*Proton*"):
                if not pdir.is_dir(): continue
                # Wstaw na SAMA GORE user_settings.py (przed proton-hook.py!)
                us = pdir / "user_settings.py"
                try:
                    cur_us = us.read_text() if us.exists() else ""
                    clean_us = re.sub(rf"\n?{re.escape(s_tag)}.*?{re.escape(e_tag)}\n?", "", cur_us, flags=re.S)
                    us.write_text(patch + "\n" + clean_us)
                    cnt += 1
                except Exception: pass
    return cnt

def build_launch_string(appid, profiles):
    is_pg = bool(appid and appid != "GLOBAL" and not str(appid).startswith("_") and isinstance(profiles.get(appid), dict))
    raw = dict(profiles[appid] if is_pg else profiles.get("GLOBAL", {}))
    env = dict(raw.get("env", {}))
    args = list(raw.get("args", []))
    wm = env.pop("XMX_WATERMARK", None) == "1"
    env.pop("MAKO_OSD", None)
    if wm and is_pg:
        env["MANGOHUD"] = "1"
        if "XESS_FG" in env:
            m = env["XESS_FG"]
            lbl = f"XeSS 3.0 MFG [{m}x]" if int(m) > 2 else "XeSS XeFG [2x]"
        elif "ENABLE_LSFG" in env:
            lbl = f"LSFG-VK [{env.get('LSFG_MULTIPLIER', '2')}x]"
        else:
            lbl = "XeSS XMX"
        prev = env.get("MANGOHUD_CONFIG", "")
        wm_txt = f"custom_text=ARC XMX • {lbl} • PG:{appid},font_size=19,text_color=10B981,fps,frametime"
        env["MANGOHUD_CONFIG"] = f"{wm_txt},{prev}" if prev else wm_txt
    parts = [f'{k}="{v}"' if ("," in str(v) or " " in str(v)) else f"{k}={v}" for k, v in env.items()]
    return " ".join(parts + ["%command%"] + args)

def inject_proton(profiles):
    updated = 0
    for ud in (Path.home() / ".local/share/Steam/userdata").glob("*/config/localconfig.vdf"):
        vdf = ud.read_text(errors="ignore")
        for appid in profiles:
            if appid == "GLOBAL" or str(appid).startswith("_"): continue
            lstr = build_launch_string(appid, profiles).replace('"', '\\"')
            pat = rf'("{appid}"\s*\{{[^}}]*?"LaunchOptions"\s*")[^"]*(")'
            if re.search(pat, vdf, flags=re.S):
                vdf = re.sub(pat, rf'\g<1>{lstr}\g<2>', vdf, count=1, flags=re.S)
                updated += 1
        ud.write_text(vdf)
    return updated
