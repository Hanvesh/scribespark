#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ "${XDG_SESSION_TYPE:-}" != "wayland" ]]; then
  echo "Warning: ScribeSpark is designed for Ubuntu Wayland."
fi
sudo apt update
sudo apt install -y python3 python3-venv python3-pip wl-clipboard libnotify-bin gnome-keyring
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
chmod +x run.sh install.sh scripts/optimize-selection.sh
echo
echo "Installation complete."
echo "Start with: ./run.sh"
echo "Configure providers in Settings → AI providers."
echo "Shortcut command: $(pwd)/scripts/optimize-selection.sh"
