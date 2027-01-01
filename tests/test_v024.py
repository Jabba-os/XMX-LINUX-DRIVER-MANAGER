import importlib.util, sys, unittest
from pathlib import Path
from PyQt6.QtWidgets import QApplication

ROOT = Path.home() / "bin"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "xmx_app"))
from gpu_watcher import AutoGpuWatcher

class TestV024Features(unittest.TestCase):
    def test_watcher_lifecycle(self):
        applied, procs = [], set()
        profs = {"GLOBAL": {"gpu_preset": "eco"}, "1091500": {"name": "Cyberpunk 2077", "gpu_preset": "oc"}}
        w = AutoGpuWatcher(lambda m: (applied.append(m), (True, m))[1], lambda: procs, lambda _: ["Cyberpunk2077"])
        self.assertIsNone(w.tick(profs))
        procs.add("cyberpunk2077.exe")
        self.assertEqual(w.tick(profs)["event"], "activated")
        procs.clear()
        self.assertEqual(w.tick(profs)["event"], "reverted")
        self.assertEqual(applied, ["oc", "eco"])

    def test_ui_tweaks_tab(self):
        app = QApplication.instance() or QApplication([])
        spec = importlib.util.spec_from_file_location("xmx_mgr", str(ROOT / "xmx-manager.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        win = mod.HubWindow()
        win.sel = "1091500"; win.active_tab = "TWEAKS"
        win._render_tab()
        self.assertTrue(hasattr(win, "gpu_watcher"))
        self.assertTrue(hasattr(win, "auto_gpu_status_lbl"))
        self.assertTrue(hasattr(win, "reset_profile_btn"))


    def test_backup_restore(self):
        import tempfile
        from ui_pages import export_xmx_backup, import_xmx_backup
        with tempfile.TemporaryDirectory() as td:
            bk = Path(td) / "test_bk.json"
            ok, _ = export_xmx_backup(bk)
            self.assertTrue(ok and bk.exists())
            ok2, _ = import_xmx_backup(bk)
            self.assertTrue(ok2)


    def test_direct_cli_import(self):
        import subprocess
        out = subprocess.check_output(["python3", "-c", "import importlib.util; spec=importlib.util.spec_from_file_location('m', '/home/jabba/bin/xmx-manager.py'); mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); print('OK')"], text=True)
        self.assertEqual(out.strip(), "OK")


    def test_reset_profile_action(self):
        app = QApplication.instance() or QApplication([])
        spec = importlib.util.spec_from_file_location("xmx_mgr", str(ROOT / "xmx-manager.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        win = mod.HubWindow()
        win.sel = "GLOBAL"
        win.active_tab = "TWEAKS"
        win._render_tab()
        self.assertTrue(hasattr(win, "auto_gpu_status_lbl"))
        self.assertTrue(hasattr(win, "reset_profile_btn"))


    def test_select_oc_combo(self):
        from PyQt6.QtWidgets import QComboBox
        app = QApplication.instance() or QApplication([])
        spec = importlib.util.spec_from_file_location("xmx_mgr", str(ROOT / "xmx-manager.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        win = mod.HubWindow()
        win.sel = "1091500"
        win.active_tab = "TWEAKS"
        win._render_tab()
        combos = win.findChildren(QComboBox)
        self.assertTrue(len(combos) > 0)
        ag_cb = next(c for c in combos if c.itemData(3) == "oc"); ag_cb.setCurrentIndex(3)
        self.assertEqual(win.profiles["1091500"].get("gpu_preset"), "oc")


    def test_polkit_rule_generation(self):
        from gpu_tuner import get_polkit_rule_content
        rule = get_polkit_rule_content()
        self.assertIn("org.freedesktop.policykit.exec", rule)
        self.assertIn("/sys/class/drm/", rule)
        self.assertIn("polkit.Result.YES", rule)


    def test_polkit_toggle_exports(self):
        from gpu_tuner import install_polkit_gpu_rule, remove_polkit_gpu_rule, is_polkit_rule_installed
        self.assertTrue(callable(install_polkit_gpu_rule))
        self.assertTrue(callable(remove_polkit_gpu_rule))
        self.assertIsInstance(is_polkit_rule_installed(), bool)

if __name__ == "__main__":
    unittest.main()
