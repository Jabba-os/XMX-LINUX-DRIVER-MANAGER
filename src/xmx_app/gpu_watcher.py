import json
from pathlib import Path
from gpu_tuner import GPU_CFG, apply_gpu_tuning, get_gpu_specs, load_custom_gpu_presets
from steam_helper import _find_game_exes

PRESET_LABELS = {
    "": ("Wyłączony (bez zmian)", "Off (Keep Current)"),
    "eco": ("Eco / Oszczędzanie energii", "Eco / Power Saving"),
    "bal": ("Zbalansowany / Stock", "Balanced / Stock"),
    "oc": ("Wydajność / OC", "Performance / OC"),
}

def is_valid_gpu_preset(mode):
    if mode in ("eco", "bal", "oc"):
        return True
    if isinstance(mode, str) and mode.startswith("custom:"):
        return mode[7:] in load_custom_gpu_presets()
    return False

def get_preset_display_name(mode, lang="en"):
    if mode in PRESET_LABELS:
        return PRESET_LABELS[mode][0 if lang == "pl" else 1]
    if isinstance(mode, str) and mode.startswith("custom:"):
        return f"Custom: {mode[7:]}"
    return str(mode or "")

def apply_named_gpu_preset(mode):
    if isinstance(mode, str) and mode.startswith("custom:"):
        cname = mode[7:]
        cp = load_custom_gpu_presets().get(cname)
        if not isinstance(cp, dict):
            return False, f"Custom preset not found: {cname}"
        saved = json.loads(GPU_CFG.read_text()) if GPU_CFG.exists() else {}
        boot = bool(saved.get("persist_boot", False))
        return apply_gpu_tuning(cp.get("power_w", 150), cp.get("min_mhz", 500), cp.get("max_mhz", 2750), cp.get("k_profile", "base"), boot)
    if mode not in ("eco", "bal", "oc"):
        return False, "No preset selected."
    sp = get_gpu_specs()
    if not sp.get("found"):
        return False, "Intel Arc GPU not detected."
    rp0, rpe, pmax, pcur = sp["rp0_freq"], sp["rpe_freq"], sp["power_max_w"], sp["power_w"]
    saved = json.loads(GPU_CFG.read_text()) if GPU_CFG.exists() else {}
    boot = bool(saved.get("persist_boot", False))
    if mode == "eco":
        return apply_gpu_tuning(max(60, int(pcur * 0.75)), max(200, rpe), max(1000, int(rp0 * 0.8)), "power_saving", boot)
    if mode == "oc":
        return apply_gpu_tuning(pmax, max(800, int(rp0 * 0.65)), rp0, "base", boot)
    return apply_gpu_tuning(pcur, max(200, rpe + 100), rp0, "base", boot)

def scan_running_processes():
    names = set()
    proc = Path("/proc")
    if not proc.exists():
        return names
    for p in proc.iterdir():
        if not p.name.isdigit():
            continue
        try:
            comm = (p / "comm").read_text(errors="ignore").strip().lower()
            if comm:
                names.add(comm)
            cmd = (p / "cmdline").read_bytes().replace(bytes([0]), b" ").decode("utf-8", errors="ignore").lower()
            for tok in cmd.split():
                if tok.endswith(".exe"):
                    stem = Path(tok.replace(chr(92), "/")).stem.lower()
                    if stem:
                        names.add(stem)
                        names.add(stem + ".exe")
        except Exception:
            continue
    return names

class AutoGpuWatcher:
    def __init__(self, applier=apply_named_gpu_preset, proc_scanner=scan_running_processes, exe_finder=_find_game_exes):
        self.applier = applier
        self.proc_scanner = proc_scanner
        self.exe_finder = exe_finder
        self.active_appid = None
        self.active_game_name = None
        self.active_preset = None
        self._exe_cache = {}

    def _get_stems(self, appid):
        aid = str(appid)
        if aid not in self._exe_cache:
            stems = set()
            for s in self.exe_finder(aid):
                sl = str(s).lower()
                if sl:
                    stems.add(sl)
                    stems.add(sl[:15])
            self._exe_cache[aid] = stems
        return self._exe_cache[aid]

    def tick(self, profiles):
        if not isinstance(profiles, dict):
            return None
        running = self.proc_scanner()
        matched_aid = matched_name = matched_preset = None
        for aid, pdata in profiles.items():
            if aid == "GLOBAL" or str(aid).startswith("_") or not isinstance(pdata, dict):
                continue
            preset = str(pdata.get("gpu_preset", "") or "")
            if not is_valid_gpu_preset(preset):
                continue
            stems = self._get_stems(aid)
            if stems and any((st in running or f"{st}.exe" in running) for st in stems):
                matched_aid, matched_name, matched_preset = str(aid), str(pdata.get("name") or f"App {aid}"), preset
                break
        if matched_aid:
            if self.active_appid != matched_aid or self.active_preset != matched_preset:
                ok, msg = self.applier(matched_preset)
                self.active_appid, self.active_game_name, self.active_preset = matched_aid, matched_name, matched_preset
                return {"event": "activated", "appid": matched_aid, "name": matched_name, "preset": matched_preset, "ok": ok, "msg": msg}
            return None
        if self.active_appid is not None:
            prev_name = self.active_game_name
            gp = str(profiles.get("GLOBAL", {}).get("gpu_preset", "") or "") if isinstance(profiles.get("GLOBAL"), dict) else ""
            revert_to = gp if is_valid_gpu_preset(gp) else "bal"
            ok, msg = self.applier(revert_to)
            self.active_appid = self.active_game_name = None
            self.active_preset = revert_to if is_valid_gpu_preset(gp) else None
            return {"event": "reverted", "prev_name": prev_name, "preset": revert_to, "ok": ok, "msg": msg}
        return None
