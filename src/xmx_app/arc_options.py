TWEAKS_GROUPS = [
    ("General (Proton & Wayland)", [
        ("PROTON_ENABLE_WAYLAND", "1", "Enable Wayland", "Natywne okno Wayland w Protonie (CachyOS / Proton 10)"),
        ("PROTON_ENABLE_HDR", "1", "Enable HDR", "Włącza obsługę HDR w grach DX12/Vulkan"),
        ("PROTON_USE_SDL", "1", "Use SDL input", "Lepsza obsługa kontrolerów zamiast Steam Input"),
        ("PROTON_DISCORD_BRIDGE", "1", "Discord Rich Presence", "Integracja statusu gry z Discordem (CachyOS)"),
        ("OBS_VKCAPTURE", "1", "Vulkan capture for OBS", "Przechwytywanie obrazu z gier Vulkan bez narzutu"),
        ("PROTON_LOG", "1", "Active Proton Logs", "Zapisuje pełny log diagnostyczny Protona w $HOME"),
    ]),
    ("Intel Arc Graphics (Mesa ANV & XeSS)", [
        ("XESS", "auto", "Intel XeSS XMX Auto", "Sprzętowa akceleracja XeSS na rdzeniach XMX"),
        ("XESS_FG", "1", "XeSS Frame Generation", "Natywne generowanie klatek Intel XeFG"),
        ("XESS_LL", "1", "Xe Low Latency", "Sprzętowa redukcja opóźnień wejścia Intela"),
        ("OFLOW_FG", "1", "Optical Flow FG (D3D12)", "Generowanie klatek w grach bez wbudowanego XeSS"),
        ("PROTON_XESS_UPGRADE", "1", "Auto-upgrade XeSS DLL", "Podmienia stare biblioteki libxess na najnowsze"),
        ("INTEL_DEBUG", "noccs", "Disable CCS Compression", "Fix na rzadkie artefakty obrazu w Mesa ANV"),
    ]),
    ("Performance & Low Latency", [
        ("CACHY_GAME_PERF", "1", "CPU Governor: Performance", "Uruchamia grę przez game-performance (CachyOS)"),
        ("PROTON_VKD3D_LOWLATENCY", "1", "Low-latency frame pacing", "Płynniejszy frametime w DX12 (VKD3D / DXVK)"),
        ("PROTON_LOCAL_SHADER_CACHE", "1", "Per-game shader cache", "Izoluje pamięć podręczną shaderów dla każdej gry"),
        ("MESA_SHADER_CACHE_MAX_SIZE", "12G", "Mesa Cache 12 GB", "Zapobiega czyszczeniu i ponownej kompilacji shaderów"),
        ("PROTON_NO_NTSYNC", "1", "Disable NTSYNC", "Wyłącza synchronizację NTSYNC (tylko dla starszych gier)"),
    ]),
]

PREDEFINED_ARGS = [
    ("-novid", "Skip intro videos and logos"),
    ("-vulkan", "Force native Vulkan renderer"),
    ("-dx12", "Force DirectX 12 backend"),
    ("-dx11", "Force DirectX 11 backend"),
    ("-nojoy", "Disable joystick subsystem"),
]
