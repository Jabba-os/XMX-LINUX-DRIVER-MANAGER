#!/usr/bin/env bash
set -e
echo "Installing Linux XMX Manager v0.1.0-alpha..."
if command -v pacman &>/dev/null; then
    sudo pacman -S --needed --noconfirm python-pyqt6 python-pillow
fi
mkdir -p "$HOME/bin/xmx_app" "$HOME/.local/share/applications" "$HOME/.config/xmx-manager"
cp src/xmx-manager.py "$HOME/bin/xmx-manager.py"
cp src/xmx_app/*.py "$HOME/bin/xmx_app/"
chmod +x "$HOME/bin/xmx-manager.py"
cat << DESK > "$HOME/.local/share/applications/xmx-manager.desktop"
[Desktop Entry]
Type=Application
Name=Linux XMX Manager
Comment=Intel Arc XMX, OptiScaler, LSFG-VK & Overlay Manager
Exec=$HOME/bin/xmx-manager.py
Icon=video-display
Terminal=false
Categories=Game;Utility;
DESK
kbuildsycoca6 2>/dev/null || true
echo "Done! Launch 'Linux XMX Manager' from your application menu."
