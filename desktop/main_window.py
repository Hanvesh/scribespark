from PySide6.QtCore import Qt, QThread
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit,
    QPushButton, QComboBox, QMessageBox, QApplication
)
from config import APP_NAME, DEFAULT_MODEL
from core.ai_engine import get_models
from core.clipboard import copy_text
from desktop.worker import OptimizeWorker

class MainWindow(QMainWindow):
    def __init__(self, initial_text=""):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(760, 650)
        self._thread = None
        self._worker = None
        self._build_ui(initial_text)

    def _build_ui(self, initial_text):
        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(12)

        title = QLabel("✦ ScribeSpark")
        title.setStyleSheet("font-size: 25px; font-weight: 700;")
        subtitle = QLabel("Your private, local-first writing assistant")
        subtitle.setStyleSheet("color: #7b8492; font-size: 12px;")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        self.status = QLabel("LOCAL AI  •  OLLAMA")
        self.status.setStyleSheet("color: #269b68; font-weight: 600;")
        layout.addWidget(self.status)

        mode_row = QHBoxLayout()
        mode_row.addWidget(QLabel("Writing style"))
        self.mode = QComboBox()
        self.mode.addItems(["Professional", "Concise", "Technical", "Grammar", "Jira", "Casual"])
        mode_row.addWidget(self.mode, 1)
        mode_row.addWidget(QLabel("Model"))
        self.model = QComboBox()
        self.model.addItem(DEFAULT_MODEL)
        self.model.setEditable(True)
        mode_row.addWidget(self.model, 1)
        layout.addLayout(mode_row)

        layout.addWidget(QLabel("YOUR TEXT"))
        self.original = QTextEdit()
        self.original.setPlaceholderText("Paste text here, or launch ScribeSpark from your Wayland selection shortcut…")
        self.original.setPlainText(initial_text)
        self.original.setMinimumHeight(175)
        layout.addWidget(self.original, 1)

        action_row = QHBoxLayout()
        self.optimize_button = QPushButton("✦  Optimize text")
        self.optimize_button.setMinimumHeight(40)
        self.optimize_button.clicked.connect(self.optimize_text)
        self.models_button = QPushButton("Refresh models")
        self.models_button.clicked.connect(self.refresh_models)
        action_row.addWidget(self.optimize_button, 2)
        action_row.addWidget(self.models_button, 1)
        layout.addLayout(action_row)

        layout.addWidget(QLabel("OPTIMIZED RESULT"))
        self.result = QTextEdit()
        self.result.setPlaceholderText("Your improved text will appear here…")
        self.result.setMinimumHeight(175)
        layout.addWidget(self.result, 1)

        result_row = QHBoxLayout()
        self.copy_button = QPushButton("Copy optimized text")
        self.copy_button.clicked.connect(self.copy_result)
        self.copy_close_button = QPushButton("Copy & close")
        self.copy_close_button.clicked.connect(self.copy_and_close)
        result_row.addWidget(self.copy_button, 1)
        result_row.addWidget(self.copy_close_button, 1)
        layout.addLayout(result_row)

        footer = QLabel(
            "Private by design: prompts go only to Ollama on this computer. "
            "To replace text in the original app, return there and press Ctrl+V."
        )
        footer.setWordWrap(True)
        footer.setStyleSheet("color: #7b8492; font-size: 11px;")
        layout.addWidget(footer)

        self.setCentralWidget(root)
        self.setStyleSheet("""
            QMainWindow { background: #151922; color: #e9edf4; }
            QWidget { color: #e9edf4; font-size: 13px; }
            QTextEdit, QComboBox {
                background: #202735; border: 1px solid #364153;
                border-radius: 8px; padding: 9px; selection-background-color: #4263eb;
            }
            QPushButton {
                background: #344b86; border: 0; border-radius: 8px;
                padding: 10px 14px; font-weight: 600;
            }
            QPushButton:hover { background: #4263a8; }
            QPushButton:disabled { background: #343b48; color: #87909f; }
        """)

    def refresh_models(self):
        try:
            models = get_models()
            current = self.model.currentText()
            self.model.clear()
            self.model.addItems(models or [DEFAULT_MODEL])
            if current:
                self.model.setCurrentText(current)
            self.status.setText(f"LOCAL AI  •  {len(models)} model(s) available")
        except Exception as exc:
            QMessageBox.warning(self, "Ollama unavailable", str(exc))

    def optimize_text(self):
        source = self.original.toPlainText().strip()
        if not source:
            QMessageBox.information(self, APP_NAME, "Paste or select some text first.")
            return
        if self._thread and self._thread.isRunning():
            return

        self.optimize_button.setEnabled(False)
        self.status.setText("OPTIMIZING LOCALLY…")
        self.result.clear()

        self._thread = QThread(self)
        self._worker = OptimizeWorker(source, self.mode.currentText(), self.model.currentText().strip() or DEFAULT_MODEL)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.succeeded.connect(self._on_success)
        self._worker.failed.connect(self._on_failure)
        self._worker.succeeded.connect(self._thread.quit)
        self._worker.failed.connect(self._thread.quit)
        self._thread.finished.connect(self._worker.deleteLater)
        self._thread.finished.connect(self._thread.deleteLater)
        self._thread.start()

    def _on_success(self, text):
        self.result.setPlainText(text)
        self.optimize_button.setEnabled(True)
        self.status.setText("DONE  •  PROCESSED ON YOUR DEVICE")

    def _on_failure(self, message):
        self.optimize_button.setEnabled(True)
        self.status.setText("OPTIMIZATION FAILED")
        QMessageBox.warning(
            self, "Could not optimize",
            f"{message}\n\nCheck that Ollama is running and the selected model is installed."
        )

    def copy_result(self):
        text = self.result.toPlainText().strip()
        if not text:
            return
        try:
            copy_text(text)
            self.status.setText("COPIED  •  RETURN TO THE ORIGINAL APP AND PRESS CTRL+V")
        except Exception as exc:
            QMessageBox.warning(self, "Clipboard error", str(exc))

    def copy_and_close(self):
        if self.result.toPlainText().strip():
            self.copy_result()
            self.close()
