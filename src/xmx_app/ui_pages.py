import json, os, platform
from pathlib import Path
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QCheckBox, QComboBox, QFileDialog, QFrame, QHBoxLayout, QLabel, QPushButton, QSlider, QVBoxLayout
from gpu_tuner import GPU_CFG, apply_gpu_tuning, get_gpu_specs, install_polkit_gpu_rule, is_polkit_rule_installed, remove_polkit_gpu_rule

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
    ba.clicked.connect(lambda: (lambda ok, msg: (win.sig.log.emit(msg), build_gpu_page(win) if ok else None))(*apply_gpu_tuning(sp.value(), smin.value(), smax.value(), cbk.currentText(), cbb.isChecked())))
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
    tv.addWidget(ba); win.gpu_lay.addWidget(tc); win.gpu_lay.addStretch()

    b_eco.clicked.connect(lambda: (sp.setValue(max(60, int(pcur * 0.75))), smin.setValue(max(200, rpe)), smax.setValue(max(1000, int(rp0 * 0.8))), cbk.setCurrentText("power_saving")))
    b_bal.clicked.connect(lambda: (sp.setValue(pcur), smin.setValue(max(200, rpe + 100)), smax.setValue(rp0), cbk.setCurrentText("base")))
    b_oc.clicked.connect(lambda: (sp.setValue(pmax), smin.setValue(max(800, int(rp0 * 0.65))), smax.setValue(rp0), cbk.setCurrentText("base")))

def build_sys_page(win):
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
    env_d = Path.home() / ".config/environment.d/50-xess-xmx.conf"
    env_txt = env_d.read_text().strip() if env_d.exists() else ("Brak konfiguracji" if pl else "Not configured")
    cards = [
        ("System i jadro Linux" if pl else "System & Kernel", f"OS: {os_name}   |   Kernel: {platform.release()}   |   Arch: {platform.machine()}"),
        ("Procesor i pamiec RAM" if pl else "CPU & Memory", f"CPU: {cpu}   |   RAM: {ram} GB"),
        ("Karta graficzna i sterownik" if pl else "Graphics & Driver", f"GPU: {specs.get('model', 'Intel Arc')}   |   Driver: {specs.get('driver', 'xe')}   |   Session: {os.environ.get('XDG_SESSION_TYPE', 'wayland').upper()}"),
        ("Aktywne zmienne sesji XMX (50-xess-xmx.conf)" if pl else "Active XMX Session Environment (50-xess-xmx.conf)", env_txt),
    ]
    for t, b in cards:
        c = QFrame(); c.setObjectName("GlassTile")
        vl = QVBoxLayout(c); vl.setContentsMargins(16, 12, 16, 12); vl.setSpacing(4)
        lt = QLabel(t); lt.setStyleSheet("color: #38BDF8; font-weight: 800; font-size: 13px;")
        lb = QLabel(b); lb.setStyleSheet("color: #E2E8F0; font-size: 12px; font-family: monospace;"); lb.setWordWrap(True)
        vl.addWidget(lt); vl.addWidget(lb); win.sys_lay.addWidget(c)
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
