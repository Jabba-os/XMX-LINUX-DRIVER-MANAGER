import sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path.home() / "bin"
sys.path.insert(0, str(ROOT / "xmx_app"))
import gpu_tuner, gpu_watcher

class TestV025CustomPresets(unittest.TestCase):
    def test_custom_preset_crud_and_watcher(self):
        with tempfile.TemporaryDirectory() as td:
            fake_cfg = Path(td) / "gpu_tuning.json"
            with patch.object(gpu_tuner, "GPU_CFG", fake_cfg), patch.object(gpu_watcher, "GPU_CFG", fake_cfg):
                ok, _ = gpu_tuner.save_custom_gpu_preset("Undervolt 120W", 120, 1800, 2750, "power_saving")
                self.assertTrue(ok)
                self.assertIn("Undervolt 120W", gpu_tuner.load_custom_gpu_presets())
                self.assertTrue(gpu_watcher.is_valid_gpu_preset("custom:Undervolt 120W"))

                applied, procs = [], {"cyberpunk2077.exe"}
                profs = {"1091500": {"name": "Cyberpunk 2077", "gpu_preset": "custom:Undervolt 120W"}}
                w = gpu_watcher.AutoGpuWatcher(lambda m: (applied.append(m), (True, m))[1], lambda: procs, lambda _: ["Cyberpunk2077"])
                ev = w.tick(profs)
                self.assertEqual(ev["event"], "activated")
                self.assertEqual(applied, ["custom:Undervolt 120W"])

                ok_del, _ = gpu_tuner.delete_custom_gpu_preset("Undervolt 120W")
                self.assertTrue(ok_del)
                self.assertFalse(gpu_watcher.is_valid_gpu_preset("custom:Undervolt 120W"))


    def test_custom_preset_in_ui(self):
        import importlib.util
        from PyQt6.QtWidgets import QApplication, QComboBox
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as td:
            fake_cfg = Path(td) / "gpu_tuning.json"
            with patch.object(gpu_tuner, "GPU_CFG", fake_cfg), patch.object(gpu_watcher, "GPU_CFG", fake_cfg):
                gpu_tuner.save_custom_gpu_preset("Night Quiet", 110, 1200, 2400, "power_saving")
                spec = importlib.util.spec_from_file_location("xmx_mgr", str(ROOT / "xmx-manager.py"))
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                win = mod.HubWindow()
                win.sel = "1091500"
                win.active_tab = "TWEAKS"
                win._render_tab()
                combos = win.findChildren(QComboBox)
                ag_cb = next(c for c in combos if c.itemData(3) == "oc")
                items = [ag_cb.itemData(i) for i in range(ag_cb.count())]
                self.assertIn("custom:Night Quiet", items)


    def test_framegen_tab_renders(self):
        import importlib.util
        from PyQt6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        spec = importlib.util.spec_from_file_location("xmx_mgr", str(ROOT / "xmx-manager.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        win = mod.HubWindow()
        win.sel = "1091500"
        win.active_tab = "FRAMEGEN"
        win._render_tab()


    def test_uninstall_lsfg_callable(self):
        from addons_manager import uninstall_lsfg_vk
        self.assertTrue(callable(uninstall_lsfg_vk))


    def test_predefined_args_expanded(self):
        from arc_options import PREDEFINED_ARGS
        flags = [f for f, _ in PREDEFINED_ARGS]
        self.assertIn("--launcher-skip", flags)
        self.assertIn("-USEALLAVAILABLECORES", flags)
        self.assertGreaterEqual(len(flags), 12)


    def test_hud_profiles_and_config_builder(self):
        import hud_manager
        with tempfile.TemporaryDirectory() as td:
            fake_hcfg = Path(td) / "hud_presets.json"
            with patch.object(hud_manager, "HUD_PRESETS_CFG", fake_hcfg):
                bm = hud_manager.BUILTIN_HUD_PROFILES["benchmark"]["env"]
                lines = hud_manager.build_mangohud_lines(bm, appid="1091500", lbl="FG_3x", mult=3)
                self.assertIn("fps_metrics=AVG,0.01", lines)
                self.assertIn("frame_timing", lines)
                self.assertIn("gpu_power", lines)
                ok, _ = hud_manager.save_custom_hud_profile("Moje Benchmarki", bm)
                self.assertTrue(ok)
                self.assertIn("Moje Benchmarki", hud_manager.load_custom_hud_profiles())


    def test_hud_tab_ui_renders(self):
        import importlib.util
        from PyQt6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        spec = importlib.util.spec_from_file_location("xmx_mgr", str(ROOT / "xmx-manager.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        win = mod.HubWindow()
        win.sel = "1091500"
        win.active_tab = "HUD"
        win._render_tab()


    def test_diag_page_renders(self):
        import importlib.util
        from PyQt6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        spec = importlib.util.spec_from_file_location("xmx_mgr", str(ROOT / "xmx-manager.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        win = mod.HubWindow()
        from ui_pages import build_sys_page
        build_sys_page(win)


    def test_full_graphics_self_test(self):
        from ui_pages import run_full_system_diagnostics
        res = run_full_system_diagnostics()
        self.assertGreaterEqual(len(res), 7)
        tags = [t for t, _ in res]
        self.assertIn("OK", tags)


    def test_gamescope_extended(self):
        from steam_helper import build_gamescope_prefix
        cmd = build_gamescope_prefix({"GS_ENABLE": "1", "GS_RES": "1440p", "GS_IN_RES": "1080p", "GS_FILTER": "fsr", "GS_SHARPNESS": "12", "GS_HDR": "1", "GS_VRR": "1", "GS_GRAB_CURSOR": "1"})
        self.assertIn("--hdr-enabled", cmd)
        self.assertIn("--adaptive-sync", cmd)
        self.assertIn("--force-grab-cursor", cmd)


    def test_launch_command_preview_in_args(self):
        import importlib.util
        from PyQt6.QtWidgets import QApplication, QLineEdit
        app = QApplication.instance() or QApplication([])
        spec = importlib.util.spec_from_file_location("xmx_mgr", str(ROOT / "xmx-manager.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        win = mod.HubWindow()
        win.sel = "1091500"
        win.active_tab = "ARGS"
        win._render_tab()
        edits = [e.text() for e in win.findChildren(QLineEdit) if "%command%" in e.text()]
        self.assertTrue(len(edits) >= 1)


    def test_clone_profile_ui(self):
        import importlib.util
        from PyQt6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        spec = importlib.util.spec_from_file_location("xmx_mgr", str(ROOT / "xmx-manager.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        win = mod.HubWindow()
        win.profiles["1091500"] = {"name": "Cyberpunk 2077", "env": {"XESS_FG": "3"}, "gpu_preset": "oc"}
        win.profiles["292030"] = {"name": "The Witcher 3", "env": {}}
        win.sel = "292030"
        win.active_tab = "TWEAKS"
        win._render_tab()


    def test_game_search_filter_and_clean_clone_names(self):
        import importlib.util
        from PyQt6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        spec = importlib.util.spec_from_file_location("xmx_mgr", str(ROOT / "xmx-manager.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        win = mod.HubWindow()
        win.game_search_in.setText("nonexistent_xyz_game")
        self.assertEqual(win.g_lay.count(), 2)


    def test_one_click_scenarios_ui(self):
        import importlib.util
        from PyQt6.QtWidgets import QApplication, QPushButton
        app = QApplication.instance() or QApplication([])
        spec = importlib.util.spec_from_file_location("xmx_mgr", str(ROOT / "xmx-manager.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        win = mod.HubWindow()
        win.sel = "1091500"
        win.active_tab = "TWEAKS"
        win._render_tab()
        btns = [b.text() for b in win.findChildren(QPushButton)]
        comp_b = next(b for b in win.findChildren(QPushButton) if "Competitive" in b.text())
        comp_b.click()
        comp_b2 = [b for b in win.findChildren(QPushButton) if "Competitive" in b.text()][-1]
        self.assertEqual(comp_b2.property("active"), "true")


    def test_gpu_preset_buttons_highlight(self):
        import importlib.util
        from PyQt6.QtWidgets import QApplication, QPushButton
        app = QApplication.instance() or QApplication([])
        spec = importlib.util.spec_from_file_location("xmx_mgr", str(ROOT / "xmx-manager.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        win = mod.HubWindow()
        from ui_pages import build_gpu_page
        build_gpu_page(win)
        oc_b = next(b for b in win.findChildren(QPushButton) if "Performance / OC" in b.text())
        eco_b = next(b for b in win.findChildren(QPushButton) if "Silent / Eco" in b.text())
        oc_b.click()
        self.assertEqual(oc_b.property("active"), "true")
        self.assertEqual(eco_b.property("active"), "false")
        win.profiles["1091500"] = {"name": "Cyberpunk 2077", "env": {}, "gpu_preset": "eco"}
        win._select("1091500")
        eco_b2 = [b for b in win.findChildren(QPushButton) if "Silent / Eco" in b.text()][-1]
        self.assertEqual(eco_b2.property("active"), "true")


    def test_optiscaler_nightly_channel_support(self):
        import inspect
        from addons_manager import install_optiscaler, optiscaler_status
        sig = inspect.signature(install_optiscaler)
        self.assertIn("channel", sig.parameters)
        self.assertEqual(sig.parameters["channel"].default, "nightly")
        self.assertTrue(callable(optiscaler_status))

if __name__ == "__main__":
    unittest.main()
