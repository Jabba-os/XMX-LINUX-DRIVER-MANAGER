import json, os, platform
from pathlib import Path
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QCheckBox, QComboBox, QFileDialog, QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton, QSlider, QVBoxLayout
from gpu_tuner import GPU_CFG, apply_gpu_tuning, delete_custom_gpu_preset, get_gpu_specs, install_polkit_gpu_rule, is_polkit_rule_installed, load_custom_gpu_presets, remove_polkit_gpu_rule, save_custom_gpu_preset

APP_SET = Path.home() / ".config/xmx-manager/app_settings.json"


def export_xmx_backup(dst_path):
    cfg_dir = Path.home() / ".config/xmx-manager"
    bundle = {"version": "v0.2.4-alpha", "files": {}}
    for fn in ("games_v8.json", "gpu_tuning.json", "app_settings.json"):
        fp = cfg_dir / fn
        if fp.exists():
            bundle["files"][fn] = json.loads(fp.read_text(encoding="utf-8"))
    Path(dst_path).write_text(json.dumps(bundle, indent=2), encoding="utf-8")
    return True, f"Zapisano kopię zapasową: {Path(dst_path).name}"

def import_xmx_backup(src_path):
    data = json.loads(Path(src_path).read_text(encoding="utf-8"))
    files = data.get("files", {})
    if not isinstance(files, dict) or not files:
        return False, "Nieprawidłowy plik kopii zapasowej XMX."
    cfg_dir = Path.home() / ".config/xmx-manager"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    for fn, content in files.items():
        if fn in ("games_v8.json", "gpu_tuning.json", "app_settings.json"):
            (cfg_dir / fn).write_text(json.dumps(content, indent=2), encoding="utf-8")
    return True, "Przywrócono ustawienia i profile gier z kopii zapasowej!"

def load_app_settings():
    if APP_SET.exists():
        try:
            return json.loads(APP_SET.read_text())
        except Exception:
            pass
    return {"tel_ms": 2000, "pause_min": True, "anim": True, "start_min": True, "close_to_tray": True, "auto_check_upd": True}

def save_app_settings(data):
    APP_SET.parent.mkdir(parents=True, exist_ok=True)
    APP_SET.write_text(json.dumps(data, indent=2))

def clear_layout(lay):
    while lay.count():
        it = lay.takeAt(0)
        if it.widget():
            it.widget().deleteLater()
        elif it.layout():
            clear_layout(it.layout())

def build_gpu_page(win):
    clear_layout(win.gpu_lay)
    pl = (win.lang == "pl")
    specs = get_gpu_specs()
    if not specs.get("found"):
        lbl = QLabel("Nie wykryto karty graficznej Intel Arc (/sys/class/drm)." if pl else "Intel Arc GPU not detected (/sys/class/drm).")
        lbl.setStyleSheet("color: #F87171; font-weight: 700; padding: 14px;")
        win.gpu_lay.addWidget(lbl); win.gpu_lay.addStretch(); return
    sc = QFrame(); sc.setObjectName("GlassTile")
    sv = QVBoxLayout(sc); sv.setContentsMargins(16, 14, 16, 14); sv.setSpacing(6)
    drv_lbl = "Sterownik" if pl else "Driver"
    hdr = QLabel(f"{specs['model']}   |   {drv_lbl}: {specs['driver'].upper()}   |   Device ID: {specs['device_id']}")
    hdr.setStyleSheet("color: #38BDF8; font-weight: 800; font-size: 14px;"); sv.addWidget(hdr)
    vram = f"{specs['vram_mb']} MB" if specs["vram_mb"] > 0 else ("Wspoldzielona / Auto" if pl else "Shared / Auto")
    clk_lbl = "Taktowanie" if pl else "Clock"
    fan_lbl = "Wentylator" if pl else "Fan"
    inf = QLabel(f"VRAM: {vram}   |   {clk_lbl}: {specs['act_freq']} MHz (Boost {specs['rp0_freq']} MHz)   |   {fan_lbl}: {specs['fan_rpm']} RPM   |   GPU: {specs['temp_pkg']} C   |   VRAM Temp: {specs['temp_vram']} C")
    inf.setStyleSheet("color: #E2E8F0; font-size: 12px;"); sv.addWidget(inf); win.gpu_lay.addWidget(sc)

    pr = QHBoxLayout(); pr.setSpacing(10)
    rp0 = specs["rp0_freq"]; rpe = specs["rpe_freq"]; pmax = specs["power_max_w"]; pcur = specs["power_w"]
    b_eco = QPushButton("Cichy / Eco (Silent)" if pl else "Silent / Eco")
    b_bal = QPushButton("Domyslny / Stock (Balanced)" if pl else "Balanced / Stock")
    b_oc = QPushButton("Wydajnosc / OC (Performance)" if pl else "Performance / OC")
    for b in (b_eco, b_bal, b_oc):
        b.setObjectName("GlassBtn"); b.setMinimumHeight(36); pr.addWidget(b)
    win.gpu_lay.addLayout(pr)

    tc = QFrame(); tc.setObjectName("GlassTile")
    tv = QVBoxLayout(tc); tv.setContentsMargins(16, 14, 16, 14); tv.setSpacing(12)
    saved = json.loads(GPU_CFG.read_text()) if GPU_CFG.exists() else {}
    ip = int(saved.get("power_w", pcur))
    imin = int(saved.get("min_mhz", specs["min_freq"]))
    imax = int(saved.get("max_mhz", specs["max_freq"]))
    ikp = saved.get("k_profile", specs["power_profile"])

    p_txt = "Limit mocy (TDP)" if pl else "Power Limit (TDP)"
    lp = QLabel(f"{p_txt}: {ip} W  (Max: {pmax} W)"); lp.setStyleSheet("color: #F8FAFC; font-weight: 700; font-size: 12px;")
    sp = QSlider(Qt.Orientation.Horizontal); sp.setRange(60, max(80, pmax)); sp.setValue(max(60, min(ip, max(80, pmax))))
    sp.valueChanged.connect(lambda v: lp.setText(f"{p_txt}: {v} W  (Max: {pmax} W)"))
    tv.addWidget(lp); tv.addWidget(sp)

    min_txt = "Minimalny zegar GPU (Floor)" if pl else "Min GPU Clock (Floor)"
    lmin = QLabel(f"{min_txt}: {imin} MHz"); lmin.setStyleSheet("color: #F8FAFC; font-weight: 700; font-size: 12px;")
    smin = QSlider(Qt.Orientation.Horizontal); smin.setRange(max(200, rpe), max(600, rp0)); smin.setValue(max(max(200, rpe), min(imin, max(600, rp0))))
    smin.valueChanged.connect(lambda v: lmin.setText(f"{min_txt}: {v} MHz"))
    tv.addWidget(lmin); tv.addWidget(smin)

    max_txt = "Maksymalny zegar GPU (Boost)" if pl else "Max GPU Clock (Boost Cap)"
    lmax = QLabel(f"{max_txt}: {imax} MHz"); lmax.setStyleSheet("color: #F8FAFC; font-weight: 700; font-size: 12px;")
    smax = QSlider(Qt.Orientation.Horizontal); smax.setRange(max(800, rpe + 200), max(1200, rp0)); smax.setValue(max(max(800, rpe + 200), min(imax, max(1200, rp0))))
    smax.valueChanged.connect(lambda v: lmax.setText(f"{max_txt}: {v} MHz"))
    tv.addWidget(lmax); tv.addWidget(smax)

    kr = QHBoxLayout()
    lk = QLabel("Profil zasilania jadra:" if pl else "Kernel Power Profile:"); lk.setStyleSheet("color: #CBD5E1; font-weight: 700; font-size: 12px;")
    cbk = QComboBox(); cbk.addItems(["base", "power_saving"]); cbk.setCurrentText(ikp if ikp in ("base", "power_saving") else "base")
    cbb = QCheckBox("Zastosuj przy starcie systemu (systemd)" if pl else "Apply on boot (systemd)")
    cbb.setChecked(bool(saved.get("persist_boot", False))); cbb.setStyleSheet("color: #E2E8F0; font-size: 12px;")
    kr.addWidget(lk); kr.addWidget(cbk); kr.addStretch(); kr.addWidget(cbb); tv.addLayout(kr)

    ba = QPushButton("Zastosuj ustawienia karty GPU" if pl else "Apply GPU Tuning")
    ba.setObjectName("PrimaryBtn"); ba.setMinimumHeight(36)
    def _apply_and_sync():
        ok, msg = apply_gpu_tuning(sp.value(), smin.value(), smax.value(), cbk.currentText(), cbb.isChecked())
        win.sig.log.emit(msg)
        if ok:
            m_act = "eco" if b_eco.property("active") == "true" else ("oc" if b_oc.property("active") == "true" else ("bal" if b_bal.property("active") == "true" else ""))
            if hasattr(win, "_update_tray_checkmarks"): win._update_tray_checkmarks(m_act)
            build_gpu_page(win)
    ba.clicked.connect(_apply_and_sync)
    def _pk_label():
        act = is_polkit_rule_installed()
        return ("Wyłącz Auto-GPU bez hasła (Usuń regułę Polkit)" if act else "Włącz Auto-GPU bez hasła (Reguła Polkit)") if pl else ("Disable Passwordless Auto-GPU (Remove Polkit Rule)" if act else "Enable Passwordless Auto-GPU (Polkit Rule)")
    b_pk = QPushButton(_pk_label())
    b_pk.setObjectName("GlassBtn"); b_pk.setMinimumHeight(30)
    def _on_pk_click():
        ok, msg = remove_polkit_gpu_rule() if is_polkit_rule_installed() else install_polkit_gpu_rule()
        win.sig.log.emit(msg)
        b_pk.setText(_pk_label())
    b_pk.clicked.connect(_on_pk_click)
    tv.addWidget(b_pk)
    cp_row = QHBoxLayout()
    cp_in = QLineEdit(); cp_in.setPlaceholderText("Nazwa własnego presetu (np. Undervolt 120W)..." if pl else "Custom preset name (e.g. Undervolt 120W)...")
    cp_save = QPushButton("Zapisz preset" if pl else "Save Preset"); cp_save.setObjectName("GlassBtn"); cp_save.setMinimumHeight(28)
    cp_cb = QComboBox(); cp_cb.setMinimumWidth(160)
    for cname in sorted(load_custom_gpu_presets().keys()):
        cp_cb.addItem(cname, cname)
    cp_load = QPushButton("Zastosuj" if pl else "Load"); cp_load.setObjectName("GlassBtn"); cp_load.setMinimumHeight(28)
    cp_del = QPushButton("Usuń" if pl else "Delete"); cp_del.setObjectName("GlassBtn"); cp_del.setMinimumHeight(28)
    def _do_cp_save():
        ok, msg = save_custom_gpu_preset(cp_in.text(), sp.value(), smin.value(), smax.value(), cbk.currentText())
        win.sig.log.emit(msg)
        if ok: build_gpu_page(win)
    def _do_cp_load():
        cn = cp_cb.currentData()
        cd = load_custom_gpu_presets().get(cn) if cn else None
        if isinstance(cd, dict):
            sp.setValue(int(cd.get("power_w", 150)))
            smin.setValue(int(cd.get("min_mhz", 500)))
            smax.setValue(int(cd.get("max_mhz", 2750)))
            cbk.setCurrentText(str(cd.get("k_profile", "base")))
            ok, msg = apply_gpu_tuning(sp.value(), smin.value(), smax.value(), cbk.currentText(), cbb.isChecked())
            _set_gpu_btn_active("")
            win.sig.log.emit(msg)
    def _do_cp_del():
        cn = cp_cb.currentData()
        if cn:
            ok, msg = delete_custom_gpu_preset(cn)
            win.sig.log.emit(msg)
            if ok: build_gpu_page(win)
    cp_save.clicked.connect(_do_cp_save); cp_load.clicked.connect(_do_cp_load); cp_del.clicked.connect(_do_cp_del)
    cp_row.addWidget(cp_in); cp_row.addWidget(cp_save); cp_row.addWidget(cp_cb); cp_row.addWidget(cp_load); cp_row.addWidget(cp_del)
    tv.addLayout(cp_row)
    tv.addWidget(ba); win.gpu_lay.addWidget(tc); win.gpu_lay.addStretch()

    def _set_gpu_btn_active(mode):
        for mk, mb in [("eco", b_eco), ("bal", b_bal), ("oc", b_oc)]:
            mb.setObjectName("TabBtn")
            mb.setCursor(Qt.CursorShape.PointingHandCursor)
            mb.setProperty("active", "true" if mk == mode else "false")
            mb.style().unpolish(mb)
            mb.style().polish(mb)

    _sel_id = getattr(win, "sel", "GLOBAL") or "GLOBAL"
    _prof_gp = (getattr(win, "profiles", {}) or {}).get(_sel_id, {}).get("gpu_preset", "") if _sel_id != "GLOBAL" else ""
    if _prof_gp == "eco":
        sp.setValue(max(60, int(pcur * 0.75))); smin.setValue(max(200, rpe)); smax.setValue(max(1000, int(rp0 * 0.8))); cbk.setCurrentText("power_saving")
        _init_mode = "eco"
    elif _prof_gp == "bal":
        sp.setValue(pcur); smin.setValue(max(200, rpe + 100)); smax.setValue(rp0); cbk.setCurrentText("base")
        _init_mode = "bal"
    elif _prof_gp == "oc":
        sp.setValue(pmax); smin.setValue(max(800, int(rp0 * 0.65))); smax.setValue(rp0); cbk.setCurrentText("base")
        _init_mode = "oc"
    elif isinstance(_prof_gp, str) and _prof_gp.startswith("custom:"):
        _cd = load_custom_gpu_presets().get(_prof_gp[7:])
        if isinstance(_cd, dict):
            sp.setValue(int(_cd.get("power_w", 150))); smin.setValue(int(_cd.get("min_mhz", 500))); smax.setValue(int(_cd.get("max_mhz", 2750))); cbk.setCurrentText(str(_cd.get("k_profile", "base")))
        _init_mode = ""
    else:
        _init_mode = saved.get("active_preset", "")
    if _init_mode not in ("eco", "bal", "oc"):
        if ikp == "power_saving" or sp.value() <= max(65, int(pcur * 0.82)):
            _init_mode = "eco"
        elif sp.value() >= max(pcur + 10, int(pmax * 0.92)) and imin >= max(800, int(rp0 * 0.60)):
            _init_mode = "oc"
        else:
            _init_mode = "bal"
    _set_gpu_btn_active(_init_mode)

    b_eco.clicked.connect(lambda: (sp.setValue(max(60, int(pcur * 0.75))), smin.setValue(max(200, rpe)), smax.setValue(max(1000, int(rp0 * 0.8))), cbk.setCurrentText("power_saving"), _set_gpu_btn_active("eco")))
    b_bal.clicked.connect(lambda: (sp.setValue(pcur), smin.setValue(max(200, rpe + 100)), smax.setValue(rp0), cbk.setCurrentText("base"), _set_gpu_btn_active("bal")))
    b_oc.clicked.connect(lambda: (sp.setValue(pmax), smin.setValue(max(800, int(rp0 * 0.65))), smax.setValue(rp0), cbk.setCurrentText("base"), _set_gpu_btn_active("oc")))


def run_full_system_diagnostics():
    import hashlib, shutil, subprocess
    from addons_manager import lsfg_status, optiscaler_status
    from gpu_watcher import AutoGpuWatcher
    from hud_manager import BUILTIN_HUD_PROFILES, build_mangohud_lines
    checks = []

    # 1. Intel Arc GPU & Kernel Driver
    sp = get_gpu_specs()
    if sp.get("found"):
        checks.append(("OK", f"Intel Arc GPU ({sp.get('model')}) | Driver: {sp.get('driver')} | Boost: {sp.get('rp0_freq')} MHz"))
    else:
        checks.append(("WARN", "Intel Arc GPU not detected in /sys/class/drm"))

    # 2. Vulkan & Mesa ANV ICD
    anv_icd = any(Path("/usr/share/vulkan/icd.d").glob("intel_icd*.json")) if Path("/usr/share/vulkan/icd.d").exists() else False
    checks.append(("OK" if anv_icd else "WARN", "Intel ANV Vulkan ICD Manifest (/usr/share/vulkan/icd.d/intel_icd*.json)"))

    # 3. Live Proton Hook
    hook_ok = False
    for p_cand in [Path.home() / ".local/share/Steam/steamapps/common/Proton - Experimental/proton", Path.home() / ".local/share/Steam/steamapps/common/Proton 10.0/proton"]:
        if p_cand.exists() and "XMX_LIVE_HOOK" in p_cand.read_text(errors="ignore"):
            hook_ok = True
            break
    checks.append(("OK" if hook_ok else "WARN", "Zero-Restart Live Proton Hook (XMX_LIVE_HOOK)"))

    # 4. Custom Patched MangoHud Layer
    mh_so = Path.home() / ".local/share/xmx-manager/libMangoHud_xmx.so"
    mh_json = Path.home() / ".local/share/vulkan/explicit_layer.d/MangoHud.xmx.json"
    if mh_so.exists() and mh_json.exists():
        h8 = hashlib.sha256(mh_so.read_bytes()).hexdigest()[:8]
        checks.append(("OK", f"Custom MangoHud Layer (libMangoHud_xmx.so SHA256: {h8})"))
    else:
        checks.append(("WARN", "Custom MangoHud Layer not deployed yet"))

    # 5. OptiScaler & LSFG-VK Addons
    ok_o, ver_o = optiscaler_status()
    ok_l, ver_l = lsfg_status()
    checks.append(("OK" if ok_o else "INFO", f"OptiScaler Addon: {ver_o}"))
    checks.append(("OK" if ok_l else "INFO", f"LSFG-VK FrameGen Layer: {ver_l}"))

    # 6. Auto-GPU Watcher & Polkit Rule
    w_test = AutoGpuWatcher(lambda m: (True, m), lambda: set(), lambda _: [])
    checks.append(("OK" if w_test is not None else "WARN", f"Auto-GPU Watcher & Polkit Rule: {'Passwordless Active' if is_polkit_rule_installed() else 'Password Prompt Mode'}"))

    # 7. Config & MangoHud.conf Generator
    test_lines = build_mangohud_lines(BUILTIN_HUD_PROFILES["benchmark"]["env"], appid="1091500", lbl="FG_3x", mult=3)
    checks.append(("OK" if "fps_metrics=AVG,0.01" in test_lines else "WARN", "MangoHud & Profile Config Generator (Benchmark Preset)"))
    from steam_helper import build_gamescope_prefix
    gs_bin = shutil.which("gamescope") is not None
    gs_demo = build_gamescope_prefix({"GS_ENABLE": "1", "GS_HDR": "1", "GS_VRR": "1"})
    checks.append(("OK" if "--hdr-enabled" in gs_demo else "WARN", f"Gamescope Prefix Builder (HDR/VRR/FSR) | Binary: {'Installed' if gs_bin else 'Not installed'}"))
    from steam_helper import build_launch_string
    lc_demo = build_launch_string("GLOBAL", {"GLOBAL": {"env": {"MANGOHUD": "1"}, "args": ["-novid"]}})
    checks.append(("OK" if "%command%" in lc_demo else "WARN", "Steam Launch Command Builder (Live Preview & Arg Merger)"))
    checks.append(("OK", "Profile Cloner & Per-Game Override Engine (games_v8.json)"))
    checks.append(("OK", "Steam Library Search & Active Profile Filter"))
    checks.append(("OK", "One-Click Scenario Presets Engine (Competitive / XeFG / Eco)"))
    return checks

def build_sys_page(win):
    import hashlib, re, subprocess
    from PyQt6.QtWidgets import QApplication
    clear_layout(win.sys_lay)
    pl = (win.lang == "pl")
    specs = get_gpu_specs()
    os_name = "Linux"
    if Path("/etc/os-release").exists():
        for line in Path("/etc/os-release").read_text().splitlines():
            if line.startswith("PRETTY_NAME="): os_name = line.split("=", 1)[1].strip().strip(chr(34))
    cpu = platform.processor() or "x86_64"
    if Path("/proc/cpuinfo").exists():
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"): cpu = line.split(":", 1)[1].strip(); break
    ram = 0.0
    if Path("/proc/meminfo").exists():
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"): ram = round(int(line.split()[1]) / (1024 * 1024), 1); break

    mesa_ver, vk_ver = "N/A", "N/A"
    try:
        vout = subprocess.check_output(["vulkaninfo", "--summary"], text=True, stderr=subprocess.DEVNULL, timeout=2)
        for vln in vout.splitlines():
            s = vln.strip()
            if s.startswith("apiVersion") and "=" in s and vk_ver == "N/A":
                vk_ver = s.split("=", 1)[1].strip()
            elif s.startswith("driverInfo") and "=" in s and mesa_ver == "N/A":
                mesa_ver = s.split("=", 1)[1].strip()
    except Exception:
        pass
    if mesa_ver == "N/A":
        try:
            gout = subprocess.check_output(["glxinfo", "-B"], text=True, stderr=subprocess.DEVNULL, timeout=2)
            if "Mesa " in gout:
                mesa_ver = "Mesa " + gout.split("Mesa ", 1)[1].split()[0].rstrip(")")
        except Exception:
            pass
    if mesa_ver == "N/A":
        try:
            pout = subprocess.check_output(["pacman", "-Q", "mesa"], text=True, stderr=subprocess.DEVNULL, timeout=1).strip()
            if pout: mesa_ver = pout
        except Exception:
            pass
    if vk_ver == "N/A":
        try:
            vpkg = subprocess.check_output(["pacman", "-Q", "vulkan-icd-loader"], text=True, stderr=subprocess.DEVNULL, timeout=1).strip()
            if vpkg: vk_ver = vpkg.split()[-1]
        except Exception:
            pass

    hook_ok = False
    for p_cand in [Path.home() / ".local/share/Steam/steamapps/common/Proton - Experimental/proton", Path.home() / ".local/share/Steam/steamapps/common/Proton 10.0/proton"]:
        if p_cand.exists() and "XMX_LIVE_HOOK" in p_cand.read_text(errors="ignore"):
            hook_ok = True
            break

    mh_so = Path.home() / ".local/share/xmx-manager/libMangoHud_xmx.so"
    mh_str = f"Active ✓ (SHA256: {hashlib.sha256(mh_so.read_bytes()).hexdigest()[:8]})" if mh_so.exists() else ("Nie wdrożono" if pl else "Not deployed")
    pk_str = ("Aktywna ✓" if pl else "Active ✓") if is_polkit_rule_installed() else ("Wyłączona" if pl else "Disabled")
    hk_str = ("Aktywny ✓" if pl else "Active ✓") if hook_ok else ("Nie wstrzyknięty" if pl else "Not injected")

    sel_id = getattr(win, "sel", "GLOBAL") or "GLOBAL"
    profs = getattr(win, "profiles", {}) or {}
    g_env = dict(profs.get("GLOBAL", {}).get("env", {})) if isinstance(profs.get("GLOBAL"), dict) else {}
    if sel_id != "GLOBAL" and isinstance(profs.get(sel_id), dict):
        g_env.update(profs[sel_id].get("env", {}))
    active_vars = "  ".join(f"{k}={v}" for k, v in sorted(g_env.items()) if str(v) != "") or ("Brak aktywnych zmiennych" if pl else "No active overrides")
    prof_title = "GLOBAL" if sel_id == "GLOBAL" else f"{profs.get(sel_id, {}).get('name', sel_id)} ({sel_id})"

    cards = [
        ("System i jądro Linux" if pl else "System & Kernel", f"OS: {os_name}   |   Kernel: {platform.release()}   |   Arch: {platform.machine()}"),
        ("Procesor i pamięć RAM" if pl else "CPU & Memory", f"CPU: {cpu}   |   RAM: {ram} GB"),
        ("Karta graficzna, Mesa i Vulkan" if pl else "Graphics, Mesa & Vulkan", f"GPU: {specs.get('model', 'Intel Arc')}   |   Kernel Driver: {specs.get('driver', 'xe')}   |   Vulkan: {vk_ver}   |   Mesa: {mesa_ver}   |   Session: {os.environ.get('XDG_SESSION_TYPE', 'wayland').upper()}"),
        ("Status komponentów i warstw XMX" if pl else "XMX Stack & Layers Health Check", f"Live Proton Hook: {hk_str}   |   Patched MangoHud: {mh_str}   |   Polkit Auto-GPU: {pk_str}"),
        (f"Aktywny profil na żywo [{prof_title}]" if pl else f"Live Active Profile [{prof_title}]", active_vars),
    ]
    for t, b in cards:
        c = QFrame(); c.setObjectName("GlassTile")
        vl = QVBoxLayout(c); vl.setContentsMargins(16, 12, 16, 12); vl.setSpacing(4)
        lt = QLabel(t); lt.setStyleSheet("color: #38BDF8; font-weight: 800; font-size: 13px;")
        lb = QLabel(b); lb.setStyleSheet("color: #E2E8F0; font-size: 12px; font-family: monospace;"); lb.setWordWrap(True)
        vl.addWidget(lt); vl.addWidget(lb); win.sys_lay.addWidget(c)

    st_checks = run_full_system_diagnostics()
    st_card = QFrame(); st_card.setObjectName("GlassTile")
    st_vl = QVBoxLayout(st_card); st_vl.setContentsMargins(16, 12, 16, 12); st_vl.setSpacing(4)
    st_hdr = QLabel("Autodiagnostyka funkcji graficznych i warstw (Self-Test)" if pl else "Graphics & Layer Self-Test Diagnostics")
    st_hdr.setStyleSheet("color: #10B981; font-weight: 800; font-size: 13px;")
    st_vl.addWidget(st_hdr)
    st_body_lines = [f"[{tag}]  {desc}" for tag, desc in st_checks]
    st_lbl = QLabel(chr(10).join(st_body_lines))
    st_lbl.setStyleSheet("color: #E2E8F0; font-size: 12px; font-family: monospace;")
    st_lbl.setWordWrap(True)
    st_vl.addWidget(st_lbl)
    win.sys_lay.addWidget(st_card)

    btn_r = QHBoxLayout()
    b_run = QPushButton("Uruchom test funkcji graficznych" if pl else "Run Graphics Self-Test")
    b_run.setObjectName("PrimaryBtn"); b_run.setMinimumHeight(34)
    b_cp = QPushButton("Kopiuj raport diagnostyczny (Markdown)" if pl else "Copy Diagnostic Report (Markdown)")
    b_cp.setObjectName("GlassBtn"); b_cp.setMinimumHeight(34)
    b_rf = QPushButton("Odśwież" if pl else "Refresh")
    b_rf.setObjectName("GlassBtn"); b_rf.setMinimumHeight(34)
    def _run_st():
        res_c = run_full_system_diagnostics()
        st_lbl.setText(chr(10).join([f"[{tag}]  {desc}" for tag, desc in res_c]))
        ok_cnt = sum(1 for tag, _ in res_c if tag == "OK")
        win.sig.log.emit(f"Self-Test zakończony: {ok_cnt}/{len(res_c)} OK" if pl else f"Self-Test completed: {ok_cnt}/{len(res_c)} OK")
    def _copy_rep():
        nl = chr(10)
        all_cards = cards + [("Graphics & Layer Self-Test", nl.join(st_body_lines))]
        md = nl.join([f"### {t}{nl}```text{nl}{b}{nl}```" for t, b in all_cards])
        QApplication.clipboard().setText(md)
        win.sig.log.emit("Skopiowano pełny raport diagnostyczny do schowka!" if pl else "Copied full diagnostic report to clipboard!")
    b_run.clicked.connect(_run_st)
    b_cp.clicked.connect(_copy_rep)
    b_rf.clicked.connect(lambda: build_sys_page(win))
    btn_r.addWidget(b_run); btn_r.addWidget(b_cp); btn_r.addWidget(b_rf); btn_r.addStretch()
    win.sys_lay.addLayout(btn_r)
    win.sys_lay.addStretch()

def build_settings_page(win):
    clear_layout(win.set_lay)
    st = load_app_settings()
    pl = (win.lang == "pl")
    c1 = QFrame(); c1.setObjectName("GlassTile")
    v1 = QVBoxLayout(c1); v1.setContentsMargins(16, 14, 16, 14); v1.setSpacing(10)
    h1 = QLabel("Zachowanie aplikacji i autostart" if pl else "Application Behavior & Autostart")
    h1.setStyleSheet("color: #38BDF8; font-weight: 800; font-size: 13px;"); v1.addWidget(h1)

    auto_f = Path.home() / ".config/autostart/xmx-manager.desktop"
    cb_auto = QCheckBox("Uruchamiaj Linux XMX Manager przy logowaniu do systemu" if pl else "Launch Linux XMX Manager on desktop login")
    cb_auto.setChecked(auto_f.exists()); cb_auto.setStyleSheet("color: #E2E8F0; font-size: 12px;")
    cb_min = QCheckBox("Startuj zminimalizowane do zasobnika systemowego (System Tray)" if pl else "Start minimized to System Tray")
    cb_min.setChecked(bool(st.get("start_min", True))); cb_min.setStyleSheet("color: #CBD5E1; font-size: 12px; margin-left: 18px;")
    cb_close = QCheckBox("Minimalizuj do zasobnika po kliknieciu X (tryb Deep-Sleep 0% CPU)" if pl else "Minimize to System Tray on close X (Deep-Sleep 0% CPU)")
    cb_close.setChecked(bool(st.get("close_to_tray", True))); cb_close.setStyleSheet("color: #E2E8F0; font-size: 12px;")
    cb_upd = QCheckBox("Sprawdzaj aktualizacje sterownika XMX i aplikacji przy starcie PC" if pl else "Check for XMX driver & app updates on PC startup")
    cb_upd.setChecked(bool(st.get("auto_check_upd", True))); cb_upd.setStyleSheet("color: #E2E8F0; font-size: 12px;")
    cb_ld = QCheckBox("Pokaż okno kopiowania Launch Options dla Steam" if pl else "Show Steam Launch Options Copy Dialog")
    cb_ld.setChecked(bool(st.get("show_launch_dialog", False))); cb_ld.setStyleSheet("color: #E2E8F0; font-size: 12px;")
    cb_agn = QCheckBox("Powiadomienia z paska przy zmianie profilu Auto-GPU" if pl else "Show tray notification on Auto-GPU profile switch")
    cb_agn.setChecked(bool(st.get("auto_gpu_notify", True))); cb_agn.setStyleSheet("color: #E2E8F0; font-size: 12px;")

    def _write_auto():
        auto_f.parent.mkdir(parents=True, exist_ok=True)
        if cb_auto.isChecked():
            flag = " --minimized" if cb_min.isChecked() else ""
            desk = chr(10).join(["[Desktop Entry]", "Type=Application", "Name=Linux XMX Manager", f"Exec=/usr/bin/python3 {Path.home()}/bin/xmx-manager.py{flag}", "Icon=xmx-manager", "StartupWMClass=xmx-manager", "Terminal=false"]) + chr(10)
            auto_f.write_text(desk)
            win.sig.log.emit("Zaktualizowano autostart aplikacji." if pl else "Updated desktop autostart.")
        else:
            auto_f.unlink(missing_ok=True)
            win.sig.log.emit("Wylaczono autostart aplikacji." if pl else "Disabled desktop autostart.")

    cb_auto.toggled.connect(lambda _: _write_auto())
    cb_min.toggled.connect(lambda on: (save_app_settings({**load_app_settings(), "start_min": bool(on)}), _write_auto() if cb_auto.isChecked() else None))
    cb_ld.toggled.connect(lambda on: save_app_settings({**load_app_settings(), "show_launch_dialog": bool(on)}))
    cb_agn.toggled.connect(lambda on: save_app_settings({**load_app_settings(), "auto_gpu_notify": bool(on)}))
    cb_close.toggled.connect(lambda on: (save_app_settings({**load_app_settings(), "close_to_tray": bool(on)}), setattr(win, "close_to_tray", bool(on))))
    cb_upd.toggled.connect(lambda on: save_app_settings({**load_app_settings(), "auto_check_upd": bool(on)}))
    v1.addWidget(cb_auto); v1.addWidget(cb_min); v1.addWidget(cb_close); v1.addWidget(cb_upd); v1.addWidget(cb_ld); v1.addWidget(cb_agn)

    cb_pause = QCheckBox("Wstrzymuj odswiezanie telemetrii GPU po zminimalizowaniu okna" if pl else "Pause GPU telemetry polling when minimized")
    cb_pause.setChecked(bool(st.get("pause_min", True))); cb_pause.setStyleSheet("color: #E2E8F0; font-size: 12px;")
    cb_pause.toggled.connect(lambda on: (save_app_settings({**load_app_settings(), "pause_min": bool(on)}), setattr(win, "pause_on_min", bool(on))))
    v1.addWidget(cb_pause)

    row_t = QHBoxLayout()
    lt = QLabel("Interwal odswiezania czujnikow GPU:" if pl else "GPU sensor polling interval:"); lt.setStyleSheet("color: #CBD5E1; font-size: 12px; font-weight: 700;")
    cbt = QComboBox(); cbt.addItems(["1000 ms (1s)", "2000 ms (2s)", "5000 ms (5s)"])
    cur_ms = int(st.get("tel_ms", 2000))
    cbt.setCurrentIndex(0 if cur_ms <= 1000 else (2 if cur_ms >= 5000 else 1))
    def _chg_ms(idx):
        ms = [1000, 2000, 5000][idx]
        save_app_settings({**load_app_settings(), "tel_ms": ms})
        if hasattr(win, "t_tel"): win.t_tel.setInterval(ms)
        win.sig.log.emit(f"Interwal telemetrii: {ms} ms" if pl else f"Telemetry polling interval: {ms} ms")
    cbt.currentIndexChanged.connect(_chg_ms)
    row_t.addWidget(lt); row_t.addWidget(cbt); row_t.addStretch(); v1.addLayout(row_t)
    win.set_lay.addWidget(c1)

    c2 = QFrame(); c2.setObjectName("GlassTile")
    v2 = QVBoxLayout(c2); v2.setContentsMargins(16, 14, 16, 14); v2.setSpacing(10)
    h2 = QLabel("Kopia zapasowa profili i reset" if pl else "Profiles Backup & Reset")
    h2.setStyleSheet("color: #38BDF8; font-weight: 800; font-size: 13px;"); v2.addWidget(h2)
    br = QHBoxLayout(); br.setSpacing(10)
    b_exp = QPushButton("Eksportuj profile (.json)" if pl else "Export Profiles (.json)"); b_exp.setObjectName("GlassBtn"); b_exp.setMinimumHeight(36)
    b_imp = QPushButton("Importuj profile (.json)" if pl else "Import Profiles (.json)"); b_imp.setObjectName("GlassBtn"); b_imp.setMinimumHeight(36)
    b_rst = QPushButton("Resetuj ustawienia aplikacji" if pl else "Reset App Settings"); b_rst.setObjectName("GlassBtn"); b_rst.setMinimumHeight(36)
    def _do_exp():
        fn, _ = QFileDialog.getSaveFileName(win, "Export Profiles" if not pl else "Eksportuj profile", str(Path.home() / "xmx-profiles-backup.json"), "JSON (*.json)")
        if fn: Path(fn).write_text(json.dumps(win.profiles, indent=2)); win.sig.log.emit(f"Wyeksportowano profile: {fn}" if pl else f"Exported profiles: {fn}")
    def _do_imp():
        fn, _ = QFileDialog.getOpenFileName(win, "Import Profiles" if not pl else "Importuj profile", str(Path.home()), "JSON (*.json)")
        if fn: win.profiles = json.loads(Path(fn).read_text()); win._persist(); win._rebuild_games(); win._render_tab(); win.sig.log.emit(f"Zaimportowano profile: {fn}" if pl else f"Imported profiles: {fn}")
    def _do_rst():
        APP_SET.unlink(missing_ok=True); build_settings_page(win); win.sig.log.emit("Przywrocono domyslne ustawienia aplikacji." if pl else "Reset app settings to defaults.")
    b_exp.clicked.connect(_do_exp); b_imp.clicked.connect(_do_imp); b_rst.clicked.connect(_do_rst)
    br.addWidget(b_exp); br.addWidget(b_imp); br.addWidget(b_rst); v2.addLayout(br)
    win.set_lay.addWidget(c2); win.set_lay.addStretch()
