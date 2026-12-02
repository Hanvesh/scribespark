#!/usr/bin/env python3
import argparse
import sys
from PySide6.QtWidgets import QApplication
from desktop.main_window import MainWindow
from config import APP_NAME

def parse_args():
    parser = argparse.ArgumentParser(description=APP_NAME)
    parser.add_argument(
        "--selection-stdin",
        action="store_true",
        help="Read selected text from stdin (used by the Wayland shortcut script).",
    )
    return parser.parse_args()

def main():
    args = parse_args()
    initial_text = sys.stdin.read() if args.selection_stdin else ""

    app = QApplication(sys.argv[:1])
    app.setApplicationName(APP_NAME)
    window = MainWindow(initial_text)
    window.show()

    if initial_text.strip():
        window.optimize_text()

    return app.exec()

if __name__ == "__main__":
    raise SystemExit(main())
