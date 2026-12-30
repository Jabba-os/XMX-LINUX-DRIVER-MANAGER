#!/usr/bin/env bash
set -e
echo "Installing XMX Linux Driver Manager..."
if command -v pacman &>/dev/null; then
    echo "Detected Arch / CachyOS (pacman)..."
    sudo pacman -S --needed --noconfirm python-pyqt6 python-pillow mangohud libnotify
elif command -v dnf &>/dev/null; then
    echo "Detected Fedora / Nobara (dnf)..."
    sudo dnf install -y python3-pyqt6 python3-pillow mangohud libnotify
elif command -v apt-get &>/dev/null; then
    echo "Detected Ubuntu / Debian / Mint (apt)..."
    sudo apt-get update && sudo apt-get install -y python3-pyqt6 python3-pil mangohud libnotify-bin
elif command -v zypper &>/dev/null; then
    echo "Detected openSUSE (zypper)..."
    sudo zypper install -y python3-qt6 python3-Pillow mangohud libnotify-tools
else
    python3 -m pip install --user -r requirements.txt
fi
mkdir -p "$HOME/bin/xmx_app" "$HOME/.local/share/applications" "$HOME/.config/xmx-manager"
cp src/xmx-manager.py "$HOME/bin/xmx-manager.py"
cp src/xmx_app/*.py src/xmx_app/*.so 2>/dev/null || cp src/xmx_app/*.py "$HOME/bin/xmx_app/"
chmod +x "$HOME/bin/xmx-manager.py"
printf "[Desktop Entry]
Type=Application
Name=Linux XMX Manager
Comment=Intel Arc XMX, OptiScaler, LSFG-VK & Overlay Manager
Exec=%s/bin/xmx-manager.py
Icon=video-display
Terminal=false
Categories=Game;Utility;
" "$HOME" > "$HOME/.local/share/applications/xmx-manager.desktop"
kbuildsycoca6 2>/dev/null || update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true
echo "Done! Launch Linux XMX Manager from your application menu."
