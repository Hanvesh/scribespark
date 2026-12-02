#!/usr/bin/env bash
set -euo pipefail
PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON="$PROJECT_DIR/.venv/bin/python"
if [[ ! -x "$PYTHON" ]]; then
  notify-send "ScribeSpark" "Run ./install.sh in the project folder first." || true
  exit 1
fi
if ! command -v wl-paste >/dev/null 2>&1; then
  notify-send "ScribeSpark" "Install wl-clipboard first." || true
  exit 1
fi
selected="$(wl-paste --primary --no-newline 2>/dev/null || true)"
if [[ -z "${selected//[[:space:]]/}" ]]; then
  selected="$(wl-paste --no-newline 2>/dev/null || true)"
fi
if [[ -z "${selected//[[:space:]]/}" ]]; then
  notify-send "ScribeSpark" "No selected text. Try Ctrl+C and invoke the shortcut again." || true
  exit 0
fi
printf '%s' "$selected" | "$PYTHON" "$PROJECT_DIR/app.py" --selection-stdin
