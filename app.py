#!/usr/bin/env python3
import argparse
import sys
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication
from desktop.main_window import MainWindow
from desktop.result_dialog import SelectionResultDialog
from config import APP_NAME


def apply_theme(app):
    """Apply a consistent accessible dark palette to windows and native Qt popups."""
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor("#111827"))
    palette.setColor(QPalette.WindowText, QColor("#F8FAFC"))
    palette.setColor(QPalette.Base, QColor("#1E293B"))
    palette.setColor(QPalette.AlternateBase, QColor("#334155"))
    palette.setColor(QPalette.Text, QColor("#F8FAFC"))
    palette.setColor(QPalette.Button, QColor("#2563EB"))
    palette.setColor(QPalette.ButtonText, QColor("#FFFFFF"))
    palette.setColor(QPalette.Highlight, QColor("#2563EB"))
    palette.setColor(QPalette.HighlightedText, QColor("#FFFFFF"))
    palette.setColor(QPalette.PlaceholderText, QColor("#CBD5E1"))
    palette.setColor(QPalette.ToolTipBase, QColor("#1E293B"))
    palette.setColor(QPalette.ToolTipText, QColor("#F8FAFC"))
    palette.setColor(QPalette.Disabled, QPalette.Text, QColor("#CBD5E1"))
    palette.setColor(QPalette.Disabled, QPalette.WindowText, QColor("#CBD5E1"))
    palette.setColor(QPalette.Disabled, QPalette.ButtonText, QColor("#CBD5E1"))
    palette.setColor(QPalette.Disabled, QPalette.Button, QColor("#334155"))
    app.setPalette(palette)
    app.setStyleSheet("""
        QTextBrowser { background: #1E293B; color: #F8FAFC; border: 1px solid #475569; border-radius: 8px; padding: 9px; selection-background-color: #2563EB; selection-color: #FFFFFF; }
        QTextBrowser:focus { border: 1px solid #60A5FA; }
        QTextBrowser a { color: #93C5FD; }
        QToolTip { background: #1E293B; color: #F8FAFC; border: 1px solid #60A5FA; padding: 6px; }
    """)


def main():
    parser = argparse.ArgumentParser(description=APP_NAME)
    parser.add_argument("--selection-stdin", action="store_true")
    args = parser.parse_args()
    initial_text = sys.stdin.read() if args.selection_stdin else ""
    app = QApplication(sys.argv[:1])
    app.setApplicationName(APP_NAME)
    apply_theme(app)
    if args.selection_stdin:
        dialog = SelectionResultDialog(initial_text)

        def open_full_editor(original_text, result_text):
            full_window = MainWindow(original_text)
            if result_text:
                full_window.result.setPlainText(result_text)
            app.full_window = full_window
            full_window.show()

        dialog.expand_requested.connect(open_full_editor)
        app.selection_dialog = dialog
        dialog.show()
    else:
        window = MainWindow()
        app.full_window = window
        window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
