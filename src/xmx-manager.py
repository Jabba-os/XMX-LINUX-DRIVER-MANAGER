#!/usr/bin/env python3
import sys as _xs; from pathlib import Path as _xp; _xs.path.insert(0, str(_xp(__file__).resolve().parent / "xmx_app"))
from gpu_watcher import AutoGpuWatcher, PRESET_LABELS, apply_named_gpu_preset, get_preset_display_name
from gpu_tuner import load_custom_gpu_presets
from hud_manager import BUILTIN_HUD_PROFILES, HUD_METRIC_TILES, delete_custom_hud_profile, load_custom_hud_profiles, save_custom_hud_profile
import gc
from PyQt6.QtGui import QPixmapCache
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
    QApplication, QMainWindow, QWidget, QVBoxLayout, QGridLayout, QHBoxLayout, QLabel,
    QPushButton, QStackedWidget, QSystemTrayIcon, QMenu, QScrollArea, QFrame, QSlider, QComboBox, QCheckBox, QLineEdit, QTextEdit, QDialog
)

sys.path.insert(0, str(Path.home() / "bin/xmx_app"))
from arc_options import TWEAKS_GROUPS, PREDEFINED_ARGS
from i18n import tr as _tr, tr_text as _trt
from ui_pages import build_gpu_page, build_settings_page, build_sys_page, load_app_settings
from addons_manager import detect_game_optiscaler, inject_optiscaler_to_game, install_lsfg_vk, uninstall_lsfg_vk, install_optiscaler, lsfg_status, optiscaler_status, remove_optiscaler_from_game
from steam_helper import get_game_proton_info, clear_game_shader_cache, get_game_maintenance_info, scan_games, inject_proton, build_launch_string, detect_intel_gpu, get_steam_state_hash, read_intel_telemetry, clear_shader_cache, send_mako_osd
from updater import get_local_ver, fetch_latest, run_install, run_uninstall, find_latest_log, install_optiscaler_to_game, remove_optiscaler_from_game

CFG_FILE = Path.home() / ".config/xmx-manager/games_v8.json"

QSS = """
QMainWindow { background: #090C12; }
QLabel { color: #F1F5F9; font-family: 'Inter', 'Noto Sans', sans-serif; }
QScrollArea { border: none; background: transparent; }
QScrollBar:vertical { background: rgba(255,255,255,0.03); width: 6px; border-radius: 3px; }
QScrollBar::handle:vertical { background: rgba(56,189,248,0.35); border-radius: 3px; min-height: 24px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
QPushButton:focus, QCheckBox:focus, QComboBox:focus, QSlider:focus { outline: none; }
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


from PyQt6.QtWidgets import QLayout
from PyQt6.QtCore import QRect, QSize, QPoint

class FlowLayout(QLayout):
    def __init__(self, parent=None, margin=0, spacing=6):
        super().__init__(parent)
        self.setContentsMargins(margin, margin, margin, margin)
        self._spacing = spacing
        self._items = []
    def addItem(self, item): self._items.append(item)
    def count(self): return len(self._items)
    def itemAt(self, idx): return self._items[idx] if 0 <= idx < len(self._items) else None
    def takeAt(self, idx): return self._items.pop(idx) if 0 <= idx < len(self._items) else None
    def expandingDirections(self): return Qt.Orientation(0)
    def hasHeightForWidth(self): return True
    def heightForWidth(self, w): return self._do_layout(QRect(0, 0, w, 0), True)
    def setGeometry(self, rect): super().setGeometry(rect); self._do_layout(rect, False)
    def sizeHint(self): return self.minimumSize()
    def minimumSize(self):
        sz = QSize()
        for it in self._items: sz = sz.expandedTo(it.minimumSize())
        m = self.contentsMargins()
        return sz + QSize(m.left() + m.right(), m.top() + m.bottom())
    def _do_layout(self, rect, test_only):
        m = self.contentsMargins()
        eff = rect.adjusted(m.left(), m.top(), -m.right(), -m.bottom())
        x, y, line_h = eff.x(), eff.y(), 0
        for it in self._items:
            w_sz = it.sizeHint()
            nxt_x = x + w_sz.width() + self._spacing
            if nxt_x - self._spacing > eff.right() and line_h > 0:
                x = eff.x()
                y = y + line_h + self._spacing
                nxt_x = x + w_sz.width() + self._spacing
                line_h = 0
            if not test_only:
                it.setGeometry(QRect(QPoint(x, y), w_sz))
            x = nxt_x
            line_h = max(line_h, w_sz.height())
        return y + line_h - rect.y() + m.bottom()


from PIL import Image, ImageFilter, ImageEnhance
from PyQt6.QtGui import QImage

class GameBackdropPanel(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("GlassPanel")
        self._bg_pix = None

    def set_game_art(self, img_path):
        if not img_path or not Path(img_path).exists():
            self._bg_pix = None
            self.update()
            return
        try:
            im = Image.open(img_path).convert("RGBA")
            im = im.resize((640, 320), Image.Resampling.BILINEAR)
            im = im.filter(ImageFilter.GaussianBlur(14))
            im = ImageEnhance.Brightness(im).enhance(0.42)
            # Plynne zanikanie alfa ku dolowi
            alpha = Image.new("L", (640, 320), 0)
            for y in range(320):
                a = int(135 * max(0.0, 1.0 - (y / 300.0) ** 1.3))
                for x in range(640):
                    alpha.putpixel((x, y), a)
            im.putalpha(alpha)
            data = im.tobytes("raw", "RGBA")
            qim = QImage(data, 640, 320, QImage.Format.Format_RGBA8888)
            self._bg_pix = QPixmap.fromImage(qim)
        except Exception:
            self._bg_pix = None
        self.update()

    def paintEvent(self, ev):
        super().paintEvent(ev)
        if self._bg_pix:
            pt = QPainter(self)
            pt.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            r = self.rect().adjusted(2, 2, -2, -2)
            scaled = self._bg_pix.scaled(r.width(), int(r.height() * 0.65), Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
            crop = scaled.copy(max(0, (scaled.width() - r.width()) // 2), 0, r.width(), min(scaled.height(), r.height()))
            pt.drawPixmap(r.left(), r.top(), crop)

class HubWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.gpu_watcher = AutoGpuWatcher()
        self.gpu_watch_timer = QTimer(self)
        self.gpu_watch_timer.timeout.connect(self._poll_auto_gpu)
        self.gpu_watch_timer.start(3000)
        self.setWindowTitle("Linux XMX Manager"); self.resize(1280, 820); self.setMinimumSize(1020, 680)
        self.profiles = json.loads(CFG_FILE.read_text()) if CFG_FILE.exists() else {"GLOBAL": {"env": {"XESS": "auto"}, "args": []}}
        self.games, self.sel, self.active_tab, self.last_hash, self._pix_cache = [], "GLOBAL", "UPSCALERS", "", {}
        self.tag, self.url, self.drawer_open = None, None, False
        self.lang = self.profiles.get('_lang', 'pl' if os.environ.get('LANG','').startswith('pl') else 'en')
        self.sig = Signals(); self.sig.log.connect(self._append_log); self.sig.gh.connect(self._on_gh_ready); self.sig.done_install.connect(self._on_install_done)
        self._build_ui(); self._select("GLOBAL")
        threading.Thread(target=self._fetch_gh, args=(False,), daemon=True).start()
        if load_app_settings().get("auto_check_upd", True):
            QTimer.singleShot(6000, lambda: threading.Thread(target=self._startup_update_check, daemon=True).start())
        st0 = load_app_settings(); self.pause_on_min = bool(st0.get("pause_min", True)); self.t_tel = QTimer(self); self.t_tel.timeout.connect(self._upd_tel); self.t_tel.start(int(st0.get("tel_ms", 2000))); self._upd_tel()
        self.t_stm = QTimer(self); self.t_stm.timeout.connect(self._watch_steam); self.t_stm.start(3000); self._watch_steam()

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

        self.top_nav_bar = QHBoxLayout()
        self.top_nav_bar.setSpacing(8)
        self.main_stack = QStackedWidget()
        self.nav_btns = {}
        for idx_n, lbl_n in [
            (0, "Gry i Mody" if self.lang == "pl" else "Games"),
            (1, "Karta GPU & OC" if self.lang == "pl" else "GPU"),
            (2, "System i Diagnostyka" if self.lang == "pl" else "System & Diagnostics"),
            (3, "Ustawienia" if self.lang == "pl" else "Settings"),
        ]:
            nb = QPushButton(lbl_n)
            nb.setMinimumHeight(34)
            nb.setCursor(Qt.CursorShape.PointingHandCursor)
            nb.clicked.connect(lambda _, i=idx_n: self._switch_main_page(i))
            self.nav_btns[idx_n] = nb
            self.top_nav_bar.addWidget(nb)
        self.top_nav_bar.addStretch()
        main.addLayout(self.top_nav_bar)
        main.addWidget(self.main_stack, 1)

        self.games_page = QWidget()
        body = QHBoxLayout(self.games_page); body.setContentsMargins(0, 0, 0, 0); body.setSpacing(16)
        self.main_stack.addWidget(self.games_page)

        self.gpu_page = QWidget()
        self.gpu_lay = QVBoxLayout(self.gpu_page)
        self.gpu_lay.setContentsMargins(6, 6, 6, 6); self.gpu_lay.setSpacing(10)
        self.main_stack.addWidget(self.gpu_page)

        self.sys_page = QWidget()
        self.sys_lay = QVBoxLayout(self.sys_page)
        self.sys_lay.setContentsMargins(6, 6, 6, 6); self.sys_lay.setSpacing(10)
        self.main_stack.addWidget(self.sys_page)

        build_gpu_page(self)
        build_sys_page(self)
        self.set_page = QWidget()
        self.set_lay = QVBoxLayout(self.set_page)
        self.set_lay.setContentsMargins(6, 6, 6, 6); self.set_lay.setSpacing(10)
        self.main_stack.addWidget(self.set_page)
        build_settings_page(self)
        self._switch_main_page(0)

        self.close_to_tray = bool(load_app_settings().get("close_to_tray", True))
        self._setup_tray()

        left = QFrame(); left.setObjectName("GlassPanel"); left.setFixedWidth(295)
        ll = QVBoxLayout(left); ll.setContentsMargins(12, 14, 10, 12); ll.setSpacing(8)
        lh_row = QHBoxLayout(); lh_row.setContentsMargins(0, 0, 0, 0)
        lh = QLabel(_tr(self.lang, "steam_lib")); lh.setStyleSheet("color: #94A3B8; font-size: 10px; font-weight: 800; letter-spacing: 0.8px;")
        btn_ref_g = QPushButton("↻"); btn_ref_g.setFixedSize(26, 24); btn_ref_g.setStyleSheet("QPushButton { background: rgba(255,255,255,16); color: #38BDF8; border: 1px solid rgba(255,255,255,32); border-radius: 7px; padding: 0px; font-size: 14px; font-weight: 800; } QPushButton:hover { background: rgba(56,189,248,45); color: #FFFFFF; }")
        btn_ref_g.setToolTip("Odśwież listę gier Steam" if self.lang == "pl" else "Refresh Steam games list")
        btn_ref_g.setCursor(Qt.CursorShape.PointingHandCursor)
        def _force_ref_games():
            if hasattr(self, "covers"): self.covers.clear()
            self.last_hash = None
            self._watch_steam()
            self._rebuild_games()
            self.sig.log.emit("Odświeżono listę gier Steam." if self.lang == "pl" else "Refreshed Steam games list.")
        btn_ref_g.clicked.connect(_force_ref_games)
        lh_row.addWidget(lh); lh_row.addStretch(); lh_row.addWidget(btn_ref_g)
        ll.addLayout(lh_row)
        sr_row = QHBoxLayout(); sr_row.setSpacing(6)
        self.game_search_in = QLineEdit()
        self.game_search_in.setPlaceholderText("Szukaj gry..." if self.lang == "pl" else "Filter games...")
        self.game_search_in.setClearButtonEnabled(True)
        self.game_cfg_chk = QCheckBox("Aktywne" if self.lang == "pl" else "Configured")
        self.game_cfg_chk.setStyleSheet("color: #CBD5E1; font-size: 11px;")
        self.game_search_in.textChanged.connect(lambda _: self._rebuild_games())
        self.game_cfg_chk.toggled.connect(lambda _: self._rebuild_games())
        sr_row.addWidget(self.game_search_in); sr_row.addWidget(self.game_cfg_chk)
        ll.addLayout(sr_row)
        self.g_scroll = QScrollArea(); self.g_scroll.setWidgetResizable(True)
        self.g_cont = QWidget(); self.g_lay = QVBoxLayout(self.g_cont); self.g_lay.setContentsMargins(0, 0, 4, 0); self.g_lay.setSpacing(5); self.g_lay.addStretch()
        self.g_scroll.setWidget(self.g_cont); ll.addWidget(self.g_scroll); body.addWidget(left)

        self.right_panel = GameBackdropPanel(); right = self.right_panel
        rl = QVBoxLayout(right); rl.setContentsMargins(20, 18, 20, 16); rl.setSpacing(10)
        self.banner_lbl = QLabel("Profil Globalny (Domyślny dla wszystkich gier)"); self.banner_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter); self.banner_lbl.setFixedHeight(115)
        self.banner_lbl.setStyleSheet("background: rgba(10,14,24,190); border: 1px solid rgba(255,255,255,24); border-radius: 14px; color: #94A3B8; font-size: 13px; font-weight: 600;"); self.banner_lbl.hide()

        tr = QHBoxLayout()
        self.lbl_title = QLabel("Profil Globalny"); self.lbl_title.setStyleSheet("font-size: 18px; font-weight: 800;")
        self.btn_play = QPushButton(_tr(self.lang, "play_btn")); self.btn_play.setObjectName("PlayBtn"); self.btn_play.clicked.connect(self._play)
        tr.addWidget(self.lbl_title); tr.addStretch(); tr.addWidget(self.btn_play); rl.addLayout(tr)

        self.cb_ovr = QCheckBox(_tr(self.lang, "override_cb")); self.cb_ovr.setStyleSheet("color: #38BDF8; font-weight: 700; font-size: 12px;")
        self.cb_ovr.toggled.connect(self._on_ovr_toggled); rl.addWidget(self.cb_ovr)

        tabs = FlowLayout(spacing=6); self.tab_btns = {}
        for code, name in [("UPSCALERS", "XeSS"), ("FRAMEGEN", "FrameGen"), ("TWEAKS", "Tweaks"), ("ARGS", "Arguments"), ("HUD", "HUD"), ("GAMESCOPE", "Gamescope")]:
            b = QPushButton(name); b.setObjectName("TabBtn"); b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet("padding: 6px 12px; font-size: 11px;")
            b.clicked.connect(lambda _, c=code: self._switch_tab(c)); tabs.addWidget(b); self.tab_btns[code] = b
        rl.addLayout(tabs)

        self.c_scroll = QScrollArea(); self.c_scroll.setWidgetResizable(True); self.c_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.c_cont = QWidget(); self.c_lay = QVBoxLayout(self.c_cont); self.c_lay.setContentsMargins(0, 2, 6, 4); self.c_lay.setSpacing(7)
        self.c_scroll.setWidget(self.c_cont); rl.addWidget(self.c_scroll, 1)

        bot = QHBoxLayout()
        btn_apply = QPushButton(_tr(self.lang, "btn_apply")); btn_apply.setObjectName("PrimaryBtn"); btn_apply.clicked.connect(self._show_launch_modal)
        bot.addWidget(btn_apply)
        for txt, fn in [(_tr(self.lang, "btn_log"), self._check_log), (_tr(self.lang, "btn_cache"), self._clear_cache)]:
            b = QPushButton(txt); b.setObjectName("GlassBtn"); b.clicked.connect(fn); bot.addWidget(b)
        bot.addStretch(); rl.addLayout(bot); body.addWidget(right, 1)

        dbar = QHBoxLayout()
        self.lbl_stat = QLabel(_tr(self.lang, "ready")); self.lbl_stat.setStyleSheet("color: #94A3B8; font-size: 11px;")
        self.btn_drw = QPushButton(_tr(self.lang, "logs_show")); self.btn_drw.setObjectName("GlassBtn"); self.btn_drw.clicked.connect(self._toggle_drawer)
        dbar.addWidget(self.lbl_stat); dbar.addStretch(); dbar.addWidget(self.btn_drw); main.addLayout(dbar)

        self.log_box = QTextEdit(); self.log_box.setReadOnly(True); self.log_box.setFixedHeight(115); self.log_box.hide()
        self.log_box.setStyleSheet("background: rgba(8,11,18,220); color: #CBD5E1; border: 1px solid rgba(255,255,255,24); border-radius: 12px; font-family: monospace; font-size: 11px; padding: 6px;"); main.addWidget(self.log_box)

    def _refresh_i18n_nav(self):
        pl = (self.lang == "pl")
        if hasattr(self, "nav_btns"):
            names = {
                0: "Gry i Mody" if pl else "Games",
                1: "Karta GPU & OC" if pl else "GPU",
                2: "System i Diagnostyka" if pl else "System & Diagnostics",
                3: "Ustawienia" if pl else "Settings",
            }
            for k, v in names.items():
                if k in self.nav_btns: self.nav_btns[k].setText(v)
        self._select(self.sel)
        if hasattr(self, "gpu_page"): build_gpu_page(self)
        if hasattr(self, "sys_page"): build_sys_page(self)
        if hasattr(self, "set_page"): build_settings_page(self)
        if getattr(self, "tray", None):
            self.tray = None
            self._setup_tray()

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

        self._refresh_i18n_nav()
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
            if not first: self.profiles["_active_game"] = self.sel; inject_proton({**self.profiles, "_active_game": self.sel})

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
        _q_txt = self.game_search_in.text().strip().lower() if hasattr(self, "game_search_in") else ""
        _only_cfg = self.game_cfg_chk.isChecked() if hasattr(self, "game_cfg_chk") else False
        _filt_games = [g for g in self.games if (not _q_txt or _q_txt in g[1].lower()) and (not _only_cfg or g[0] in self.profiles)]
        for aid, name, thumb, _ in [("GLOBAL", _tr(self.lang, "global_prof"), None, None)] + _filt_games:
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
            self.lbl_title.setText("Profil Globalny" if self.lang == "pl" else "Global Profile"); self.btn_play.hide(); self.cb_ovr.hide()
            if hasattr(self, "right_panel"): self.right_panel.set_game_art(None)
        else:
            g = next((x for x in self.games if x[0] == aid), (aid, aid, None, None))
            self.lbl_title.setText(g[1][:34]); self.btn_play.show(); self.cb_ovr.show()
            self.cb_ovr.blockSignals(True); self.cb_ovr.setChecked(aid in self.profiles); self.cb_ovr.blockSignals(False)
            if hasattr(self, "right_panel"): self.right_panel.set_game_art(g[3] if (g[3] and g[3].exists()) else None)
        self._render_tab()

        build_gpu_page(self)
    def _switch_tab(self, tab): self.active_tab = tab; self._select(self.sel)
    def _on_ovr_toggled(self, chk):
        if chk: self.profiles[self.sel] = json.loads(json.dumps(self.profiles.get("GLOBAL", {"env": {}, "args": []})))
        else: self.profiles.pop(self.sel, None)
        self._persist(); self._select(self.sel)

    def _persist(self):
        CFG_FILE.parent.mkdir(parents=True, exist_ok=True); CFG_FILE.write_text(json.dumps(self.profiles, indent=2))
        self.profiles["_active_game"] = self.sel; inject_proton({**self.profiles, "_active_game": self.sel}); self.sig.log.emit(f"Zapisano profil ({self.sel}) -> kliknij 'Zastosuj / Launch Options', aby skopiować dla Steam.")

    def _cur_prof(self):
        if self.sel != "GLOBAL" and self.sel in self.profiles: return self.profiles[self.sel], True
        return self.profiles.get("GLOBAL", {"env": {}, "args": []}), (self.sel == "GLOBAL")

    def _set_env(self, k, val, on):
        if k == "XESS_ASYNC" and str(val) == "1" and on:
            self.sig.log.emit("Uwaga (UE5): XESS_ASYNC=1 może wywołać błąd Wine C++ Runtime w grach z natywnym libxell.dll." if self.lang == "pl" else "Warning (UE5): XESS_ASYNC=1 may cause Wine C++ Runtime crashes in games shipping native libxell.dll.")
        elif k == "LSFG_MULTIPLIER" and on and str(val):
            p_cur = self.profiles.setdefault(self.sel, {"env": {}})
            if p_cur.get("env", {}).get("XESS_FG"):
                p_cur["env"].pop("XESS_FG", None)
        if self.sel != "GLOBAL" and self.sel not in self.profiles: return
        p = self.profiles.setdefault(self.sel, {"env": {}, "args": []})
        if on: p["env"][k] = str(val)
        else: p["env"].pop(k, None)
        self._persist()



    def _setup_tray(self):
        if getattr(self, "tray", None) is not None:
            return
        if not QSystemTrayIcon.isSystemTrayAvailable():
            self.tray = None
            return
        from PyQt6.QtGui import QIcon, QPixmapCache, QPixmap, QPainter, QColor, QAction
        pm = QPixmap(64, 64)
        pm.fill(QColor(0, 0, 0, 0))
        pt = QPainter(pm)
        pt.setRenderHint(QPainter.RenderHint.Antialiasing)
        pt.setBrush(QColor(14, 165, 233))
        pt.setPen(QColor(16, 185, 129))
        pt.drawRoundedRect(4, 4, 56, 56, 14, 14)
        pt.setPen(QColor(4, 16, 30))
        f = pt.font(); f.setBold(True); f.setPointSize(16); pt.setFont(f)
        pt.drawText(pm.rect(), Qt.AlignmentFlag.AlignCenter, "XMX")
        pt.end()
        self.tray = QSystemTrayIcon(QIcon(pm), self)
        self.tray.setToolTip("Linux XMX Manager")
        self.tray_menu = QMenu()
        menu = self.tray_menu
        act_show = QAction("Otworz / Pokaz" if self.lang == "pl" else "Open / Show", self)
        act_eco = QAction("GPU: Cichy / Eco (Silent)" if self.lang == "pl" else "GPU: Silent / Eco", self)
        act_bal = QAction("GPU: Domyslny / Stock" if self.lang == "pl" else "GPU: Balanced / Stock", self)
        act_oc = QAction("GPU: Wydajnosc / OC" if self.lang == "pl" else "GPU: Performance / OC", self)
        act_quit = QAction("Zamknij calkowicie" if self.lang == "pl" else "Quit", self)
        act_show.triggered.connect(self._toggle_tray_win)
        self._tray_acts = {"eco": act_eco, "bal": act_bal, "oc": act_oc}
        act_eco.triggered.connect(lambda: self._tray_gpu_preset("eco"))
        act_bal.triggered.connect(lambda: self._tray_gpu_preset("bal"))
        act_oc.triggered.connect(lambda: self._tray_gpu_preset("oc"))
        act_quit.triggered.connect(QApplication.instance().quit)
        menu.addAction(act_show); menu.addSeparator()
        menu.addAction(act_eco); menu.addAction(act_bal); menu.addAction(act_oc)
        menu.addSeparator(); menu.addAction(act_quit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(lambda reason: self._toggle_tray_win() if reason in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick) else None)
        self.tray.show()


    def _enter_tray_sleep(self):
        if hasattr(self, "t_tel") and self.t_tel.isActive():
            self.t_tel.stop()
        if hasattr(self, "t_stm") and self.t_stm.isActive():
            self.t_stm.setInterval(15000)
        if hasattr(self, "covers"):
            self.covers.clear()
        QPixmapCache.clear()
        gc.collect()

    def _wake_from_tray(self):
        st = load_app_settings()
        if hasattr(self, "t_tel"):
            self.t_tel.start(int(st.get("tel_ms", 2000)))
            self._upd_tel()
        if hasattr(self, "t_stm"):
            self.t_stm.setInterval(3000)
        self._rebuild_games()



    def _startup_update_check(self):
        try:
            import urllib.request
            alerts = []
            # 1. Sprawdz najnowsza wersje customowego sterownika xess-xmx-linux (HHHHanasak1)
            req1 = urllib.request.Request("https://https://github.com/repos/HHHHanasak1/xess-xmx-linux/releases/latest", headers={"User-Agent": "Linux-XMX-Manager"})
            with urllib.request.urlopen(req1, timeout=12) as r1:
                latest_drv = json.loads(r1.read().decode()).get("tag_name", "")
            ver_f = Path.home() / ".local/share/xmx-manager/xmx_version.txt"
            cur_drv = ver_f.read_text().strip() if ver_f.exists() else ""
            if not cur_drv:
                src_dirs = sorted((Path.home() / ".local/share/xess-xmx-src").glob("xess-xmx-linux-*"))
                if src_dirs:
                    cur_drv = src_dirs[-1].name.replace("xess-xmx-linux-", "v")
            if latest_drv and cur_drv and latest_drv.lstrip("v") != cur_drv.lstrip("v"):
                alerts.append(f"Sterownik XMX: {latest_drv} (masz: {cur_drv})" if self.lang == "pl" else f"XMX Driver: {latest_drv} (installed: {cur_drv})")

            # 2. Sprawdz najnowsza wersje samej aplikacji Linux XMX Manager
            req2 = urllib.request.Request("https://https://github.com/repos/Jabba-os/XMX-LINUX-DRIVER-MANAGER/releases/latest", headers={"User-Agent": "Linux-XMX-Manager"})
            with urllib.request.urlopen(req2, timeout=12) as r2:
                latest_app = json.loads(r2.read().decode()).get("tag_name", "")
            cur_app = "v0.2.5-alpha"
            if latest_app and latest_app not in (cur_app, "v0.2.5-alpha"):
                alerts.append(f"Aplikacja: {latest_app} (masz: {cur_app})" if self.lang == "pl" else f"App: {latest_app} (installed: {cur_app})")

            if alerts:
                msg = ("Dostepne aktualizacje — " if self.lang == "pl" else "Updates available — ") + " | ".join(alerts)
                self.sig.log.emit(msg)
                if getattr(self, "tray", None):
                    QTimer.singleShot(0, lambda m=msg: self.tray.showMessage("Linux XMX Manager — Update", m, QSystemTrayIcon.MessageIcon.Information, 7000))
        except Exception:
            pass

    def _reset_current_game_profile(self):
        old_name = "GLOBAL" if self.sel == "GLOBAL" else self.profiles.get(self.sel, {}).get("name", self.sel)
        self.profiles[self.sel] = {"env": {}} if self.sel == "GLOBAL" else {"name": old_name, "env": {}}
        self.profiles["_active_game"] = self.sel
        (Path.home() / ".config/xmx-manager/games_v8.json").write_text(json.dumps(self.profiles, indent=2))
        inject_proton({**self.profiles, "_active_game": self.sel})
        self.sig.log.emit(f"Zresetowano profil gry: {old_name}" if self.lang == "pl" else f"Reset game profile: {old_name}")
        self._render_tab()

    def _poll_auto_gpu(self):
        try:
            res = self.gpu_watcher.tick(self.profiles)
            if not res: return
            li = 0 if self.lang == "pl" else 1
            pt = get_preset_display_name(res["preset"], self.lang)
            note = f"Auto-GPU: {res['name']} -> {pt}" if res["event"] == "activated" else (f"Auto-GPU: {res['prev_name']} zamknięte -> {pt}" if self.lang == "pl" else f"Auto-GPU: {res['prev_name']} exited -> {pt}")
            self.sig.log.emit(note)
            if getattr(self, "auto_gpu_status_lbl", None): self.auto_gpu_status_lbl.setText(note)
            if getattr(self, "tray", None):
                self.tray.setToolTip(f"Linux XMX Manager — {note}")
                if load_app_settings().get("auto_gpu_notify", True): self.tray.showMessage("Linux XMX Manager — Auto-GPU", note, QSystemTrayIcon.MessageIcon.Information, 3000)
        except Exception: pass

    def _update_tray_checkmarks(self, active_mode):
        base_lbls = {
            "eco": ("GPU: Oszczędzanie / Eco" if self.lang == "pl" else "GPU: Silent / Eco"),
            "bal": ("GPU: Domyślny / Stock" if self.lang == "pl" else "GPU: Balanced / Stock"),
            "oc": ("GPU: Wydajność / OC" if self.lang == "pl" else "GPU: Performance / OC"),
        }
        for k, act in getattr(self, "_tray_acts", {}).items():
            act.setText(("✓ " if k == active_mode else "") + base_lbls[k])

    def _tray_gpu_preset(self, mode):
        self._update_tray_checkmarks(mode)
        QTimer.singleShot(400, lambda: build_gpu_page(self))
        from gpu_tuner import get_gpu_specs, apply_gpu_tuning, GPU_CFG
        sp = get_gpu_specs()
        if not sp.get("found"):
            return
        rp0, rpe, pmax, pcur = sp["rp0_freq"], sp["rpe_freq"], sp["power_max_w"], sp["power_w"]
        saved = json.loads(GPU_CFG.read_text()) if GPU_CFG.exists() else {}
        boot = bool(saved.get("persist_boot", False))
        if mode == "eco":
            ok, msg = apply_gpu_tuning(max(60, int(pcur * 0.75)), max(200, rpe), max(1000, int(rp0 * 0.8)), "power_saving", boot)
        elif mode == "oc":
            ok, msg = apply_gpu_tuning(pmax, max(800, int(rp0 * 0.65)), rp0, "base", boot)
        else:
            ok, msg = apply_gpu_tuning(pcur, max(200, rpe + 100), rp0, "base", boot)
        self.sig.log.emit(msg)
        if getattr(self, "tray", None):
            self.tray.showMessage("Linux XMX Manager", msg, QSystemTrayIcon.MessageIcon.Information, 2500)

    def _toggle_tray_win(self):
        if self.isVisible() and not self.isMinimized():
            self.hide()
            self._enter_tray_sleep()
        else:
            self.showNormal()
            self.activateWindow()
            self._wake_from_tray()

    def closeEvent(self, ev):
        if not load_app_settings().get("close_to_tray", True):
            try:
                if getattr(self, "timer", None): self.timer.stop()
                if getattr(self, "tray", None): self.tray.hide()
            except Exception:
                pass
            event.accept()
            QApplication.quit()
            return
        if getattr(self, "close_to_tray", True) and getattr(self, "tray", None):
            ev.ignore()
            self.hide()
            self._enter_tray_sleep()
        else:
            ev.accept()

    def _switch_main_page(self, idx):
        self.main_stack.setCurrentIndex(idx)
        for i, b in self.nav_btns.items():
            if i == idx:
                b.setStyleSheet("background: qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 rgba(14,165,233,220),stop:1 rgba(16,185,129,210)); color: #04101E; font-weight: 800; border-radius: 10px; padding: 6px 18px; border: 1px solid rgba(255,255,255,140);")
            else:
                b.setStyleSheet("background: rgba(15,23,42,180); color: #CBD5E1; font-weight: 700; border-radius: 10px; padding: 6px 18px; border: 1px solid rgba(148,163,184,55);")
        if idx == 1: build_gpu_page(self)
        elif idx == 2: build_sys_page(self)
        elif idx == 3: build_settings_page(self)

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
        d.setStyleSheet("font-size: 10px; color: #94A3B8;"); d.setWordWrap(True)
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
        elif self.active_tab == "FRAMEGEN":
            ok_o, ver_o = optiscaler_status()
            in_game, g_folder, g_proxy = detect_game_optiscaler(self.sel)
            oc = QFrame(); oc.setObjectName("GlassTile")
            ov = QVBoxLayout(oc); ov.setContentsMargins(14, 10, 14, 10); ov.setSpacing(8)
            if in_game:
                status_txt = f"OptiScaler w tej grze: ZAINSTALOWANY ({g_proxy})" if self.lang == "pl" else f"OptiScaler in this game: INSTALLED ({g_proxy})"
                col_s = "#34D399"
            elif self.sel != "GLOBAL":
                status_txt = f"OptiScaler w tej grze: Brak  |  Paczka lokalna: {ver_o}" if self.lang == "pl" else f"OptiScaler in this game: Not installed  |  Cache: {ver_o}"
                col_s = "#FBBF24"
            else:
                status_txt = f"OptiScaler — Magazyn lokalny: {ver_o}" if self.lang == "pl" else f"OptiScaler — Local cache: {ver_o}"
                col_s = "#34D399" if ok_o else "#FBBF24"
            olbl = QLabel(status_txt)
            olbl.setWordWrap(True)
            olbl.setStyleSheet(f"font-weight: 700; font-size: 12px; color: {col_s};")
            ov.addWidget(olbl)

            ohl = QHBoxLayout(); ohl.setSpacing(8)
            cb_och = QComboBox()
            cb_och.addItem("Bleeding Edge (Nightly)", "nightly")
            cb_och.addItem("Stable (Release)", "stable")
            ohl.addWidget(cb_och)

            if in_game:
                bo_rm = QPushButton("Usuń OptiScaler z gry" if self.lang == "pl" else "Remove from Game")
                bo_rm.setObjectName("GlassBtn"); bo_rm.setMinimumHeight(28)
                bo_rm.clicked.connect(lambda: (lambda ok, m: (self.sig.log.emit(m), self._render_tab()))(*remove_optiscaler_from_game(self.sel)))
                ohl.addWidget(bo_rm)
            elif self.sel != "GLOBAL" and ok_o:
                bo_inj = QPushButton("Wstrzyknij do gry (dxgi.dll)" if self.lang == "pl" else "Inject into Game (dxgi.dll)")
                bo_inj.setObjectName("PrimaryBtn"); bo_inj.setMinimumHeight(28)
                bo_inj.clicked.connect(lambda: (lambda ok, m: (self.sig.log.emit(m), self._render_tab()))(*inject_optiscaler_to_game(self.sel, "dxgi.dll")))
                ohl.addWidget(bo_inj)

            bo_dl = QPushButton(("Aktualizuj z GitHub" if ok_o else "Pobierz z GitHub") if self.lang == "pl" else ("Update from GitHub" if ok_o else "Download from GitHub"))
            bo_dl.setObjectName("GlassBtn" if (self.sel != "GLOBAL" and ok_o and not in_game) else "PrimaryBtn"); bo_dl.setMinimumHeight(28)
            def _dl_opti_ch():
                bo_dl.setEnabled(False)
                ch = cb_och.currentData() or "nightly"
                def _wo():
                    ok, msg = install_optiscaler(self.sig.log.emit, channel=ch)
                    self.sig.log.emit(msg)
                    QTimer.singleShot(0, self._render_tab)
                threading.Thread(target=_wo, daemon=True).start()
            bo_dl.clicked.connect(_dl_opti_ch)
            ohl.addWidget(bo_dl)
            ohl.addStretch()
            ov.addLayout(ohl)
            self.c_lay.addWidget(oc)
            self._add_tile("WINEDLLOVERRIDES", "dxgi=n,b", "OptiScaler Proxy (dxgi.dll)", "Forces Proton to load injected OptiScaler proxy DLL" if self.lang != "pl" else "Wymusza ładowanie OptiScalera w Protonie", env, en)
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
            ok_l, ver_l = lsfg_status()
            lc = QFrame(); lc.setObjectName("GlassTile")
            lhl = QHBoxLayout(lc); lhl.setContentsMargins(14, 10, 14, 10); lhl.setSpacing(8)
            llbl = QLabel(f"LSFG-VK (PancakeTAS): {ver_l}")
            llbl.setStyleSheet(f"font-weight: 700; font-size: 12px; color: {'#34D399' if ok_l else '#FBBF24'};")
            _lsfg_inst = any(w in str(ver_l).lower() for w in ("installed", "zainstalowano", "2.", "3."))
            bl_dl = QPushButton(("Przeinstaluj / Aktualizuj LSFG-VK" if _lsfg_inst else "Pobierz / Zainstaluj LSFG-VK") if self.lang == "pl" else ("Reinstall / Update LSFG-VK" if _lsfg_inst else "Download / Install LSFG-VK"))
            bl_dl.setObjectName("PrimaryBtn"); bl_dl.setMinimumHeight(30)
            def _dl_lsfg():
                bl_dl.setEnabled(False)
                def _w():
                    ok, msg = install_lsfg_vk(self.sig.log.emit)
                    self.sig.log.emit(msg)
                    QTimer.singleShot(0, self._render_tab)
                threading.Thread(target=_w, daemon=True).start()
            bl_dl.clicked.connect(_dl_lsfg)
            lhl.addWidget(llbl); lhl.addStretch(); lhl.addWidget(bl_dl)
            if _lsfg_inst:
                bl_un = QPushButton("Odinstaluj LSFG-VK" if self.lang == "pl" else "Uninstall LSFG-VK")
                bl_un.setObjectName("GlassBtn")
                def _un_lsfg():
                    bl_un.setEnabled(False)
                    def _wu():
                        ok, msg = uninstall_lsfg_vk(self.sig.log.emit)
                        self.sig.log.emit(msg)
                        QTimer.singleShot(0, self._render_tab)
                    threading.Thread(target=_wu, daemon=True).start()
                bl_un.clicked.connect(_un_lsfg)
                lhl.addWidget(bl_un)
            self.c_lay.addWidget(lc)
            mc_mod = QFrame(); mc_mod.setObjectName("GlassTile")
            mhl = QHBoxLayout(mc_mod); mhl.setContentsMargins(14, 10, 14, 10); mhl.setSpacing(10)
            lbl_m = QLabel("Wersja modelu LSFG-VK:" if self.lang == "pl" else "LSFG-VK Model Version:")
            lbl_m.setStyleSheet("color: #E2E8F0; font-weight: 700; font-size: 12px;")
            cb_m = QComboBox(); cb_m.addItems(["4.0 (Latest / Best Quality)", "3.1 (Legacy / Fast)"])
            cur_m = str(env.get("LSFG_MODEL", "4.0"))
            cb_m.setCurrentIndex(1 if cur_m.startswith("3") else 0)
            cb_m.setEnabled(en)
            cb_m.currentTextChanged.connect(lambda val: self._set_env("LSFG_MODEL", val.split()[0], True))
            mhl.addWidget(lbl_m); mhl.addWidget(cb_m); mhl.addStretch()
            self.c_lay.addWidget(mc_mod)


            self._add_tile("ENABLE_LSFG","1","Aktywuj LSFG-VK (Lossless Scaling)","Interpolacja klatek dla każdej gry Vulkan/DXVK/VKD3D",env,en)
            sl = QFrame(); sl.setObjectName("GlassTile"); sll = QVBoxLayout(sl); sll.setContentsMargins(14, 10, 14, 10)
            lm = QLabel(f"{_tr(self.lang, 'lsfg_mult')}: {env.get('LSFG_MULTIPLIER', 2)}x FPS"); sll.addWidget(lm)
            sm = QSlider(Qt.Orientation.Horizontal); sm.setRange(2, 4); sm.setValue(int(env.get("LSFG_MULTIPLIER", 2)))
            sm.valueChanged.connect(lambda x: (lm.setText(f"{_tr(self.lang, 'lsfg_mult')}: {x}x FPS"), self._set_env("LSFG_MULTIPLIER", x, True), self._set_env("XESS_FG", "", True), self.sig.log.emit("Wyłączono XeSS FG (konflikt z LSFG-VK)." if self.lang == "pl" else "Disabled XeSS FG (conflicts with LSFG-VK)."))); sll.addWidget(sm); self.c_lay.addWidget(sl)
            for k, v, t, d in [("LSFG_PERF_MODE","1","Performance Mode","Lżejszy model przepływu optycznego"),("LSFG_HDR","1","HDR Support","Poprawne mapowanie kolorów w HDR")]:
                self._add_tile(k, v, t, d, env, en)
        elif self.active_tab == "TWEAKS":
            ag_card = QFrame(); ag_card.setObjectName("GlassTile")
            ag_v = QVBoxLayout(ag_card); ag_v.setContentsMargins(14, 10, 14, 10); ag_v.setSpacing(6)
            ag_top = QHBoxLayout()
            ag_lbl = QLabel("Profil Auto-GPU dla gry (taktowanie po uruchomieniu .exe):" if self.lang == "pl" else "Per-Game Auto-GPU Profile (auto-applies on game .exe launch):")
            ag_lbl.setStyleSheet("color: #E2E8F0; font-weight: 700; font-size: 12px;")
            ag_cb = QComboBox(); ag_cb.setMinimumWidth(210)
            li = 0 if self.lang == "pl" else 1
            modes = ["", "eco", "bal", "oc"] + [f"custom:{k}" for k in sorted(load_custom_gpu_presets().keys())]
            for mc_code in modes: ag_cb.addItem(get_preset_display_name(mc_code, self.lang), mc_code)
            cur_gp = str(self.profiles.get(self.sel, {}).get("gpu_preset", "") or "")
            ag_cb.setCurrentIndex(modes.index(cur_gp) if cur_gp in modes else 0)
            def _on_gp_change(idx_c):
                vm = ag_cb.itemData(idx_c)
                po = self.profiles.setdefault(self.sel, {"env": {}})
                if vm: po["gpu_preset"] = vm
                else: po.pop("gpu_preset", None)
                (Path.home() / ".config/xmx-manager/games_v8.json").write_text(json.dumps(self.profiles, indent=2))
                self.sig.log.emit(f"Auto-GPU [{self.sel}]: {get_preset_display_name(vm, self.lang)}")
            ag_cb.currentIndexChanged.connect(_on_gp_change)
            ag_top.addWidget(ag_lbl); ag_top.addStretch(); ag_top.addWidget(ag_cb)
            ag_v.addLayout(ag_top)
            st_txt = f"Auto-GPU: {self.gpu_watcher.active_game_name} -> {get_preset_display_name(self.gpu_watcher.active_preset, self.lang)}" if getattr(self, "gpu_watcher", None) and self.gpu_watcher.active_appid else ("Auto-GPU: Oczekiwanie na grę (Standby)" if self.lang == "pl" else "Auto-GPU: Standby (watching game processes)")
            self.auto_gpu_status_lbl = QLabel(st_txt)
            self.auto_gpu_status_lbl.setStyleSheet("color: #10B981; font-size: 11px; font-weight: 600;")
            ag_bot = QHBoxLayout()
            ag_bot.addWidget(self.auto_gpu_status_lbl); ag_bot.addStretch()
            self.reset_profile_btn = QPushButton(("Resetuj profil GLOBAL" if self.sel == "GLOBAL" else "Resetuj profil gry") if self.lang == "pl" else ("Reset GLOBAL Profile" if self.sel == "GLOBAL" else "Reset Game Profile"))
            self.reset_profile_btn.setObjectName("GlassBtn"); self.reset_profile_btn.setMinimumHeight(28)
            self.reset_profile_btn.clicked.connect(self._reset_current_game_profile)
            ag_bot.addWidget(self.reset_profile_btn)
            ag_v.addLayout(ag_bot)
            ag_cl = QHBoxLayout()
            cl_lbl = QLabel("Skopiuj ustawienia z profilu:" if self.lang == "pl" else "Clone Settings From Profile:")
            cl_lbl.setStyleSheet("color: #94A3B8; font-size: 12px;")
            cl_cb = QComboBox(); cl_cb.setMinimumWidth(210)
            _gnames = {aid: nm for aid, nm, _, _ in getattr(self, "games", [])}
            for pk, pv in self.profiles.items():
                if pk.startswith("_") or pk == self.sel or not isinstance(pv, dict):
                    continue
                pname = ("GLOBAL (Domyślny)" if self.lang == "pl" else "GLOBAL (Default)") if pk == "GLOBAL" else str(_gnames.get(pk) or pv.get("name") or pk)
                cl_cb.addItem(pname, pk)
            b_cl = QPushButton("Klonuj" if self.lang == "pl" else "Clone")
            b_cl.setObjectName("GlassBtn"); b_cl.setMinimumHeight(26)
            b_cl.setEnabled(cl_cb.count() > 0)
            def _do_clone():
                import copy as _cp
                src_k = cl_cb.currentData()
                src_obj = self.profiles.get(src_k) if src_k else None
                if isinstance(src_obj, dict):
                    dst_obj = self.profiles.setdefault(self.sel, {"env": {}})
                    dst_obj["env"] = _cp.deepcopy(src_obj.get("env", {}))
                    if "args" in src_obj: dst_obj["args"] = list(src_obj["args"])
                    else: dst_obj.pop("args", None)
                    if "gpu_preset" in src_obj: dst_obj["gpu_preset"] = src_obj["gpu_preset"]
                    else: dst_obj.pop("gpu_preset", None)
                    (Path.home() / ".config/xmx-manager/games_v8.json").write_text(json.dumps(self.profiles, indent=2))
                    inject_proton({**self.profiles, "_active_game": self.sel})
                    self.sig.log.emit(f"Sklonowano ustawienia z {cl_cb.currentText()}" if self.lang == "pl" else f"Cloned settings from {cl_cb.currentText()}")
                    self._render_tab()
            b_cl.clicked.connect(_do_clone)
            ag_cl.addWidget(cl_lbl); ag_cl.addStretch(); ag_cl.addWidget(cl_cb); ag_cl.addWidget(b_cl)
            ag_v.addLayout(ag_cl)
            ag_sc = QHBoxLayout()
            sc_lbl = QLabel("Szybkie scenariusze 1-klik:" if self.lang == "pl" else "One-Click Scenario Presets:")
            sc_lbl.setStyleSheet("color: #94A3B8; font-size: 12px;")
            def _apply_scenario(sc_key):
                po = self.profiles.setdefault(self.sel, {"env": {}})
                pe = po.setdefault("env", {})
                if sc_key == "comp":
                    pe.update({"XESS": "auto", "XESS_LL": "1"})
                    pe.pop("XESS_FG", None)
                    po["gpu_preset"] = "oc"; po["scenario"] = "comp"
                    t_msg = "Competitive / Max FPS (XeLL + OC)"
                elif sc_key == "fg":
                    pe.update({"XESS": "auto", "XESS_FG": "3", "XESS_LL": "1"})
                    po["gpu_preset"] = "bal"; po["scenario"] = "fg"
                    t_msg = "Ultra Quality + XeFG 3x"
                else:
                    pe.update({"XESS": "auto", "GS_ENABLE": "1", "GS_HZ": "60"})
                    po["gpu_preset"] = "eco"; po["scenario"] = "eco"
                    t_msg = "Quiet / Eco 60 FPS"
                (Path.home() / ".config/xmx-manager/games_v8.json").write_text(json.dumps(self.profiles, indent=2))
                inject_proton({**self.profiles, "_active_game": self.sel})
                self.sig.log.emit(f"Zastosowano scenariusz: {t_msg}" if self.lang == "pl" else f"Applied scenario: {t_msg}")
                self._render_tab()

            ag_sc.addWidget(sc_lbl); ag_sc.addStretch()
            for sk, sl_pl, sl_en in [
                ("comp", "Max FPS / Competitive", "Max FPS / Competitive"),
                ("fg", "Ultra + XeFG 3x", "Ultra + XeFG 3x"),
                ("eco", "Cichy / Eco 60Hz", "Quiet / Eco 60Hz"),
            ]:
                bs = QPushButton(sl_pl if self.lang == "pl" else sl_en)
                bs.setObjectName("TabBtn"); bs.setMinimumHeight(26); bs.setCursor(Qt.CursorShape.PointingHandCursor); bs.setProperty("active", "true" if self.profiles.get(self.sel, {}).get("scenario") == sk else "false")
                bs.clicked.connect(lambda _, k=sk: _apply_scenario(k))
                ag_sc.addWidget(bs)
            ag_v.addLayout(ag_sc)
            self.c_lay.addWidget(ag_card)
            if self.sel != "GLOBAL":
                mi = get_game_maintenance_info(self.sel)
                if mi.get("found"):
                    mc = QFrame(); mc.setObjectName("GlassTile")
                    mhl = QHBoxLayout(mc); mhl.setContentsMargins(14, 10, 14, 10); mhl.setSpacing(10)
                    mi['proton_ver'] = get_game_proton_info(self.sel); mlbl = QLabel(f"Proton: {mi['proton_ver']}   |   Shader Cache: {mi['shader_mb']} MB")
                    mlbl.setStyleSheet("color: #38BDF8; font-weight: 700; font-size: 12px;")
                    bm_clr = QPushButton("Wyczysc shadery gry" if self.lang == "pl" else "Clear Shader Cache")
                    bm_clr.setObjectName("GlassBtn"); bm_clr.setMinimumHeight(28)
                    def _do_clr():
                        ok, msg = clear_game_shader_cache(self.sel)
                        self.sig.log.emit(msg)
                        self._render_tab()
                    bm_clr.clicked.connect(_do_clr)
                    mhl.addWidget(mlbl); mhl.addStretch(); mhl.addWidget(bm_clr)
                    self.c_lay.addWidget(mc)
                if False:
                    self.c_lay.addWidget(mc)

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
            cmd_card = QFrame(); cmd_card.setObjectName("GlassTile")
            cv = QVBoxLayout(cmd_card); cv.setContentsMargins(14, 10, 14, 10); cv.setSpacing(6)
            ch = QHBoxLayout()
            clbl = QLabel("Podgląd wygenerowanej komendy startowej na żywo:" if self.lang == "pl" else "Live Generated Launch Command Preview:")
            clbl.setStyleSheet("color: #38BDF8; font-weight: 700; font-size: 12px;")
            b_cpc = QPushButton("Kopiuj" if self.lang == "pl" else "Copy")
            b_cpc.setObjectName("GlassBtn"); b_cpc.setMinimumHeight(26)
            ch.addWidget(clbl); ch.addStretch(); ch.addWidget(b_cpc)
            cv.addLayout(ch)
            cmd_box = QLineEdit()
            cmd_box.setReadOnly(True)
            cmd_box.setText(build_launch_string(self.sel, self.profiles))
            cmd_box.setStyleSheet("font-family: monospace; font-size: 11px; color: #A7F3D0;")
            b_cpc.clicked.connect(lambda: (QApplication.clipboard().setText(cmd_box.text()), self.sig.log.emit("Skopiowano komendę startową!" if self.lang == "pl" else "Copied launch command!")))
            cv.addWidget(cmd_box)
            self.c_lay.addWidget(cmd_card)
        elif self.active_tab == "HUD":
            pl = self.lang == "pl"
            hc = QFrame(); hc.setObjectName("GlassTile")
            hv = QVBoxLayout(hc); hv.setContentsMargins(14, 10, 14, 10); hv.setSpacing(8)
            r1 = QHBoxLayout()
            lbl_p = QLabel("Profil nakładki MangoHud:" if pl else "MangoHud Overlay Profile:")
            lbl_p.setStyleSheet("color: #E2E8F0; font-weight: 700; font-size: 12px;")
            cb_hp = QComboBox(); cb_hp.setMinimumWidth(260)
            for pk, pinfo in BUILTIN_HUD_PROFILES.items():
                cb_hp.addItem(pinfo["label_pl" if pl else "label_en"], f"builtin:{pk}")
            for ck in sorted(load_custom_hud_profiles().keys()):
                cb_hp.addItem(f"Custom: {ck}", f"custom:{ck}")
            b_hp_load = QPushButton("Zastosuj profil" if pl else "Apply Profile"); b_hp_load.setObjectName("PrimaryBtn"); b_hp_load.setMinimumHeight(28)
            def _apply_hud_prof():
                sel_p = cb_hp.currentData() or ""
                pdata = BUILTIN_HUD_PROFILES[sel_p[8:]]["env"] if sel_p.startswith("builtin:") else load_custom_hud_profiles().get(sel_p[7:], {})
                if isinstance(pdata, dict):
                    po = self.profiles.setdefault(self.sel, {"env": {}})
                    pe = po.setdefault("env", {})
                    for ek, ev in pdata.items():
                        if ev != "": pe[ek] = str(ev)
                        else: pe.pop(ek, None)
                    (Path.home() / ".config/xmx-manager/games_v8.json").write_text(json.dumps(self.profiles, indent=2))
                    inject_proton({**self.profiles, "_active_game": self.sel})
                    self.sig.log.emit(f"Zastosowano profil HUD: {cb_hp.currentText()}" if pl else f"Applied HUD Profile: {cb_hp.currentText()}")
                    self._render_tab()
            b_hp_load.clicked.connect(_apply_hud_prof)
            r1.addWidget(lbl_p); r1.addStretch(); r1.addWidget(cb_hp); r1.addWidget(b_hp_load)
            hv.addLayout(r1)

            r2 = QHBoxLayout()
            in_hp = QLineEdit(); in_hp.setPlaceholderText("Nazwa własnego profilu HUD (np. Moje Benchmarki)..." if pl else "Custom HUD profile name (e.g. My Benchmarks)...")
            b_hp_save = QPushButton("Zapisz jako własny" if pl else "Save Custom"); b_hp_save.setObjectName("GlassBtn"); b_hp_save.setMinimumHeight(28)
            b_hp_del = QPushButton("Usuń" if pl else "Delete"); b_hp_del.setObjectName("GlassBtn"); b_hp_del.setMinimumHeight(28)
            def _save_hud_prof():
                ok, msg = save_custom_hud_profile(in_hp.text(), env)
                self.sig.log.emit(msg)
                if ok: self._render_tab()
            def _del_hud_prof():
                sel_p = cb_hp.currentData() or ""
                if sel_p.startswith("custom:"):
                    ok, msg = delete_custom_hud_profile(sel_p[7:])
                    self.sig.log.emit(msg)
                    if ok: self._render_tab()
            b_hp_save.clicked.connect(_save_hud_prof); b_hp_del.clicked.connect(_del_hud_prof)
            r2.addWidget(in_hp); r2.addWidget(b_hp_save); r2.addWidget(b_hp_del)
            hv.addLayout(r2)

            r3 = QHBoxLayout()
            lbl_pos = QLabel("Pozycja na ekranie:" if pl else "Screen Position:")
            lbl_pos.setStyleSheet("color: #94A3B8; font-size: 12px;")
            cb_pos = QComboBox()
            positions = ["top-left", "top-right", "top-center", "bottom-left", "bottom-right"]
            cb_pos.addItems(positions)
            cur_pos = str(env.get("MH_POS", "top-left"))
            cb_pos.setCurrentIndex(positions.index(cur_pos) if cur_pos in positions else 0)
            cb_pos.currentTextChanged.connect(lambda v: self._set_env("MH_POS", v, False))
            lbl_fnt = QLabel("Czcionka (px):" if pl else "Font Size (px):")
            lbl_fnt.setStyleSheet("color: #94A3B8; font-size: 12px;")
            cb_fnt = QComboBox()
            fonts = ["16", "18", "20", "22", "24", "28"]
            cb_fnt.addItems(fonts)
            cur_fnt = str(env.get("MH_FONT", "20"))
            cb_fnt.setCurrentIndex(fonts.index(cur_fnt) if cur_fnt in fonts else 2)
            cb_fnt.currentTextChanged.connect(lambda v: self._set_env("MH_FONT", v, False))
            r3.addWidget(lbl_pos); r3.addWidget(cb_pos); r3.addSpacing(16); r3.addWidget(lbl_fnt); r3.addWidget(cb_fnt); r3.addStretch()
            hv.addLayout(r3)
            self.c_lay.addWidget(hc)

            eff_env = dict(env)
            eff_env.setdefault("MH_FPS", "1")
            eff_env.setdefault("MH_FRAMETIME", "1")
            if eff_env.get("MH_FULL") == "1":
                for fk in ("MH_GPU_CORE", "MH_GPU_TEMP_PWR", "MH_VRAM", "MH_CPU", "MH_RAM"):
                    eff_env.setdefault(fk, "1")
            mc_card = QFrame(); mc_card.setObjectName("GlassTile")
            mv = QVBoxLayout(mc_card); mv.setContentsMargins(14, 10, 14, 10); mv.setSpacing(6)
            m_hdr = QLabel("Widoczne elementy w MangoHud (zaznacz, co ma być wyświetlane):" if pl else "Visible MangoHud Metrics (check what you want to see on screen):")
            m_hdr.setStyleSheet("color: #E2E8F0; font-weight: 700; font-size: 12px;")
            mv.addWidget(m_hdr)
            grid = QGridLayout(); grid.setHorizontalSpacing(18); grid.setVerticalSpacing(6)
            for idx_t, (k, v, t_pl, t_en, d_pl, d_en) in enumerate(HUD_METRIC_TILES):
                cb = QCheckBox(t_pl if pl else t_en)
                cb.setToolTip(d_pl if pl else d_en)
                cb.setChecked(str(eff_env.get(k, "")) == v)
                cb.setEnabled(en)
                cb.setStyleSheet("color: #CBD5E1; font-size: 12px;")
                cb.toggled.connect(lambda on, key=k, val=v: self._set_env(key, val if on else "", False))
                grid.addWidget(cb, idx_t // 2, idx_t % 2)
            mv.addLayout(grid)
            self.c_lay.addWidget(mc_card)
        elif self.active_tab == "GAMESCOPE":
            import shutil
            pl = (self.lang == "pl")
            has_gs = shutil.which("gamescope") is not None
            st_card = QFrame(); st_card.setObjectName("GlassTile")
            shl = QHBoxLayout(st_card); shl.setContentsMargins(14, 10, 14, 10)
            slbl = QLabel(("Status Gamescope: Zainstalowany w systemie" if pl else "Gamescope Status: Installed") if has_gs else ("Status Gamescope: Nie wykryto (zainstaluj pakiet gamescope)" if pl else "Gamescope Status: Not found (install gamescope package)"))
            slbl.setStyleSheet(f"font-weight: 700; font-size: 12px; color: {'#34D399' if has_gs else '#FBBF24'};")
            shl.addWidget(slbl); shl.addStretch(); self.c_lay.addWidget(st_card)

            rc = QFrame(); rc.setObjectName("GlassTile")
            rv = QVBoxLayout(rc); rv.setContentsMargins(14, 12, 14, 12); rv.setSpacing(10)
            r1 = QHBoxLayout(); r1.setSpacing(8)
            cb_res = QComboBox(); cb_res.addItems(["native", "1080p", "1440p", "4k"]); cb_res.setCurrentText(str(env.get("GS_RES", "native"))); cb_res.setEnabled(en)
            cb_res.currentTextChanged.connect(lambda v: self._set_env("GS_RES", v, v != "native"))
            cb_in = QComboBox(); cb_in.addItems(["auto", "720p", "900p", "1080p", "1440p"]); cb_in.setCurrentText(str(env.get("GS_IN_RES", "auto"))); cb_in.setEnabled(en)
            cb_in.currentTextChanged.connect(lambda v: self._set_env("GS_IN_RES", v, v != "auto"))
            cb_hz = QComboBox(); cb_hz.addItems(["0 (Unlimited)", "60", "120", "144", "165", "240"]); cur_hz = str(env.get("GS_HZ", "0"))
            cb_hz.setCurrentIndex(0 if cur_hz == "0" else (["0", "60", "120", "144", "165", "240"].index(cur_hz) if cur_hz in ("60", "120", "144", "165", "240") else 0)); cb_hz.setEnabled(en)
            cb_hz.currentTextChanged.connect(lambda v: (lambda h: self._set_env("GS_HZ", h, h != "0"))(v.split()[0]))
            for lbl_t, w_c in [("Wyjście (-W/-H):" if pl else "Output (-W/-H):", cb_res), ("Render (-w/-h):" if pl else "Render (-w/-h):", cb_in), ("Limit Hz:" if pl else "Refresh Hz:", cb_hz)]:
                lb = QLabel(lbl_t); lb.setStyleSheet("color: #E2E8F0; font-weight: 700; font-size: 12px;"); r1.addWidget(lb); r1.addWidget(w_c)
            r1.addStretch()

            r2 = QHBoxLayout(); r2.setSpacing(8)
            cb_flt = QComboBox(); cb_flt.addItems(["none", "fsr", "nis", "integer", "pixel", "linear"]); cb_flt.setCurrentText(str(env.get("GS_FILTER", "none"))); cb_flt.setEnabled(en)
            cb_flt.currentTextChanged.connect(lambda v: self._set_env("GS_FILTER", v, v != "none"))
            cb_shp = QComboBox(); cb_shp.addItems(["0", "4", "8", "12", "16", "20"]); cur_s = str(env.get("GS_SHARPNESS", "0"))
            cb_shp.setCurrentText(cur_s if cur_s in ("0", "4", "8", "12", "16", "20") else "0"); cb_shp.setEnabled(en)
            cb_shp.currentTextChanged.connect(lambda v: self._set_env("GS_SHARPNESS", v, v != "0"))
            for lbl_t, w_c in [("Filtr (-F):" if pl else "Filter (-F):", cb_flt), ("Ostrość (--sharpness):" if pl else "Sharpness (0-20):", cb_shp)]:
                lb = QLabel(lbl_t); lb.setStyleSheet("color: #E2E8F0; font-weight: 700; font-size: 12px;"); r2.addWidget(lb); r2.addWidget(w_c)
            r2.addStretch()
            rv.addLayout(r1); rv.addLayout(r2); self.c_lay.addWidget(rc)

            gs_card = QFrame(); gs_card.setObjectName("GlassTile")
            gv = QVBoxLayout(gs_card); gv.setContentsMargins(14, 10, 14, 10); gv.setSpacing(6)
            g_hdr = QLabel("Opcje kompozytora Gamescope:" if pl else "Gamescope Compositor Flags:")
            g_hdr.setStyleSheet("color: #E2E8F0; font-weight: 700; font-size: 12px;"); gv.addWidget(g_hdr)
            gs_grid = QGridLayout(); gs_grid.setHorizontalSpacing(18); gs_grid.setVerticalSpacing(6)
            gs_opts = [
                ("GS_ENABLE", "Włącz Gamescope (Microcompositor)" if pl else "Enable Gamescope (Microcompositor)"),
                ("GS_BORDERLESS", "Okno bez ramki (-b)" if pl else "Borderless Window (-b)"),
                ("GS_HDR", "Wyjście HDR10 (--hdr-enabled)" if pl else "HDR10 Output (--hdr-enabled)"),
                ("GS_HDR_ITM", "Konwersja SDR -> HDR (--hdr-itm-enable)" if pl else "SDR -> HDR Tone Mapping (--hdr-itm-enable)"),
                ("GS_VRR", "Adaptive Sync / VRR (--adaptive-sync)" if pl else "Adaptive Sync / VRR (--adaptive-sync)"),
                ("GS_GRAB_CURSOR", "Przechwyć kursor (--force-grab-cursor)" if pl else "Force Grab Cursor (--force-grab-cursor)"),
                ("GS_TEARING", "Niskie opóźnienie (--immediate-flips)" if pl else "Low Latency Flips (--immediate-flips)"),
                ("GS_MANGOAPP", "Licznik FPS (--mangoapp)" if pl else "Gamescope FPS Overlay (--mangoapp)"),
            ]
            for i_g, (k, t_lbl) in enumerate(gs_opts):
                cb = QCheckBox(t_lbl); cb.setChecked(str(env.get(k, "")) == "1"); cb.setEnabled(en)
                cb.setStyleSheet("color: #CBD5E1; font-size: 12px;")
                cb.toggled.connect(lambda on, key=k: self._set_env(key, "1" if on else "", False))
                gs_grid.addWidget(cb, i_g // 2, i_g % 2)
            gv.addLayout(gs_grid); self.c_lay.addWidget(gs_card)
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
        if not load_app_settings().get("show_launch_dialog", False):
            self.sig.log.emit("✓ Zastosowano profil (okno Launch Options ukryte — możesz je włączyć w Ustawieniach)." if self.lang == "pl" else "✓ Profile applied (Launch Options dialog hidden — enable it in Settings).")
            return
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
    def _on_install_done(self): self.profiles["_active_game"] = self.sel; inject_proton({**self.profiles, "_active_game": self.sel}); self.btn_up.setEnabled(True); self.btn_un.setEnabled(True); threading.Thread(target=self._fetch_gh, args=(True,), daemon=True).start()
    def _check_log(self):
        if not self.drawer_open: self._toggle_drawer()
        lf = find_latest_log()
        if not lf: self.sig.log.emit("Brak logów w ~/.cache/xess-xmx/ (włącz XESS=auto i odpal grę)."); return
        txt = lf.read_text(errors="ignore").strip()
        self.sig.log.emit(f"=== {lf.name} ===\n{txt[-900:]}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False); app.setProperty("_no_kde_accel", True); app.setApplicationName("Linux XMX Manager"); app.setDesktopFileName("xmx-manager"); app.setStyleSheet(QSS)
    w = HubWindow()
    if "--minimized" not in sys.argv:
        w.show()
    else:
        w._enter_tray_sleep()
    sys.exit(app.exec())
