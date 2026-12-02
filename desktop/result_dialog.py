from PySide6.QtCore import QThread, QTimer, Qt, Signal
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import (
    QDialog, QHBoxLayout, QLabel, QMessageBox, QPushButton, QProgressBar,
    QTextEdit, QToolButton, QVBoxLayout,
)

from config import APP_NAME, DEFAULT_MAX_OUTPUT_TOKENS
from core.clipboard import copy_text
from core.provider_manager import ProviderManager
from core.secrets import SecretStore
from core.usage_tracker import DailyUsageTracker, estimate_tokens
from desktop.worker import OptimizeWorker


class SelectionResultDialog(QDialog):
    """A compact rewrite preview for text captured by the desktop shortcut."""

    expand_requested = Signal(str, str)

    def __init__(self, original_text, parent=None):
        super().__init__(parent)
        self.original_text = original_text.strip()
        self.manager = ProviderManager()
        self.secrets = SecretStore()
        self.usage = DailyUsageTracker()
        self.provider = None
        self.thread = None
        self.worker = None
        self._last_usage = None
        self._request_input_estimate = 0

        self.setWindowTitle(f"{APP_NAME} · Rewrite")
        self.setMinimumSize(400, 280)
        self.resize(440, 320)
        self._build_ui()
        QTimer.singleShot(0, self.optimize)

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 16)
        layout.setSpacing(9)

        header = QHBoxLayout()
        title = QLabel("✦  Rewrite selection")
        title.setObjectName("dialogTitle")
        header.addWidget(title, 1)
        self.expand_btn = QToolButton()
        self.expand_btn.setText("↗")
        self.expand_btn.setToolTip("Open full editor")
        self.expand_btn.setAccessibleName("Open full editor")
        self.expand_btn.setFixedSize(34, 34)
        self.expand_btn.clicked.connect(self.open_full_editor)
        header.addWidget(self.expand_btn)
        layout.addLayout(header)

        self.status = QLabel("Preparing rewrite…")
        self.status.setObjectName("statusText")
        layout.addWidget(self.status)

        self.error_detail = QLabel()
        self.error_detail.setObjectName("errorDetail")
        self.error_detail.setWordWrap(True)
        self.error_detail.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.error_detail.hide()
        layout.addWidget(self.error_detail)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setTextVisible(False)
        layout.addWidget(self.progress)

        self.result = QTextEdit()
        self.result.setReadOnly(True)
        self.result.setPlaceholderText("Improved text will appear here…")
        self.result.setMinimumHeight(105)
        layout.addWidget(self.result, 1)

        actions = QHBoxLayout()
        self.close_btn = QPushButton("Close")
        self.close_btn.setObjectName("secondaryButton")
        self.close_btn.clicked.connect(self.reject)
        self.copy_btn = QPushButton("Copy")
        self.copy_btn.setEnabled(False)
        self.copy_btn.clicked.connect(self.copy_result)
        self.clear_btn = QPushButton("Clear")
        self.clear_btn.setObjectName("secondaryButton")
        self.clear_btn.setEnabled(False)
        self.clear_btn.clicked.connect(self.clear_result)
        self.replace_btn = QPushButton("Copy & return")
        self.replace_btn.setEnabled(False)
        self.replace_btn.setToolTip("Copy the rewrite, close this dialog, then press Ctrl+V in the original field")
        self.replace_btn.clicked.connect(self.replace_in_original_app)
        actions.addWidget(self.close_btn)
        actions.addStretch(1)
        actions.addWidget(self.clear_btn)
        actions.addWidget(self.copy_btn)
        actions.addWidget(self.replace_btn)
        layout.addLayout(actions)

        self.setStyleSheet("""
            QDialog { background: #111827; color: #F8FAFC; }
            QLabel { color: #E2E8F0; font-size: 13px; }
            QLabel#dialogTitle { color: #FFFFFF; font-size: 17px; font-weight: 700; }
            QLabel#statusText { color: #93C5FD; font-weight: 600; }
            QLabel#errorDetail { background: #3F1D2E; color: #FECACA; border: 1px solid #BE123C; border-radius: 6px; padding: 7px; }
            QTextEdit { background: #1E293B; color: #F8FAFC; border: 1px solid #475569; border-radius: 8px; padding: 8px; selection-background-color: #2563EB; selection-color: #FFFFFF; }
            QProgressBar { background: #1E293B; border: 0; border-radius: 3px; min-height: 5px; max-height: 5px; }
            QProgressBar::chunk { background: #2563EB; border-radius: 3px; }
            QPushButton { background: #2563EB; color: #FFFFFF; border: 2px solid transparent; border-radius: 7px; padding: 7px 10px; font-weight: 600; }
            QPushButton:hover { background: #1D4ED8; }
            QPushButton:focus, QToolButton:focus { border-color: #BFDBFE; }
            QPushButton:disabled { background: #334155; color: #CBD5E1; }
            QPushButton#secondaryButton, QToolButton { background: #1E293B; color: #E2E8F0; border: 1px solid #475569; border-radius: 7px; }
            QPushButton#secondaryButton:hover, QToolButton:hover { background: #334155; }
        """)

    def optimize(self):
        if not self.original_text:
            self.failed("No selected text was received. Select text, then try the shortcut again.")
            return
        try:
            self.provider = self.manager.build(self.secrets)
            provider_id = self.manager.active_id
            limit = self.manager.daily_limit()
            self._request_input_estimate = estimate_tokens(self.original_text)
            reservation = self._request_input_estimate + DEFAULT_MAX_OUTPUT_TOKENS
            allowed, reason = self.usage.can_start(provider_id, limit, reservation)
            if not allowed:
                self.failed(reason)
                return
            model = self.manager.model() or "default"
            self.manager.set_model(model)
            self.thread = QThread(self)
            self.worker = OptimizeWorker(
                self.provider, self.original_text, "Professional", model, DEFAULT_MAX_OUTPUT_TOKENS
            )
            self.worker.moveToThread(self.thread)
            self.thread.started.connect(self.worker.run)
            self.worker.fragment.connect(self.append_fragment)
            self.worker.usage_received.connect(self.capture_usage)
            self.worker.succeeded.connect(self.optimization_finished)
            self.worker.failed.connect(self.failed)
            self.worker.succeeded.connect(self.thread.quit)
            self.worker.failed.connect(self.thread.quit)
            self.thread.finished.connect(self.worker.deleteLater)
            self.thread.finished.connect(
                lambda thread=self.thread, worker=self.worker: self._release_worker_thread(thread, worker)
            )
            self.thread.finished.connect(self.thread.deleteLater)
            self.status.setText(f"Optimizing with {self.provider.display_name}…")
            self.thread.start()
        except Exception as exc:
            self.failed(str(exc))

    def append_fragment(self, value):
        cursor = self.result.textCursor()
        cursor.movePosition(QTextCursor.End)
        cursor.insertText(value)
        self.result.setTextCursor(cursor)
        self.result.ensureCursorVisible()

    def capture_usage(self, usage):
        if usage and usage.total_tokens is not None:
            self._last_usage = usage

    def _record_request(self):
        if self._last_usage and self._last_usage.total_tokens is not None:
            input_n = self._last_usage.input_tokens
            output_n = self._last_usage.output_tokens
            if input_n is None or output_n is None:
                input_n = self._request_input_estimate
                output_n = max(0, self._last_usage.total_tokens - input_n)
            self.usage.record(self.manager.active_id, input_n, output_n, self._last_usage.source)
        else:
            self.usage.record_estimate(
                self.manager.active_id, self._request_input_estimate, DEFAULT_MAX_OUTPUT_TOKENS
            )

    def _release_worker_thread(self, thread, worker):
        if self.thread is thread:
            self.thread = None
        if self.worker is worker:
            self.worker = None

    def optimization_finished(self):
        self._record_request()
        self.progress.hide()
        self.status.setText("Rewrite ready")
        has_result = bool(self.result.toPlainText().strip())
        self.copy_btn.setEnabled(has_result)
        self.clear_btn.setEnabled(has_result)
        self.replace_btn.setEnabled(has_result)

    def failed(self, message):
        self.progress.hide()
        self.status.setText("Could not optimize")
        self.error_detail.setText(f"{message}\n\nUse ↗ to open the full editor and check provider settings.")
        self.error_detail.show()

    def clear_result(self):
        self.result.clear()
        self.copy_btn.setEnabled(False)
        self.clear_btn.setEnabled(False)
        self.replace_btn.setEnabled(False)
        self.status.setText("Rewrite cleared")

    def copy_result(self):
        value = self.result.toPlainText().strip()
        if not value:
            return
        try:
            copy_text(value)
            self.status.setText("Copied · press Ctrl+V in the original field")
        except Exception as exc:
            QMessageBox.warning(self, "Clipboard error", str(exc))

    def replace_in_original_app(self):
        value = self.result.toPlainText().strip()
        if not value:
            return
        try:
            copy_text(value)
        except Exception as exc:
            QMessageBox.warning(self, "Clipboard error", str(exc))
            return
        self.accept()

    def open_full_editor(self):
        if self.thread and self.thread.isRunning():
            self.status.setText("Finish the current rewrite before opening the full editor")
            return
        self.expand_requested.emit(self.original_text, self.result.toPlainText())
        self.accept()

    def reject(self):
        if self.thread and self.thread.isRunning():
            self.status.setText("Optimization is still running. Please wait for it to finish.")
            return
        super().reject()
