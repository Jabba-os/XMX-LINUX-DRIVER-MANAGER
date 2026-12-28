#!/usr/bin/env python3
import os
import ctypes, json, subprocess, sys, threading
try:
    ctypes.CDLL("libc.so.6").prctl(15, b"linux-xmx-mgr", 0, 0, 0)
except Exception:
    pass
from pathlib import Path
from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve, pyqtProperty, pyqtSignal, QObject
from PyQt6.QtGui import QColor, QPainter, QLinearGradient, QBrush, QPen, QPixmap, QPainterPath
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QScrollArea, QFrame, QSlider, QComboBox, QCheckBox, QLineEdit, QTextEdit, QDialog
)

sys.path.insert(0, str(Path.home() / "bin/xmx_app"))
from arc_options import TWEAKS_GROUPS, PREDEFINED_ARGS
from i18n import tr as _tr, tr_text as _trt
from steam_helper import scan_games, inject_proton, build_launch_string, detect_intel_gpu, get_steam_state_hash, read_intel_telemetry, clear_shader_cache, send_mako_osd
from updater import get_local_ver, fetch_latest, run_install, run_uninstall, find_latest_log, install_optiscaler_to_game, remove_optiscaler_from_game

CFG_FILE = Path.home() / ".config/xmx-manager/games_v8.json"

QSS = """
QMainWindow { background: #090C12; }
QLabel { color: #F1F5F9; font-family: 'Inter', 'Noto Sans', sans-serif; }
QScrollArea { border: none; background: transparent; }
QScrollBar:vertical { background: rgba(255,255,255,0.03); width: 6px; border-radius: 3px; }
QScrollBar::handle:vertical { background: rgba(56,189,248,0.35); border-radius: 3px; min-height: 24px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
QFrame#GlassPanel { background-color: rgba(22, 28, 42, 185); border: 1px solid rgba(255, 255, 255, 34); border-radius: 18px; }
QFrame#GlassTile { background-color: rgba(255, 255, 255, 13); border: 1px solid rgba(255, 255, 255, 22); border-radius: 13px; }
QFrame#GlassTile:hover { background-color: rgba(56, 189, 248, 22); border: 1px solid rgba(56, 189, 248, 85); }
QPushButton#TabBtn { background-color: rgba(255, 255, 255, 14); color: #94A3B8; border: 1px solid rgba(255, 255, 255, 20); border-radius: 11px; padding: 7px 14px; font-weight: 600; font-size: 12px; }
QPushButton#TabBtn[active="true"] { background-color: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #0284C7, stop:1 #2563EB); color: #FFFFFF; border: 1px solid rgba(125, 211, 252, 140); }
QPushButton#PrimaryBtn { background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0071C5, stop:1 #0EA5E9); color: #FFFFFF; border: 1px solid rgba(255,255,255,60); border-radius: 11px; padding: 7px 16px; font-weight: 700; }
QPushButton#PlayBtn { background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #059669, stop:1 #10B981); color: #FFFFFF; border: 1px solid rgba(255,255,255,70); border-radius: 11px; padding: 7px 18px; font-weight: 700; }
QPushButton#GlassBtn { background-color: rgba(255, 255, 255, 16); color: #E2E8F0; border: 1px solid rgba(255, 255, 255, 26); border-radius: 10px; padding: 6px 12px; font-weight: 600; }
QComboBox, QLineEdit { background-color: rgba(15, 20, 32, 210); color: #F8FAFC; border: 1px solid rgba(255, 255, 255, 30); border-radius: 9px; padding: 5px 10px; }
"""

class Signals(QObject):
    log = pyqtSignal(str)
    gh = pyqtSignal(str, bool)
    done_install = pyqtSignal()

class LiquidToggle(QWidget):
    toggled = pyqtSignal(bool)
    def __init__(self, checked=False, enabled=True):
        super().__init__()
        self.setFixedSize(48, 26)
        self._checked, self._enabled = checked, enabled
        self._pos = 24.0 if checked else 3.0
        self.anim = QPropertyAnimation(self, b"thumb_pos", self)
        self.anim.setDuration(210)
        self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.setCursor(Qt.CursorShape.PointingHandCursor if enabled else Qt.CursorShape.ArrowCursor)

    @pyqtProperty(float)
    def thumb_pos(self): return self._pos
    @thumb_pos.setter
    def thumb_pos(self, v): self._pos = v; self.update()

    def mousePressEvent(self, e):
        if not self._enabled: return
        self._checked = not self._checked
        self.anim.stop(); self.anim.setStartValue(self._pos); self.anim.setEndValue(24.0 if self._checked else 3.0); self.anim.start()
        self.toggled.emit(self._checked)

    def paintEvent(self, e):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        bg = QColor(255, 255, 255, 15) if not self._enabled else (QColor(14, 165, 233, 220) if self._checked else QColor(255, 255, 255, 28))
        p.setBrush(QBrush(bg)); p.setPen(QPen(QColor(255, 255, 255, 55), 1)); p.drawRoundedRect(1, 1, 46, 24, 12, 12)
        p.setBrush(QBrush(QColor(255, 255, 255, 245 if self._enabled else 90))); p.setPen(Qt.PenStyle.NoPen); p.drawEllipse(int(self._pos), 3, 20, 20)

class GlassBackdrop(QWidget):
    def paintEvent(self, e):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        g = QLinearGradient(0, 0, self.width(), self.height())
        g.setColorAt(0.0, QColor("#070B14")); g.setColorAt(0.5, QColor("#0B1222")); g.setColorAt(1.0, QColor("#080D18"))
        p.fillRect(self.rect(), g)
        for cx, cy, r, col in [(160, 110, 260, QColor(0, 113, 197, 45)), (840, 520, 300, QColor(14, 165, 233, 32))]:
            rg = QLinearGradient(cx - r, cy - r, cx + r, cy + r); rg.setColorAt(0, col); rg.setColorAt(1, QColor(0, 0, 0, 0))
            p.setBrush(QBrush(rg)); p.setPen(Qt.PenStyle.NoPen); p.drawEllipse(cx - r, cy - r, r * 2, r * 2)

class HubWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Linux XMX Manager"); self.resize(1040, 700); self.setMinimumSize(940, 640)
        self.profiles = json.loads(CFG_FILE.read_text()) if CFG_FILE.exists() else {"GLOBAL": {"env": {"XESS": "auto"}, "args": []}}
        self.games, self.sel, self.active_tab, self.last_hash, self._pix_cache = [], "GLOBAL", "UPSCALERS", "", {}
        self.tag, self.url, self.drawer_open = None, None, False
        self.lang = self.profiles.get('_lang', 'pl' if os.environ.get('LANG','').startswith('pl') else 'en')
        self.sig = Signals(); self.sig.log.connect(self._append_log); self.sig.gh.connect(self._on_gh_ready); self.sig.done_install.connect(self._on_install_done)
        self._build_ui(); self._select("GLOBAL")
        threading.Thread(target=self._fetch_gh, args=(False,), daemon=True).start()
        t_tel = QTimer(self); t_tel.timeout.connect(self._upd_tel); t_tel.start(2000); self._upd_tel()
        t_stm = QTimer(self); t_stm.timeout.connect(self._watch_steam); t_stm.start(3000); self._watch_steam()

    def _build_ui(self):
        root = GlassBackdrop(); self.setCentralWidget(root)
        main = QVBoxLayout(root); main.setContentsMargins(22, 18, 22, 16); main.setSpacing(12)

        r1 = QHBoxLayout()
        title = QLabel("<span style='color:#38BDF8;font-weight:800;'>LINUX</span> <span style='color:#F8FAFC;font-weight:800;'>XMX MANAGER</span>")
        title.setStyleSheet("font-size: 20px; letter-spacing: 0.5px;"); r1.addWidget(title); r1.addStretch()
        self.btn_lang = QPushButton(f"🌐 {self.lang.upper()}"); self.btn_lang.setObjectName("GlassBtn"); self.btn_lang.clicked.connect(self._toggle_lang)
        r1.addWidget(self.btn_lang)
        self.btn_ref = QPushButton("↻"); self.btn_ref.setObjectName("GlassBtn"); self.btn_ref.clicked.connect(lambda: threading.Thread(target=self._fetch_gh, args=(True,), daemon=True).start())
        self.btn_up = QPushButton(_tr(self.lang, "update_xmx")); self.btn_up.setObjectName("PrimaryBtn"); self.btn_up.clicked.connect(self._start_install)
        self.btn_un = QPushButton(_tr(self.lang, "uninstall")); self.btn_un.setObjectName("GlassBtn")
        self.btn_un.setStyleSheet("QPushButton { background: rgba(239,68,68,28); color: #FCA5A5; border: 1px solid rgba(239,68,68,75); border-radius: 10px; padding: 7px 12px; font-weight: 600; } QPushButton:hover { background: rgba(239,68,68,55); }")
        self.btn_un.clicked.connect(self._start_uninstall)
        r1.addWidget(self.btn_ref); r1.addWidget(self.btn_up); r1.addWidget(self.btn_un); main.addLayout(r1)

        r2 = QHBoxLayout()
        gpu_pill = QLabel(detect_intel_gpu()); gpu_pill.setFixedHeight(28); gpu_pill.setStyleSheet("background: rgba(255,255,255,16); border: 1px solid rgba(255,255,255,28); border-radius: 9px; padding: 0px 12px; font-weight: 700; font-size: 11px;")
        self.lbl_tel = QLabel("0 MHz • — W • —°C"); self.lbl_tel.setFixedHeight(28); self.lbl_tel.setStyleSheet("background: rgba(16,185,129,24); color: #34D399; border: 1px solid rgba(16,185,129,65); border-radius: 9px; padding: 0px 12px; font-family: monospace; font-weight: 700; font-size: 11px;")
        self.lbl_ver = QLabel(_tr(self.lang, "checking_gh")); self.lbl_ver.setStyleSheet("color: #94A3B8; font-size: 11px;")
        r2.addWidget(gpu_pill); r2.addWidget(self.lbl_tel); r2.addStretch(); r2.addWidget(self.lbl_ver); main.addLayout(r2)

        body = QHBoxLayout(); body.setSpacing(16); main.addLayout(body, 1)
        left = QFrame(); left.setObjectName("GlassPanel"); left.setFixedWidth(295)
        ll = QVBoxLayout(left); ll.setContentsMargins(12, 14, 10, 12); ll.setSpacing(8)
        lh = QLabel(_tr(self.lang, "steam_lib")); lh.setStyleSheet("color: #94A3B8; font-size: 10px; font-weight: 800; letter-spacing: 0.8px;"); ll.addWidget(lh)
        self.g_scroll = QScrollArea(); self.g_scroll.setWidgetResizable(True)
        self.g_cont = QWidget(); self.g_lay = QVBoxLayout(self.g_cont); self.g_lay.setContentsMargins(0, 0, 4, 0); self.g_lay.setSpacing(5); self.g_lay.addStretch()
        self.g_scroll.setWidget(self.g_cont); ll.addWidget(self.g_scroll); body.addWidget(left)

        right = QFrame(); right.setObjectName("GlassPanel")
        rl = QVBoxLayout(right); rl.setContentsMargins(20, 18, 20, 16); rl.setSpacing(10)
        self.banner_lbl = QLabel("Profil Globalny (Domyślny dla wszystkich gier)"); self.banner_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter); self.banner_lbl.setFixedHeight(115)
        self.banner_lbl.setStyleSheet("background: rgba(10,14,24,190); border: 1px solid rgba(255,255,255,24); border-radius: 14px; color: #94A3B8; font-size: 13px; font-weight: 600;"); rl.addWidget(self.banner_lbl)

        tr = QHBoxLayout()
        self.lbl_title = QLabel("Profil Globalny"); self.lbl_title.setStyleSheet("font-size: 18px; font-weight: 800;")
        self.btn_play = QPushButton(_tr(self.lang, "play_btn")); self.btn_play.setObjectName("PlayBtn"); self.btn_play.clicked.connect(self._play)
        tr.addWidget(self.lbl_title); tr.addStretch(); tr.addWidget(self.btn_play); rl.addLayout(tr)

        self.cb_ovr = QCheckBox(_tr(self.lang, "override_cb")); self.cb_ovr.setStyleSheet("color: #38BDF8; font-weight: 700; font-size: 12px;")
        self.cb_ovr.toggled.connect(self._on_ovr_toggled); rl.addWidget(self.cb_ovr)

        tabs = QHBoxLayout(); tabs.setSpacing(6); self.tab_btns = {}
        for code, name in [("UPSCALERS", "OptiScaler & XeSS"), ("FRAMEGEN", "LSFG-VK & Mako"), ("TWEAKS", "Tweaks & EnvVars"), ("ARGS", "Arguments"), ("HUD", "HUD & Watermark")]:
            b = QPushButton(name); b.setObjectName("TabBtn"); b.setCursor(Qt.CursorShape.PointingHandCursor); b.clicked.connect(lambda _, c=code: self._switch_tab(c)); tabs.addWidget(b); self.tab_btns[code] = b
        tabs.addStretch(); rl.addLayout(tabs)

        self.c_scroll = QScrollArea(); self.c_scroll.setWidgetResizable(True)
        self.c_cont = QWidget(); self.c_lay = QVBoxLayout(self.c_cont); self.c_lay.setContentsMargins(0, 2, 6, 4); self.c_lay.setSpacing(7)
        self.c_scroll.setWidget(self.c_cont); rl.addWidget(self.c_scroll, 1)

        bot = QHBoxLayout()
        btn_apply = QPushButton(_tr(self.lang, "btn_apply")); btn_apply.setObjectName("PrimaryBtn"); btn_apply.clicked.connect(self._show_launch_modal)
        bot.addWidget(btn_apply)
        for txt, fn in [(_tr(self.lang, "btn_log"), self._check_log), (_tr(self.lang, "btn_cache"), self._clear_cache), (_tr(self.lang, "btn_mako"), self._test_mako)]:
            b = QPushButton(txt); b.setObjectName("GlassBtn"); b.clicked.connect(fn); bot.addWidget(b)
        bot.addStretch(); rl.addLayout(bot); body.addWidget(right, 1)

        dbar = QHBoxLayout()
        self.lbl_stat = QLabel(_tr(self.lang, "ready")); self.lbl_stat.setStyleSheet("color: #94A3B8; font-size: 11px;")
        self.btn_drw = QPushButton(_tr(self.lang, "logs_show")); self.btn_drw.setObjectName("GlassBtn"); self.btn_drw.clicked.connect(self._toggle_drawer)
        dbar.addWidget(self.lbl_stat); dbar.addStretch(); dbar.addWidget(self.btn_drw); main.addLayout(dbar)

        self.log_box = QTextEdit(); self.log_box.setReadOnly(True); self.log_box.setFixedHeight(115); self.log_box.hide()
        self.log_box.setStyleSheet("background: rgba(8,11,18,220); color: #CBD5E1; border: 1px solid rgba(255,255,255,24); border-radius: 12px; font-family: monospace; font-size: 11px; padding: 6px;"); main.addWidget(self.log_box)

    def _toggle_lang(self):
        self.lang = "en" if self.lang == "pl" else "pl"
        self.profiles["_lang"] = self.lang
        self._persist()
        self.btn_lang.setText(f"🌐 {self.lang.upper()}")
        self.cb_ovr.setText(_tr(self.lang, "override_cb"))
        self.btn_play.setText(_tr(self.lang, "play_btn"))
        self.btn_drw.setText(_tr(self.lang, "logs_hide" if self.drawer_open else "logs_show"))
        self.lbl_stat.setText(_tr(self.lang, "ready"))
        if self.tag: self._on_gh_ready(self.tag, False)
        self._select(self.sel)

    def _toggle_drawer(self):
        self.drawer_open = not self.drawer_open; self.log_box.setVisible(self.drawer_open)
        self.btn_drw.setText(_tr(self.lang, "logs_hide") if self.drawer_open else _tr(self.lang, "logs_show"))

    def _append_log(self, m): self.lbl_stat.setText(m[:90]); self.log_box.append(m)
    def _upd_tel(self):
        if self.isVisible() and not self.isMinimized():
            self.lbl_tel.setText(f"  {read_intel_telemetry()}  ")

    def _watch_steam(self):
        h = get_steam_state_hash()
        if h != self.last_hash:
            first = (self.last_hash == ""); self.last_hash = h; self._rebuild_games()
            if not first: inject_proton(self.profiles); self.sig.log.emit("Zaktualizowano listę gier Steam.")

    def _round_pix(self, path, w, h, r=8):
        ck = (str(path), w, h, r)
        if ck in self._pix_cache: return self._pix_cache[ck]
        pm = QPixmap(str(path))
        if pm.isNull(): return QPixmap()
        pm = pm.scaled(w, h, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
        pm = pm.copy((pm.width() - w) // 2, (pm.height() - h) // 2, w, h)
        out = QPixmap(w, h); out.fill(Qt.GlobalColor.transparent)
        p = QPainter(out); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        path_clip = QPainterPath(); path_clip.addRoundedRect(0, 0, w, h, r, r); p.setClipPath(path_clip); p.drawPixmap(0, 0, pm); p.end()
        return out

    def _rebuild_games(self):
        while self.g_lay.count() > 1:
            it = self.g_lay.takeAt(0)
            if it.widget(): it.widget().deleteLater()
        self.games = scan_games()
        for aid, name, thumb, _ in [("GLOBAL", _tr(self.lang, "global_prof"), None, None)] + self.games:
            btn = QPushButton(); btn.setCursor(Qt.CursorShape.PointingHandCursor); btn.setFixedHeight(44)
            active, custom = (self.sel == aid), (aid != "GLOBAL" and aid in self.profiles)
            bg = "rgba(14,165,233,55)" if active else "rgba(255,255,255,10)"
            bdr = "rgba(56,189,248,140)" if active else "rgba(255,255,255,16)"
            btn.setStyleSheet(f"QPushButton {{ background: {bg}; border: 1px solid {bdr}; border-radius: 11px; text-align: left; padding: 4px 8px; }} QPushButton:hover {{ background: rgba(56,189,248,35); }}")
            hl = QHBoxLayout(btn); hl.setContentsMargins(4, 2, 6, 2); hl.setSpacing(8)
            if thumb and thumb.exists():
                il = QLabel(); il.setPixmap(self._round_pix(thumb, 64, 30, 6)); hl.addWidget(il)
            tl = QLabel((name[:21] + "…" if len(name) > 22 else name) + (" ●" if custom else ""))
            tl.setStyleSheet(f"color: {'#38BDF8' if custom else '#F1F5F9'}; font-weight: {'700' if (aid=='GLOBAL' or custom) else '500'}; font-size: 12px;")
            hl.addWidget(tl, 1); btn.clicked.connect(lambda _, a=aid: self._select(a)); self.g_lay.insertWidget(self.g_lay.count() - 1, btn)

    def _select(self, aid):
        self.sel = aid; self._rebuild_games()
        for c, b in self.tab_btns.items():
            b.setProperty("active", "true" if self.active_tab == c else "false"); b.style().unpolish(b); b.style().polish(b)
        if aid == "GLOBAL":
            self.lbl_title.setText("Profil Globalny"); self.btn_play.hide(); self.cb_ovr.hide()
            self.banner_lbl.setPixmap(QPixmap()); self.banner_lbl.setText(_tr(self.lang, "global_banner"))
        else:
            g = next((x for x in self.games if x[0] == aid), (aid, aid, None, None))
            self.lbl_title.setText(g[1][:34]); self.btn_play.show(); self.cb_ovr.show()
            self.cb_ovr.blockSignals(True); self.cb_ovr.setChecked(aid in self.profiles); self.cb_ovr.blockSignals(False)
            if g[3] and g[3].exists(): self.banner_lbl.setText(""); self.banner_lbl.setPixmap(self._round_pix(g[3], 640, 115, 14))
            else: self.banner_lbl.setPixmap(QPixmap()); self.banner_lbl.setText(g[1])
        self._render_tab()

    def _switch_tab(self, tab): self.active_tab = tab; self._select(self.sel)
    def _on_ovr_toggled(self, chk):
        if chk: self.profiles[self.sel] = json.loads(json.dumps(self.profiles.get("GLOBAL", {"env": {}, "args": []})))
        else: self.profiles.pop(self.sel, None)
        self._persist(); self._select(self.sel)

    def _persist(self):
        CFG_FILE.parent.mkdir(parents=True, exist_ok=True); CFG_FILE.write_text(json.dumps(self.profiles, indent=2))
        inject_proton(self.profiles); self.sig.log.emit(f"Zapisano profil ({self.sel}) -> kliknij 'Zastosuj / Launch Options', aby skopiować dla Steam.")

    def _cur_prof(self):
        if self.sel != "GLOBAL" and self.sel in self.profiles: return self.profiles[self.sel], True
        return self.profiles.get("GLOBAL", {"env": {}, "args": []}), (self.sel == "GLOBAL")

    def _set_env(self, k, val, on):
        if self.sel != "GLOBAL" and self.sel not in self.profiles: return
        p = self.profiles.setdefault(self.sel, {"env": {}, "args": []})
        if on: p["env"][k] = str(val)
        else: p["env"].pop(k, None)
        self._persist()

    def _clear_layout(self, lay):
        while lay.count():
            it = lay.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
            elif it.layout():
                self._clear_layout(it.layout())

    def _add_tile(self, k, v, title, desc, env, en):
        card = QFrame()
        card.setObjectName("GlassTile")
        hl = QHBoxLayout(card)
        hl.setContentsMargins(14, 9, 14, 9)
        vl = QVBoxLayout()
        vl.setSpacing(2)
        t = QLabel(_trt(self.lang, title))
        t.setStyleSheet(f"font-weight: 700; font-size: 12px; color: {'#F8FAFC' if en else '#64748B'};")
        d = QLabel(f"{_trt(self.lang, desc)}  [{k}={v}]")
        d.setStyleSheet("font-size: 10px; color: #94A3B8;")
        vl.addWidget(t)
        vl.addWidget(d)
        hl.addLayout(vl, 1)
        tog = LiquidToggle(k in env, en)
        tog.toggled.connect(lambda st, key=k, val=v: (self._set_env(key, val, st), QTimer.singleShot(220, self._render_tab) if key == "XESS_FG" else None))
        hl.addWidget(tog)
        self.c_lay.addWidget(card)

    def _render_tab(self):
        self._clear_layout(self.c_lay)
        prof, en = self._cur_prof(); env, args = prof.get("env", {}), prof.get("args", [])
        if self.active_tab == "UPSCALERS":
            for k, v, t, d in [
                ("XESS","auto","Intel XeSS XMX Auto (SDK 3.0.2+)","Aktualizuje libxess w grze i aktywuje sprzętowe rdzenie XMX"),
                ("XESS_FG","3","Intel XeSS Frame Gen / MFG","Odblokowuje XeFG (2x) oraz XeSS 3.0 Multi-Frame Gen (3x-5x)"),
                ("XESS_ASYNC","1","Async Present Thread (XESS_ASYNC=1)","Osobny wątek prezentacji — mniej zacięć i niższe opóźnienia FG"),
                ("FSR","xess","Wymuś XeSS przez trasę FSR (FSR=xess)","Użyj gdy gra ma ukryte XeSS-FG w menu (wybierz FSR w grze)"),
                ("OFLOW_FG","1","Optical Flow FG (D3D12)","Generowanie klatek 2x dla dowolnej gry DX12 bez XeSS/FSR"),
                ("WINEDLLOVERRIDES","dxgi=n,b","OptiScaler Proxy (dxgi.dll)","Wymusza ładowanie OptiScalera w Protonie"),
            ]:
                self._add_tile(k, v, t, d, env, en)
            if "XESS_FG" in env:
                box_m = QFrame(); box_m.setObjectName("GlassTile"); hl_m = QHBoxLayout(box_m); hl_m.setContentsMargins(14, 8, 14, 8)
                lbl_mx = QLabel(_tr(self.lang, "fg_mult")); lbl_mx.setStyleSheet("font-weight: 700; color: #38BDF8;")
                hl_m.addWidget(lbl_mx); hl_m.addStretch()
                cur_m = str(env.get("XESS_FG", "3"))
                for m_val in ("2", "3", "4", "5"):
                    bm = QPushButton(f"{m_val}x"); bm.setObjectName("TabBtn"); bm.setFixedWidth(58); bm.setCursor(Qt.CursorShape.PointingHandCursor)
                    bm.setProperty("active", "true" if cur_m == m_val else "false")
                    bm.clicked.connect(lambda _, mv=m_val: (self._set_env("XESS_FG", str(mv), True), self._render_tab()))
                    hl_m.addWidget(bm)
                self.c_lay.addWidget(box_m)
            if self.sel != "GLOBAL":
                box = QFrame(); box.setObjectName("GlassTile"); bl = QVBoxLayout(box); bl.setContentsMargins(14, 10, 14, 10)
                bl.addWidget(QLabel(_tr(self.lang, "opti_hdr"))); r = QHBoxLayout()
                c_dll, c_up, c_fg = QComboBox(), QComboBox(), QComboBox()
                c_dll.addItems(["dxgi.dll","winmm.dll","version.dll"]); c_up.addItems(["xess","fsr31","fsr22"]); c_fg.addItems(["xefg","fsr31","none"])
                for l, w in [("DLL:", c_dll), ("Upscaler:", c_up), ("FG:", c_fg)]: r.addWidget(QLabel(l)); r.addWidget(w)
                r.addStretch(); bl.addLayout(r); br = QHBoxLayout()
                bi = QPushButton(_tr(self.lang, "opti_inj")); bi.setObjectName("PrimaryBtn")
                bi.clicked.connect(lambda: threading.Thread(target=lambda: install_optiscaler_to_game(self.sel, c_dll.currentText(), c_up.currentText(), c_fg.currentText(), True, self.sig.log.emit), daemon=True).start())
                bu = QPushButton(_tr(self.lang, "opti_rem")); bu.setObjectName("GlassBtn"); bu.clicked.connect(lambda: remove_optiscaler_from_game(self.sel, self.sig.log.emit))
                br.addWidget(bi); br.addWidget(bu); br.addStretch(); bl.addLayout(br); self.c_lay.addWidget(box)
        elif self.active_tab == "FRAMEGEN":
            self._add_tile("ENABLE_LSFG","1","Aktywuj LSFG-VK (Lossless Scaling)","Interpolacja klatek dla każdej gry Vulkan/DXVK/VKD3D",env,en)
            sl = QFrame(); sl.setObjectName("GlassTile"); sll = QVBoxLayout(sl); sll.setContentsMargins(14, 10, 14, 10)
            lm = QLabel(f"{_tr(self.lang, 'lsfg_mult')}: {env.get('LSFG_MULTIPLIER', 2)}x FPS"); sll.addWidget(lm)
            sm = QSlider(Qt.Orientation.Horizontal); sm.setRange(2, 4); sm.setValue(int(env.get("LSFG_MULTIPLIER", 2)))
            sm.valueChanged.connect(lambda x: (lm.setText(f"{_tr(self.lang, 'lsfg_mult')}: {x}x FPS"), self._set_env("LSFG_MULTIPLIER", x, True))); sll.addWidget(sm); self.c_lay.addWidget(sl)
            for k, v, t, d in [("LSFG_PERF_MODE","1","Performance Mode","Lżejszy model przepływu optycznego"),("LSFG_HDR","1","HDR Support","Poprawne mapowanie kolorów w HDR"),("MAKO_OSD","1","Powiadomienie Mako OSD przy starcie","Dymek z aktywnymi warstwami po odpaleniu gry")]:
                self._add_tile(k, v, t, d, env, en)
        elif self.active_tab == "TWEAKS":
            for grp, items in TWEAKS_GROUPS:
                gl = QLabel(grp.upper()); gl.setStyleSheet("color: #38BDF8; font-size: 10px; font-weight: 800; margin-top: 6px;"); self.c_lay.addWidget(gl)
                for k, v, t, d in items: self._add_tile(k, v, t, d, env, en)
        elif self.active_tab == "ARGS":
            for arg, desc in PREDEFINED_ARGS:
                card = QFrame(); card.setObjectName("GlassTile"); hl = QHBoxLayout(card); hl.setContentsMargins(14, 8, 14, 8); hl.addWidget(QLabel(f"{desc} ({arg})"), 1)
                tog = LiquidToggle(arg in args, en); tog.toggled.connect(lambda st, a=arg: self._tog_arg(a, st)); hl.addWidget(tog); self.c_lay.addWidget(card)
            cr = QHBoxLayout(); ent = QLineEdit(); ent.setPlaceholderText(_tr(self.lang, "custom_ph"))
            ent.setText(" ".join([a for a in args if a not in [x[0] for x in PREDEFINED_ARGS]]))
            bs = QPushButton("Zapisz"); bs.setObjectName("PrimaryBtn"); bs.clicked.connect(lambda: self._save_args(ent.text()))
            cr.addWidget(ent, 1); cr.addWidget(bs); self.c_lay.addLayout(cr)
        elif self.active_tab == "HUD":
            for k, v, t, d in [
                ("MAKO_OSD","1","Powiadomienie Mako OSD przy starcie","Dymek z aktywnymi warstwami po odpaleniu gry"),
                ("XMX_WATERMARK","1","Znak wodny w grze (TYLKO gdy XMX + Per-Game OK)","Zielony napis w rogu potwierdzający profil gry i mnożnik FG"),
                ("MANGOHUD","1","Włącz nakładkę MangoHud","Licznik FPS i statystyki w grze"),
                ("MH_FULL","1","MangoHud: Pełne metryki GPU/CPU/VRAM/Temp/Watt","Taktowanie GPU, pobór mocy W, temperatura, CPU, RAM i VRAM"),
                ("MH_GRAPH","1","MangoHud: Wykres płynności klatek (Frametime Graph)","Pokazuje wykres czasu klatek na żywo"),
                ("MH_HORIZ","1","MangoHud: Kompaktowy pasek poziomy (Horizontal)","Układa statystyki w jednej poziomej linii u góry ekranu"),
                ("MH_BASE_FPS","1","Pokaż dzielnik bazowego FPS (BASE_DIV_<N>)","Oznacza w znaku wodnym dzielnik mnożnika FG (klatki przed generowaniem = FPS / N)"),
            ]:
                self._add_tile(k, v, t, d, env, en)
        self.c_lay.addStretch()

    def _tog_arg(self, a, st):
        if self.sel != "GLOBAL" and self.sel not in self.profiles: return
        p = self.profiles.setdefault(self.sel, {"env": {}, "args": []})
        if st and a not in p["args"]: p["args"].append(a)
        elif not st and a in p["args"]: p["args"].remove(a)
        self._persist()

    def _save_args(self, raw):
        if self.sel != "GLOBAL" and self.sel not in self.profiles: return
        p = self.profiles.setdefault(self.sel, {"env": {}, "args": []})
        p["args"] = [a for a in p["args"] if a in [x[0] for x in PREDEFINED_ARGS]] + [x for x in raw.split() if x]; self._persist()

    def _show_launch_modal(self):
        self._persist()
        cmd = f"{Path.home()}/bin/xmx-run %command%"
        QApplication.clipboard().setText(cmd)
        dlg = QDialog(self)
        dlg.setWindowTitle("Dynamic Steam Wrapper (xmx-run)")
        dlg.setFixedSize(560, 235)
        dlg.setStyleSheet("QDialog { background: #0B1222; border: 1px solid rgba(56,189,248,120); border-radius: 16px; } QLabel { color: #F1F5F9; }")
        vl = QVBoxLayout(dlg); vl.setContentsMargins(20, 18, 20, 18); vl.setSpacing(10)
        hdr = QLabel("✓ Skopiowano dynamiczny wrapper! Wklej RAZ w Steam → Opcje uruchamiania:" if self.lang == "pl" else "✓ Dynamic wrapper copied! Paste ONCE into Steam → Launch Options:")
        hdr.setStyleSheet("color: #34D399; font-weight: 800; font-size: 13px;")
        vl.addWidget(hdr)
        box = QLineEdit(cmd); box.setReadOnly(True); box.selectAll()
        box.setStyleSheet("background: rgba(15,23,42,230); color: #38BDF8; border: 1px solid rgba(56,189,248,90); border-radius: 10px; padding: 10px; font-family: monospace; font-size: 12px;")
        vl.addWidget(box)
        hint = QLabel("Od teraz wszystkie suwaki (2x-5x, MangoHud, Override) aktualizują się NA ŻYWO bez zamykania Steama!" if self.lang == "pl" else "All toggles (2x-5x, MangoHud, Override) now update LIVE on game launch without restarting Steam!")
        hint.setStyleSheet("color: #94A3B8; font-size: 11px;")
        vl.addWidget(hint)
        br = QHBoxLayout()
        bc = QPushButton(_tr(self.lang, "dlg_copy")); bc.setObjectName("PrimaryBtn")
        bc.clicked.connect(lambda: (QApplication.clipboard().setText(cmd), bc.setText(_tr(self.lang, "dlg_copied"))))
        bx = QPushButton(_tr(self.lang, "dlg_close")); bx.setObjectName("GlassBtn"); bx.clicked.connect(dlg.accept)
        br.addWidget(bc); br.addStretch(); br.addWidget(bx); vl.addLayout(br)
        dlg.exec()

    def _play(self): subprocess.Popen(["xdg-open", f"steam://rungameid/{self.sel}"])
    def _test_mako(self): send_mako_osd("Intel Arc Liquid Hub", "Powiadomienia Mako OSD działają!"); self.sig.log.emit("Wysłano test Mako OSD.")
    def _clear_cache(self): self.sig.log.emit(f"Wyczyszczono shader cache ({clear_shader_cache(self.sel)}) dla: {self.sel}")
    def _fetch_gh(self, force):
        try: self.tag, self.url, c = fetch_latest(force=force); self.sig.gh.emit(self.tag, c)
        except Exception as e: self.sig.log.emit(f"GitHub błąd: {e}")
    def _on_gh_ready(self, tag, c):
        loc = get_local_ver()
        self.lbl_ver.setText(f"XMX: {loc}  •  GitHub: {tag}{' (cache)' if c else ''}")
        if loc == "brak":
            self.btn_up.setText(_tr(self.lang, "install_xmx")); self.btn_un.hide()
        else:
            self.btn_up.setText(_tr(self.lang, "installed_ok") if loc == tag else _tr(self.lang, "update_xmx")); self.btn_un.show()
    def _start_uninstall(self):
        if not self.drawer_open: self._toggle_drawer()
        self.btn_un.setEnabled(False)
        threading.Thread(target=lambda: (run_uninstall(self.sig.log.emit), self.sig.done_install.emit()), daemon=True).start()
    def _start_install(self):
        if not self.url: return
        if not self.drawer_open: self._toggle_drawer()
        self.btn_up.setEnabled(False)
        threading.Thread(target=lambda: (run_install(self.tag, self.url, self.sig.log.emit), self.sig.done_install.emit()), daemon=True).start()
    def _on_install_done(self): inject_proton(self.profiles); self.btn_up.setEnabled(True); self.btn_un.setEnabled(True); threading.Thread(target=self._fetch_gh, args=(True,), daemon=True).start()
    def _check_log(self):
        if not self.drawer_open: self._toggle_drawer()
        lf = find_latest_log()
        if not lf: self.sig.log.emit("Brak logów w ~/.cache/xess-xmx/ (włącz XESS=auto i odpal grę)."); return
        txt = lf.read_text(errors="ignore").strip()
        self.sig.log.emit(f"=== {lf.name} ===\n{txt[-900:]}")

if __name__ == "__main__":
    app = QApplication(sys.argv); app.setApplicationName("Linux XMX Manager"); app.setDesktopFileName("xmx-manager"); app.setStyleSheet(QSS)
    w = HubWindow(); w.show(); sys.exit(app.exec())
