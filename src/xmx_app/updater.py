import json, shutil, subprocess, time, urllib.request, zipfile
from pathlib import Path
from steam_helper import find_steam_libs, get_game_install_dir

REPO = "HHHHanasak1/xess-xmx-linux"
API_URL = "https://" + "api." + "github." + f"com/repos/{REPO}/releases/latest"
OPTI_API = "https://" + "api." + "github." + "com/repos/cdozdil/OptiScaler/releases/latest"
SRC_DIR, OPTI_DIR = Path.home() / ".local/share/xess-xmx-src", Path.home() / ".local/share/optiscaler-src"
VER_FILE, CACHE_FILE = SRC_DIR / ".installed_version", Path.home() / ".config/xmx-manager/gh_cache.json"

def get_local_ver():
    return VER_FILE.read_text().strip() if VER_FILE.exists() else "brak"

def fetch_latest(force=False):
    if not force and CACHE_FILE.exists():
        try:
            c = json.loads(CACHE_FILE.read_text())
            if time.time() - c.get("ts", 0) < 21600 and c.get("tag"): return c["tag"], c.get("url"), True
        except Exception: pass
    req = urllib.request.Request(API_URL, headers={"User-Agent": "xmx-manager"})
    with urllib.request.urlopen(req, timeout=10) as resp: data = json.loads(resp.read().decode())
    tag = data.get("tag_name", "?")
    url = next((a["browser_download_url"] for a in data.get("assets", []) if a["name"].endswith(".zip") and "debug" not in a["name"] and "Source" not in a["name"]), None)
    CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    CACHE_FILE.write_text(json.dumps({"ts": time.time(), "tag": tag, "url": url}))
    return tag, url, False

def run_install(tag, zip_url, log_cb):
    SRC_DIR.mkdir(parents=True, exist_ok=True)
    zpath = SRC_DIR / "release.zip"
    log_cb(f"Pobieranie {tag}...")
    urllib.request.urlretrieve(zip_url, zpath)
    with zipfile.ZipFile(zpath, "r") as zf: zf.extractall(SRC_DIR)
    zpath.unlink(missing_ok=True)
    wdir = list(SRC_DIR.rglob("install.sh"))[0].parent
    for ext in ("*.sh", "*.py"):
        for f in wdir.rglob(ext): f.chmod(0o755)
    proc = subprocess.Popen(["bash", "./install.sh"], cwd=wdir, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for line in proc.stdout: log_cb(line.rstrip())
    proc.wait()
    if proc.returncode == 0: VER_FILE.write_text(tag or "unknown"); return True
    return False

def install_optiscaler_to_game(appid, dll_name, upscaler, fg_out, spoof_dlss, log_cb):
    gdir = get_game_install_dir(appid)
    if not gdir: log_cb("Nie znaleziono katalogu gry!"); return False
    OPTI_DIR.mkdir(parents=True, exist_ok=True)
    if not list(OPTI_DIR.rglob("OptiScaler.dll")):
        log_cb("Pobieranie OptiScaler z GitHub...")
        req = urllib.request.Request(OPTI_API, headers={"User-Agent": "xmx-manager"})
        with urllib.request.urlopen(req, timeout=15) as resp: data = json.loads(resp.read().decode())
        asset = next((a for a in data.get("assets", []) if a["name"].endswith(".zip")), None)
        if not asset: log_cb("Brak archiwum OptiScaler."); return False
        zpath = OPTI_DIR / "opti.zip"
        urllib.request.urlretrieve(asset["browser_download_url"], zpath)
        with zipfile.ZipFile(zpath, "r") as zf: zf.extractall(OPTI_DIR)
        zpath.unlink(missing_ok=True)
    opti_dll = list(OPTI_DIR.rglob("OptiScaler.dll"))[0]
    exe_dirs = [p.parent for p in gdir.rglob("*.exe") if "Engine" not in str(p) and "Redist" not in str(p)]
    tdir = exe_dirs[0] if exe_dirs else gdir
    shutil.copy2(opti_dll, tdir / dll_name)
    ini = opti_dll.parent / "OptiScaler.ini"
    if ini.exists():
        txt = ini.read_text(errors="ignore").replace("Dx12Upscaler = auto", f"Dx12Upscaler = {upscaler}").replace("FGType = auto", f"FGType = {fg_out}")
        if spoof_dlss: txt = txt.replace("Dxgi = auto", "Dxgi = true")
        (tdir / "OptiScaler.ini").write_text(txt)
    log_cb(f"Wstrzyknięto OptiScaler ({dll_name}, upscaler={upscaler}, fg={fg_out}) -> {tdir}")
    return True

def remove_optiscaler_from_game(appid, log_cb):
    gdir = get_game_install_dir(appid)
    if not gdir: return
    rem = sum(1 for name in ("dxgi.dll", "winmm.dll", "version.dll", "dbghelp.dll", "OptiScaler.ini", "OptiScaler.log") for f in gdir.rglob(name) if not f.unlink(missing_ok=True))
    log_cb(f"Usunięto pliki OptiScaler ({rem}) z katalogu gry.")

def find_latest_log():
    hook_dir = Path.home() / ".cache/xess-xmx"
    found = list(hook_dir.glob("hook-*.log")) if hook_dir.exists() else []
    for d in [Path("/tmp"), Path.home()] + [lib / "steamapps/common" for lib in find_steam_libs()]:
        if d.exists():
            found.extend(list(d.glob("*xess*.log")) + list(d.glob("*/*xess*.log")))
    return max(found, key=lambda p: p.stat().st_mtime) if found else None

def run_uninstall(log_cb):
    scripts = list(SRC_DIR.rglob("uninstall.sh")) if SRC_DIR.exists() else []
    if not scripts:
        log_cb("Brak lokalnych plików instalatora (uninstall.sh).")
        VER_FILE.unlink(missing_ok=True)
        return True
    wdir = scripts[0].parent
    proc = subprocess.Popen(["bash", "./uninstall.sh"], cwd=wdir, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for line in proc.stdout: log_cb(line.rstrip())
    proc.wait()
    VER_FILE.unlink(missing_ok=True)
    return proc.returncode == 0

def get_hook_dll_versions(appid):
    import re
    log_path = Path.home() / ".cache/xess-xmx" / f"hook-{appid}.log"
    if not log_path.exists():
        return {}
    try:
        content = log_path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return {}
    found = {}
    for dll in ("libxess_fg.dll", "libxell.dll", "libxess.dll"):
        pat = re.escape(dll) + r"[^\r\n0-9]*(\d.*)"
        m = re.search(pat, content, flags=re.I)
        if m:
            found[dll.replace(".dll", "")] = m.group(1)
    return found
