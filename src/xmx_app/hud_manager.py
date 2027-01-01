import json
from pathlib import Path

HUD_PRESETS_CFG = Path.home() / ".config/xmx-manager/hud_presets.json"

ALL_MH_KEYS = (
    "XMX_WATERMARK", "MAKO_OSD", "MH_FULL", "MH_FPS", "MH_FRAMETIME",
    "MH_1PCT_LOW", "MH_GRAPH", "MH_GPU_CORE", "MH_GPU_TEMP_PWR",
    "MH_VRAM", "MH_CPU", "MH_RAM", "MH_ENGINE", "MH_HORIZ",
    "MH_BASE_FPS", "MH_POS", "MH_FONT"
)

HUD_METRIC_TILES = [
    ("MANGOHUD", "1", "Włącz nakładkę MangoHud (libMangoHud_xmx.so)", "Enable MangoHud Overlay (libMangoHud_xmx.so)", "Aktywuje customowy licznik FPS i telemetrii", "Enables custom post-FG FPS & telemetry overlay"),
    ("MH_FPS", "1", "Licznik FPS [fps]", "FPS Counter [fps]", "Wyświetla aktualną liczbę klatek na sekundę", "Displays current frames per second"),
    ("MH_FRAMETIME", "1", "Czas klatki w ms [frametime]", "Frametime (ms) [frametime]", "Wyświetla czas renderowania pojedynczej klatki", "Displays per-frame render time in milliseconds"),
    ("MH_1PCT_LOW", "1", "Benchmark: Średni FPS i 1% Low [fps_metrics]", "Benchmark: Avg FPS & 1% Low [fps_metrics]", "Dodaje statystyki AVG oraz 1% Low do testów wydajności", "Adds AVG and 1% Low metrics for benchmarking"),
    ("MH_GRAPH", "1", "Wykres płynności klatek [frame_timing]", "Frametime Graph [frame_timing]", "Pokazuje wykres czasu klatek na żywo", "Displays real-time frame pacing graph"),
    ("MH_GPU_CORE", "1", "GPU: Obciążenie i zegar MHz [gpu_stats/clock]", "GPU: Load % & Core Clock MHz", "Wyświetla użycie rdzenia Intel Arc oraz taktowanie MHz", "Shows Intel Arc GPU utilization and core frequency"),
    ("MH_GPU_TEMP_PWR", "1", "GPU: Temperatura °C i pobór mocy W", "GPU: Temperature °C & Power Draw W", "Wyświetla temperaturę pakietu GPU oraz moc w Watach", "Shows GPU package temperature and board power in Watts"),
    ("MH_VRAM", "1", "Pamięć karty graficznej [vram]", "GPU VRAM Usage [vram]", "Pokazuje zajętość pamięci wideo karty", "Displays dedicated video memory usage"),
    ("MH_CPU", "1", "Procesor: Obciążenie % i temperatura [cpu_stats]", "CPU: Load % & Temperature [cpu_stats]", "Wyświetla użycie oraz temperaturę CPU", "Shows CPU utilization and package temperature"),
    ("MH_RAM", "1", "Pamięć systemowa [ram]", "System RAM Usage [ram]", "Pokazuje zużycie pamięci operacyjnej RAM", "Displays system RAM consumption"),
    ("MH_ENGINE", "1", "API i sterownik (Vulkan / VKD3D / Mesa)", "Graphics API & Driver Version", "Pokazuje wersję silnika DXVK/VKD3D oraz sterownika", "Displays DXVK/VKD3D engine and Vulkan driver info"),
    ("MH_HORIZ", "1", "Kompaktowy poziomy pasek [horizontal]", "Compact Horizontal Bar [horizontal]", "Układa wszystkie statystyki w jednej linii u góry ekranu", "Arranges all metrics in a single top horizontal bar"),
    ("MH_BASE_FPS", "1", "Dzielnik bazowego FPS (BASE_DIV_<N>)", "Show Base FPS Divisor (BASE_DIV_<N>)", "Pokazuje dzielnik mnożnika FG (klatki bazowe = FPS / N)", "Shows FG multiplier divisor (base FPS = FPS / N)"),
    ("XMX_WATERMARK", "1", "Znak wodny XMX w rogu ekranu", "XMX Corner Watermark Badge", "Zielony napis w rogu potwierdzający aktywny profil i mnożnik FG", "Green corner badge verifying active profile & FG multiplier"),
]

BUILTIN_HUD_PROFILES = {
    "minimal": {"label_pl": "Minimal FPS (Tylko FPS + Frametime)", "label_en": "Minimal FPS (FPS + Frametime Only)", "env": {"MANGOHUD": "1", "MH_FPS": "1", "MH_FRAMETIME": "1", "MH_1PCT_LOW": "", "MH_GRAPH": "", "MH_GPU_CORE": "", "MH_GPU_TEMP_PWR": "", "MH_VRAM": "", "MH_CPU": "", "MH_RAM": "", "MH_ENGINE": "", "MH_HORIZ": "", "MH_BASE_FPS": "", "XMX_WATERMARK": "1", "MH_POS": "top-left", "MH_FONT": "20"}},
    "benchmark": {"label_pl": "Benchmark Suite (1% Low + Wykres + Pełne GPU/CPU)", "label_en": "Benchmark Suite (1% Low + Graph + Full GPU/CPU)", "env": {"MANGOHUD": "1", "MH_FPS": "1", "MH_FRAMETIME": "1", "MH_1PCT_LOW": "1", "MH_GRAPH": "1", "MH_GPU_CORE": "1", "MH_GPU_TEMP_PWR": "1", "MH_VRAM": "1", "MH_CPU": "1", "MH_RAM": "1", "MH_ENGINE": "1", "MH_HORIZ": "", "MH_BASE_FPS": "1", "XMX_WATERMARK": "1", "MH_POS": "top-left", "MH_FONT": "20"}},
    "compact": {"label_pl": "Kompaktowy pasek poziomy (Top Bar)", "label_en": "Compact Horizontal Top Bar", "env": {"MANGOHUD": "1", "MH_FPS": "1", "MH_FRAMETIME": "", "MH_1PCT_LOW": "", "MH_GRAPH": "", "MH_GPU_CORE": "1", "MH_GPU_TEMP_PWR": "1", "MH_VRAM": "1", "MH_CPU": "1", "MH_RAM": "1", "MH_ENGINE": "", "MH_HORIZ": "1", "MH_BASE_FPS": "", "XMX_WATERMARK": "", "MH_POS": "top-left", "MH_FONT": "18"}},
    "full": {"label_pl": "Pełna telemetria sprzętowa (Full Telemetry)", "label_en": "Full Hardware Telemetry", "env": {"MANGOHUD": "1", "MH_FPS": "1", "MH_FRAMETIME": "1", "MH_1PCT_LOW": "", "MH_GRAPH": "1", "MH_GPU_CORE": "1", "MH_GPU_TEMP_PWR": "1", "MH_VRAM": "1", "MH_CPU": "1", "MH_RAM": "1", "MH_ENGINE": "", "MH_HORIZ": "", "MH_BASE_FPS": "", "XMX_WATERMARK": "1", "MH_POS": "top-left", "MH_FONT": "20"}},
}

def load_custom_hud_profiles():
    try:
        if HUD_PRESETS_CFG.exists():
            data = json.loads(HUD_PRESETS_CFG.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {}

def save_custom_hud_profile(name, env):
    cname = str(name or "").strip()
    if not cname:
        return False, "Podaj nazwę profilu HUD."
    data = load_custom_hud_profiles()
    snap = {"MANGOHUD": str(env.get("MANGOHUD", "1"))}
    for k in ALL_MH_KEYS:
        if k in env:
            snap[k] = str(env[k])
    data[cname] = snap
    HUD_PRESETS_CFG.parent.mkdir(parents=True, exist_ok=True)
    HUD_PRESETS_CFG.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return True, f"Zapisano własny profil MangoHud: {cname}"

def delete_custom_hud_profile(name):
    cname = str(name or "").strip()
    data = load_custom_hud_profiles()
    if cname in data:
        del data[cname]
        HUD_PRESETS_CFG.parent.mkdir(parents=True, exist_ok=True)
        HUD_PRESETS_CFG.write_text(json.dumps(data, indent=2), encoding="utf-8")
        return True, f"Usunięto własny profil MangoHud: {cname}"
    return False, "Nie znaleziono profilu HUD."

def build_mangohud_lines(env, appid="GLOBAL", lbl="XMX_ON", mult=1):
    font_sz = str(env.get("MH_FONT", "20") or "20")
    if not font_sz.isdigit(): font_sz = "20"
    pos = str(env.get("MH_POS", "top-left") or "top-left")
    if pos not in ("top-left", "top-right", "top-center", "bottom-left", "bottom-right"): pos = "top-left"
    lines = ["# XMX_MANAGED", "legacy_layout=0", f"font_size={font_sz}", "text_color=10B981", f"position={pos}"]
    if env.get("MH_HORIZ") == "1": lines.append("horizontal")
    if env.get("XMX_WATERMARK") == "1":
        base_info = f"_BASE_DIV_{mult}" if (env.get("MH_BASE_FPS") == "1" and mult > 1) else ""
        lines.append(f"custom_text=ARC_XMX_{lbl}{base_info}_ID_{appid}")
    legacy_full = env.get("MH_FULL") == "1"
    if env.get("MH_GPU_CORE") == "1" or legacy_full: lines.extend(["gpu_stats", "gpu_core_clock"])
    if env.get("MH_GPU_TEMP_PWR") == "1" or legacy_full: lines.extend(["gpu_temp", "gpu_power"])
    if env.get("MH_VRAM") == "1" or legacy_full: lines.append("vram")
    if env.get("MH_CPU") == "1" or legacy_full: lines.extend(["cpu_stats", "cpu_temp"])
    if env.get("MH_RAM") == "1" or legacy_full: lines.append("ram")
    if env.get("MH_ENGINE") == "1": lines.extend(["engine_version", "vulkan_driver"])
    if env.get("MH_FPS", "1") != "0": lines.append("fps")
    if env.get("MH_FRAMETIME", "1") != "0": lines.append("frametime")
    if env.get("MH_1PCT_LOW") == "1": lines.append("fps_metrics=AVG,0.01")
    if env.get("MH_GRAPH") == "1": lines.append("frame_timing")
    return lines
