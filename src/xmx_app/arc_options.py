TWEAKS_GROUPS = [
    ("General (Proton & Wayland)", [
        ("PROTON_ENABLE_WAYLAND", "1", "Enable Wayland", "Natywne okno Wayland w Protonie (CachyOS / Proton 10)"),
        ("PROTON_ENABLE_HDR", "1", "Enable HDR", "Włącza obsługę HDR w grach DX12/Vulkan"),
        ("PROTON_USE_SDL", "1", "Use SDL input", "Lepsza obsługa kontrolerów zamiast Steam Input"),
        ("PROTON_DISCORD_BRIDGE", "1", "Discord Rich Presence", "Integracja statusu gry z Discordem (CachyOS)"),
        ("OBS_VKCAPTURE", "1", "Vulkan capture for OBS", "Przechwytywanie obrazu z gier Vulkan bez narzutu"),
        ("PROTON_LOG", "1", "Active Proton Logs", "Zapisuje pełny log diagnostyczny Protona w $HOME"),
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
    ("--launcher-skip", "Skip REDlauncher (Cyberpunk 2077 / The Witcher 3)"),
    ("-skip-launcher", "Skip 2K / Paradox / external game launcher"),
    ("-novid", "Skip intro videos and logos"),
    ("-nointro", "Skip startup intro movies (Unreal Engine)"),
    ("-vulkan", "Force native Vulkan renderer"),
    ("-dx12", "Force DirectX 12 backend (VKD3D-Proton)"),
    ("-dx11", "Force DirectX 11 backend (DXVK)"),
    ("-USEALLAVAILABLECORES", "Use all CPU cores (Unreal Engine 4 / 5)"),
    ("-high", "Set high CPU process priority"),
    ("-fullscreen", "Force exclusive fullscreen mode"),
    ("-windowed -noborder", "Borderless windowed mode"),
    ("-nojoy", "Disable joystick subsystem (fixes input/controller stutters)"),
    ("+fps_max 0", "Unlock frame rate cap (Source / Apex / CS2)"),
    ("-console", "Enable in-game developer console"),
]
