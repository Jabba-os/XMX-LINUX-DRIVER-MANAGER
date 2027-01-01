import json, os, re, shutil, subprocess, tempfile, urllib.request, zipfile
from pathlib import Path

OPTI_DIR = Path.home() / ".local/share/xmx-manager/optiscaler"
LSFG_DIR = Path.home() / ".local/share/xmx-manager/lsfg-vk"

def _find_game_dir(appid):
    if not appid or appid == "GLOBAL": return None
    libs = [Path.home() / ".local/share/Steam/steamapps"]
    vdf = libs[0] / "libraryfolders.vdf"
    q = chr(34)
    if vdf.exists():
        for line in vdf.read_text(errors="ignore").splitlines():
            if q + "path" + q in line:
                parts = line.split(q)
                if len(parts) >= 4:
                    lp = Path(parts[3]) / "steamapps"
                    if lp.exists() and lp not in libs: libs.append(lp)
    for lib in libs:
        acf = lib / f"appmanifest_{appid}.acf"
        if acf.exists():
            for line in acf.read_text(errors="ignore").splitlines():
                if q + "installdir" + q in line:
                    parts = line.split(q)
                    if len(parts) >= 4:
                        gd = lib / "common" / parts[3]
                        if gd.exists(): return gd
    return None

def detect_game_optiscaler(appid):
    gd = _find_game_dir(appid)
    if not gd: return False, None, ""
    ini = next(gd.rglob("OptiScaler.ini"), None)
    if ini:
        proxy = next((p.name for p in ini.parent.iterdir() if p.name.lower() in ("dxgi.dll", "winmm.dll", "version.dll", "optiscaler.dll")), "OptiScaler.ini")
        return True, ini.parent, proxy
    dll = next(gd.rglob("OptiScaler.dll"), None)
    if dll:
        return True, dll.parent, "OptiScaler.dll"
    return False, gd, ""

def inject_optiscaler_to_game(appid, proxy_name="dxgi.dll"):
    gd = _find_game_dir(appid)
    if not gd: return False, "Nie znaleziono folderu gry na dysku."
    src_dll = OPTI_DIR / "OptiScaler.dll"
    if not src_dll.exists(): return False, "Najpierw pobierz paczke OptiScaler z GitHuba."
    exes = [e for e in gd.rglob("*.exe") if not any(x in e.name.lower() for x in ("crash", "unins", "redist", "setup", "ue4prereq"))]
    target_dir = max(exes, key=lambda x: x.stat().st_size).parent if exes else gd
    shutil.copy2(src_dll, target_dir / proxy_name)
    src_ini = OPTI_DIR / "OptiScaler.ini"
    if src_ini.exists() and not (target_dir / "OptiScaler.ini").exists():
        shutil.copy2(src_ini, target_dir / "OptiScaler.ini")
    return True, f"Wstrzyknieto OptiScaler ({proxy_name}) do {target_dir.name}"

def remove_optiscaler_from_game(appid):
    found, folder, _ = detect_game_optiscaler(appid)
    if not found or not folder: return False, "Nie wykryto OptiScalera w tej grze."
    for fn in ("OptiScaler.ini", "OptiScaler.dll", "OptiScaler.log", "dxgi.dll", "winmm.dll", "version.dll"):
        fp = folder / fn
        if fp.exists():
            try: fp.unlink()
            except Exception: pass
    return True, f"Usunieto pliki OptiScaler z {folder.name}"

def _gh_latest(repo):
    url = f"https://github.com{repo}/releases/latest"
    req = urllib.request.Request(url, headers={"User-Agent": "Linux-XMX-Manager"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode())

def optiscaler_status():
    dll = OPTI_DIR / "OptiScaler.dll"
    ver_f = OPTI_DIR / "version.txt"
    if dll.exists():
        return True, (ver_f.read_text().strip() if ver_f.exists() else "Cache ready")
    return False, "Not cached"

def install_optiscaler(log_cb=None):
    try:
        if log_cb: log_cb("Pobieranie najnowszego OptiScaler z GitHub (cdozdil/OptiScaler)...")
        rel = _gh_latest("cdozdil/OptiScaler")
        tag = rel.get("tag_name", "latest")
        assets = rel.get("assets", [])
        zip_asset = next((a for a in assets if a["name"].lower().endswith(".zip")), None)
        if not zip_asset: return False, "Brak archiwum .zip w najnowszym wydaniu OptiScaler."
        OPTI_DIR.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as td:
            zp = Path(td) / zip_asset["name"]
            urllib.request.urlretrieve(zip_asset["browser_download_url"], zp)
            with zipfile.ZipFile(zp, "r") as zf: zf.extractall(td)
            found_dll = next(Path(td).rglob("OptiScaler.dll"), None)
            if not found_dll: return False, "Nie znaleziono OptiScaler.dll w archiwum."
            for item in found_dll.parent.iterdir():
                dst = OPTI_DIR / item.name
                if item.is_dir():
                    if dst.exists(): shutil.rmtree(dst)
                    shutil.copytree(item, dst)
                else: shutil.copy2(item, dst)
        (OPTI_DIR / "version.txt").write_text(tag)
        return True, f"Pobrano OptiScaler {tag}"
    except Exception as e:
        return False, f"Blad pobierania OptiScaler: {e}"

def lsfg_status():
    checks = [
        Path("/usr/share/vulkan/implicit_layer.d/VkLayer_LS_frame_generation.json"),
        Path("/etc/vulkan/implicit_layer.d/VkLayer_LS_frame_generation.json"),
        Path("/usr/local/share/vulkan/implicit_layer.d/VkLayer_LS_frame_generation.json"),
        Path.home() / ".local/share/vulkan/implicit_layer.d/VkLayer_LS_frame_generation.json",
        Path("/usr/lib/liblsfg-vk.so"),
    ]
    for c in checks:
        if c.exists(): return True, f"Installed ({c.name})"
    if shutil.which("lsfg-vk") or (Path.home() / ".config/lsfg-vk").exists():
        return True, "Installed in system"
    ver_f = LSFG_DIR / "version.txt"
    if ver_f.exists(): return True, ver_f.read_text().strip()
    return False, "Not installed"

def install_lsfg_vk(log_cb=None):
    try:
        if log_cb: log_cb("Sprawdzanie PancakeTAS/lsfg-vk na GitHub...")
        rel = _gh_latest("PancakeTAS/lsfg-vk")
        tag = rel.get("tag_name", "latest")
        assets = rel.get("assets", [])
        arch_asset = next((a for a in assets if any(a["name"].lower().endswith(ext) for ext in (".zip", ".tar.gz", ".pkg.tar.zst"))), None)
        if not arch_asset: return False, f"Wydanie {tag} nie ma paczki binarnej."
        LSFG_DIR.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as td:
            ap = Path(td) / arch_asset["name"]
            urllib.request.urlretrieve(arch_asset["browser_download_url"], ap)
            if ap.name.endswith(".pkg.tar.zst") and shutil.which("pkexec") and shutil.which("pacman"):
                res = subprocess.run(["pkexec", "pacman", "-U", "--noconfirm", str(ap)], capture_output=True, text=True)
                if res.returncode == 0:
                    (LSFG_DIR / "version.txt").write_text(tag)
                    return True, f"Zainstalowano pakiet systemowy lsfg-vk {tag}!"
            if ap.name.endswith((".zip", ".tar.gz")): shutil.unpack_archive(str(ap), td)
            so_f = next(Path(td).rglob("*lsfg*.so"), None)
            js_f = next(Path(td).rglob("*LS_frame_generation*.json"), None)
            if so_f and js_f:
                lib_dst = Path.home() / ".local/lib"; lib_dst.mkdir(parents=True, exist_ok=True)
                lay_dst = Path.home() / ".local/share/vulkan/implicit_layer.d"; lay_dst.mkdir(parents=True, exist_ok=True)
                shutil.copy2(so_f, lib_dst / so_f.name)
                (lay_dst / js_f.name).write_text(js_f.read_text().replace(so_f.name, str(lib_dst / so_f.name)))
        (LSFG_DIR / "version.txt").write_text(tag)
        return True, f"Zainstalowano lsfg-vk {tag}!"
    except Exception as e:
        return False, f"Blad instalacji lsfg-vk: {e}"


def uninstall_lsfg_vk(log_cb=None):
    try:
        if log_cb:
            log_cb("Odinstalowywanie LSFG-VK...")
        removed_any = False
        for d, pat in [
            (Path.home() / ".local/lib", "*lsfg*.so"),
            (Path.home() / ".local/share/vulkan/implicit_layer.d", "*LS_frame_generation*.json"),
        ]:
            if d.exists():
                for f in d.glob(pat):
                    f.unlink(missing_ok=True)
                    removed_any = True
        vf = LSFG_DIR / "version.txt"
        if vf.exists():
            vf.unlink(missing_ok=True)
            removed_any = True
        if shutil.which("pacman") and shutil.which("pkexec"):
            for pkg in ("lsfg-vk", "lsfg-vk-git"):
                chk = subprocess.run(["pacman", "-Qi", pkg], capture_output=True)
                if chk.returncode == 0:
                    res = subprocess.run(["pkexec", "pacman", "-Rns", "--noconfirm", pkg], capture_output=True, text=True)
                    if res.returncode == 0:
                        removed_any = True
                    else:
                        return False, (res.stderr.strip() or f"Nie udało się usunąć pakietu {pkg}.")
        if removed_any:
            return True, "Odinstalowano LSFG-VK."
        return False, "Nie znaleziono zainstalowanych plików LSFG-VK."
    except Exception as e:
        return False, f"Błąd odinstalowywania LSFG-VK: {e}"
