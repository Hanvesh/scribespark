#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [[ "${XDG_SESSION_TYPE:-}" != "wayland" ]]; then
  echo "Warning: XDG_SESSION_TYPE is '${XDG_SESSION_TYPE:-unset}', not 'wayland'."
  echo "This project is designed for Ubuntu Wayland."
fi

sudo apt update
sudo apt install -y python3 python3-venv python3-pip wl-clipboard libnotify-bin

python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt

if ! command -v ollama >/dev/null 2>&1; then
  curl -fsSL https://ollama.com/install.sh | sh
fi

if command -v systemctl >/dev/null 2>&1; then
  sudo systemctl enable --now ollama || true
fi

if ! curl -fsS http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
  echo "Ollama API is not responding. Start it with: ollama serve"
  exit 1
fi

ollama pull qwen3:4b

chmod +x run.sh scripts/optimize-selection.sh
echo
echo "ScribeSpark installation complete."
echo "Run: ./run.sh"
echo "Shortcut command: $(pwd)/scripts/optimize-selection.sh"
