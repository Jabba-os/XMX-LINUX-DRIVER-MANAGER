import json, re, subprocess
from pathlib import Path

GPU_CFG = Path.home() / ".config/xmx-manager/gpu_tuning.json"

def find_intel_gpu():
    for card in sorted(Path("/sys/class/drm").glob("card[0-9]")):
        dev = card / "device"
        vf = dev / "vendor"
        if vf.exists() and "8086" in vf.read_text(errors="ignore"):
            hwmon = None
            hw_root = dev / "hwmon"
            if hw_root.exists():
                subs = sorted(hw_root.glob("hwmon*"))
                if subs:
                    hwmon = subs[0]
            freq0 = dev / "tile0/gt0/freq0"
            return card, dev, hwmon, (freq0 if freq0.exists() else None)
    return None, None, None, None

def _read_int(path, div=1, default=0):
    try:
        if path and path.exists():
            return int(path.read_text().strip()) // div
    except Exception:
        pass
    return default

def _detect_model_name(dev):
    try:
        slot = dev.resolve().name
        out = subprocess.check_output(["lspci", "-s", slot], text=True, stderr=subprocess.DEVNULL)
        m = re.search(r"Intel Corporation\s+(.+?)(?:\s+\[|\s+\(rev|$)", out)
        if m:
            return "Intel " + m.group(1).strip()
    except Exception:
        pass
    return "Intel Arc Graphics"

def get_gpu_specs():
    card, dev, hwmon, freq0 = find_intel_gpu()
    if not dev:
        return {"found": False}
    drv = (dev / "driver").resolve().name if (dev / "driver").is_symlink() else "xe"
    model = _detect_model_name(dev)
    vram_mb = _read_int(dev / "mem_info_vram_total", 1024 * 1024, 0)
    did = (dev / "device").read_text().strip() if (dev / "device").exists() else "unknown"
    p_cap = _read_int(hwmon / "power1_cap" if hwmon else None, 1000000, 150)
    p_crit = _read_int(hwmon / "power1_crit" if hwmon else None, 1000000, 250)
    fan_rpm = _read_int(hwmon / "fan1_input" if hwmon else None, 1, 0)
    t_pkg = _read_int(hwmon / "temp2_input" if hwmon else None, 1000, _read_int(hwmon / "temp1_input" if hwmon else None, 1000, 0))
    t_vram = _read_int(hwmon / "temp3_input" if hwmon else None, 1000, 0)
    if freq0:
        min_f = _read_int(freq0 / "min_freq", 1, 500)
        max_f = _read_int(freq0 / "max_freq", 1, 2400)
        act_f = _read_int(freq0 / "act_freq", 1, 0)
        rp0_f = _read_int(freq0 / "rp0_freq", 1, max_f)
        rpe_f = _read_int(freq0 / "rpe_freq", 1, 300)
    else:
        min_f = _read_int(card / "gt_min_freq_mhz", 1, 500)
        max_f = _read_int(card / "gt_max_freq_mhz", 1, 2400)
        act_f = _read_int(card / "gt_act_freq_mhz", 1, 0)
        rp0_f = _read_int(card / "gt_RP0_freq_mhz", 1, max_f)
        rpe_f = _read_int(card / "gt_RPn_freq_mhz", 1, 300)
    prof = "base"
    if freq0 and (freq0 / "power_profile").exists():
        if "[power_saving]" in (freq0 / "power_profile").read_text():
            prof = "power_saving"
    return {
        "found": True, "model": model, "card": card.name, "device_id": did, "driver": drv,
        "vram_mb": vram_mb, "power_w": p_cap, "power_max_w": max(p_cap, min(p_crit, 260)),
        "fan_rpm": fan_rpm, "temp_pkg": t_pkg, "temp_vram": t_vram,
        "min_freq": min_f, "max_freq": max_f, "act_freq": act_f,
        "rp0_freq": rp0_f, "rpe_freq": rpe_f, "power_profile": prof
    }

def apply_gpu_tuning(power_w, min_mhz, max_mhz, k_profile, persist_boot=False):
    card, dev, hwmon, freq0 = find_intel_gpu()
    if not dev:
        return False, "Intel Arc GPU not detected."
    cmds = []
    if hwmon and (hwmon / "power1_cap").exists():
        uw = int(power_w) * 1000000
        cmds.append(f"echo {uw} > {hwmon}/power1_cap")
    if freq0:
        if (freq0 / "power_profile").exists():
            cmds.append(f"echo {k_profile} > {freq0}/power_profile")
        if (freq0 / "min_freq").exists() and (freq0 / "max_freq").exists():
            cmds.append(f"echo {int(min_mhz)} > {freq0}/min_freq && echo {int(max_mhz)} > {freq0}/max_freq")
    elif (card / "gt_min_freq_mhz").exists():
        cmds.append(f"echo {int(min_mhz)} > {card}/gt_min_freq_mhz && echo {int(max_mhz)} > {card}/gt_max_freq_mhz")
    if persist_boot:
        inner = " && ".join(cmds)
        q1 = chr(39)
        svc = chr(10).join(["[Unit]", "Description=XMX GPU Tuning", "After=multi-user.target", "[Service]", "Type=oneshot", "ExecStart=/usr/bin/bash -c " + q1 + inner + q1, "[Install]", "WantedBy=multi-user.target"]) + chr(10)
        cmds.append(f"printf %s {repr(svc)} > /etc/systemd/system/xmx-gpu-tune.service && systemctl daemon-reload && systemctl enable xmx-gpu-tune.service")
    else:
        cmds.append("systemctl disable xmx-gpu-tune.service 2>/dev/null || true; rm -f /etc/systemd/system/xmx-gpu-tune.service")
    full_sh = " && ".join(cmds)
    res = subprocess.run(["pkexec", "bash", "-c", full_sh], capture_output=True, text=True)
    GPU_CFG.parent.mkdir(parents=True, exist_ok=True)
    GPU_CFG.write_text(json.dumps({"power_w": power_w, "min_mhz": min_mhz, "max_mhz": max_mhz, "k_profile": k_profile, "persist_boot": persist_boot}, indent=2))
    if res.returncode == 0:
        return True, f"Applied: {power_w}W | {min_mhz}-{max_mhz} MHz | Profile: {k_profile}"
    return False, (res.stderr.strip() or "Authorization cancelled or kernel rejected value.")


POLKIT_RULE_PATH = Path("/etc/polkit-1/rules.d/50-xmx-gpu-tuning.rules")
POLKIT_FLAG_PATH = Path.home() / ".config/xmx-manager/polkit_enabled.flag"

def get_polkit_rule_content():
    q = chr(34)
    return chr(10).join([
        "polkit.addRule(function(action, subject) {",
        f"    if (action.id == {q}org.freedesktop.policykit.exec{q} && (subject.isInGroup({q}wheel{q}) || subject.isInGroup({q}sudo{q}))) {{",
        f"        var prog = action.lookup({q}program{q});",
        f"        var cmd = action.lookup({q}command_line{q});",
        f"        if ((prog == {q}/usr/bin/bash{q} || prog == {q}/bin/bash{q}) && cmd && cmd.indexOf({q}echo {q}) !== -1 && cmd.indexOf({q}/sys/class/drm/{q}) !== -1) {{",
        "            return polkit.Result.YES;",
        "        }",
        "    }",
        "});",
        ""
    ])

def is_polkit_rule_installed():
    try:
        if POLKIT_RULE_PATH.exists():
            return True
    except PermissionError:
        pass
    return POLKIT_FLAG_PATH.exists()

def install_polkit_gpu_rule():
    import base64
    b64 = base64.b64encode(get_polkit_rule_content().encode("utf-8")).decode("ascii")
    sh_cmd = f"mkdir -p /etc/polkit-1/rules.d && echo {b64} | base64 -d > /etc/polkit-1/rules.d/50-xmx-gpu-tuning.rules && chmod 644 /etc/polkit-1/rules.d/50-xmx-gpu-tuning.rules"
    res = subprocess.run(["pkexec", "bash", "-c", sh_cmd], capture_output=True, text=True)
    if res.returncode == 0:
        POLKIT_FLAG_PATH.parent.mkdir(parents=True, exist_ok=True)
        POLKIT_FLAG_PATH.write_text("1")
        return True, "Zainstalowano regułę Polkit — Auto-GPU działa teraz bez hasła!"
    return False, (res.stderr.strip() or "Anulowano instalację reguły Polkit.")

def remove_polkit_gpu_rule():
    res = subprocess.run(["pkexec", "rm", "-f", "/etc/polkit-1/rules.d/50-xmx-gpu-tuning.rules"], capture_output=True, text=True)
    if res.returncode == 0:
        POLKIT_FLAG_PATH.unlink(missing_ok=True)
        return True, "Usunięto regułę Polkit — przywrócono wymaganie hasła administratora."
    return False, (res.stderr.strip() or "Anulowano usuwanie reguły Polkit.")


def load_custom_gpu_presets():
    try:
        if GPU_CFG.exists():
            data = json.loads(GPU_CFG.read_text(encoding="utf-8"))
            cp = data.get("custom_presets", {})
            if isinstance(cp, dict):
                return cp
    except Exception:
        pass
    return {}

def save_custom_gpu_preset(name, power_w, min_mhz, max_mhz, k_profile="base"):
    clean_name = str(name or "").strip()
    if not clean_name:
        return False, "Podaj nazwę presetu."
    data = {}
    try:
        if GPU_CFG.exists():
            data = json.loads(GPU_CFG.read_text(encoding="utf-8"))
    except Exception:
        data = {}
    cp = data.setdefault("custom_presets", {})
    cp[clean_name] = {
        "power_w": int(power_w),
        "min_mhz": int(min_mhz),
        "max_mhz": int(max_mhz),
        "k_profile": str(k_profile or "base"),
    }
    GPU_CFG.parent.mkdir(parents=True, exist_ok=True)
    GPU_CFG.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return True, f"Zapisano własny preset GPU: {clean_name}"

def delete_custom_gpu_preset(name):
    clean_name = str(name or "").strip()
    if not clean_name or not GPU_CFG.exists():
        return False, "Nie znaleziono presetu."
    data = json.loads(GPU_CFG.read_text(encoding="utf-8"))
    cp = data.get("custom_presets", {})
    if clean_name in cp:
        del cp[clean_name]
        GPU_CFG.write_text(json.dumps(data, indent=2), encoding="utf-8")
        return True, f"Usunięto własny preset GPU: {clean_name}"
    return False, "Nie znaleziono presetu."
