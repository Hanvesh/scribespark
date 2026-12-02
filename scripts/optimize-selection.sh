#!/usr/bin/env bash
# Wayland selection launcher for ScribeSpark.
# Reads PRIMARY selection first, then the regular clipboard.
set -euo pipefail

PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON="$PROJECT_DIR/.venv/bin/python"

if [[ ! -x "$PYTHON" ]]; then
  notify-send "ScribeSpark" "Python environment missing. Run ./install.sh in the project directory." || true
  exit 1
fi

if ! command -v wl-paste >/dev/null 2>&1; then
  notify-send "ScribeSpark" "wl-paste is missing. Install wl-clipboard." || true
  exit 1
fi

# Keep selected text out of argv and the shell command line.
selected_text="$(wl-paste --primary --no-newline 2>/dev/null || true)"
if [[ -z "${selected_text//[[:space:]]/}" ]]; then
  selected_text="$(wl-paste --no-newline 2>/dev/null || true)"
fi

if [[ -z "${selected_text//[[:space:]]/}" ]]; then
  notify-send "ScribeSpark" "No text found. Try selecting text, or copy it with Ctrl+C first." || true
  exit 0
fi

printf '%s' "$selected_text" | "$PYTHON" "$PROJECT_DIR/app.py" --selection-stdin
